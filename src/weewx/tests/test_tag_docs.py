#
#    See the file LICENSE.txt for your full rights.
#
# This file is machine-generated: drafted by an LLM. It needs human review.
#
"""Check that the tag quick reference mentions every tag that comes with WeeWX

If one of these tests fails, a tag was probably added without adding it to
docs_src/reference/tags.md.
"""

import inspect
import os
import re

import pytest

import weewx.cheetahgenerator
import weewx.station
import weewx.tags
import weewx.units
import weewx.xtypes

DOC_PATH = os.path.join(os.path.dirname(__file__), '../../../docs_src/reference/tags.md')

# Tags that are deliberately left out, because they are deprecated, are only there for backwards
# compatibility, or are not meant for use in templates.
LEFT_OUT = {
    'TimeBinder': {'hours_ago', 'days_ago'},
    'TimespanBinder': {'check_for_data'},
    'ValueHelper': {'formatted', 'nolabel', 'string', 'toString'},
    'StationInfo': {'altitude_vt', 'webpath'},
    'SearchList': {'finalize', 'get_extension_list'},
}


@pytest.fixture(scope='module')
def documented():
    """The set of all words that appear in a code span or a code block."""
    if not os.path.exists(DOC_PATH):
        pytest.skip("The documentation is not available")
    with open(DOC_PATH, encoding='utf-8') as fd:
        text = fd.read()
    words = set()
    for code in re.findall(r'```.*?```|`[^`]+`', text, re.DOTALL):
        words.update(re.findall(r'\w+', code))
    return words


def public_names(cls):
    """The public methods and properties defined by a class itself, not by its parents."""
    return {name for name, value in vars(cls).items()
            if not name.startswith('_')
            and (inspect.isfunction(value) or isinstance(value, (property, staticmethod)))}


@pytest.mark.parametrize('cls', [
    weewx.tags.TimeBinder,
    weewx.tags.RecordBinder,
    weewx.tags.TimespanBinder,
    weewx.tags.ObservationBinder,
    weewx.units.ValueHelper,
])
def test_binders(documented, cls):
    missing = public_names(cls) - LEFT_OUT.get(cls.__name__, set()) - documented
    assert not missing


def test_aggregation_types(documented):
    aggregates = {'avg', 'count', 'max', 'min', 'sum'}
    for cls in (weewx.xtypes.ArchiveTable, weewx.xtypes.DailySummaries, weewx.xtypes.WindVec):
        aggregates.update(cls.agg_sql_dict)
    assert not aggregates - documented


def test_station(documented):
    stn_info = weewx.station.StationInfo(altitude=['0', 'foot'], latitude='0', longitude='0')
    station = weewx.station.Station(stn_info, weewx.units.Formatter(), weewx.units.Converter(),
                                    {})
    names = set(vars(stn_info)) | set(vars(station)) | public_names(weewx.station.Station)
    names -= {'stn_info', 'formatter', 'converter'}
    assert not names - LEFT_OUT['StationInfo'] - documented


class FakeGenerator:
    """Just enough of a generator for the simpler search list extensions."""
    skin_dict = {}
    formatter = weewx.units.Formatter()
    converter = weewx.units.Converter()


def test_search_list(documented):
    """Check the tags offered directly by the default search list"""
    # The first two need a database or a station. The next two are covered by test_binders().
    top_level = {'almanac', 'station'}
    for path in weewx.cheetahgenerator.default_search_list:
        name = path.rsplit('.', 1)[1]
        cls = getattr(weewx.cheetahgenerator, name)
        top_level.update(public_names(cls))
        if name not in ('Almanac', 'Station', 'Current', 'Stats'):
            top_level.update(vars(cls(FakeGenerator())))
    top_level -= {'generator'}
    assert not top_level - LEFT_OUT['SearchList'] - documented
