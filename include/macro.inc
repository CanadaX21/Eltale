# Assembly Macros

.set K0BASE, 0x80000000
.set K1BASE, 0xA0000000
.set K2BASE, 0xC0000000

.macro glabel label
    .global \label
    \label:
.endm

# A function's end. splat writes it after every function it disassembles (eltail.jp.yaml, asm_end_label), and the
# boot entry has it by hand. It types the label as a function and gives its size, so the linked ELF describes the
# assembly functions as it does the C ones (a tool such as N64Recomp reads both). glabel stays untyped: splat
# writes jump-table case labels and data labels with it too.
.macro endlabel label
    .type \label, @function
    .size \label, . - \label
.endm

.macro .word32 x
    .word \x
.endm
