# weectl rest

Use the `weectl` subcommand `rest` to list the configured RESTful upload
services, to force an upload on demand, and to show what the station registry
and the station census would send.

RESTful services are the uploaders that publish your data to online weather
networks, such as the Weather Underground, CWOP, PWSWeather, WOW-BE, AWEKAS, and
the WeeWX station registry and census. They are configured in the `[StdRESTful]` section of
`weewx.conf`.

Specify `--help` to see the actions and options.

## List RESTful services

    weectl rest list
        [--config=FILENAME]

The `list` action lists all the RESTful services configured in
`restful_services` (under `[Engine] / [[Services]]`), along with whether each
one is enabled. A service is considered _enabled_ if it has been configured with
everything it needs to run (for example, the Weather Underground requires a
`station` and `password`). 

For example:

```
$ weectl rest list
Using configuration file /home/ted_user/weewx-data/weewx.conf

Service              Enabled   Class
StationRegistry         N      weewx.restx.StdStationRegistry
StationCensus           N      weewx.restx.StdStationCensus
Wunderground            Y      weewx.restx.StdWunderground
PWSweather              N      weewx.restx.StdPWSweather
CWOP                    N      weewx.restx.StdCWOP
WOWBE                   N      weewx.restx.StdWOWBE
AWEKAS                  N      weewx.restx.StdAWEKAS
```

## Force an upload on demand

    weectl rest run [NAME ...]
        [--config=FILENAME]

In normal operation, WeeWX uploads to a RESTful service only when a new archive
record arrives, and only as often as the service's posting schedule allows. The
action `weectl rest run` forces an immediate upload of the most recent archive
record in the database, irrespective of the normal posting schedule (the
`stale` and `post_interval` limits are ignored). It uses the same configuration
file that `weewxd` uses.

The names of the services to upload to can be given on the command line,
separated by spaces. Names are _case insensitive_, and can be given either as
the short name shown by `weectl rest list` (for example, `Wunderground`) or as
the class name (for example, `StdWunderground`). Use `weectl rest list` to
determine the names.

For example, to force an upload to the Weather Underground and CWOP:

    weectl rest run Wunderground CWOP

If no names are given, then all _enabled_ services will be run:

    # Upload to all enabled services:
    weectl rest run

Uploading will only be done to enabled services. If you name a service that is 
not enabled, it will be skipped with a notice.

## Show what the station registry and census would send

    weectl rest show [NAME ...]
        [--config=FILENAME]

Prints, as indented JSON, what the [station registry](../reference/weewx-options/stdrestful.md#stationregistry)
and the [station census](../reference/weewx-options/stdrestful.md#stationcensus)
would send to weewx.com, and where. Nothing is sent. Services that are not
enabled are shown too, so you can check what would be sent before turning them
on. Use `NAME` to show only `StationRegistry` (or `registry`) or
`StationCensus` (or `census`).

Notes, such as a service not being enabled, go to stderr, so stdout holds only
JSON and can be piped to other tools.

```
$ weectl rest show census
Using configuration file /home/ted_user/weewx-data/weewx.conf
StationCensus: entry_path is where weewxd appears to be installed; weewxd reports its own path.
{
  "StationCensus": {
    "url": "https://weewx.com/api/v2/census/",
    "body": {
      "station_uuid": "680888cc-d15d-4123-9ac1-82272cc032ac",
      "weewx_info": "5.7.0",
      "python_info": "3.13.5",
      "platform_info": "Linux-6.12.0-amd64-x86_64-with-glibc2.41",
      "config_path": "~/weewx-data/weewx.conf",
      "entry_path": "~/weewx-venv/bin/weewxd"
    }
  }
}
```

Two values may differ from what `weewxd` sends. `station_model` comes from the
driver when `weewxd` runs. `entry_path` is the path that `weewxd` reports for
itself.

Names that could identify you are hidden in the two paths, as shown here.

## Options

### --config

Path to the configuration file. Default is `~/weewx-data/weewx.conf`.

### --help

Show the help message, then exit.
