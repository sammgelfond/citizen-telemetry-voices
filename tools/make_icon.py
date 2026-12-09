"""Draw the tool's icon (assets/app.ico): the logo's brass hexagon and sound wave on a dark rounded square.

No image library: each size is drawn with 4x4 supersampling and stored as a PNG inside the .ico.
    .venv/Scripts/python.exe tools/make_icon.py
"""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

BACKGROUND = (0x11, 0x12, 0x10)
EDGE = (0x3A, 0x3B, 0x34)
ACCENT = (0xD3, 0xB7, 0x7F)
BRIGHT = (0xF0, 0xD7, 0xA2)
SIZES = (16, 24, 32, 48, 64, 128, 256)
SAMPLES = 4

# assets/logo.svg, in its 64×64 box: the hexagon's corners and the wave's bars (x, half height).
HEXAGON = [(32, 7), (54, 19.5), (54, 44.5), (32, 57), (10, 44.5), (10, 19.5)]
BARS = [(22, 4), (27, 8), (32, 13), (37, 9), (42, 4)]


def rounded_square(x: float, y: float, radius: float) -> bool:
    qx, qy = abs(x) - (32 - radius), abs(y) - (32 - radius)
    if qx <= 0 or qy <= 0:
        return abs(x) <= 32 and abs(y) <= 32
    return qx * qx + qy * qy <= radius * radius


def segment_distance(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def colour_at(x: float, y: float, size: int) -> tuple[int, int, int] | None:
    """Colour of the point (x, y) in the logo's 64×64 box; None is transparent."""
    if not rounded_square(x - 32, y - 32, 12):
        return None
    stroke = 1.3 if size >= 48 else 2.2  # thicker lines so small sizes stay readable
    for index, (ax, ay) in enumerate(HEXAGON):
        bx, by = HEXAGON[(index + 1) % len(HEXAGON)]
        if segment_distance(x, y, ax, ay, bx, by) <= stroke:
            return ACCENT
    bars = BARS if size >= 32 else BARS[1:4]
    for bx, half in bars:
        if segment_distance(x, y, bx, 32 - half, bx, 32 + half) <= stroke:
            return BRIGHT
    if not rounded_square(x - 32, y - 32, 12) or not rounded_square((x - 32) / 0.97, (y - 32) / 0.97, 11.5):
        return EDGE
    return BACKGROUND


def draw(size: int) -> bytes:
    rows = []
    for row in range(size):
        line = bytearray([0])
        for column in range(size):
            totals = [0, 0, 0, 0]
            for sy in range(SAMPLES):
                for sx in range(SAMPLES):
                    x = (column + (sx + 0.5) / SAMPLES) * 64 / size
                    y = (row + (sy + 0.5) / SAMPLES) * 64 / size
                    colour = colour_at(x, y, size)
                    if colour:
                        totals[0] += colour[0]
                        totals[1] += colour[1]
                        totals[2] += colour[2]
                        totals[3] += 1
            count = totals[3]
            if count:
                line += bytes((totals[0] // count, totals[1] // count, totals[2] // count, 255 * count // SAMPLES**2))
            else:
                line += bytes(4)
        rows.append(bytes(line))
    return png(size, b"".join(rows))


def png(size: int, raw: bytes) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def main() -> None:
    images = [draw(size) for size in SIZES]
    offset = 6 + 16 * len(images)
    directory = b""
    for size, image in zip(SIZES, images):
        side = 0 if size == 256 else size
        directory += struct.pack("<BBBBHHII", side, side, 0, 0, 1, 32, len(image), offset)
        offset += len(image)
    target = Path(__file__).resolve().parent.parent / "assets" / "app.ico"
    target.write_bytes(struct.pack("<HHH", 0, 1, len(images)) + directory + b"".join(images))
    (target.parent / "app-256.png").write_bytes(images[-1])
    print(f"-> {target}")


if __name__ == "__main__":
    main()
