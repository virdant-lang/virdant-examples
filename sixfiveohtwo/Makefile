VIR ?= vir
IVERILOG ?= iverilog

# The core's Verilog that the CPU-only testbench flows (tb.sv) link:
# top::* -> core::* -> alu::*, and top::* -> uart::*.
# Lazily expanded: after `make clean` the files only exist once the
# build/.virdant.stamp prerequisite has run. Extend the list when
# src/ grows new modules.
TB_SV = build/top.sv build/core.sv build/alu.sv build/uart.sv

check:
	$(VIR) check

build:
	$(VIR) build

# -- The virt board (`vir run`) flow --
#
# Programs link with their own per-program config (asm/<name>.cfg)
# into a 16K ROM image -- see asm/helloworld.cfg for why the code
# links at $F000: the 4K ROM's wrapping load leaves only the image's
# last 4K -- and tools/mkvirflash.py packs the image at flash
# $080000, where the boot ROM reads it.

build/%.rom: asm/%.s asm/%.cfg
	mkdir -p build
	ca65 $< -o build/$*.o
	ld65 -C asm/$*.cfg -o $@ build/$*.o

build/%.flash: build/%.rom tools/mkvirflash.py
	python3 tools/mkvirflash.py $< $@

# Run a program on the virtual board. It ends itself through the
# $8000 exit register (src/top.vir), so no --cycles cap is needed;
# pass one via RUNFLAGS as a backstop, e.g.
# `make run-helloworld RUNFLAGS=--cycles=400000`.
RUNFLAGS ?=

run-%: build/%.flash
	vir run --flash=$< $(RUNFLAGS)

hello helloworld: build/helloworld.flash
	vir run --flash=$< $(RUNFLAGS)

build/.virdant.stamp: $(wildcard src/*.vir) $(wildcard ../lib/*.vir)
	$(VIR) build
	touch $@

# -- The Klaus Dormann 6502 functional test (see klaus/README.md) --

klaus: build/klaus.hex

build/klaus.hex: klaus/6502_functional_test.bin tools/mkklaus.py
	mkdir -p build
	python3 tools/mkklaus.py $< > $@

klaus-run: build/.virdant.stamp build/klaus.hex
	$(IVERILOG) -g2012 $(TB_SV) tb.sv -o build/run
	./build/run +hex=build/klaus.hex +klaus=1

clean:
	rm -rf build

.PHONY: check build hello helloworld klaus klaus-run clean
.PRECIOUS: build/%.rom
