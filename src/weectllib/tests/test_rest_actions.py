#
#    Copyright (c) 2009-2026 Tom Keffer <tkeffer@gmail.com>
#
#    See the file LICENSE.txt for your full rights.
#
"""Test 'weectl rest show'."""
import io
import json

import configobj
import pytest

import weeutil.config
import weeutil.weeutil
import weectllib.rest_actions
import weewx

with weeutil.weeutil.get_resource_fd('weewx_data', 'weewx.conf') as fd:
    CONFIG_DICT = configobj.ConfigObj(fd, encoding='utf-8', file_error=True)

UUID = '2f1c5b8e-7d4a-4c1e-9b0a-1234567890ab'


@pytest.fixture
def config_dict():
    config_dict = weeutil.config.deep_copy(CONFIG_DICT)
    config_dict['config_path'] = '/etc/weewx/weewx.conf'
    config_dict['Station']['station_url'] = 'https://example.com'
    config_dict['StdRESTful']['StationCensus']['station_uuid'] = UUID
    return config_dict


def _show(config_dict, services=None):
    out = io.StringIO()
    result = weectllib.rest_actions.show_rest(config_dict, services=services, out=out)
    # What was printed must be valid JSON, and the same as what was returned
    assert json.loads(out.getvalue()) == result
    return result


def test_show_all(config_dict, capsys):
    result = _show(config_dict)
    registry = result['StationRegistry']['body']
    census = result['StationCensus']['body']
    assert registry['station_url'] == 'https://example.com'
    assert registry['weewx_info'] == weewx.__version__
    assert 'python_info' not in registry
    assert census['station_uuid'] == UUID
    assert census['weewx_info'] == weewx.__version__
    assert census['config_path'] == '/etc/weewx/weewx.conf'
    assert result['StationCensus']['url'] == 'https://weewx.com/api/v2/census/'
    # Both are disabled in the shipped weewx.conf, which is noted on stderr
    assert 'not enabled' in capsys.readouterr().err


def test_show_one_with_optional_off(config_dict):
    census = config_dict['StdRESTful']['StationCensus']
    census['send_config_path'] = False
    census['send_entry_path'] = False
    result = _show(config_dict, ['census'])
    assert list(result) == ['StationCensus']
    assert 'config_path' not in result['StationCensus']['body']
    assert 'entry_path' not in result['StationCensus']['body']
    assert 'python_info' in result['StationCensus']['body']


def test_show_nothing_to_send(config_dict, capsys):
    del config_dict['Station']['station_url']
    config_dict['StdRESTful']['StationCensus']['station_uuid'] = ''
    assert _show(config_dict) == {}
    err = capsys.readouterr().err
    assert 'no station_url' in err
    assert 'station_uuid' in err


def test_show_unknown_name(config_dict, capsys):
    assert _show(config_dict, ['bogus']) == {}
    assert "Cannot show service 'bogus'" in capsys.readouterr().err


def test_show_not_upgraded(config_dict, capsys):
    del config_dict['StdRESTful']['StationCensus']
    result = _show(config_dict)
    assert 'StationCensus' not in result
    body = result['StationRegistry']['body']
    assert body['config_path'] == '/etc/weewx/weewx.conf'
    assert 'python_info' in body and 'entry_path' in body
    assert 'no [[StationCensus]] section' in capsys.readouterr().err
