from abc import ABC, abstractmethod
from base64 import b64encode
import binascii
import requests
import logging
import json
import re

from homeassistant.const import ATTR_ENTITY_ID
from . import Helper

_LOGGER = logging.getLogger(__name__)

BROADLINK_CONTROLLER = 'Broadlink'
XIAOMI_CONTROLLER = 'Xiaomi'
MQTT_CONTROLLER = 'MQTT'
LOOKIN_CONTROLLER = 'LOOKin'
ESPHOME_CONTROLLER = 'ESPHome'

ENC_BASE64 = 'Base64'
ENC_HEX = 'Hex'
ENC_PRONTO = 'Pronto'
ENC_RAW = 'Raw'

BROADLINK_COMMANDS_ENCODING = [ENC_BASE64, ENC_HEX, ENC_PRONTO]
XIAOMI_COMMANDS_ENCODING = [ENC_PRONTO, ENC_RAW]
MQTT_COMMANDS_ENCODING = [ENC_RAW]
LOOKIN_COMMANDS_ENCODING = [ENC_PRONTO, ENC_RAW]
ESPHOME_COMMANDS_ENCODING = [ENC_RAW]


def get_controller(hass, controller, encoding, controller_data, delay):
    """Return a controller compatible with the specification provided."""
    controllers = {
        BROADLINK_CONTROLLER: BroadlinkController,
        XIAOMI_CONTROLLER: XiaomiController,
        MQTT_CONTROLLER: MQTTController,
        LOOKIN_CONTROLLER: LookinController,
        ESPHOME_CONTROLLER: ESPHomeController,
        "ElectraESPHome": ElectraESPHomeController,
        "TornadoESPHome": TornadoESPHomeController,
        "SferaESPHome": SferaESPHomeController,
    }
    try:
        return controllers[controller](hass, controller, encoding, controller_data, delay)
    except KeyError:
        raise Exception("The controller is not supported.")


class AbstractController(ABC):
    """Representation of a controller."""
    def __init__(self, hass, controller, encoding, controller_data, delay):
        self.check_encoding(encoding)
        self.hass = hass
        self._controller = controller
        self._encoding = encoding
        self._controller_data = controller_data
        self._delay = delay

    @abstractmethod
    def check_encoding(self, encoding):
        """Check if the encoding is supported by the controller."""
        pass

    @abstractmethod
    async def send(self, command):
        """Send a command."""
        pass


class BroadlinkController(AbstractController):
    """Controls a Broadlink device."""

    def check_encoding(self, encoding):
        """Check if the encoding is supported by the controller."""
        if encoding not in BROADLINK_COMMANDS_ENCODING:
            raise Exception("The encoding is not supported "
                            "by the Broadlink controller.")

    async def send(self, command):
        """Send a command."""
        commands = []

        if not isinstance(command, list): 
            command = [command]

        for _command in command:
            if self._encoding == ENC_HEX:
                try:
                    _command = binascii.unhexlify(_command)
                    _command = b64encode(_command).decode('utf-8')
                except:
                    raise Exception("Error while converting "
                                    "Hex to Base64 encoding")

            if self._encoding == ENC_PRONTO:
                try:
                    _command = _command.replace(' ', '')
                    _command = bytearray.fromhex(_command)
                    _command = Helper.pronto2lirc(_command)
                    _command = Helper.lirc2broadlink(_command)
                    _command = b64encode(_command).decode('utf-8')
                except:
                    raise Exception("Error while converting "
                                    "Pronto to Base64 encoding")

            commands.append('b64:' + _command)

        service_data = {
            ATTR_ENTITY_ID: self._controller_data,
            'command':  commands,
            'delay_secs': self._delay
        }

        await self.hass.services.async_call(
            'remote', 'send_command', service_data)


