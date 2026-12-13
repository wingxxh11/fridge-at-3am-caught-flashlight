#!/usr/bin/env python3
"""Entrypoint: write the fridge-at-3-a.m. image to /output/entry.png.

"Caught in the flashlight": a milk guard sweeps a flashlight beam
across a secret 3 a.m. fridge party; the dancers freeze hands-up
with guilty faces and a pickle dives back into its jar. The shipped
entry.png was drawn with PIL shapes; the pinned server image does
not provide PIL, so this program is a deterministic stdlib-only
copier: it copies the shipped entry.png to the output directory and
verifies the copy (PNG signature, IHDR dimensions, byte-for-byte
hash). Both harness runs write identical bytes.
"""
import binascii
import hashlib
import os
import shutil
import struct
from pathlib import Path

EXPECTED_SIZE = (1024, 1024)
MAX_BYTES = 1_048_576  # gate cap: at most 1 MiB
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def verify(path):
    data = Path(path).read_bytes()
    if data[:8] != PNG_SIGNATURE:
        raise SystemExit("bad PNG signature")
    if len(data) > MAX_BYTES:
        raise SystemExit(f"entry.png is {len(data)} bytes, over the 1 MiB cap")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != EXPECTED_SIZE:
        raise SystemExit(f"unexpected dimensions {width}x{height}")
    # Walk every chunk to IEND, checking each CRC, so a truncated or
    # corrupt file fails here instead of at the sealed gate scorer,
    # which requires a whole PNG.
    pos = len(PNG_SIGNATURE)
    seen_iend = False
    while pos + 8 <= len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        kind = data[pos + 4 : pos + 8]
        end = pos + 8 + length
        if end + 4 > len(data):
            raise SystemExit(f"truncated {kind!r} chunk")
        (crc,) = struct.unpack(">I", data[end : end + 4])
        if binascii.crc32(data[pos + 4 : end]) & 0xFFFFFFFF != crc:
            raise SystemExit(f"bad CRC in {kind!r} chunk")
        pos = end + 4
        if kind == b"IEND":
            seen_iend = True
            break
    if not seen_iend or pos != len(data):
        raise SystemExit("PNG does not end cleanly at IEND")
    return hashlib.sha256(data).hexdigest()


def main():
    here = Path(__file__).resolve().parent
    src = here / "entry.png"
    out_dir = Path(os.environ.get("OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    dst = out_dir / "entry.png"
    shutil.copyfile(src, dst)
    if verify(src) != verify(dst):
        raise SystemExit("copy mismatch")
    print("entry.png written and verified")


if __name__ == "__main__":
    main()
