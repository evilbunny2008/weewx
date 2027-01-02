<!-- This page is machine-generated: drafted by an LLM from the WeeWX source
     and the existing documentation. It needs human review. -->

# Tag quick reference

This page lists the tags that come with WeeWX, for use in Cheetah templates.
It is a list to look things up in. For full explanations, see
[_The Cheetah generator_](../custom/cheetah-generator.md).

It cannot list every tag you might have. Extensions can
[add their own](../custom/cheetah-generator.md#defining-new-tags).

## How a tag is put together

Most tags that show weather data follow one of two patterns. Parts in square
brackets are optional.

```
$current.observation[.unit][.format]
$time_period.observation.aggregation[.unit][.format]
```

Here, `$time_period` stands for a tag such as `$day` or `$month`. They are listed
under [Time periods](#time-periods).

| Tag                                  | What it shows                                        |
|--------------------------------------|------------------------------------------------------|
| `$current.outTemp`                   | The current temperature                              |
| `$day.outTemp.max`                   | Today's maximum                                      |
| `$day.outTemp.maxtime`               | When it happened                                     |
| `$day.outTemp.max.degree_C`          | Today's maximum, in °C                               |
| `$day.outTemp.max.format("%.0f")`    | Today's maximum, with no decimals                    |
| `$week(weeks_ago=1).rain.sum`        | Last week's rain                                     |

A tag for weather data always starts with a time period, such as `$current` or
`$day`. An observation type on its own, such as `$outTemp.last`, does not work.

### The last good reading

`$current` and `$latest` show `N/A` if the record they use has no value
for that observation type. To get the last value that was actually recorded,
use aggregation type `last` with a time period that is long enough to include it:

| Tag                                  | What it shows                                        |
|--------------------------------------|------------------------------------------------------|
| `$day.outTemp.last`                  | The last temperature recorded today                  |
| `$day.outTemp.lasttime`              | When it was recorded                                 |
| `$span($hour_delta=6).outTemp.last`  | The last temperature recorded in the past 6 hours    |
| `$alltime.outTemp.last`              | The last temperature in the database                 |

## A single record

| Tag                                        | Record used                                          |
|--------------------------------------------|------------------------------------------------------|
| `$current`                                 | The current record                                   |
| `$current(timestamp=$ts, max_delta=300)`   | The record at time `$ts`, or up to 300 seconds away  |
| `$latest`                                  | The last record in the database                      |

Use `.dateTime` for the time of the record, such as `$current.dateTime`.

See [`$current`](../custom/cheetah-generator.md#time-period-current) and
[`$latest`](../custom/cheetah-generator.md#time-period-latest).

## Time periods

| Tag            | Time period                                 | Earlier time periods                     |
|----------------|---------------------------------------------|------------------------------------------|
| `$hour`        | This hour                                   | `$hour(hours_ago=1)`                     |
| `$day`         | Today, since midnight                       | `$day(days_ago=1)`                       |
| `$yesterday`   | Yesterday                                   |                                          |
| `$week`        | This week                                   | `$week(weeks_ago=1)`                     |
| `$month`       | This month                                  | `$month(months_ago=1)`                   |
| `$season`      | This season                                 | `$season(seasons_ago=1)`, `$season(years_ago=1)` |
| `$year`        | This year                                   | `$year(years_ago=1)`                     |
| `$seasonyear`  | The year that starts with spring            | `$seasonyear(years_ago=1)`               |
| `$rainyear`    | This rain year                              |                                          |
| `$alltime`     | Everything in the database                  |                                          |
| `$span`        | A length of time that you set, up to now    |                                          |

`$span` takes `time_delta` (in seconds), `hour_delta`, `day_delta` and
`week_delta`, which are added together. It also takes `boundary='midnight'`,
which starts the time period at midnight.

All of these, and `$current`, `$latest` and `$trend`, can take `data_binding`
to [use another database](../custom/multiple-bindings.md).

See [Aggregation periods](../custom/cheetah-generator.md#aggregation-periods)
and [`$span`](../custom/cheetah-generator.md#tag-span).

### About the time period itself

| Tag               | What it shows          |
|-------------------|------------------------|
| `$month.start`    | When the month starts  |
| `$month.end`      | When the month ends    |
| `$month.length`   | How long the month is  |

See [start, end, and dateTime](../custom/cheetah-generator.md#start-end-and-datetime).

### Looping over a time period

Use these in a `#for` loop, such as `#for $day in $month.days`.

| Tag                              | Goes through                                    |
|----------------------------------|-------------------------------------------------|
| `$day.records`                   | Every record                                    |
| `$day.hours`                     | Hours                                           |
| `$month.days`                    | Days                                            |
| `$year.months`                   | Months                                          |
| `$year.seasons`                  | Seasons                                         |
| `$alltime.years`                 | Years                                           |
| `$day.spans(interval=10800)`     | Blocks of time, with the length in seconds      |

See [Iteration](../custom/cheetah-generator.md#iteration).

## Aggregation types

These go after the observation type, as in `$month.outTemp.max`. Not all of
them work with every observation type. Each is explained in
[_Aggregation types_](aggtypes.md).

| To get                                   | Use                                                         |
|------------------------------------------|-------------------------------------------------------------|
| Highest and lowest                       | `max`, `min`                                                |
| When they happened                       | `maxtime`, `mintime`                                        |
| First and last good value                | `first`, `last`                                             |
| When they were recorded                  | `firsttime`, `lasttime`                                     |
| Average and total                        | `avg`, `sum`, `rms`                                         |
| Change over the time period              | `diff`, `tderiv`                                            |
| Wind                                     | `gustdir`, `vecavg`, `vecdir`                               |
| Whether there is data, and how much      | `exists`, `has_data`, `not_null`, `count`                   |

The next group works from daily values, so the time period must be a day
or longer. The ones with `(val)` need a value with its unit, such as
`$month.outTemp.max_ge((30, 'degree_C', 'group_temperature'))`.

| To get                                   | Use                                                         |
|------------------------------------------|-------------------------------------------------------------|
| Average daily maximum and minimum        | `meanmax`, `meanmin`                                        |
| Highest daily minimum, and when          | `maxmin`, `maxmintime`                                      |
| Lowest daily maximum, and when           | `minmax`, `minmaxtime`                                      |
| Largest daily total, and when            | `maxsum`, `maxsumtime`                                      |
| Smallest daily total, and when           | `minsum`, `minsumtime`                                      |
| Days at or above a value                 | `max_ge(val)`, `min_ge(val)`, `avg_ge(val)`, `sum_ge(val)`  |
| Days at or below a value                 | `max_le(val)`, `min_le(val)`, `avg_le(val)`, `sum_le(val)`  |

### Series

`.series()` gives a list of values instead of one, mostly for JavaScript
charts. It is experimental and could change.

| Tag                                                                          | What it gives              |
|------------------------------------------------------------------------------|----------------------------|
| `$day.outTemp.series.json`                                                   | Every reading today        |
| `$month.outTemp.series(aggregate_type='max', aggregate_interval='1d').json`  | The maximum for each day   |

See [Support for series](../custom/cheetah-generator.md#support-for-series).

## Units and formatting

These go at the end of a tag.

| Option                             | What it does                                                        |
|------------------------------------|---------------------------------------------------------------------|
| `.degree_C`, `.mbar`, `.mm`, ...   | Converts to another [unit](units.md)                                |
| `.convert('degree_C')`             | The same, with the unit as a string                                 |
| `.format("%.1f")`                  | Sets the format. For times, use a `strftime()` format               |
| `.format(add_label=False)`         | Leaves the unit label off                                           |
| `.format(None_string="--")`        | Sets what to show if there is no value                              |
| `.long_form`                       | Shows a length of time in words, such as `1 day, 4 hours, 5 minutes` |
| `.ordinal_compass`                 | Shows a direction as letters, such as `SW`                          |
| `.round(1)`                        | Rounds the value. Meant for raw data and JSON                       |
| `.json`                            | Gives the value as JSON                                             |
| `.raw`                             | Gives the plain value, for arithmetic. It can be `None`             |

See [Unit conversion](../custom/cheetah-generator.md#unit-conversion-options)
and [Formatting options](../custom/cheetah-generator.md#formatting-options).

## Trends

| Tag                                   | What it shows                                  |
|---------------------------------------|------------------------------------------------|
| `$trend.barometer`                    | The change over the default trend time         |
| `$trend(time_delta=3600).barometer`   | The change over the last hour                  |
| `$trend.time_delta`                   | The default trend time                         |

See [`$trend`](../custom/cheetah-generator.md#tag-trend).

## Labels and units in use

| Tag                         | What it shows                                       |
|-----------------------------|-----------------------------------------------------|
| `$obs.label.outTemp`        | The descriptive name, such as `Outside Temperature` |
| `$unit.label.outTemp`       | Its unit label, such as `°C`                        |
| `$unit.unit_type.outTemp`   | Its unit, such as `degree_C`                        |
| `$unit.format.outTemp`      | Its format, such as `%.1f`                          |

See [`$unit`](../custom/cheetah-generator.md#tag-unit) and
[`$obs`](../custom/cheetah-generator.md#tag-obs).

## The station

| Tag                                              | What it shows                                          |
|--------------------------------------------------|--------------------------------------------------------|
| `$station.location`                              | The description of the station                         |
| `$station.latitude`, `$station.longitude`        | Its position, as a list: degrees, minutes, hemisphere  |
| `$station.latitude_f`, `$station.longitude_f`    | Its position, as numbers                               |
| `$station.altitude`                              | Its altitude                                           |
| `$station.hardware`                              | The type of hardware                                   |
| `$station.station_url`                           | The station's website, if set                          |
| `$station.week_start`                            | The first day of the week, where 0 is Monday           |
| `$station.rain_year_start`                       | The month that the rain year starts, as a number       |
| `$station.rain_year_str`                         | The same, as a short name                              |
| `$station.season_type`                           | `meteorological` or `astronomical`                     |
| `$station.uptime`                                | How long WeeWX has been running                        |
| `$station.os_uptime`                             | How long the computer has been running                 |
| `$station.version`                               | The version of WeeWX                                   |
| `$station.python_version`                        | The version of Python                                  |

## Almanac

These always work:

| Tag                                              | What it shows                                          |
|--------------------------------------------------|--------------------------------------------------------|
| `$almanac.sunrise`, `$almanac.sunset`            | Sunrise and sunset                                     |
| `$almanac.moon_phase`                            | The phase of the moon, in words                        |
| `$almanac.moon_index`                            | The phase as a number, from 0 to 7                     |
| `$almanac.moon_fullness`                         | How full the moon is, as a percentage                  |
| `$almanac.hasExtras`                             | Whether the tags below will work                       |

These need the Skyfield extension or PyEphem. Skyfield is recommended, because
PyEphem is deprecated and its data is no longer updated. See [Almanac
extensions](../custom/cheetah-generator.md#almanac-extensions).

| Tag                                              | What it shows                                          |
|--------------------------------------------------|--------------------------------------------------------|
| `$almanac.sun.rise`, `.transit`, `.set`          | When a body rises, is highest, and sets                |
| `$almanac.sun.azimuth`, `.altitude`              | Where it is in the sky                                 |
| `$almanac.sun.visible`                           | How long it is up today                                |
| `$almanac.sun.visible_change`                    | How that has changed since yesterday                   |
| `$almanac.next_full_moon`                        | The next full moon. Also `new`, `first_quarter` and `last_quarter` |
| `$almanac.next_solstice`, `$almanac.next_equinox` | The next solstice and equinox                         |
| `$almanac.previous_full_moon`                    | `previous_` works in place of `next_` for all of these |
| `$almanac.sidereal_angle`                        | The sidereal time, in degrees                          |
| `$almanac.separation($a, $b)`                    | The angle between two positions in the sky             |

`moon`, `venus`, `mars` and many others can be used in place of `sun`. Use
`$almanac(...)` to change the time, place or horizon.

See [Almanac](../custom/cheetah-generator.md#almanac) for all the events and
attributes.

## The skin and report

| Tag                                | What it gives                                                   |
|------------------------------------|-----------------------------------------------------------------|
| `$Extras.name`                     | Option `name` in section `[Extras]` of the skin                 |
| `$DisplayOptions.name`             | Option `name` in section `[DisplayOptions]` of the skin         |
| `$lang`                            | The language code, such as `en`                                 |
| `$unit_system`                     | The option `unit_system`, if it is set                          |
| `$skin`                            | The option `skin` in `weewx.conf`                               |
| `$SKIN_NAME`, `$SKIN_VERSION`      | The name and version of the skin                                |
| `$SKIN_ROOT`, `$HTML_ROOT`         | The folders for skins and for the finished pages                |
| `$REPORT_NAME`                     | The name of the report                                          |
| `$page`                            | The section of `skin.conf` that the template is in              |
| `$filename`                        | The name of the file being made                                 |
| `$encoding`                        | Its character encoding                                          |
| `$year_name`, `$month_name`        | The year and month of a summary page                            |
| `$SummaryByDay`, `$SummaryByMonth`, `$SummaryByYear` | The summary pages made so far                 |

See [General tags](../custom/cheetah-generator.md#general-tags).

## Functions

Here, `$x` stands for a value of your own, such as one made with `#set`.

| Tag                                | What it does                                                    |
|------------------------------------|-----------------------------------------------------------------|
| `$gettext("text")`, `$_("text")`   | Translates a piece of text                                      |
| `$pgettext("context", "text")`     | The same, for text that has more than one meaning               |
| `$rnd($x, 2)`                      | Rounds a number, or a list of numbers                           |
| `$jsonize($x)`                     | Turns a list into JSON                                          |
| `$to_int($x)`, `$to_bool($x)`, `$to_list($x)` | Converts a value to another type                        |
| `$getobs('plot_name')`             | Gives the observation types used in a plot                      |

See [Helper functions](../custom/cheetah-generator.md#helper-functions) and
[`$gettext`](../custom/cheetah-generator.md#gettext-internationalization).
