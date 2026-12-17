1:
add x0, x1, x2
add w0, w1, w2
add x0, x1, #67
add x0, x1, #0x43, lsl #12
add x0, x1, #0x43000
add x0, sp, #16
add sp, sp, #32
add x0, x1, x2, lsl #3
add x0, x1, w2, uxtw #2
add x0, x1, w2, sxtw
add sp, sp, x16
adds x0, x1, x2
sub x0, x1, #1
sub x0, x1, x2, asr #7
sub sp, sp, #0x90
subs w3, w4, #5
cmp x0, #100
cmp x0, x1
cmp w0, w1, lsl #2
cmn x0, #1
neg x0, x1
negs w0, w1
add x0, x1, #-5
and x0, x1, x2
and x0, x1, #0xff
and w0, w1, #0xf0
orr x0, x1, x2, lsl #4
orr x0, x1, #0x5555555555555555
eor x0, x1, x2
eor w0, w1, #0x80000000
ands x0, x1, #0xfffffffffffffffe
bic x0, x1, x2
orn x0, x1, x2
eon x0, x1, x2
bics x0, x1, x2
tst x0, #0x8
tst x0, x1
mvn x0, x1
mov x0, x1
mov w0, w1
mov x0, sp
mov sp, x0
mov x0, #67
mov x0, #-1
mov x0, #0x670000
mov w0, #0xffffff9a
mov x0, #0xffff0000ffff0000
movz x0, #67, lsl #16
movn w0, #67
movk x0, #0xffff, lsl #48
lsl x0, x1, #3
lsl w0, w1, #31
lsr x0, x1, #40
asr w0, w1, #1
ror x0, x1, #17
lsl x0, x1, x2
lsr w0, w1, w2
asr x0, x1, x2
ror x0, x1, x2
ubfx x0, x1, #4, #8
sbfx w0, w1, #3, #5
ubfiz x0, x1, #8, #16
sbfiz x0, x1, #2, #30
bfi x0, x1, #4, #4
bfxil x0, x1, #8, #8
ubfm x0, x1, #1, #2
sbfm w0, w1, #3, #4
sxtb x0, w1
sxth w0, w1
sxtw x0, w1
uxtw x3, w5
uxtb w0, w1
uxth w0, w1
mul x0, x1, x2
mneg w0, w1, w2
madd x0, x1, x2, x3
msub w0, w1, w2, w3
smulh x0, x1, x2
umulh x0, x1, x2
smull x0, w1, w2
umull x0, w1, w2
smaddl x0, w1, w2, x3
umaddl x0, w1, w2, x3
udiv x0, x1, x2
sdiv w0, w1, w2
rbit x0, x1
rev16 w0, w1
rev32 x0, x1
rev x0, x1
rev w0, w1
clz x0, x1
cls w0, w1
cset w0, eq
cset x0, hi
csetm x0, lt
csel x0, x1, x2, ne
csinc w0, w1, w2, ge
csinv x0, x1, x2, cc
csneg x0, x1, x2, mi
cinc x0, x1, cs
cinv w0, w1, ls
cneg x0, x1, le
ccmp x0, x1, #4, ne
ccmp w0, #3, #0, eq
ccmn x0, #5, #2, gt
ldr x0, [x1]
ldr w0, [x1, #4]
ldr x0, [x1, #32760]
ldr x0, [x1, #-8]
ldr x0, [x1, #8]!
ldr x0, [x1], #16
ldr x0, [x1, x2]
ldr x0, [x1, x2, lsl #3]
ldr w0, [x1, w2, uxtw #2]
ldr x0, [x1, w2, sxtw]
str x0, [sp, #24]
str w0, [x1, #-4]!
strb w0, [x1, #3]
strh w0, [x1, #6]
ldrb w0, [x1]
ldrh w0, [x1, x2, lsl #1]
ldrsb x0, [x1, #1]
ldrsb w0, [x1, #1]
ldrsh x0, [x1, #2]
ldrsw x0, [x1, #4]
ldur x0, [x1, #3]
stur w0, [x1, #-3]
ldr d0, [x1, #8]
str s1, [x1, #4]
ldr q2, [x1, #16]
str q3, [sp, #-16]!
ldp x0, x1, [sp]
ldp x29, x30, [sp], #16
stp x29, x30, [sp, #-16]!
stp w0, w1, [x2, #8]
ldxr x0, [x1]
ldxrb w0, [x1]
ldaxr w0, [x1]
ldaxrh w0, [x1]
stxr w2, x0, [x1]
stlxr w2, w0, [x1]
stlxrb w2, w0, [x1]
ldar x0, [x1]
stlr w0, [x1]
stlrb w0, [x1]
b 1b
bl 1b
b.eq 1b
b.hi 2f
beq 1b
bne 2f
cbz x0, 1b
cbnz w0, 2f
tbz x0, #63, 1b
tbnz w0, #0, 2f
adr x0, 1b
br x16
blr x17
ret
ret x1
2:
3:
nop
yield
wfe
wfi
sev
sevl
isb
clrex
dsb sy
dsb ish
dmb ish
dmb oshld
hint #34
svc #0
hvc #1
smc #2
brk #0x3e8
udf #67
bti c
bti j
bti jc
bti
paciasp
autiasp
mrs x0, nzcv
msr nzcv, x1
mrs x0, tpidr_el0
msr tpidr_el0, x0
mrs x9, cntvct_el0
mrs x0, midr_el1
mrs x0, currentel
mrs x0, s3_3_c13_c0_3
msr s3_0_c4_c1_0, x2
mrs x0, fpcr
msr fpsr, x0
fmov d0, d1
fmov s0, s1
fmov d0, x1
fmov x0, d1
fmov s0, w1
fmov w0, s1
fadd d0, d1, d2
fsub s0, s1, s2
fmul d0, d1, d2
fdiv s0, s1, s2
fneg d0, d1
fabs s0, s1
fsqrt d0, d1
fcmp d0, d1
fcmpe s0, s1
fcmp d0, #0.0
fcvt d0, s1
fcvt s0, d1
fcvt h0, s1
fcvt h2, d3
fcvt s4, h5
fcvt d6, h7
fmov h1, w0
fmov w2, h1
fmov h0, h1
fmov h3, #2.0
fneg h0, h1
fadd h0, h1, h2
fcmp h3, h4
fccmp h0, h1, #0, eq
fcsel h1, h2, h3, ne
scvtf h0, x1
fcvtzs w0, h1
scvtf d0, x1
ucvtf s0, w1
fcvtzs x0, d1
fcvtzu w0, s1
.long 0x43
.long 2b - .
.quad 0x4300000067
.byte 1, 2, 3, 67
.short 0x4321
.inst 0xd503201f
adc x0, x1, x2
adcs w0, w1, w2
sbc x0, x1, x2
sbcs w0, w1, w2
ngc x0, x1
ngcs w0, w1
extr x0, x1, x2, #17
extr w0, w1, w2, #5
crc32b w0, w1, w2
crc32h w0, w1, w2
crc32w w0, w1, w2
crc32x w0, w1, x2
crc32cb w0, w1, w2
crc32cx w0, w1, x2
ldurb w0, [x1, #-1]
sturb w0, [x1, #3]
ldurh w0, [x1, #-2]
sturh w0, [x1, #1]
ldursb x0, [x1, #-1]
ldursh w0, [x1, #-2]
ldursw x0, [x1, #-4]
ldr b0, [x1, #3]
str h1, [x1, #2]
ldp d0, d1, [sp, #16]
stp q0, q1, [x0, #32]
ldp s2, s3, [x1], #8
stp d8, d9, [sp, #-32]!
ldpsw x0, x1, [x2, #8]
ldnp x0, x1, [x2, #16]
stnp w0, w1, [x2]
prfm #0, [x1, #8]
prfum #1, [x1, #-3]
ldaddal w8, w9, [x11]
ldadd x0, x1, [x2]
ldclra w0, w1, [x2]
ldeorl x0, x1, [x2]
ldsetalb w0, w1, [x2]
ldsmaxh w0, w1, [x2]
lduminal x0, x1, [sp]
swpal w0, w1, [x2]
swpb w0, w1, [x2]
cas w0, w1, [x2]
casal x0, x1, [x2]
casab w0, w1, [x2]
caslh w0, w1, [x2]
fmov d1, #10.00000000
fmov d0, #0.25000000
fmov s0, #-1.5
fmov d0, #31.0
fmov s3, #0.125
scvtf s1, s0
ucvtf d0, d0
fcvtzs d0, d1
fcvtzu s0, s1
fcsel d1, d2, d1, mi
fcsel s0, s1, s2, eq
fccmp d0, d1, #4, ne
fccmpe s0, s1, #0, ge
fcvtns x0, d1
fcvtau w0, s1
fcvtms x0, s1
fcvtpu w0, d1
frintn d0, d1
frintp s0, s1
frintm d0, d1
frintz s0, s1
frinta d0, d1
frintx s0, s1
frinti d0, d1
fmadd d0, d1, d2, d3
fmsub s0, s1, s2, s3
fnmadd d0, d1, d2, d3
fnmsub s0, s1, s2, s3
fnmul d0, d1, d2
fmax s0, s1, s2
fmin d0, d1, d2
fmaxnm d0, d1, d2
fminnm s0, s1, s2
msr daifset, #0xf
msr daifclr, #2
msr spsel, #1
msr pan, #1
msr uao, #0
sys #0, c7, c5, #0
sys #3, c7, c11, #1, x0
sysl x1, #0, c1, c0, #2
tlbi vmalle1
tlbi vmalle1is
tlbi vae1is, x0
tlbi vale1, x1
tlbi aside1is, x2
tlbi alle1
tlbi alle2is
tlbi vmalls12e1is
dc zva, x0
dc cvau, x1
dc civac, x2
dc ivac, x3
dc cisw, x4
ic ialluis
ic iallu
ic ivau, x0
at s1e1r, x0
at s12e1w, x1
.long 3b - 1b
.byte 3f - 3b
3:
.p2align 3
nop
fmov d31, 2.0e+0
fmov s0, 5.0e-1
fmov d1, -1.0e+1
fmov d2, #1.25e0
bic x3, x0, 15
bic w3, w0, #0xff
bics x0, x1, #0xf
orn x0, x1, #0xff00
eon w0, w1, #1
ldtr x0, [x1]
sttr xzr, [x0]
ldtrb w0, [x1, #1]
sttrh w0, [x1, #-2]
ldtrsw x0, [x1, #4]
ldtrsb w0, [x1]
msr ttbr1_el1, x1
mrs x0, sctlr_el1
msr vbar_el1, x2
mrs x3, id_aa64mmfr0_el1
msr tcr_el1, x4
mrs x5, esr_el1
msr elr_el1, x6
mrs x7, spsr_el1
msr oslar_el1, x8
mrs x9, far_el1
msr mair_el1, x10
msr cpacr_el1, x11
mrs x12, hcr_el2
msr cntkctl_el1, x13
mrs x14, icc_iar1_el1
msr apiakeylo_el1, x15
mrs x16, mpidr_el1
msr sp_el0, x17
msr mdscr_el1, x18
msr ttbr0_el1, x19
mrs x20, par_el1
msr contextidr_el1, x21
movz x0, :abs_g1_s:0x12345678
movk x0, :abs_g0_nc:0x12345678
movz x1, :abs_g2_s:-0x123456789a
movk x1, :abs_g1_nc:-0x123456789a
movk x1, :abs_g0_nc:-0x123456789a
movz x2, :abs_g3:0xfedcba9876543210
movk x2, :abs_g2_nc:0xfedcba9876543210
.long ((1b) - .)
.long (3b - .) + 4
.short ((3 << 5) | 2)
add v0.4s, v1.4s, v2.4s
add v3.16b, v4.16b, v5.16b
sub v0.2d, v1.2d, v2.2d
add d19, d19, d20
sub d0, d1, d2
eor v0.16b, v1.16b, v2.16b
and v0.8b, v1.8b, v2.8b
orr v3.16b, v4.16b, v5.16b
bic v0.16b, v1.16b, v2.16b
orn v0.16b, v1.16b, v2.16b
ext v1.16b, v1.16b, v1.16b, #12
ext v2.8b, v3.8b, v4.8b, #3
shl v1.4s, v2.4s, #12
shl v1.2d, v2.2d, #63
sri v1.4s, v2.4s, #20
ushr v1.8h, v2.8h, #3
sshr v1.16b, v2.16b, #7
sli v1.4s, v2.4s, #9
mov v0.16b, v1.16b
mvn v0.16b, v1.16b
rev32 v3.8h, v3.8h
rev64 v3.4s, v4.4s
rev16 v3.16b, v4.16b
uzp1 v0.4s, v0.4s, v0.4s
uzp2 v0.8h, v1.8h, v2.8h
zip1 v0.16b, v1.16b, v2.16b
zip2 v0.2d, v1.2d, v2.2d
trn1 v0.4s, v1.4s, v2.4s
trn2 v0.4s, v1.4s, v2.4s
movi v1.16b, #0
movi v2.2s, #1
movi v2.4s, #255
movi v2.8h, #67
movi v0.2d, #0000000000000000
movi v0.2d, #0xff00ff00ff00ff00
movi d0, #0000000000000000
mov v16.d[0], x8
mov v16.d[1], x9
mov v1.s[1], w8
mov v1.b[15], w3
mov x8, v4.d[1]
mov w8, v4.s[3]
mov v1.s[1], v2.s[3]
dup v0.4s, w1
dup v0.2d, x1
dup v0.16b, w2
ld1 { v17.4s, v18.4s }, [x1]
ld1 { v19.2s }, [x2]
st1 { v19.2s }, [x2]
st1 { v0.16b - v3.16b }, [x0]
ld1 { v0.16b, v1.16b, v2.16b }, [x1], #48
st1 { v30.2d, v31.2d, v0.2d, v1.2d }, [sp]
prfm pstl1strm, [x9]
prfm pldl1keep, [x2, #64]
prfum plil3strm, [x5, #-8]
prfm #7, [sp, #16]
ldxp x0, x1, [x2]
ldaxp w3, w4, [sp]
stxp w5, x6, x7, [x8]
stlxp w9, w10, w11, [x12]
msr s0_3_c1_c0_1, x3
mrs x4, s3_3_c13_c0_2
tlbi vaale1is, x10
tlbi rvale1is, x3
tlbi vaae1, x4
tlbi vale3is, x5
stadd w10, [x9]
stclrl x3, [sp]
stsetb w4, [x5]
stumaxlh w6, [x7]
aese v0.16b, v1.16b
aesd v2.16b, v3.16b
aesmc v4.16b, v5.16b
aesimc v6.16b, v7.16b
sha1c q12, s13, v4.4s
sha1p q0, s1, v2.4s
sha1m q3, s4, v5.4s
sha1h s13, s12
sha1su0 v10.4s, v11.4s, v8.4s
sha1su1 v10.4s, v9.4s
sha256h q24, q25, v22.4s
sha256h2 q25, q26, v22.4s
sha256su0 v16.4s, v17.4s
sha256su1 v16.4s, v18.4s, v19.4s
sha512h q0, q6, v7.2d
sha512h2 q0, q4, v1.2d
sha512su0 v12.2d, v13.2d
sha512su1 v12.2d, v19.2d, v5.2d
eor3 v25.16b, v0.16b, v5.16b, v10.16b
bcax v0.16b, v1.16b, v2.16b, v3.16b
rax1 v25.2d, v26.2d, v27.2d
xar v1.2d, v6.2d, v25.2d, #20
sm3ss1 v5.4s, v8.4s, v11.4s, v9.4s
sm3tt1a v8.4s, v5.4s, v10.s[0]
sm3tt1b v8.4s, v5.4s, v10.s[1]
sm3tt2a v9.4s, v5.4s, v0.s[2]
sm3tt2b v9.4s, v5.4s, v0.s[3]
sm3partw1 v0.4s, v1.4s, v4.4s
sm3partw2 v0.4s, v7.4s, v6.4s
sm4e v1.4s, v2.4s
sm4ekey v3.4s, v4.4s, v5.4s
pmull v0.1q, v3.1d, v10.1d
pmull2 v1.1q, v0.2d, v10.2d
pmull v0.8h, v3.8b, v10.8b
pmull2 v1.8h, v0.16b, v10.16b
pmul v10.16b, v11.16b, v12.16b
bsl v12.16b, v13.16b, v15.16b
bit v1.8b, v2.8b, v3.8b
bif v2.16b, v7.16b, v22.16b
cmeq v6.16b, v7.16b, v8.16b
cmeq v1.4s, v2.4s, #0
cmtst v0.2d, v7.2d, v8.2d
cmhi v1.8h, v2.8h, v3.8h
cmhs v4.4s, v5.4s, v6.4s
cmgt v7.16b, v8.16b, v9.16b
cmge v10.2d, v11.2d, v12.2d
tbl v0.16b, {v16.16b-v19.16b}, v1.16b
tbl v2.8b, {v3.16b}, v4.8b
tbx v0.16b, {v20.16b, v21.16b}, v8.16b
ld1 {v0.16b}, [x1], x4
st1 {v21.16b, v22.16b}, [x1], x14
ld1r {v31.2d}, [x9], #8
ld1r {v1.4s}, [x2]
ld1r {v3.8b}, [sp], x7
mov d19, v0.d[1]
mov s3, v4.s[2]
ins v5.d[0], x8
umov w0, v0.h[3]
smov w1, v2.b[9]
smov x3, v4.s[1]
sminv b0, v6.16b
uminv h1, v2.8h
smaxv s3, v4.4s
umaxv b5, v6.8b
addv s7, v8.4s
sb
ldr x3, 1f
ldr q4, 1f
ldrsw x5, 1f
1:
casp x0, x1, x2, x3, [x4]
caspa w6, w7, w8, w9, [sp]
caspl x10, x11, x12, x13, [x14]
caspal w20, w21, w22, w23, [x24]
tlbi ripas2e1is, x10
tlbi rvae1os, x1
tlbi alle1os
at s1e2w, x3
irg x1, x2
irg sp, x3, x4
gmi x1, sp, x3
subp x1, x2, sp
subps x4, sp, x6
cmpp x7, sp
addg x1, sp, #1008, #15
subg sp, x2, #32, #1
stg x1, [x2]
stg sp, [x3, #-4096]
stzg x1, [sp], #16
st2g x4, [x5, #4080]!
stz2g sp, [x2, #-32]
ldg x3, [sp, #48]
stgp x1, x2, [x3, #16]
stgp x4, xzr, [sp, #-1024]!
stgp x6, x7, [x8], #1008
stgm xzr, [x0]
stzgm x1, [x2]
ldgm x3, [sp]
dc gva, x2
dc gzva, x3
mul v20.16b, v18.16b, v19.16b
mul v18.8h, v17.8h, v0.8h
mul v20.4s, v19.4s, v21.4s
mul v3.2s, v4.2s, v5.2s
sshl v20.16b, v18.16b, v16.16b
sshl v1.2d, v2.2d, v3.2d
ushl v22.4s, v21.4s, v16.4s
ushl v20.8b, v18.8b, v16.8b
addp v16.2s, v17.2s, v17.2s
addp v0.16b, v1.16b, v2.16b
addp d16, v17.2d
fadd v18.2d, v17.2d, v19.2d
fadd v18.2s, v17.2s, v17.2s
fadd v17.4s, v18.4s, v2.4s
fsub v20.4s, v18.4s, v19.4s
fsub v20.2d, v18.2d, v19.2d
fmul v17.2d, v18.2d, v0.2d
fmul v18.4s, v17.4s, v1.4s
fdiv v19.2d, v17.2d, v18.2d
fdiv v19.2s, v17.2s, v18.2s
fmla v19.4s, v17.4s, v18.4s
fmla v1.2d, v2.2d, v3.2d
fcmeq v19.2d, v17.2d, v18.2d
fcmeq v18.4s, v17.4s, v17.4s
fcmge v19.4s, v18.4s, v17.4s
fcmge v19.2s, v18.2s, v17.2s
fcmgt v18.2d, v0.2d, v17.2d
fcmgt v18.4s, v17.4s, v1.4s
neg v16.16b, v19.16b
neg v16.2d, v18.2d
neg v16.4s, v19.4s
neg v16.8b, v19.8b
neg v7.4h, v9.4h
fneg v18.2d, v17.2d
fneg v22.4s, v21.4s
fabs v1.2s, v2.2s
fsqrt v3.2d, v4.2d
scvtf v18.2d, v17.2d
scvtf v18.4s, v17.4s
ucvtf v18.2d, v17.2d
ucvtf v18.2s, v17.2s
fcvtzs v18.2d, v17.2d
fcvtzs v17.4s, v18.4s
fcvtzu v18.2d, v17.2d
fcvtzu v18.4s, v17.4s
xtn v21.4h, v17.4s
xtn v18.8b, v20.8h
xtn v2.2s, v3.2d
sshll v19.2d, v18.2s, #0
sshll v19.4s, v18.4h, #3
sshll v18.8h, v17.8b, #0
ushll v20.4s, v18.4h, #0
ushll v19.8h, v18.8b, #7
ushll v1.2d, v2.2s, #31
sxtl v5.8h, v6.8b
uxtl v7.2d, v8.2s
dup v0.2d, v8.d[0]
dup v20.4s, v19.s[3]
dup v1.16b, v2.b[15]
dup v3.4h, v4.h[2]
lslv x9, x9, x13
lsrv w17, w10, w12
asrv x16, x11, x12
rorv w1, w2, w3
