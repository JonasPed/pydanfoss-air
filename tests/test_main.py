"""Command-line device information tests."""

from unittest.mock import call, patch

import pytest

from pydanfossair.__main__ import main
from pydanfossair.device_info import DeviceInfo


def test_device_info_only(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["pydanfossair", "--host", "test", "--device-info"])
    with patch("pydanfossair.danfossclient.DanfossClient") as factory:
        client = factory.return_value
        client.read_device_info.return_value = DeviceInfo(
            1234, 514, "01.02", "03.04", 5678, 2, "05.06", "07.08"
        )
        main()
        factory.assert_called_once_with("test")
        assert client.method_calls == [call.read_device_info()]

    assert capsys.readouterr().out.splitlines() == [
        "CCM serial: 1234",
        "CCM product code: 514",
        "CCM hardware revision: 01.02",
        "CCM firmware revision: 03.04",
        "Ventilation unit serial: 5678",
        "Ventilation unit type code: 2",
        "Ventilation unit hardware revision: 05.06",
        "Ventilation unit firmware revision: 07.08",
    ]


def test_device_info_rejects_update(monkeypatch):
    monkeypatch.setattr("sys.argv", [
        "pydanfossair", "--host", "test", "--device-info", "--command", "boost_on"
    ])
    with patch("pydanfossair.danfossclient.DanfossClient") as factory:
        with pytest.raises(SystemExit) as error:
            main()
        assert error.value.code == 2
        factory.assert_not_called()
