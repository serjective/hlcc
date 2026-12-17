#ifdef __APPLE__
#define NAME(x) _##x
#define READ_ONLY .section __TEXT,__const
#define END_OF(name)
#else
#define NAME(x) x
#define READ_ONLY .section .rodata
#define END_OF(name) .size name, . - name
#endif
#define WEIGHT 67

// A semicolon starts a comment in one assembler and separates statements in the other. Keep
// one statement per line.
.macro address_of register, name
#ifdef __APPLE__
    adrp \register, \name@PAGE
    add \register, \register, \name@PAGEOFF
#else
    adrp \register, \name
    add \register, \register, :lo12:\name
#endif
.endm

.macro entry name
    .globl NAME(\name)
    .p2align 2
NAME(\name):
.endm

.macro scale times, plus=0
    mov x9, #\times
    mul x0, x0, x9
    .if \plus != 0
    add x0, x0, #\plus
    .endif
.endm

.macro add_all first:req, others:vararg
    add x0, x0, \first
    .ifnb \others
    add_all \others
    .endif
.endm

.macro words label, count
\label\()_table:
    .set step, 0
    .rept \count
    .long WEIGHT + step
    .set step, step + 1
    .endr
.endm

.text
entry asante_scale
    scale WEIGHT, 5
    ret
END_OF(asante_scale)

entry adwoa_sum
    add_all x1, x2, x3
    ret
END_OF(adwoa_sum)

entry kofi_table_sum
    address_of x1, kofi_table
    mov x0, #0
    mov x2, #6
1:  ldr w3, [x1], #4
    add x0, x0, x3
    subs x2, x2, #1
    b.ne 1b
    ret
END_OF(kofi_table_sum)

entry ama_letters
    mov x0, #0
    .irpc letter, akwaaba
    add x0, x0, #1
    .endr
    .irp amount, 10, 20, 30
    add x0, x0, #\amount
    .endr
    ret
END_OF(ama_letters)

entry yaa_choice
    .ifdef UNKNOWN_NAME
    mov x0, #1
    .elseif WEIGHT == 67
    mov x0, #67
    .else
    mov x0, #2
    .endif
    .ifc first, second
    add x0, x0, #100
    .endif
    .ifnc first, second
    add x0, x0, #1
    .endif
    ret
END_OF(yaa_choice)

entry kwame_greeting
    address_of x0, greeting
    ret
END_OF(kwame_greeting)

entry esi_calls
    stp x29, x30, [sp, #-16]!
    mov x29, sp
    bl NAME(doubled)
    add x0, x0, #1
    ldp x29, x30, [sp], #16
    ret
END_OF(esi_calls)

READ_ONLY
    .p2align 2
words kofi, 6
greeting:
    .asciz "Akwaaba\t\"Osu\"\n"

.data
    .globl NAME(counter)
    .p2align 3
NAME(counter):
    .quad 0x4300000067
    .quad NAME(counter)

.text
entry abena_pool
    ldr x0, =0x1122334455667788
#ifndef __APPLE__
    ldr x1, =NAME(counter)
    ldr x1, [x1]
    add x0, x0, x1
#endif
    ldr w2, =67
    add x0, x0, x2
    ret
    .ltorg
END_OF(abena_pool)

entry efua_bytes
    address_of x1, included
    ldrb w0, [x1]
    ldrb w2, [x1, #6]
    add x0, x0, x2, lsl #8
    ret
END_OF(efua_bytes)

READ_ONLY
included:
    .incbin "tests/asm/files/kumasi.bin"
included_end:
    .byte included_end - included

#ifndef __APPLE__
    .section ".rodata.kumasi","a"
    .long later_number
    .set later_number, included_end - included
#endif
