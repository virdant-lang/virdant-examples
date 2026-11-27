; helloworld: print "Hello, World!" on the UART, then halt.
;
; The `vir run` flow streams the 16K image from SPI flash $080000
; into the ROM's 4K memory, wrapping as it goes -- the CPU ends up
; seeing the image's LAST 4K (offsets $3000-$3FFF, linked at
; $F000-$FFFF; the reset vector at $FFFC-$FFFD = image $3FFC). See
; asm/helloworld.cfg.
;
; The UART is memory-mapped at $D000-$DFFF (mirrored across the page):
;
;   $D000 DATA   - write: queue a byte for transmission (polled via
;                  STATUS bit 0 before writing)
;   $D001 STATUS - bit 0: transmitter holding register empty
;                  bit 1: received byte waiting
;                  bit 2: transmitter busy (a byte still owes the
;                         wire: hold register full or a frame
;                         mid-transmission)
;
; "Halting": the 6502 has no halt instruction, so after the message
; the program drains the transmitter (STATUS bit 2 polls to 0
; once every byte has left the wire -- the hold-register poll of
; the print loop only gates handoff, so without this the last
; two bytes die in the buffers), stores an exit code to $8000
; (the exit register: virt boards end the simulation with it as
; the exit code; other boards ignore the store), and then spins.
; --------------------------------------------------------------
        .segment "CODE"

start:
        sei                     ; I=1 (interrupts off, unused)

        ; Point the zero-page pointer at the message.
        lda #<message
        sta $10
        lda #>message
        sta $11
        ldy #$00

print_loop:
        lda ($10),y             ; next message byte
        beq done                ; $00 terminator -> all sent
        pha                     ; save it (the status poll clobbers A)
wait:
        lda $D001               ; STATUS
        and #$01                ; transmitter holding register empty?
        beq wait                ; no -> keep polling
        pla                     ; recover the message byte
        sta $D000               ; DATA: queue it for transmission
        iny
        bne print_loop

done:   lda $D001               ; STATUS: transmitter busy?
        and #$04
        bne done                ; still draining the wire -> wait
        lda #$00                ; exit code 0
        sta $8000               ; end the simulation (exit 0)
        jmp done                ; halt if the board ignores $8000

; An unexpected interrupt (none can fire: nmi_n is tied high and
; I=1 from reset): exit with $FF so it cannot pass unnoticed.
bad_int:
        lda #$FF
        sta $8000
        jmp bad_int

        .segment "VECTORS"
        .word bad_int           ; NMI  $FFFA (never fires: nmi_n tied high)
        .word start             ; RESET $FFFC
        .word bad_int           ; IRQ/BRK $FFFE (masked: I=1 from reset)

; --------------------------------------------------------------
; "Hello, World!", newline, carriage return, NUL terminator.
; --------------------------------------------------------------
        .segment "CODE"
message:
        .byte "Hello, World!", $0A, $0D, 0
