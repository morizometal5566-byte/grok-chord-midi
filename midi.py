"""Tiny Standard MIDI File (SMF) writer. Standard library only."""
from __future__ import annotations

import struct


def vlq(value: int) -> bytes:
    """Encode an int as a MIDI variable-length quantity."""
    if value < 0:
        raise ValueError("negative delta time")
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(out))


class Track:
    def __init__(self, name: str = ""):
        self.events: list[tuple[int, int, bytes]] = []  # (tick, order, data)
        self._n = 0
        if name:
            self.meta(0, 0x03, name.encode("utf-8"))

    def _add(self, tick: int, data: bytes, prio: int = 1):
        self._n += 1
        self.events.append((max(0, int(tick)), prio * 1_000_000 + self._n, data))

    def meta(self, tick: int, kind: int, payload: bytes):
        self._add(tick, bytes([0xFF, kind]) + vlq(len(payload)) + payload, prio=0)

    def tempo(self, tick: int, bpm: float):
        us = int(round(60_000_000 / bpm))
        self.meta(tick, 0x51, us.to_bytes(3, "big"))

    def time_signature(self, tick: int, num: int = 4, den: int = 4):
        self.meta(tick, 0x58, bytes([num, den.bit_length() - 1, 24, 8]))

    def note(self, tick: int, length: int, pitch: int, velocity: int = 100, channel: int = 0):
        pitch = max(0, min(127, int(pitch)))
        velocity = max(1, min(127, int(velocity)))
        self._add(tick + max(1, int(length)), bytes([0x80 | channel, pitch, 0]), prio=0)
        self._add(tick, bytes([0x90 | channel, pitch, velocity]), prio=1)

    def encode(self) -> bytes:
        body = b""
        last = 0
        for tick, _, data in sorted(self.events):
            body += vlq(tick - last) + data
            last = tick
        body += vlq(0) + b"\xff\x2f\x00"
        return b"MTrk" + struct.pack(">I", len(body)) + body


def build(tracks: list[Track], ppq: int = 480) -> bytes:
    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), ppq)
    return header + b"".join(t.encode() for t in tracks)


def write(path: str, tracks: list[Track], ppq: int = 480) -> None:
    with open(path, "wb") as fh:
        fh.write(build(tracks, ppq))
