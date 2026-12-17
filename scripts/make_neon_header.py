#!/usr/bin/env python3
"""Writes lib/cantonments/c/src/headers_neon.yugo: hlcc's <arm_neon.h>.

The header is regular enough to be generated: one block of functions per
vector type. Run from any working directory.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "lib/cantonments/c/src/headers_neon.yugo"

LANES = [("s8", "__INT8_TYPE__", 8, True), ("u8", "__UINT8_TYPE__", 8, False),
         ("s16", "__INT16_TYPE__", 16, True), ("u16", "__UINT16_TYPE__", 16, False),
         ("s32", "__INT32_TYPE__", 32, True), ("u32", "__UINT32_TYPE__", 32, False),
         ("s64", "__INT64_TYPE__", 64, True), ("u64", "__UINT64_TYPE__", 64, False)]


def vector_name(suffix, bits, total):
    kind = "int" if suffix[0] == "s" else "uint"
    return f"{kind}{bits}x{total // bits}_t"


lines = []
emit = lines.append
emit("#ifndef __HLCC_ARM_NEON_H")
emit("#define __HLCC_ARM_NEON_H")
emit("/* hlcc's <arm_neon.h>: the integer and floating-point vector types of 64")
emit("   and 128 bits and the intrinsics below. Vectors of one 64-bit lane,")
emit("   saturating, widening, narrowing, pairwise and across-vector operations,")
emit("   the")
emit("   floating-point maximum and minimum are not here; a missing intrinsic is")
emit("   an undeclared function. */")
emit("#include <stdint.h>")
emit("#define __hlcc_neon static __inline__ __attribute__((__always_inline__, __unused__))")
for suffix, scalar, bits, signed in LANES:
    kind = "int" if signed else "uint"
    emit(f"typedef {scalar} __hlcc_{suffix};")
emit("typedef __UINT8_TYPE__ poly8_t;")
types = []  # (vector type, element typedef, suffix, q, bytes, mask type, bits, signed)
for total, q in ((64, ""), (128, "q")):
    for suffix, scalar, bits, signed in LANES:
        if total // bits < 2:
            continue
        name = vector_name(suffix, bits, total)
        emit(f"typedef __hlcc_{suffix} {name} __attribute__((__vector_size__({total // 8})));")
        types.append((name, f"__hlcc_{suffix}", suffix, q, total // 8, vector_name("u" + suffix[1:], bits, total), bits, signed))
emit("typedef uint8x8_t poly8x8_t;")
emit("typedef uint8x16_t poly8x16_t;")
for name, _, _, _, _, _, _, _ in types:
    base = name[:-2]
    for count in (2, 3, 4):
        emit(f"typedef struct {base}x{count}_t {{ {name} val[{count}]; }} {base}x{count}_t;")

for name, element, suffix, q, size, mask, bits, signed in types:
    v, e, s, m = name, element, suffix, mask
    emit(f"__hlcc_neon {v} vld1{q}_{s}(const {e} *__p) {{ {v} __v; __builtin_memcpy(&__v, __p, {size}); return __v; }}")
    emit(f"__hlcc_neon void vst1{q}_{s}({e} *__p, {v} __v) {{ __builtin_memcpy(__p, &__v, {size}); }}")
    emit(f"__hlcc_neon {v} vdup{q}_n_{s}({e} __x) {{ {v} __v = {{ 0 }}; return __v + __x; }}")
    emit(f"__hlcc_neon {v} vmov{q}_n_{s}({e} __x) {{ {v} __v = {{ 0 }}; return __v + __x; }}")
    emit(f"__hlcc_neon {e} vget{q}_lane_{s}({v} __v, int __i) {{ return __v[__i]; }}")
    emit(f"__hlcc_neon {v} vset{q}_lane_{s}({e} __x, {v} __v, int __i) {{ __v[__i] = __x; return __v; }}")
    for op, text in (("veor", "__a ^ __b"), ("vand", "__a & __b"), ("vorr", "__a | __b"), ("vbic", "__a & ~__b"),
                     ("vorn", "__a | ~__b"), ("vadd", "__a + __b"), ("vsub", "__a - __b")):
        emit(f"__hlcc_neon {v} {op}{q}_{s}({v} __a, {v} __b) {{ return {text}; }}")
    if bits < 64:
        emit(f"__hlcc_neon {v} vmul{q}_{s}({v} __a, {v} __b) {{ return __a * __b; }}")
        emit(f"__hlcc_neon {v} vmvn{q}_{s}({v} __a) {{ return ~__a; }}")
    if signed:
        emit(f"__hlcc_neon {v} vneg{q}_{s}({v} __a) {{ return -__a; }}")
    emit(f"__hlcc_neon {v} vshl{q}_n_{s}({v} __a, int __n) {{ return __a << __n; }}")
    emit(f"__hlcc_neon {v} vshr{q}_n_{s}({v} __a, int __n) {{ return __a >> __n; }}")
    for op, text in (("vceq", "__a == __b"), ("vcgt", "__a > __b"), ("vcge", "__a >= __b"), ("vclt", "__a < __b"),
                     ("vcle", "__a <= __b"), ("vtst", "(__a & __b) != 0")):
        emit(f"__hlcc_neon {m} {op}{q}_{s}({v} __a, {v} __b) {{ return ({m})({text}); }}")
    emit(f"__hlcc_neon {m} vceqz{q}_{s}({v} __a) {{ return ({m})(__a == 0); }}")
    emit(f"__hlcc_neon {v} vbsl{q}_{s}({m} __m, {v} __a, {v} __b) {{ return ({v})((__m & ({m})__a) | (~__m & ({m})__b)); }}")
    if bits < 64:
        emit(f"__hlcc_neon {v} vmax{q}_{s}({v} __a, {v} __b) {{ {m} __m = ({m})(__a > __b); return ({v})((__m & ({m})__a) | (~__m & ({m})__b)); }}")
        emit(f"__hlcc_neon {v} vmin{q}_{s}({v} __a, {v} __b) {{ {m} __m = ({m})(__a < __b); return ({v})((__m & ({m})__a) | (~__m & ({m})__b)); }}")

FLOATS = [("f32", "float32_t", 32), ("f64", "float64_t", 64)]
emit("typedef float float32_t;")
emit("typedef double float64_t;")
float_types = []  # (vector type, element type, suffix, q, bytes, mask type, integer vector of the same shape)
for total, q in ((64, ""), (128, "q")):
    for suffix, element, bits in FLOATS:
        if total // bits < 2:
            continue
        name = f"float{bits}x{total // bits}_t"
        emit(f"typedef {element} {name} __attribute__((__vector_size__({total // 8})));")
        float_types.append((name, element, suffix, q, total // 8, f"uint{bits}x{total // bits}_t", f"int{bits}x{total // bits}_t"))
for name, _, _, _, _, _, _ in float_types:
    base = name[:-2]
    for count in (2, 3, 4):
        emit(f"typedef struct {base}x{count}_t {{ {name} val[{count}]; }} {base}x{count}_t;")
for v, e, s, q, size, m, i in float_types:
    emit(f"__hlcc_neon {v} vld1{q}_{s}(const {e} *__p) {{ {v} __v; __builtin_memcpy(&__v, __p, {size}); return __v; }}")
    emit(f"__hlcc_neon void vst1{q}_{s}({e} *__p, {v} __v) {{ __builtin_memcpy(__p, &__v, {size}); }}")
    emit(f"__hlcc_neon {v} vdup{q}_n_{s}({e} __x) {{ {v} __v = {{ 0 }}; return __v + __x; }}")
    emit(f"__hlcc_neon {v} vmov{q}_n_{s}({e} __x) {{ {v} __v = {{ 0 }}; return __v + __x; }}")
    emit(f"__hlcc_neon {e} vget{q}_lane_{s}({v} __v, int __i) {{ return __v[__i]; }}")
    emit(f"__hlcc_neon {v} vset{q}_lane_{s}({e} __x, {v} __v, int __i) {{ __v[__i] = __x; return __v; }}")
    for op, text in (("vadd", "__a + __b"), ("vsub", "__a - __b"), ("vmul", "__a * __b"), ("vdiv", "__a / __b")):
        emit(f"__hlcc_neon {v} {op}{q}_{s}({v} __a, {v} __b) {{ return {text}; }}")
    emit(f"__hlcc_neon {v} vmul{q}_n_{s}({v} __a, {e} __x) {{ return __a * __x; }}")
    emit(f"__hlcc_neon {v} vneg{q}_{s}({v} __a) {{ return -__a; }}")
    emit(f"__hlcc_neon {v} vabs{q}_{s}({v} __a) {{ {m} __k = {{ 0 }}; __k = ~__k >> 1; return ({v})(({m})__a & __k); }}")
    emit(f"__hlcc_neon {v} vfma{q}_{s}({v} __a, {v} __b, {v} __c) {{ return __builtin_hlcc_fused(__b, __c, __a); }}")
    emit(f"__hlcc_neon {v} vfms{q}_{s}({v} __a, {v} __b, {v} __c) {{ return __builtin_hlcc_fused(-__b, __c, __a); }}")
    emit(f"__hlcc_neon {v} vfma{q}_n_{s}({v} __a, {v} __b, {e} __x) {{ {v} __c = {{ 0 }}; return __builtin_hlcc_fused(__b, __c + __x, __a); }}")
    emit(f"__hlcc_neon {v} vfms{q}_n_{s}({v} __a, {v} __b, {e} __x) {{ {v} __c = {{ 0 }}; return __builtin_hlcc_fused(-__b, __c + __x, __a); }}")
    # Multiply and add as two operations, each rounded, as these two intrinsics are defined.
    emit(f"__hlcc_neon {v} vmla{q}_{s}({v} __a, {v} __b, {v} __c) {{ return __a + __b * __c; }}")
    emit(f"__hlcc_neon {v} vmls{q}_{s}({v} __a, {v} __b, {v} __c) {{ return __a - __b * __c; }}")
    for op, text in (("vceq", "__a == __b"), ("vcgt", "__a > __b"), ("vcge", "__a >= __b"), ("vclt", "__a < __b"), ("vcle", "__a <= __b")):
        emit(f"__hlcc_neon {m} {op}{q}_{s}({v} __a, {v} __b) {{ return ({m})({text}); }}")
    emit(f"__hlcc_neon {v} vbsl{q}_{s}({m} __m, {v} __a, {v} __b) {{ return ({v})((__m & ({m})__a) | (~__m & ({m})__b)); }}")
for target, sources in (("float32x2_t", ("int32x2_t", "uint32x2_t")), ("float32x4_t", ("int32x4_t", "uint32x4_t")), ("float64x2_t", ("int64x2_t", "uint64x2_t"))):
    q = "q" if target != "float32x2_t" else ""
    to = "f32" if "32" in target else "f64"
    for source in sources:
        from_suffix = ("s" if source.startswith("int") else "u") + ("32" if "32" in source else "64")
        emit(f"__hlcc_neon {target} vcvt{q}_{to}_{from_suffix}({source} __a) {{ return __builtin_hlcc_lanes_to_float(__a); }}")
for source, targets in (("float32x2_t", ("int32x2_t", "uint32x2_t")), ("float32x4_t", ("int32x4_t", "uint32x4_t")), ("float64x2_t", ("int64x2_t", "uint64x2_t"))):
    q = "q" if source != "float32x2_t" else ""
    of = "f32" if "32" in source else "f64"
    for target in targets:
        to_suffix = ("s" if target.startswith("int") else "u") + ("32" if "32" in target else "64")
        builtin = "__builtin_hlcc_lanes_to_integer" if target.startswith("int") else "__builtin_hlcc_lanes_to_unsigned"
        emit(f"__hlcc_neon {target} vcvt{q}_{to_suffix}_{of}({source} __a) {{ return {builtin}(__a); }}")
emit("__hlcc_neon float32x2_t vget_low_f32(float32x4_t __v) { float32x2_t __h; __builtin_memcpy(&__h, &__v, 8); return __h; }")
emit("__hlcc_neon float32x2_t vget_high_f32(float32x4_t __v) { float32x2_t __h; __builtin_memcpy(&__h, (const char *)&__v + 8, 8); return __h; }")
emit("__hlcc_neon float32x4_t vcombine_f32(float32x2_t __l, float32x2_t __h) { float32x4_t __v; __builtin_memcpy(&__v, &__l, 8); __builtin_memcpy((char *)&__v + 8, &__h, 8); return __v; }")

for suffix, scalar, bits, signed in LANES:
    if bits == 64:
        continue
    half, whole = vector_name(suffix, bits, 64), vector_name(suffix, bits, 128)
    emit(f"__hlcc_neon {half} vget_low_{suffix}({whole} __v) {{ {half} __h; __builtin_memcpy(&__h, &__v, 8); return __h; }}")
    emit(f"__hlcc_neon {half} vget_high_{suffix}({whole} __v) {{ {half} __h; __builtin_memcpy(&__h, (const char *)&__v + 8, 8); return __h; }}")
    emit(f"__hlcc_neon {whole} vcombine_{suffix}({half} __l, {half} __h) {{ {whole} __v; __builtin_memcpy(&__v, &__l, 8); __builtin_memcpy((char *)&__v + 8, &__h, 8); return __v; }}")

for total, q in ((64, ""), (128, "q")):
    group = [(s, vector_name(s, b, total)) for s, _, b, _ in LANES if total // b >= 2] + [("p8", f"poly8x{total // 8}_t")]
    group += [(s, f"float{b}x{total // b}_t") for s, _, b in FLOATS if total // b >= 2]
    for to_suffix, to_name in group:
        for from_suffix, _ in group:
            if to_suffix != from_suffix:
                emit(f"#define vreinterpret{q}_{to_suffix}_{from_suffix}(__v) (({to_name})(__v))")

emit("/* Table lookups and polynomial multiplication, on bytes. */")
emit("__hlcc_neon uint8x16_t vqtbl1q_u8(uint8x16_t __t, uint8x16_t __i) { return __builtin_hlcc_table_lookup(__t, __i); }")
emit("__hlcc_neon int8x16_t vqtbl1q_s8(int8x16_t __t, uint8x16_t __i) { return (int8x16_t)__builtin_hlcc_table_lookup((uint8x16_t)__t, __i); }")
emit("__hlcc_neon uint8x8_t vqtbl1_u8(uint8x16_t __t, uint8x8_t __i) { return __builtin_hlcc_table_lookup(__t, __i); }")
emit("__hlcc_neon uint8x8_t vtbl1_u8(uint8x8_t __t, uint8x8_t __i) { uint8x8_t __z = { 0 }; return __builtin_hlcc_table_lookup(vcombine_u8(__t, __z), __i); }")
emit("#define vtbl2_u8(__t, __i) __extension__ ({ uint8x8x2_t __hlcc_t = (__t); __builtin_hlcc_table_lookup(vcombine_u8(__hlcc_t.val[0], __hlcc_t.val[1]), (__i)); })")
emit("__hlcc_neon poly8x16_t vmulq_p8(poly8x16_t __a, poly8x16_t __b) { return __builtin_hlcc_polynomial_multiply(__a, __b); }")
emit("__hlcc_neon poly8x8_t vmul_p8(poly8x8_t __a, poly8x8_t __b) { return __builtin_hlcc_polynomial_multiply(__a, __b); }")
emit("#undef __hlcc_neon")
emit("#endif")

text = "\n".join(lines) + "\n"
assert '"""#' not in text
with open(OUT, "w") as out:
    out.write("// Generated by scripts/make_neon_header.py; edit that, not this.\n")
    out.write("// hlcc's <arm_neon.h>, built on GNU C vectors and two builtins.\n")
    out.write("func neon_header() -> StaticString {\n    return #\"\"\"\n")
    out.write(text)
    out.write("\"\"\"#\n}\n")
print(f"{len(lines)} lines, {sum(1 for line in lines if line.startswith('__hlcc_neon'))} functions")