class XiaomiController(AbstractController):
    """Controls a Xiaomi device."""

    def check_encoding(self, encoding):
        """Check if the encoding is supported by the controller."""
        if encoding not in XIAOMI_COMMANDS_ENCODING:
            raise Exception("The encoding is not supported "
                            "by the Xiaomi controller.")

    async def send(self, command):
        """Send a command."""
        service_data = {
            ATTR_ENTITY_ID: self._controller_data,
            'command':  self._encoding.lower() + ':' + command
        }

        await self.hass.services.async_call(
            'remote', 'send_command', service_data)


class MQTTController(AbstractController):
    """Controls a MQTT device."""

    def check_encoding(self, encoding):
        """Check if the encoding is supported by the controller."""
        if encoding not in MQTT_COMMANDS_ENCODING:
            raise Exception("The encoding is not supported "
                            "by the mqtt controller.")

    async def send(self, command):
        """Send a command."""
        service_data = {
            'topic': self._controller_data,
            'payload': command
        }

        await self.hass.services.async_call(
            'mqtt', 'publish', service_data)


class LookinController(AbstractController):
    """Controls a Lookin device."""

    def check_encoding(self, encoding):
        """Check if the encoding is supported by the controller."""
        if encoding not in LOOKIN_COMMANDS_ENCODING:
            raise Exception("The encoding is not supported "
                            "by the LOOKin controller.")

    async def send(self, command):
        """Send a command."""
        encoding = self._encoding.lower().replace('pronto', 'prontohex')
        url = f"http://{self._controller_data}/commands/ir/" \
                f"{encoding}/{command}"
        await self.hass.async_add_executor_job(requests.get, url)


class ESPHomeController(AbstractController):
    """Controls a ESPHome device."""

    def check_encoding(self, encoding):
        """Check if the encoding is supported by the controller."""
        if encoding not in ESPHOME_COMMANDS_ENCODING:
            raise Exception("The encoding is not supported "
                            "by the ESPHome controller.")
    
    async def send(self, command):
        """Send a command."""
        service_data = {'command':  json.loads(command)}

        await self.hass.services.async_call(
            'esphome', self._controller_data, service_data)

################################################################################
# custom code...
################################################################################

IRelectraMode = {
    "auto" : 0b000,
    "off": 0b001,
    "dry" : 0b010,
    "cool" : 0b001,
    "heat" : 0b100,
    "fan_only" : 0b110,
}

IRelectraSwing = {
    "off": 0b111,
    "on": 0b000,
}

IRelectraFan = {
    "low" : 0b011,
    "medium" : 0b010,
    "mid" : 0b010,
    "high" : 0b001,
    "auto" : 0b101,
}

ELECTRA_TEMP_OFFSET = 8
ELECTRA_TEMPLATE = [1,1,0,0,0,0,1,1,0,0,0,0,0,0,0,0,1,0,1,0,1,1,1,1,0,0,0,1,1,1,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,1,0,0,0,0,0,0,0,1,1,1,0,1,1]

def extract_numbers(string):
    return list(map(int, re.findall(r'-?\d+', string)))


def extract_pulses(string):
    out = []
    for line in string.splitlines():
        line = line.split(":")[-1]
        out += extract_numbers(line)
    return out


def long_print(arr):
    for i in arr:
        print(i, end=',')
    print("")


def encode_my_bits(bits):
    pulse_us = 590
    data = [8800, -4400]
    for bit in bits:
        if bit == "space":
            data += [pulse_us, -8000]
        else:
            data += [pulse_us, -pulse_us  -(2 * pulse_us * (bit))]
    return data + [pulse_us]


def decode_my_bits(pulse_arr):
    pulse_arr = pulse_arr[2:]
    bits = []
    for i in range(0, (len(pulse_arr) >> 1) << 1, 2):

        if pulse_arr[i + 1] > 0 or abs(pulse_arr[i] - 500) > 300:
            print("skpping idx ", i)
            continue
        if pulse_arr[1 + i] < -4000:
            bits.append("space")
            continue
        bit = 1 if pulse_arr[1 + i] < -1000 else 0
    return bits



