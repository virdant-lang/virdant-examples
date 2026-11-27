#!/usr/bin/env python3
"""Convert a 16K ROM image into the binary flash image `vir run
--flash=<FILE>` preloads (the virt board).

The board's boot ROM issues a $03 (READ) from flash $080000 and
streams 16K into its 4K program ROM -- the image wraps, so its last
4K (linked at $F000; see asm/helloworld.cfg) is what the CPU sees.
The output is therefore the 16K ROM image placed at flash offset
$080000 of a 1 MiB binary file: the boot read never goes past
$083FFF, and the simulator fills the rest of the 16 MiB device
with erased-flash $FF beyond the file.

Cf. tools/mkflash.py, the hex-format flash image for the iverilog
Fomu flow.

Usage: mkvirflash.py <rom.bin> <out.flash>
"""

import sys

FLASH_OFFSET = 0x080000     # where the boot ROM reads
ROM_SIZE = 0x4000           # the 16K image
OUT_SIZE = 0x100000         # 1 MiB: covers flash $080000-$0FFFFF


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 1
    rom = open(sys.argv[1], "rb").read()
    if len(rom) != ROM_SIZE:
        print(f"expected a {ROM_SIZE}-byte ROM image, got {len(rom)}",
              file=sys.stderr)
        return 1
    img = bytearray(OUT_SIZE)
    img[FLASH_OFFSET:FLASH_OFFSET + ROM_SIZE] = rom
    with open(sys.argv[2], "wb") as f:
        f.write(img)
    return 0


if __name__ == "__main__":
    sys.exit(main())
