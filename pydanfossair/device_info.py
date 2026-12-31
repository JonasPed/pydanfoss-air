"""Read-only device information from the CCM and ventilation unit."""

from dataclasses import dataclass, field

from .commands import DeviceInfoCommand


@dataclass(frozen=True)
class DeviceInfo:
    """Device identifiers and revisions from one TCP session."""

    ccm_serial: int = field(repr=False)
    ccm_product_code: int
    ccm_hardware_revision: str
    ccm_firmware_revision: str
    unit_serial: int = field(repr=False)
    unit_type_code: int
    unit_hardware_revision: str
    unit_firmware_revision: str


def _revision(data):
    return f"{data[0]:02d}.{data[1]:02d}"


def read_device_info(sock):
    """Read the eight identity registers on a connected socket."""
    def read(command: DeviceInfoCommand, size=2):
        sock.sendall(command.value)
        frame = bytearray()
        while len(frame) < 63:
            chunk = sock.recv(63 - len(frame))
            if not chunk:
                raise ConnectionError("Incomplete Danfoss Air device information frame")
            frame.extend(chunk)
        return frame[:size]

    product = read(DeviceInfoCommand.ccm_product_code)
    revisions = read(DeviceInfoCommand.ccm_revisions, size=4)
    ccm_serial = read(DeviceInfoCommand.ccm_serial, size=4)
    unit_type = read(DeviceInfoCommand.unit_type_code)
    hardware = read(DeviceInfoCommand.unit_hardware_revision)
    firmware = read(DeviceInfoCommand.unit_firmware_revision)
    unit_serial = read(DeviceInfoCommand.unit_serial_high) + read(DeviceInfoCommand.unit_serial_low)

    return DeviceInfo(
        ccm_serial=int.from_bytes(ccm_serial, "big"),
        ccm_product_code=int.from_bytes(product, "big"),
        # Only the CCM hardware pair is stored minor byte first.
        ccm_hardware_revision=_revision(revisions[:2][::-1]),
        ccm_firmware_revision=_revision(revisions[2:]),
        unit_serial=int.from_bytes(unit_serial, "big"),
        unit_type_code=int.from_bytes(unit_type, "big"),
        unit_hardware_revision=_revision(hardware),
        unit_firmware_revision=_revision(firmware),
    )
