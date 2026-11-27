#!/usr/bin/env python3
"""Assemble the Fomu DFU upload image: bitstream + program.

Foboot (the Fomu's DFU bootloader, v2) protects itself: it lives at
flash $000000 and writes every DFU download starting at flash
$040000, then boots the bitstream found there. The image is therefore
laid out relative to that base:

    image offset $00000 -> flash $040000   the bitstream (<= 256 KiB)
    image offset $40000 -> flash $080000   the 64K program image

The boot ROM (src/fomu_boot.vir) reads the program from flash
$080000, matching tools/mkflash.py (the simulation flash image). The
program's reset vector is patched to $0200.

Usage: mkimg.py <bitstream.bin> <program.bin> <output.img>
"""

import sys

FOBOOT_BASE = 0x40000       # flash address of image offset 0
PROGRAM_FLASH = 0x80000     # flash address the boot ROM reads
PROGRAM_OFFSET = PROGRAM_FLASH - FOBOOT_BASE


def main():
    bitstream_path, program_path, out_path = sys.argv[1:4]
    with open(bitstream_path, 'rb') as f:
        bitstream = f.read()
    with open(program_path, 'rb') as f:
        program = bytearray(f.read())
    if len(program) != 65536:
        sys.exit(f"program image must be 64K, got {len(program)} bytes")
    if len(bitstream) > PROGRAM_OFFSET:
        sys.exit(f"bitstream ({len(bitstream)} bytes) overlaps the program "
                 f"at image offset ${PROGRAM_OFFSET:x}")
    program[0xFFFC] = 0x00
    program[0xFFFD] = 0x02

    image = bytearray(PROGRAM_OFFSET)
    image[:len(bitstream)] = bitstream
    image += program
    with open(out_path, 'wb') as f:
        f.write(image)
    print(f"wrote {out_path}: bitstream {len(bitstream)} bytes at flash "
          f"${FOBOOT_BASE:x}, program 64K at flash ${PROGRAM_FLASH:x}, "
          f"total {len(image)} bytes")


main()
