"""Protocolo serie NUC <-> FRDM-A-S32K344 (v0.2; el lado C esta en
proyecto-reto/08-software/control/firmware-frdm-s32k344/core/amr_proto.c).

Trama:  0xAA 0x55 | len u8 | tipo u8 | payload | CRC16-CCITT (little-endian)
  len  = 1 + len(payload)   (tipo + payload)
  CRC  = sobre los bytes [len, tipo, payload...], init 0xFFFF, poli 0x1021.

CMD   0x01 (NUC -> MCU): seq u16, vx f32, vy f32, wz f32           (14 B)
STATE 0x02 (MCU -> NUC): t_ms u32, w[4] f32 (rad/s), ticks[4] i32,
                         flags u16, vbat_mV u16                    (40 B)
CAN_TX 0x10 (NUC -> MCU) y CAN_RX 0x11 (MCU -> NUC): id u32 (bit 31 = extendido),
                         dlc u8, data[8]                          (13 B)
Orden de ruedas: FL, FR, RL, RR. Todo little-endian.
"""
import struct
from dataclasses import dataclass
from typing import List, Optional, Tuple

SYNC = b"\xAA\x55"
TYPE_CMD = 0x01
TYPE_STATE = 0x02
TYPE_CAN_TX = 0x10
TYPE_CAN_RX = 0x11
CAN_EXT_BIT = 0x80000000

CMD_FMT = "<Hfff"
STATE_FMT = "<I4f4iHH"
CAN_FMT = "<IB8s"
CMD_SIZE = struct.calcsize(CMD_FMT)
STATE_SIZE = struct.calcsize(STATE_FMT)
CAN_SIZE = struct.calcsize(CAN_FMT)

FLAG_WATCHDOG = 1 << 0   # el MCU detuvo el robot por falta de comandos
FLAG_ESTOP = 1 << 1      # paro de emergencia activo
FLAG_FAULT = 1 << 2      # falla de driver/encoder
FLAG_CAN_ERR = 1 << 3    # cola CAN llena o error de bus

MAX_PAYLOAD = 64


def crc16(data: bytes, crc: int = 0xFFFF) -> int:
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def encode_frame(ftype: int, payload: bytes) -> bytes:
    body = bytes([1 + len(payload), ftype]) + payload
    return SYNC + body + struct.pack("<H", crc16(body))


@dataclass
class Cmd:
    seq: int
    vx: float
    vy: float
    wz: float


@dataclass
class State:
    t_ms: int
    w: Tuple[float, float, float, float]
    ticks: Tuple[int, int, int, int]
    flags: int
    vbat_mv: int


@dataclass
class CanFrame:
    id: int          # 11 o 29 bits
    extended: bool
    data: bytes      # 0..8 bytes


def encode_can(f: CanFrame, ftype: int = TYPE_CAN_TX) -> bytes:
    data = bytes(f.data[:8])
    word = (f.id & 0x1FFFFFFF) | (CAN_EXT_BIT if f.extended else 0)
    return encode_frame(ftype, struct.pack(CAN_FMT, word, len(data), data.ljust(8, b"\x00")))


def encode_cmd(c: Cmd) -> bytes:
    return encode_frame(TYPE_CMD, struct.pack(CMD_FMT, c.seq & 0xFFFF, c.vx, c.vy, c.wz))


def encode_state(s: State) -> bytes:
    return encode_frame(TYPE_STATE, struct.pack(
        STATE_FMT, s.t_ms & 0xFFFFFFFF, *s.w, *s.ticks, s.flags, s.vbat_mv))


def decode(ftype: int, payload: bytes):
    """Devuelve Cmd/State o None si el largo no corresponde."""
    if ftype == TYPE_CMD and len(payload) == CMD_SIZE:
        return Cmd(*struct.unpack(CMD_FMT, payload))
    if ftype == TYPE_STATE and len(payload) == STATE_SIZE:
        u = struct.unpack(STATE_FMT, payload)
        return State(u[0], tuple(u[1:5]), tuple(u[5:9]), u[9], u[10])
    if ftype in (TYPE_CAN_TX, TYPE_CAN_RX) and len(payload) == CAN_SIZE:
        word, dlc, data = struct.unpack(CAN_FMT, payload)
        dlc = min(dlc, 8)
        return CanFrame(word & 0x1FFFFFFF, bool(word & CAN_EXT_BIT), data[:dlc])
    return None


class FrameParser:
    """Parser por flujo: tolera basura, tramas cortadas y CRC malo."""

    def __init__(self):
        self._buf = bytearray()
        self.crc_errors = 0
        self.length_errors = 0
        self.frames_ok = 0

    def feed(self, data: bytes) -> List[object]:
        self._buf += data
        out = []
        while True:
            i = self._buf.find(SYNC)
            if i < 0:
                # conserva un 0xAA suelto al final por si el 0x55 llega luego
                if self._buf and self._buf[-1] == SYNC[0]:
                    del self._buf[:-1]
                else:
                    self._buf.clear()
                break
            if i > 0:
                del self._buf[:i]
            if len(self._buf) < 3:
                break
            n = self._buf[2]
            if n < 1 or n > MAX_PAYLOAD + 1:
                self.length_errors += 1
                del self._buf[:2]
                continue
            total = 2 + 1 + n + 2
            if len(self._buf) < total:
                break
            body = bytes(self._buf[2:3 + n])
            (rx_crc,) = struct.unpack("<H", self._buf[3 + n:total])
            if crc16(body) != rx_crc:
                self.crc_errors += 1
                del self._buf[:2]
                continue
            msg = decode(body[1], body[2:])
            del self._buf[:total]
            if msg is None:
                self.length_errors += 1
                continue
            self.frames_ok += 1
            out.append(msg)
        return out
