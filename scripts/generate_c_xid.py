#!/usr/bin/env python3
"""Pack the pinned Unicode XID properties for the C23 lexer."""
import gzip
import struct
from pathlib import Path
from toolchain import ROOT, settings, snapshot


def main():
    data = Path(snapshot(settings())["source_path"]) / "stdlib/unicode/data"
    dest = ROOT / "lib/cantonments/c/src/unicode"
    dest.mkdir(exist_ok=True)
    properties = bytearray(0x110000)
    with gzip.open(data / "DerivedCoreProperties.txt.gz", "rt", encoding="utf-8") as source:
        for line in source:
            fields = [part.strip() for part in line.split("#", 1)[0].split(";")]
            if len(fields) < 2 or fields[1] not in ("XID_Start", "XID_Continue"):
                continue
            bounds = fields[0].split("..")
            flag = 1 if fields[1] == "XID_Start" else 2
            for point in range(int(bounds[0], 16), int(bounds[-1], 16) + 1):
                properties[point] |= flag
    packed = bytearray()
    for point, flags in enumerate(properties):
        if not point or flags != properties[point - 1]:
            packed.extend(struct.pack("<I", point * 4 + flags))
    (dest / "xid.bin").write_bytes(packed)
    (dest / "NOTICE.txt").write_bytes((data / "LICENSE.txt").read_bytes())


if __name__ == "__main__":
    main()
