#
#    Copyright (c) 2009-2024 Tom Keffer <tkeffer@gmail.com> and Matthew Wall
#
#    See the file LICENSE.txt for your rights.
#
"""List RESTful services and force uploads on demand."""

import contextlib
import sys

import weecfg
import weectllib
import weectllib.rest_actions
from weeutil.weeutil import bcolors

rest_list_usage = f"""{bcolors.BOLD}weectl rest list
            [--config=FILENAME]{bcolors.ENDC}
"""
rest_run_usage = f"""  {bcolors.BOLD}weectl rest run [NAME ...]
            [--config=FILENAME]{bcolors.ENDC}
"""

rest_show_usage = f"""  {bcolors.BOLD}weectl rest show [NAME ...]
            [--config=FILENAME]{bcolors.ENDC}
"""

rest_usage = '\n     '.join((rest_list_usage, rest_run_usage, rest_show_usage))

show_epilog = """Print, as indented JSON, what the station registry and the station census
would send to weewx.com. Nothing is sent. Services that are not enabled are shown
too, so you can see what would be sent before you turn them on. NAME can be
StationRegistry (or registry) and StationCensus (or census). Notes go to stderr,
so the output can be piped to other tools."""

run_epilog = """In normal operation, WeeWX uploads to RESTful services only when a new archive
record arrives. This command forces an upload of the most recent archive record,
irrespective of the normal posting schedule. Use 'weectl rest list' to see the
names of the configured RESTful services."""


def add_subparser(subparsers):
    rest_parser = subparsers.add_parser('rest',
                                        usage=rest_usage,
                                        description='List RESTful services, or force an upload',
                                        help="List RESTful services, or force an upload.")
    # 1. The 'prog' argument is necessary to get a proper error message.
    #    See Python issue https://bugs.python.org/issue42297
    # 2. Python 3.6 does not have the "required" keyword. Catching the resultant "TypeError"
    #    exception results in multiple subparsers, so we need to detect v3.6 before the call.
    if sys.version_info[1] > 6:
        action_parser = rest_parser.add_subparsers(dest='action',
                                                   prog='weectl rest',
                                                   title="Which action to take",
                                                   required=True)
    else:
        # No "required" keyword for Python 3.6. Omit it. Things will work, but error message will
        # be less helpful.
        action_parser = rest_parser.add_subparsers(dest='action',
                                                   prog='weectl rest',
                                                   title="Which action to take")


    # ---------- Action 'list' ----------
    list_rest_parser = action_parser.add_parser('list',
                                                description="List all configured RESTful services",
                                                usage=rest_list_usage,
                                                help='List all configured RESTful services')
    list_rest_parser.add_argument('--config',
                                  metavar='FILENAME',
                                  help=f'Path to configuration file. '
                                       f'Default is "{weecfg.default_config_path}".')
    list_rest_parser.set_defaults(func=weectllib.dispatch)
    list_rest_parser.set_defaults(action_func=list_rest)

    # ---------- Action 'run' ----------
    run_rest_parser = action_parser.add_parser('run',
                                               description="Force an upload to RESTful services",
                                               usage=rest_run_usage,
                                               help='Force an upload to RESTful services',
                                               epilog=run_epilog)
    run_rest_parser.add_argument('--config',
                                 metavar='FILENAME',
                                 help=f'Path to configuration file. '
                                      f'Default is "{weecfg.default_config_path}".')
    run_rest_parser.add_argument('services',
                                 nargs="*",
                                 metavar='NAME',
                                 help="Services to upload to, separated by spaces. "
                                      "Names are case insensitive. "
                                      "If not given, all enabled services will be run.")
    run_rest_parser.set_defaults(func=weectllib.dispatch)
    run_rest_parser.set_defaults(action_func=run_rest)

    # ---------- Action 'show' ----------
    show_rest_parser = action_parser.add_parser('show',
                                                description="Show what the station registry "
                                                            "and census would send",
                                                usage=rest_show_usage,
                                                help='Show, as JSON, what the station registry '
                                                     'and census would send',
                                                epilog=show_epilog)
    show_rest_parser.add_argument('--config',
                                  metavar='FILENAME',
                                  help=f'Path to configuration file. '
                                       f'Default is "{weecfg.default_config_path}".')
    show_rest_parser.add_argument('services',
                                  nargs="*",
                                  metavar='NAME',
                                  help="Services to show, separated by spaces. "
                                       "Names are case insensitive. "
                                       "If not given, all of them are shown.")
    show_rest_parser.set_defaults(func=dispatch_json)
    show_rest_parser.set_defaults(action_func=show_rest)


def dispatch_json(namespace):
    """Like weectllib.dispatch(), but anything printed while starting up, such as which
    configuration file is used, goes to stderr. Then stdout holds only the JSON."""
    real_func = namespace.action_func

    def action_func(config_dict, ns):
        sys.stdout = real_stdout
        real_func(config_dict, ns)

    real_stdout = sys.stdout
    namespace.action_func = action_func
    try:
        with contextlib.redirect_stdout(sys.stderr):
            weectllib.dispatch(namespace)
    finally:
        sys.stdout = real_stdout


def list_rest(config_dict, _):
    weectllib.rest_actions.list_rest(config_dict)


def run_rest(config_dict, namespace):
    weectllib.rest_actions.run_rest(config_dict, services=namespace.services)


def show_rest(config_dict, namespace):
    weectllib.rest_actions.show_rest(config_dict, services=namespace.services)