TORNADO_TEMP_OFFSET = 0x10
TORNADO_TEMPLATE = [1, 1, 0, 0, 0, 0, 0, 1, 0, 1, 1, 0, 0, 0, 0, 0, 1,
                     0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 0, 0,
                     0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]

class Tornado:
    fanBit = 16
    toggleBit = 18 
    modeBit = 24
    tempBit = 28
    tempendBit = 32
    heatMode = 0b0000
    coolMode = 0b0010
    dryMode = 0b0011
    fanMode = 0b0100
    fanAuto = 0b11
    fanLow = 0b10
    fanHigh = 0b11
    fanMed = 0b01


TornadoHVACMode = {
    "off": Tornado.coolMode,
    "dry" : Tornado.dryMode,
    "cool" : Tornado.coolMode,
    "heat" : Tornado.heatMode,
    "fan_only" : Tornado.fanMode,
}

TornadoFanMode = {
    "low" : Tornado.fanLow,
    "medium" : Tornado.fanMed,
    "mid" : Tornado.fanMed,
    "high" : Tornado.fanHigh,
    "auto" : Tornado.fanAuto,
}

def calc8BitCsum(arr, init=0xff):
    csum = init
    for b in arr:
        csum = 0xff & (csum + b)
    return csum


def leInt(bits):
    return int("".join(map(str, bits[::-1])), 2)


def leBits(num, totBits):
    return [int(i) for i in bin(num)[2:].zfill(totBits)[::-1]]


def parseElectraCode(bits):
    raw = [leInt(bits[i:i+8]) for i in range(0, len(bits), 8)]
    swingV = leInt(bits[8:8+3])
    temp = leInt(bits[11:16]) + ELECTRA_TEMP_OFFSET
    swingH = leInt(bits[21:24])
    fan = leInt(bits[37:40])
    mode = leInt(bits[53:56])
    power = leInt(bits[77:78])
    csum = leInt(bits[8*12:])
    print("swing:", swingV, swingH)
    print("temp:", temp)
    print("fan:", fan)
    print("mode:", mode)
    print("power:", power)
    print("csum:", csum, calc8BitCsum(raw[0:-1], 0))


def encodeElectraCode(swing, temp, fan, mode, power):
    bits = ELECTRA_TEMPLATE.copy()
    bits[8:8+3] = leBits(swing, 3)
    bits[11:16] = leBits(int(temp) - ELECTRA_TEMP_OFFSET, 5)
    _LOGGER.info(f"raw temp is: {temp} becomes {bits[11:16]}")
    bits[21:24] = leBits(swing, 3)
    bits[37:40] = leBits(fan, 3)
    bits[53:56] = leBits(mode, 3)
    bits[77:78] = leBits(int(power), 1)
    raw = [leInt(bits[i:i+8]) for i in range(0, len(bits), 8)]
    bits[8*12:8*13] = leBits(calc8BitCsum(raw[0:-1], 0), 8)
    return bits


def encodeTornadoCode(temp, fan, mode, power_toggle):
    bits = TORNADO_TEMPLATE.copy()
    bits[Tornado.tempBit:Tornado.tempendBit] = leBits(int(temp) - TORNADO_TEMP_OFFSET, 4)
    _LOGGER.info(bin(fan))
    bits[Tornado.fanBit:Tornado.fanBit+2] = leBits(fan & 0b11, 2)
    bits[Tornado.modeBit:Tornado.modeBit+4] = leBits(mode, 4)
    bits[Tornado.toggleBit] = int(bool(power_toggle))

    return bits


def extract_numbers(string):
    return list(map(int, re.findall(r'-?\d+', string)))


def extract_pulses(string):
    out = []
    for line in string.splitlines():
        line = line.split(":")[-1]
        out += extract_numbers(line)
    return out


