        .text
        .globl _start
_start:
        mov x29, #0
        bl main
        mov x8, #93
        svc #0

        .globl write_out
write_out:
        mov x2, x1
        mov x1, x0
        mov x0, #1
        mov x8, #64
        svc #0
        ret
