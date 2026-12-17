.macro __each from:req, to:req
    .if (\from) == (\to)
    _each_body %\from
    .else
    __each %\from, %((\from) + ((\to) - (\from)) / 2)
    __each %((\from) + ((\to) - (\from)) / 2 + 1), %\to
    .endif
.endm
.macro _each var:req, from:req, to:req, insn:vararg
    .macro _each_body \var:req
    .noaltmacro
    \insn
    .altmacro
    .endm
    .altmacro
    __each \from, \to
    .noaltmacro
    .purgem _each_body
.endm

    .text
    .globl tema_count
    .type tema_count, %function
tema_count:
    mov w0, #0
    _each n, 0, 7, add w0, w0, #\n
    ret
    .size tema_count, . - tema_count

.macro tema_scaled value, times
    mov w0, #\value
    mov w1, #\times
    mul w0, w0, w1
.endm
    .globl tema_named
    .type tema_named, %function
tema_named:
    tema_scaled times = 1, value = 67
    ret
    .size tema_named, . - tema_named

    .globl tema_pair
    .type tema_pair, %function
tema_pair:
    mov x4, x0
    ldp x0, x1, [x4]
    mov x2, #60
    mov x3, #7
    casp x0, x1, x2, x3, [x4]
    ldp x0, x1, [x4]
    add x0, x0, x1
    ret
    .size tema_pair, . - tema_pair

    .globl tema_steps
    .type tema_steps, %function
tema_steps:
    mov w0, #0
.Lsteps: .irp amount, 1, 2, 3, 61
    add w0, w0, #\amount
    .endr
    ret
    .size tema_steps, . - tema_steps

    .globl tema_shuffle
    .type tema_shuffle, %function
tema_shuffle:
    ldr q1, .Lorder
    ldr q0, .Lletters
    tbl v0.16b, {v0.16b}, v1.16b
    umov w0, v0.b[0]
    ins v0.d[1], x0
    mov d2, v0.d[1]
    fmov x1, d2
    add w0, w0, w1
    ret
    .balign 16
.Lorder:
    .octa 0x000102030405060708090a0b0c0d0e0f
.Lletters:
    .ascii "Tema harbour 67!"
    .size tema_shuffle, . - tema_shuffle

    .globl tema_alias
    .type tema_alias, %function
tema_alias:
    .set .Lalias, 0x670000 + .Lalias_end - tema_alias
    movz x0, :abs_g2_s:.Lalias
    movk x0, :abs_g1_nc:.Lalias
    movk x0, :abs_g0_nc:.Lalias
    ret
.Lalias_end:
    .size tema_alias, . - tema_alias

    .globl tema_below
    .type tema_below, %function
tema_below:
    .set .Lbelow, tema_below - .Lbelow_end - 51
    movz x0, :abs_g2_s:.Lbelow
    movk x0, :abs_g1_nc:.Lbelow
    movk x0, :abs_g0_nc:.Lbelow
    ret
.Lbelow_end:
    .size tema_below, . - tema_below

    .globl tema_distance
    .type tema_distance, %function
tema_distance:
1:  nop
    nop
2:  mov w0, #(2b - 1b + 59)
    ret
    .size tema_distance, . - tema_distance

    .globl tema_near
    .type tema_near, %function
tema_near:
    ldr x0, .Lnear_value
    ldrsw x1, .Lnear_small
    add x0, x0, x1
    ret
    .balign 8
.Lnear_value:
    .quad 0x6700000000
.Lnear_small:
    .long -1
    .size tema_near, . - tema_near

    .globl tema_far
    .type tema_far, %function
tema_far:
    adr x1, .Lfar_base
    ldrsw x2, [x1, #4]
    add x1, x1, x2
    ldr w0, [x1]
    ret
    .balign 4
.Lfar_base:
    .long 0
    .long tema_c_value - .Lfar_base
    .size tema_far, . - tema_far

    .globl tema_parts
    .type tema_parts, %function
tema_parts:
    b .Lpart
    .subsection 1
.Lpart:
    mov w0, #67
    ret
    .previous
    .size tema_parts, . - tema_parts

    .globl tema_round
    .type tema_round, %function
tema_round:
    movi v0.16b, #0
    movi v1.16b, #0
    aese v0.16b, v1.16b
    umov w0, v0.b[5]
    ret
    .size tema_round, . - tema_round

    .section .rodata
    .globl tema_header
    .type tema_header, %object
tema_header:
    .short .Lentries
    .short (.Ltable_end - .Ltable) / 4
    .byte .Lentries + 1
    .balign 4
.Ltable:
    .rep 3
    .word 67
    .endr
    .set .Lentries, (. - .Ltable) / 4
.Ltable_end:
    .size tema_header, . - tema_header

    .text
    .globl tema_past
    .type tema_past, %function
tema_past:
3:  mov w0, #1
4:  b tema_past_base + (4b - 3b + 4)
tema_past_base:
    mov w0, #2
    mov w0, #3
    mov w0, #67
    ret
    .size tema_past, . - tema_past

    .globl tema_told
    .type tema_told, %function
tema_told:
    adr x1, .Ltold
    ldrsw x2, [x1]
    ldr w0, [x1, x2]
    ret
.Ltold:
    .long 0
    .reloc .Ltold, R_AARCH64_PREL32, tema_c_value
    .size tema_told, . - tema_told