class ElectraESPHomeController(AbstractController):
    """Controls a ESPHome device."""
    def __init__(self, *args, **kwargs):
        self.min_temp = 16
        self.max_temp = 2*16
        super(ElectraESPHomeController, self).__init__(*args, **kwargs)

    def check_encoding(self, encoding):
        """Check if the encoding is supported by the controller."""
        return True
    
    @staticmethod
    def _translate_hvac_mode(mode):
        return IRelectraMode.get(mode.lower())
    
    @staticmethod
    def _translate_fan_mode(fan):
        return IRelectraFan.get(fan.lower())
    
    async def send(self, power, mode, fan, temperature, swing, sleep):
        """Send a command."""
        # temperature = max(self.min_temp, temperature)
        # temperature = min(self.max_temp, temperature)
        _LOGGER.debug(fan)
        ir_bits = encodeElectraCode(IRelectraSwing["off"], temperature, self._translate_fan_mode(fan), self._translate_hvac_mode(mode), power)
        ir_pulses = encode_my_bits(ir_bits)
        service_data = {'command':  json.loads(str(ir_pulses))}
        _LOGGER.debug("----> " + str(ir_pulses))
        await self.hass.services.async_call(
            'esphome', self._controller_data, service_data)


class TornadoESPHomeController(AbstractController):
    """Controls a ESPHome device."""
    def __init__(self, *args, **kwargs):
        self.min_temp = 16
        self.max_temp = 30
        super(TornadoESPHomeController, self).__init__(*args, **kwargs)

    def check_encoding(self, encoding):
        """Check if the encoding is supported by the controller."""
        return True
    
    @staticmethod
    def _translate_hvac_mode(mode):
        return TornadoHVACMode.get(mode.lower())
    
    @staticmethod
    def _translate_fan_mode(fan):
        return TornadoFanMode.get(fan.lower())
    
    async def send(self, power_toggle, mode, fan, temperature, swing, sleep):
        """Send a command."""
        # temperature = max(self.min_temp, temperature)
        # temperature = min(self.max_temp, temperature)
        _LOGGER.debug(fan)
        ir_bits = encodeTornadoCode(temperature, self._translate_fan_mode(fan), self._translate_hvac_mode(mode), power_toggle)
        ir_pulses = encode_my_bits(ir_bits)
        service_data = {'command':  json.loads(str(ir_pulses))}
        _LOGGER.info("----> " + str(ir_pulses))
        await self.hass.services.async_call(
            'esphome', self._controller_data, service_data)


