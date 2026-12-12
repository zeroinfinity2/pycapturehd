"""Observed CAPTURE-HD-PRO CIP subset, not a general CIP implementation."""
from dataclasses import dataclass
import struct

REGISTER = bytes.fromhex('01000b00000000000340fffff101')
QUERY = bytes.fromhex('0500050000020300')
HEARTBEAT = bytes.fromhex('0d00020000')
HEARTBEAT_REPLY = bytes.fromhex('0e00020000')
DISCONNECT = bytes.fromhex('030000')

@dataclass(frozen=True)
class JoinUpdate:
    kind: str
    join: int
    value: bool | int | str

class FrameDecoder:
    def __init__(self):
        self.buffer = bytearray()

    def feed(self, data: bytes) -> list[tuple[int, bytes]]:
        self.buffer.extend(data)
        frames = []
        while len(self.buffer) >= 3:
            length = int.from_bytes(self.buffer[1:3], 'big')
            if len(self.buffer) < length + 3:
                break
            frames.append((self.buffer[0], bytes(self.buffer[3:3+length])))
            del self.buffer[:3+length]
        return frames

def decode_join(kind: int, payload: bytes) -> JoinUpdate | None:
    if kind != 5 or len(payload) < 4 or payload[:2] != b'\xff\xff' or payload[2] != len(payload)-3:
        return None
    typ = payload[3]
    if typ == 0 and len(payload) == 6:
        wire = int.from_bytes(payload[4:6], 'little')
        return JoinUpdate('d', (wire & 0x7fff)+1, not bool(wire & 0x8000))
    if typ == 0x14 and len(payload) == 8:
        offset, value = struct.unpack('>HH', payload[4:])
        return JoinUpdate('a', offset+1, value)
    if typ == 0x15 and len(payload) >= 7 and payload[6] == 3:
        # Only complete, single-frame strings have been observed.
        try:
            value = payload[7:].decode('utf-8')
        except UnicodeDecodeError:
            return None
        return JoinUpdate('s', int.from_bytes(payload[4:6], 'big')+1, value)
    return None

def analog_packet(join: int, value: int) -> bytes:
    if type(join) is not int or not 1 <= join <= 65536 or type(value) is not int or not 0 <= value <= 65535:
        raise ValueError('Analog join and unsigned 16-bit value out of range')
    return bytes.fromhex('05000800000514') + struct.pack('>HH', join-1, value)

def digital_packet(join: int, pressed: bool) -> bytes:
    if type(join) is not int or not 1 <= join <= 32768 or type(pressed) is not bool:
        raise ValueError('Digital join or state out of range')
    return bytes.fromhex('05000600000327') + struct.pack('<H', (join-1) | (0 if pressed else 0x8000))
