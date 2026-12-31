"""Synthetic TCP frames for device information reads."""

from unittest.mock import call, patch

import pytest

from pydanfossair.danfossclient import DanfossClient
from pydanfossair.device_info import DeviceInfo


def test_read_device_info():
    frames = [
        bytes.fromhex(value).ljust(63, b"\xff")
        for value in ("8123", "03040a0b", "fedcba98", "0002",
                      "120f", "0210", "abcd", "0123")
    ]
    with patch("pydanfossair.danfossclient.python_socket") as factory:
        sock = factory.return_value.__enter__.return_value
        sock.recv.side_effect = [frames[0][:1], frames[0][1:], *frames[1:]]
        info = DanfossClient("test", timeout=3).read_device_info()

    factory.assert_called_once()
    sock.settimeout.assert_called_once_with(3)
    sock.connect.assert_called_once_with(("test", 30046))
    assert sock.sendall.call_args_list == [
        call(bytes.fromhex(command))
        for command in ("00040013", "00040015", "00040016", "04040013",
                        "04040022", "04040023", "04040024", "04040025")
    ]
    assert info == DeviceInfo(
        ccm_serial=0xfedcba98,
        ccm_product_code=0x8123,
        ccm_hardware_revision="04.03",
        ccm_firmware_revision="10.11",
        unit_serial=0xabcd0123,
        unit_type_code=2,
        unit_hardware_revision="18.15",
        unit_firmware_revision="02.16",
    )
    assert str(info.ccm_serial) not in repr(info)
    assert str(info.unit_serial) not in repr(info)


@pytest.mark.parametrize("end, error", [(b"", ConnectionError), (TimeoutError(), TimeoutError)])
def test_incomplete_reply_closes_connection(end, error):
    with patch("pydanfossair.danfossclient.python_socket") as factory:
        sock = factory.return_value.__enter__.return_value
        sock.recv.side_effect = [b"\x01\x02", end]
        with pytest.raises(error):
            DanfossClient("test").read_device_info()
        sock.sendall.assert_called_once()
        factory.return_value.__exit__.assert_called_once()
