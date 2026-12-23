#
#    Copyright (c) 2009-2024 Tom Keffer <tkeffer@gmail.com> and Matthew Wall
#
#    See the file LICENSE.txt for your rights.
#
"""Actions related to listing and running RESTful upload services.

Normally, RESTful uploads (Weather Underground, CWOP, PWSWeather, etc.) happen
only when the WeeWX engine receives a new archive record. These actions allow a
RESTful upload to be forced manually, outside of the engine's scheduler.
"""

import importlib.util
import json
import logging
import os.path
import queue
import shutil
import socket
import sys

import weewx.engine
import weewx.manager
import weewx.restx
import weeutil.weeutil
import weewx.station
from weeutil.config import accumulateLeaves
from weeutil.weeutil import bcolors, timestamp_to_string, to_bool

log = logging.getLogger('weectl-rest')


def list_rest(config_dict):
    """List all configured RESTful services, along with whether they are enabled.

    Args:
        config_dict (dict): The configuration dictionary.
    """

    # Instantiate a dummy engine. This loads (and starts) all the configured services,
    # including the RESTful ones.
    engine = weewx.engine.DummyEngine(config_dict)
    try:
        service_map = _build_service_map(engine, config_dict)

        if not service_map:
            print("No RESTful services are configured.")
            return

        # Print a header
        print(f"\n{bcolors.BOLD}{'Service':<20} {'Enabled':^8}  {'Class'}{bcolors.ENDC}")

        for svc_path, name, inst in service_map:
            enabled = _is_enabled(inst)
            print(f"{name:<20} {'Y' if enabled else 'N':^8}  {svc_path}")
    finally:
        engine.shutDown()


def run_rest(config_dict, services=None):
    """Force an upload to one or more RESTful services.

    Args:
        config_dict (dict): The configuration dictionary.
        services (list[str]|None): The names of the services to upload to. If None or
            empty, all enabled RESTful services will be uploaded to.
    """

    # Use a sane default socket timeout, the same as 'weectl report run' does.
    socket.setdefaulttimeout(10)

    # Instantiate a dummy engine. This loads (and starts) all the configured services,
    # including the RESTful ones.
    engine = weewx.engine.DummyEngine(config_dict)
    try:
        service_map = _build_service_map(engine, config_dict)

        # Figure out which services the user asked for.
        if services:
            # Build a set of all the names a service can be matched by (case-insensitive).
            known = set()
            for svc_path, name, _inst in service_map:
                known.add(name.lower())
                known.add(svc_path.split('.')[-1].lower())
            # Warn about any names that don't match a configured service.
            for requested in services:
                if requested.lower() not in known:
                    print(f"Unknown RESTful service: '{requested}'. "
                          f"Use 'weectl rest list' to see configured services.",
                          file=sys.stderr)
            wanted = {s.lower() for s in services}
            selected = [t for t in service_map
                        if t[1].lower() in wanted
                        or t[0].split('.')[-1].lower() in wanted]
        else:
            selected = service_map

        if not selected:
            print("No matching RESTful services to run.")
            return

        # Retrieve the most recent archive record from the database. This is the record
        # that will be uploaded.
        try:
            binding = config_dict['StdArchive']['data_binding']
        except KeyError:
            binding = 'wx_binding'

        with weewx.manager.DBBinder(config_dict) as db_binder:
            db_manager = db_binder.get_manager(binding)
            ts = db_manager.lastGoodStamp()
            record = db_manager.getRecord(ts) if ts else None

        if record is None:
            print("No archive record is available to upload.", file=sys.stderr)
            return

        print(f"Uploading record for {timestamp_to_string(record['dateTime'])}")

        for svc_path, name, inst in selected:
            if not _is_enabled(inst):
                print(f"{name}: not enabled; skipping.")
                continue
            _force_post(name, inst, record)
    finally:
        engine.shutDown()

    print("Done.")


