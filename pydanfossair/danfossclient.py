from socket import socket as python_socket
from socket import AF_INET
from socket import SOCK_STREAM
from .commands import ReadCommand
from .commands import UpdateCommand
from .device_info import DeviceInfo, read_device_info
from .operation_mode import OperationMode

TCP_PORT = 30046
DEFAULT_TIMEOUT = 5


class DanfossClient:
    '''
    Primary class for communicatin with Danfoss HRV.

    timeout is the number of seconds to wait for the connection and for each
    reply before raising TimeoutError (a subclass of OSError).
    '''
    def __init__(self, host, timeout=DEFAULT_TIMEOUT):
        self._host = host
        self._timeout = timeout

    def command(self, command):
        with python_socket(AF_INET, SOCK_STREAM) as danfoss_socket:
            danfoss_socket.settimeout(self._timeout)
            danfoss_socket.connect((self._host, TCP_PORT))
            result = self._command(command, danfoss_socket)
            danfoss_socket.close()

            return result

    def read_device_info(self) -> DeviceInfo:
        """Read CCM and ventilation unit information over one TCP connection."""
        with python_socket(AF_INET, SOCK_STREAM) as danfoss_socket:
            danfoss_socket.settimeout(self._timeout)
            danfoss_socket.connect((self._host, TCP_PORT))
            return read_device_info(danfoss_socket)

    def read_all(self):
        result = {}

        with python_socket(AF_INET, SOCK_STREAM) as danfoss_socket:
            danfoss_socket.settimeout(self._timeout)
            danfoss_socket.connect((self._host, TCP_PORT))
            for command in ReadCommand:
                result[command] = self._command(command, danfoss_socket)

            danfoss_socket.close()

        return result

    def _command(self, command, socket):
        if isinstance(command, ReadCommand):
            return self._read_command(command, socket)

        elif isinstance(command, UpdateCommand):
            return self._update_command(command, socket)
        else:
            raise Exception("Not yet implemented")


    def _update_command(self, command, socket):
        if command in {UpdateCommand.boost_activate,
                       UpdateCommand.boost_deactivate,
                       UpdateCommand.bypass_activate,
                       UpdateCommand.bypass_deactivate,
                       UpdateCommand.automatic_bypass_activate,
                       UpdateCommand.automatic_bypass_deactivate,
                       UpdateCommand.operation_mode_demand,
                       UpdateCommand.operation_mode_program,
                       UpdateCommand.operation_mode_manual}:
            self._update_switch(command, socket)

            if command in {UpdateCommand.boost_activate,
                           UpdateCommand.boost_deactivate}:
                return self._read_command(ReadCommand.boost, socket)

            if command in {UpdateCommand.bypass_activate,
                           UpdateCommand.bypass_deactivate}:
                return self._read_command(ReadCommand.bypass, socket)

            if command in {UpdateCommand.automatic_bypass_activate,
                           UpdateCommand.automatic_bypass_deactivate}:
                return self._read_command(ReadCommand.automatic_bypass, socket)

            if command in {UpdateCommand.operation_mode_demand,
                           UpdateCommand.operation_mode_program,
                           UpdateCommand.operation_mode_manual}:
                return self._read_command(ReadCommand.operation_mode, socket)


        if command in {UpdateCommand.set_fan_step_1,
                      UpdateCommand.set_fan_step_2,
                      UpdateCommand.set_fan_step_3,
                      UpdateCommand.set_fan_step_4,
                      UpdateCommand.set_fan_step_5,
                      UpdateCommand.set_fan_step_6,
                      UpdateCommand.set_fan_step_7,
                      UpdateCommand.set_fan_step_8,
                      UpdateCommand.set_fan_step_9,
                      UpdateCommand.set_fan_step_10}:
                      return self._read_byte(command, socket)

        raise Exception("Unknown comand: {0}".format(command))

    def _update_switch(self, command, socket):
        self._read_value(command, socket)

    def _read_command(self, command, socket):
        '''
        Internal method to read data from unit.
        '''

        return_value = None

        if command in {ReadCommand.exhaustTemperature,
                       ReadCommand.outdoorTemperature,
                       ReadCommand.extractTemperature,
                       ReadCommand.supplyTemperature,
                       ReadCommand.roomTemperature,
                       ReadCommand.roomTemperatureCalculated}:
            return_value = self._read_temperature(command, socket)

        if command in {ReadCommand.humidity,
                       ReadCommand.filterPercent}:
            return_value = self._read_percent(command, socket)

        if command in {ReadCommand.battery_percent,
                       ReadCommand.fan_speed_percent}:
            return_value = self._read_byte(command, socket)

        if command in {ReadCommand.bypass,
                       ReadCommand.boost,
                       ReadCommand.away_mode}:
            return_value = self._read_bit(command, socket)

        if command == ReadCommand.automatic_bypass:
            return_value = not self._read_bit(command, socket)

        if command in {ReadCommand.supply_fan_speed,
                       ReadCommand.exhaust_fan_speed}:
            return_value = self._read_short(command, socket)

        if command == ReadCommand.fan_step:
            return_value = self._read_byte(command, socket)

        if command == ReadCommand.operation_mode:
            return_value = OperationMode(self._read_byte(command, socket)).name

        if return_value is not None:
            return return_value

        raise Exception("Unknown command: {0}".format(command))

    def _read_temperature(self, command, socket):
        return self._read_short(command, socket)/100

    def _read_bit(self, command, socket):
        result = self._read_value(command, socket)
        return result[0] != 0x00

    def _read_percent(self, command, socket):
        result = self._read_value(command, socket)
        return int(result[0]) * 100/255

    def _read_value(self, command, socket):
        socket.send(command.value)
        result = socket.recv(63)

        return result

    def _read_byte(self, command, socket):
        result = self._read_value(command, socket)
        r = bytes([result[0]])

        return int.from_bytes(r, byteorder='big', signed=True)

    def _read_short(self, command, socket):
        result = self._read_value(command, socket)

        r = bytes([result[0], result[1]])

        return int.from_bytes(r, byteorder='big', signed=True)
