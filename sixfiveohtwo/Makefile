VIR ?= vir
IVERILOG ?= iverilog

# The fomu-upload recipe uses bash's ${PIPESTATUS}; make's default
# shell (dash on Debian/Ubuntu) rejects it with "Bad substitution".
SHELL := /bin/bash

# The 6502 program (asm/<name>.s, name without the extension) that the
# Fomu flows assemble, simulate, and upload. Override per invocation,
# e.g. `make fomu-sim PROG=s3` or `make fomu-upload PROG=myprog`.
PROG ?= hw1

# The CPU-only flows (tb.sv) link the core's Verilog; the Fomu build's
# fomu_top.sv and fomu_memory.sv (hard-cell SPRAM instantiations) are
# excluded there (the fomu-sim flow links them with the native models).
# Lazily expanded: after `make clean` the files only exist once the
# build/.virdant.stamp prerequisite has run.
TB_SV = $(filter-out build/fomu_top.sv build/fomu_memory.sv,$(wildcard build/*.sv))

check:
	$(VIR) check

build:
	$(VIR) build

build/%.exp.hex: asm/%.exp tools/exp.py
	python3 tools/exp.py $< $@

build/%.bin: asm/%.s asm/6502.cfg
	mkdir -p build
	ca65 $< -o build/$*.o
	ld65 -C asm/6502.cfg -o $@ build/$*.o

build/%.hex: build/%.bin tools/mkhex.py
	python3 tools/mkhex.py $< > $@

test-%: build/.virdant.stamp build/%.hex build/%.exp.hex
	$(IVERILOG) -g2012 $(TB_SV) tb.sv -o build/run
	./build/run +hex=build/$*.hex +exp=build/$*.exp.hex

test: test-s1 test-s2 test-s3 test-s4 test-s5 test-s6 test-s7

# -- The virt board (`vir run`) flow --
#
# Programs for the virtual board link with their own per-program
# config (asm/<name>.cfg) into a 16K ROM image -- see
# asm/helloworld.cfg for why the code links at $F000: the 4K ROM's
# wrapping load leaves only the image's last 4K -- and
# tools/mkvirflash.py packs the image at flash $080000, where the
# boot ROM reads it. (`build/<name>.bin` stays the smoke-test 64K
# image from asm/6502.cfg; the ROM-flow artifact is .rom.)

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

# -- Fomu (iCE40 UP5K) flows --

# The emitted Verilog (build/*.sv) that the sim flows link; `vir build`
# also copies ext/ to build/ext/ for synthesis.
build/.virdant.stamp: $(wildcard src/*.vir) $(wildcard ../lib/*.vir)
	$(VIR) build
	touch $@

# -- models: the native simulation models (models/src/models.vir) --
# Compiled as their own project so the main design's build/ never
# contains them: yosys must take the SB_SPRAM256KA cell from its own
# library in synthesis, so the sim flows link the models' emitted
# Verilog by explicit file name instead of the build/*.sv glob.
models/build/models.sv: models/src/models.vir
	cd models && $(VIR) build

# The flash image: the program at $080000 (reset vector patched to
# $0200), zero bytes before that -- the flat one-byte-per-line format
# the native flash model's @image_hex loads. The image name is shared
# across PROG values, so the rule runs unconditionally: a timestamp
# comparison alone would not notice a PROG switch (and the conversion
# is cheap).
models/build/flash_image.hex: build/$(PROG).bin tools/mkflash.py FORCE
	python3 tools/mkflash.py build/$(PROG).bin models/build/flash_image.hex

FORCE:

# Differential testbenches (models/tb): each native model against the
# reference Verilog model it replaces (models/reference, formerly
# ext/) -- random stimulus for the two RAMs, directed SPI
# transactions for the flash. Those reference models are
# simulation-only and must stay out of ext/ (the whole ext/ directory
# is copied into build/ext/ for synthesis, where $readmemh and
# $value$plusargs do not exist).
models-test: models/build/models.sv models/build/flash_image.hex
	$(IVERILOG) -g2012 models/build/models.sv models/reference/Spram.sv models/tb/tb_spram.sv -o build/run-model-spram
	./build/run-model-spram
	$(IVERILOG) -g2012 models/build/models.sv models/reference/Spram.sv models/tb/tb_memory.sv -o build/run-model-memory
	./build/run-model-memory
	$(IVERILOG) -g2012 models/build/models.sv models/reference/Flash.sv models/tb/tb_flash.sv -o build/run-model-flash
	./build/run-model-flash +flashhex=models/build/flash_image.hex

# ClkDiv is an ext mod instantiated directly in Virdant; `vir build`
# emits it under build/ext/ (in synthesis yosys reads build/ext/, and
# the SB_SPRAM256KA cells come from yosys's own cell library; in
# iverilog the plain cell instances resolve through models/shim to the
# native models::SB_SPRAM256KA).
fomu-sim: build/.virdant.stamp models/build/models.sv models/build/flash_image.hex
	$(IVERILOG) -g2012 build/*.sv build/ext/ClkDiv.sv models/build/models.sv models/shim/sb_spram256ka_sim.sv tb-fomu.sv -o build/run-fomu
	./build/run-fomu

# The bitstream. Depends on the sources so a stale bitstream can never
# be embedded in an upload image (fomu-upload links this file).
build/sixfiveohtwo.bin: $(wildcard src/*.vir) $(wildcard ../lib/*.vir) $(wildcard ext/*.sv) sixfiveohtwo.extra.pcf
	$(VIR) bitstream

fomu-build: build/sixfiveohtwo.bin

# Flash image: Foboot writes DFU downloads at flash $040000 (it never
# overwrites itself), so the image holds the bitstream at image offset
# 0 (flash $040000) and the 64K program at image offset $40000 (flash
# $080000, where the boot ROM reads it; reset vector patched to
# $0200). See tools/mkimg.py.
#
# The upload regenerates the image first, then adds the DFU suffix
# (dfu-suffix needs the filename on its action flag, -a, and refuses
# to double-suffix; the bare img target stays suffixless). dfu-util
# reports failure when the board reboots into the new bitstream before
# the final status poll; reaching that poll means every byte was sent,
# and the Fomu drops off USB the moment the design boots (it holds the
# USB pins low) -- that is success, not failure, so the specific error
# is accepted here (the same logic lives in `vir upload`).
fomu-upload: build/sixfiveohtwo.bin build/$(PROG).bin
	python3 tools/mkimg.py build/sixfiveohtwo.bin build/$(PROG).bin build/sixfiveohtwo.img
	dfu-suffix -v 1209 -p 5bf0 -a build/sixfiveohtwo.img
	set +e; dfu-util -d 1209:5bf0 -D build/sixfiveohtwo.img 2>&1 | tee build/dfu.log; rc=$${PIPESTATUS[0]}; set -e; \
	if grep -q "unable to read DFU status" build/dfu.log; then \
		echo "Uploaded: the board rebooted into the new design (USB gone, as expected)"; \
	elif test $$rc -eq 0; then \
		echo "Uploaded"; \
	else \
		echo "dfu-util failed:"; cat build/dfu.log; exit 1; \
	fi

# The suffixless base image (no DFU suffix; fomu-upload adds one).
build/sixfiveohtwo.img: build/sixfiveohtwo.bin build/$(PROG).bin tools/mkimg.py
	python3 tools/mkimg.py build/sixfiveohtwo.bin build/$(PROG).bin $@

clean:
	rm -rf build models/build

.PHONY: check build test hello helloworld fomu-sim fomu-build fomu-upload models-test clean FORCE
.PRECIOUS: build/%.hex build/%.rom

klaus: build/klaus.hex

build/klaus.hex: klaus/6502_functional_test.bin tools/mkklaus.py
	mkdir -p build
	python3 tools/mkklaus.py $< > $@

klaus-run: build/.virdant.stamp build/klaus.hex
	$(IVERILOG) -g2012 $(TB_SV) tb.sv -o build/run
	./build/run +hex=build/klaus.hex +klaus=1

.PHONY: klaus klaus-run