# Services whose post can be shown with 'weectl rest show'. Each entry is
# (config section, service class, thread class, option that turns it on).
SHOWABLE = (
    ('StationRegistry', 'weewx.restx.StdStationRegistry', 'weewx.restx.StationRegistryThread',
     'register_this_station'),
    ('StationCensus', 'weewx.restx.StdStationCensus', 'weewx.restx.StationCensusThread',
     'enable'),
)


def show_rest(config_dict, services=None, out=None):
    """Print, as indented JSON, what the station registry and the station census would send.

    Nothing is sent. Notes, such as a service not being enabled, go to stderr, so that
    stdout holds only JSON.

    Args:
        config_dict (dict): The configuration dictionary.
        services (list[str]|None): The names of the services to show, such as
            'StationCensus' or 'census'. If None or empty, show all of them.
        out (file|None): Where to write the JSON. Default is stdout.

    Returns:
        dict: What was printed, keyed by service name.
    """
    out = out or sys.stdout

    selected = []
    for entry in SHOWABLE:
        section, svc_path = entry[0], entry[1]
        names = {section.lower(), svc_path.split('.')[-1].lower(),
                 section.lower().replace('station', '')}
        if not services or names & {s.lower() for s in services}:
            selected.append(entry)
    if services:
        known = {n for e in SHOWABLE
                 for n in (e[0].lower(), e[1].split('.')[-1].lower(),
                           e[0].lower().replace('station', ''))}
        for requested in services:
            if requested.lower() not in known:
                print(f"Cannot show service '{requested}'. Choose from: "
                      f"{', '.join(e[0] for e in SHOWABLE)}.", file=sys.stderr)

    configured = config_dict.get('Engine', {}).get('Services', {}).get('restful_services', [])
    configured = weeutil.weeutil.option_as_list(configured) or []
    stn_info = weewx.station.StationInfo(**config_dict.get('Station', {}))

    result = {}
    for section, svc_path, thread_path, flag in selected:
        try:
            site_dict = accumulateLeaves(config_dict['StdRESTful'][section], max_level=1)
        except KeyError:
            print(f"{section}: no [StdRESTful] / [[{section}]] section. Nothing to show.",
                  file=sys.stderr)
            continue
        site_dict = dict(site_dict)
        enabled = to_bool(site_dict.pop(flag, False))
        service_class = weeutil.weeutil.get_object(svc_path)
        thread_class = weeutil.weeutil.get_object(thread_path)
        try:
            if section == 'StationRegistry':
                kwargs = service_class.thread_kwargs(site_dict, config_dict, stn_info,
                                                     entry_path=_weewxd_path())
            else:
                kwargs = service_class.thread_kwargs(site_dict, config_dict,
                                                     entry_path=_weewxd_path())
        except ValueError as e:
            print(f"{section}: nothing would be sent: {e}", file=sys.stderr)
            continue

        # Build the thread, but do not start it. Then ask it for the body of the post.
        thread = thread_class(queue.Queue(), **kwargs)
        body, _ = thread.get_post_body(None)
        result[section] = {'url': thread.format_url(None), 'body': json.loads(body)}

        if not enabled:
            print(f"{section}: not enabled ({flag} is false). This is what would be sent "
                  f"if it were.", file=sys.stderr)
        if svc_path not in configured:
            print(f"{section}: {svc_path} is not in [Engine] / [[Services]] / "
                  f"restful_services, so it will not run.", file=sys.stderr)
        if section == 'StationRegistry':
            print(f"{section}: station_model is taken from the driver when weewxd runs, "
                  f"so it may differ.", file=sys.stderr)
            if kwargs.get('legacy_fields'):
                print(f"{section}: there is no [[StationCensus]] section, so installation "
                      f"details are sent with the registration. Run 'weectl station "
                      f"upgrade --what config' to move them to the census.", file=sys.stderr)
        if 'entry_path' in result[section]['body']:
            print(f"{section}: entry_path is where weewxd appears to be installed; "
                  f"weewxd reports its own path.", file=sys.stderr)

    print(json.dumps(result, indent=2), file=out)
    return result