class SferaESPHomeController(AbstractController):
    """Controls an ESPHome device using the IRBlaster3 dual-frame protocol."""

    HEADER_MARK = 3050
    HEADER_SPACE = -1600
    BIT_MARK = 500
    ZERO_SPACE = -340
    ONE_SPACE = -1100
    TRAILER_MARK = 500
    FRAME_GAP_SPACE = -150 * 1000

    MODE_MAP = {
        "off": 0x03,
        "dry": 0x02,
        "cool": 0x03,
        "heat": 0x01,
        "fan_only": 0x07,
        "fan": 0x07,
        "auto": 0x08,
    }

    FAN_MAP = {
        "auto": 0x20,
        "low": 0x40,
        "medium": 0x80,
        "mid": 0x80,
        "high": 0xC0,
    }

    FAN_SPEED_MAP = {
        "auto": 0x00,
        "low": 0x02,
        "medium": 0x03,
        "mid": 0x03,
        "high": 0x05,
    }

    def __init__(self, *args, **kwargs):
        self.min_temp = 16
        self.max_temp = 31
        super(SferaESPHomeController, self).__init__(*args, **kwargs)

    def check_encoding(self, encoding):
        """Check if the encoding is supported by the controller."""
        return True

    @staticmethod
    def _bytes_to_raw_bits(byte_list):
        bits = []
        for b in byte_list:
            b_str = f"{b:08b}"[::-1]
            bits.extend(int(ch) for ch in b_str)
        return bits

    @classmethod
    def _bits_to_pulses(cls, bits):
        pulses = [cls.HEADER_MARK, cls.HEADER_SPACE]
        for bit in bits:
            pulses.append(cls.BIT_MARK)
            pulses.append(cls.ONE_SPACE if bit == 1 else cls.ZERO_SPACE)
        pulses.append(cls.TRAILER_MARK)
        return pulses

    @classmethod
    def build_frame1(cls, silent: bool = False, fan: str = 'auto'):
        f1 = [0] * 14
        f1[0] = 0x23
        f1[1] = 0xCB
        f1[2] = 0x26
        f1[3] = 0x02
        f1[4] = 0x00
        f1[5] = 0x40 if not silent else 0x60
        f1[6] = cls.FAN_MAP.get(str(fan).lower(), 0x20)
        f1[7] = 0x00
        f1[8] = 0x80
        f1[9] = 0x00
        f1[10] = 0x00
        f1[11] = 0x00
        f1[12] = 0x00
        f1[13] = (sum(f1[:13]) + 0x0F) & 0xFF
        return f1

    @classmethod
    def build_frame2(cls, power: bool = True, mode: str = 'cool', temp: int = 24, fan: str = 'auto', turbo: bool = False):
        f2 = [0] * 14
        f2[0] = 0x23
        f2[1] = 0xCB
        f2[2] = 0x26
        f2[3] = 0x01
        f2[4] = 0x00
        f2[5] = 0x24 if power else 0x20
        
        mode_key = str(mode).lower()
        f2[6] = cls.MODE_MAP.get(mode_key, 0x03)
        if turbo:
            f2[6] |= 0x40

        if 16 <= temp <= 31:
            f2[7] = 31 - temp
        else:
            f2[7] = 31 - 24

        f2[8] = cls.FAN_SPEED_MAP.get(str(fan).lower(), 0x00)
        f2[9] = 0x00
        f2[10] = 0x00
        f2[11] = 0x00
        f2[12] = 0x80
        f2[13] = sum(f2[:13]) & 0xFF
        return f2

    @classmethod
    def generate_pulses(cls, power: bool = True, mode: str = 'cool', temp: int = 24, fan: str = 'auto', turbo: bool = False):
        f1_bytes = cls.build_frame1(silent=turbo, fan=fan)
        f2_bytes = cls.build_frame2(power=power, mode=mode, temp=temp, fan=fan, turbo=turbo)

        f1_bits = cls._bytes_to_raw_bits(f1_bytes)
        f2_bits = cls._bytes_to_raw_bits(f2_bytes)

        f1_pulses = cls._bits_to_pulses(f1_bits)
        f2_pulses = cls._bits_to_pulses(f2_bits)

        combined_pulses = f1_pulses[:]
        combined_pulses.append(cls.FRAME_GAP_SPACE)
        combined_pulses.extend(f2_pulses)
        return combined_pulses
    
    async def send(self, power_toggle, mode, fan, temperature, swing, sleep):
        power_bool = bool(power_toggle) if not isinstance(power_toggle, str) else (power_toggle.lower() not in ('off', 'false', '0'))
        # Normalize mode
        mode_str = str(mode).lower() if mode else 'cool'
        if mode_str == 'off':
            power_bool = False
            mode_str = 'cool'
            
        # Normalize fan
        fan_str = str(fan).lower() if fan else 'auto'

        # Normalize temperature
        try:
            temp_int = int(temperature)
        except (ValueError, TypeError):
            temp_int = 24

        temp_int = max(self.min_temp, min(self.max_temp, temp_int))
        _LOGGER.info(f"sending cmd: ({power_bool}) {mode} {temp_int} {fan_str}")
        ir_pulses = self.generate_pulses(
            power=power_bool,
            mode=mode_str,
            temp=temp_int,
            fan=fan_str,
            turbo=False
        )

        service_data = {'command': ir_pulses}
        _LOGGER.debug("SferaESPHomeController sending pulses: %s", ir_pulses)
        await self.hass.services.async_call(
            'esphome', self._controller_data, service_data)
