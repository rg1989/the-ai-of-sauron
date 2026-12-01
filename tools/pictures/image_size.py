"""The real size of a picture in pixels, read from its head: a JPEG's frame header or a PNG's IHDR. No image
library: the kit index needs only the two numbers.

    size_of(data) -> (width, height)     ValueError when the bytes are neither a JPEG nor a PNG with a size
"""

import struct

PNG = b"\x89PNG\r\n\x1a\n"
# The JPEG markers that start a frame (SOF0..SOF15 without DHT C4, JPG C8 and DAC CC): they carry the size.
FRAMES = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def size_of(data: bytes) -> tuple[int, int]:
    if data.startswith(PNG) and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    if data.startswith(b"\xff\xd8"):
        return _jpeg(data)
    raise ValueError("the picture is neither a JPEG nor a PNG")


def _jpeg(data: bytes) -> tuple[int, int]:
    at = 2
    while at + 4 <= len(data):
        if data[at] != 0xFF:
            raise ValueError(f"a JPEG segment does not start with FF at byte {at}")
        marker = data[at + 1]
        if marker == 0xFF:  # fill byte
            at += 1
            continue
        length = struct.unpack(">H", data[at + 2 : at + 4])[0]
        if marker in FRAMES:
            height, width = struct.unpack(">HH", data[at + 5 : at + 9])
            return width, height
        at += 2 + length
    raise ValueError("the JPEG has no frame header")