def _weewxd_path():
    """Best guess at the path weewxd will report as its entry point. Prefer the weewxd
    that sits beside the program that is running now, which is usually weectl."""
    here = getattr(sys.modules['__main__'], '__file__', None)
    if here:
        here_dir = os.path.dirname(os.path.abspath(here))
        for name in ('weewxd', 'weewxd.py'):
            candidate = os.path.join(here_dir, name)
            if os.path.isfile(candidate):
                return candidate
    path = shutil.which('weewxd')
    if path:
        return path
    spec = importlib.util.find_spec('weewxd')
    if spec and spec.origin:
        return spec.origin
    return 'Unknown'


def _build_service_map(engine, config_dict):
    """Build a list describing the configured RESTful services.

    Args:
        engine (weewx.engine.DummyEngine): The dummy engine, which has already loaded
            and started all the configured services.
        config_dict (dict): The configuration dictionary.

    Returns:
        list[tuple]: A list of 3-way tuples (svc_path, name, instance), where
            'svc_path' is the fully-qualified class path from the configuration file,
            'name' is a short, user-friendly name, and 'instance' is the loaded service
            object (or None if it could not be loaded).
    """
    # Retrieve the list of configured RESTful services. ConfigObj parses a single entry
    # (no trailing comma) as a string, so coerce to a list.
    services = config_dict['Engine']['Services'].get('restful_services', [])
    if not isinstance(services, list):
        services = [services]

    service_map = []
    for svc_path in services:
        if not svc_path:
            continue
        # Find the loaded instance whose class matches this configuration entry.
        inst = None
        try:
            klass = weeutil.weeutil.get_object(svc_path)
        except Exception:
            klass = None
        if klass is not None:
            for obj in engine.service_obj:
                if type(obj) is klass:
                    inst = obj
                    break
        service_map.append((svc_path, _short_name(svc_path), inst))

    return service_map


def _short_name(svc_path):
    """Derive a short, user-friendly name from a service class path.

    For example, 'weewx.restx.StdWunderground' becomes 'Wunderground'.

    Args:
        svc_path (str): The fully-qualified class path of a RESTful service.

    Returns:
        str: A short, user-friendly name for the service.
    """
    cls = svc_path.split('.')[-1]
    if cls.startswith('Std'):
        cls = cls[3:]
    return cls


def _is_enabled(inst):
    """A RESTful service is considered enabled if it was loaded and started a thread."""
    return inst is not None and (hasattr(inst, 'archive_thread')
                                 or hasattr(inst, 'loop_thread'))


def _force_post(name, inst, record):
    """Force a single record to be posted to a RESTful service.

    The post is done by calling the posting thread's process_record() directly. This
    bypasses the normal skip_this_post() checks (the 'stale' and 'post_interval'
    gates), so the upload happens regardless of when the last upload occurred.

    Args:
        name (str): A short, user-friendly name for the service.
        inst (weewx.restx.StdRESTful): The loaded service instance.
        record (dict): The archive record to be posted.
    """
    thread = inst.archive_thread

    try:
        if thread.manager_dict is not None:
            with weewx.manager.open_manager(thread.manager_dict) as dbmanager:
                thread.process_record(record, dbmanager)
        else:
            thread.process_record(record, None)
    except weewx.restx.AbortedPost as e:
        print(f"{name}: post skipped: {e}")
    except weewx.restx.BadLogin as e:
        print(f"{name}: bad login: {e}", file=sys.stderr)
    except weewx.restx.FailedPost as e:
        print(f"{name}: upload FAILED: {e}", file=sys.stderr)
    except Exception as e:
        print(f"{name}: upload error: {e}", file=sys.stderr)
        log.error("rest run: unexpected error posting to %s: %s", name, e)
    else:
        print(f"{name}: upload successful.")
