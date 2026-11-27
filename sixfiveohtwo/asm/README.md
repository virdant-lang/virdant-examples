# asm/

Assembly programs for sixfiveohtwo.

* `helloworld.s` + `helloworld.cfg` — the `vir run` demo: prints
  "Hello, World!" on the UART and exits through the `$8000` exit
  register. The file header documents the UART registers and the
  16K-ROM wrapping rules that the linker config encodes (code links
  at `$F000` because the 4K ROM's wrapping load keeps only the image's
  last 4K).

Build and run with `make run-helloworld` (or `make hello`).

The Klaus Dormann 6502 functional test lives in `klaus/` (see
`klaus/README.md`); it uses its own prebuilt 64K image and does not
go through ca65 here.
