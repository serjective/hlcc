#define x 23
#define n 19
#define high 8
#define low 4
#include <stdbit.h>
#undef low
#undef high
#undef n
#undef x
#include <stdckdint.h>
#include <limits.h>
#include <stdint.h>
#include <float.h>
static_assert(BOOL_WIDTH == 1 && BITINT_MAXWIDTH == 128);
static_assert(INT8_WIDTH == 8 && UINT32_WIDTH == 32 && UINT_LEAST64_WIDTH == 64);
static_assert(SIZE_WIDTH == CHAR_BIT * sizeof(size_t));
static_assert(INT_FAST16_WIDTH == CHAR_BIT * sizeof(int_fast16_t));
static_assert(UINT_FAST32_WIDTH == CHAR_BIT * sizeof(uint_fast32_t));
static_assert(FLT_NORM_MAX == FLT_MAX && DBL_NORM_MAX == DBL_MAX);
constexpr double infinity = INFINITY;
constexpr double nan_value = NAN;
static_assert(infinity > DBL_MAX && nan_value != nan_value);

static_assert(_Generic(FLT_SNAN, float: 1, default: 0));
static_assert(_Generic(DBL_SNAN, double: 1, default: 0));
static_assert(_Generic(LDBL_SNAN, long double: 1, default: 0));

constexpr float single = FLT_SNAN;
constexpr float copied = single;
constexpr double pair[] = { +DBL_SNAN, -DBL_SNAN };
constexpr long double extended = -LDBL_SNAN;

// Read the representations without a floating operation that might
// quiet a signaling NaN. All supported targets are little-endian.
static unsigned bits32(float f) {
    unsigned u;
    __builtin_memcpy(&u, &f, sizeof u);
    return u;
}
static unsigned long long bits64(double f) {
    unsigned long long u;
    __builtin_memcpy(&u, &f, sizeof u);
    return u;
}
static int nan_bits(void) {
    if (bits32(single) != 0x7fa00000u || bits32(copied) != bits32(single)) return 10;
    if (bits32(-FLT_SNAN) != 0xffa00000u) return 11;
    if (bits64(pair[0]) != 0x7ff4000000000000ULL || bits64(pair[1]) != 0xfff4000000000000ULL) return 12;
    unsigned long long words[2] = {};
    __builtin_memcpy(words, &extended, sizeof extended);
#if LDBL_MANT_DIG == 53
    if (words[0] != 0xfff4000000000000ULL) return 13;
#else
    if (words[0] != 0 || words[1] != 0xffff400000000000ULL) return 13;
#endif
    if (bits32(__builtin_nansf("67")) != 0x7f800043u) return 14;
    if (bits64(__builtin_nan("0x43")) != 0x7ff8000000000043ULL) return 15;
    if (bits32(__builtin_nanf("0x7fc00000")) != 0x7fc00000u) return 16;
    if (bits32(__builtin_nanf("0xffc00043")) != 0x7fc00043u) return 17;
    if (bits64(__builtin_nan("0xfff8000000000043")) != 0x7ff8000000000043ULL) return 18;
    return 0;
}

static_assert(__STDC_ENDIAN_NATIVE__ == __STDC_ENDIAN_LITTLE__);
static_assert(_Generic(stdc_has_single_bit(1u), bool:1, default:0));
static_assert(_Generic(stdc_bit_ceil((unsigned _BitInt(16))23), unsigned _BitInt(16):1, default:0));

typedef unsigned __int128 U;
typedef unsigned _BitInt(128) B;
static_assert(_Generic(stdc_bit_floor((B)0), B: 1, default: 0));
static_assert(_Generic(stdc_bit_ceil((B)0), B: 1, default: 0));
static_assert(_Generic(stdc_bit_floor((U)0), U: 1, default: 0));
static_assert(_Generic(stdc_bit_ceil((U)0), U: 1, default: 0));
static_assert(_Generic(stdc_has_single_bit((U)0), bool: 1, default: 0));

static int wide_bits(void) {
    U zero = 0, max = ~zero, top = (U)1 << 127, base = (U)1 << 64;
    if (stdc_leading_zeros(zero) != 128 || stdc_trailing_zeros(zero) != 128) return 20;
    if (stdc_leading_ones(max) != 128 || stdc_trailing_ones(max) != 128) return 21;
    if (stdc_first_leading_zero(max) || stdc_first_trailing_one(zero)) return 22;
    if (stdc_first_leading_one(base - 1) != 65 || stdc_first_trailing_zero(base - 1) != 65) return 23;
    if (stdc_count_ones(top + 67) != 4 || stdc_count_zeros(top + 67) != 124) return 24;
    if (!stdc_has_single_bit(top) || stdc_has_single_bit(top + 1)) return 25;
    if (stdc_bit_width(top) != 128 || stdc_bit_width(zero) != 0) return 26;
    if (stdc_bit_floor(max) != top || stdc_bit_floor(base - 1) != base >> 1) return 27;
    if (stdc_bit_ceil(top) != top || stdc_bit_ceil(top + 1) || stdc_bit_ceil(base + 1) != 2 * base) return 28;
    if (stdc_bit_ceil_ull(ULLONG_MAX) || stdc_bit_ceil(ULONG_MAX) || stdc_bit_ceil(UINT_MAX)) return 29;
    if (stdc_bit_ceil((unsigned _BitInt(64))ULLONG_MAX)) return 30;
    if (stdc_bit_floor(base++) != (U)1 << 64 || base != ((U)1 << 64) + 1) return 31;
    B bits = ((B)1 << 100) + 67;
    if (stdc_bit_width(bits) != 101 || stdc_leading_zeros(bits) != 27 || stdc_count_ones(bits) != 4) return 32;
    if (stdc_bit_ceil(bits) != (B)1 << 101 || stdc_bit_floor(bits++) != (B)1 << 100) return 33;
    if (bits != ((B)1 << 100) + 68 || stdc_trailing_zeros((B)top) != 127) return 34;
    return 0;
}

int main(void) {
    unsigned char a = 67;
    int b;
    unsigned long long big = 1ULL<<63;
    if (stdc_count_ones(a++) != 3 || a != 68 || stdc_count_zeros(a) != 6) return 1;
    if (stdc_leading_ones_uc(255) != 8 || stdc_trailing_zeros(0u) != 32 || stdc_leading_zeros(1UL) != 63) return 2;
    if (!stdc_has_single_bit(big) || stdc_bit_floor(67U) != 64 || stdc_bit_ceil(67U)!=128 || stdc_bit_width(big) != 64) return 3;
    if (stdc_first_leading_zero_uc(255) || stdc_first_trailing_one_us(256) != 9 || stdc_trailing_ones(7ULL) != 3) return 4;
    if (stdc_first_leading_one(a) != 2 || stdc_first_trailing_zero(7U) != 4 || stdc_bit_ceil(0U)!=1 || stdc_bit_floor(0U)) return 5;
    if (!ckd_add(&a, 255, 68) || a != 67) return 6;
    if (!ckd_mul(&b, INT_MAX, 2) || b != -2) return 7;
    if (ckd_sub(&b, 100u, 33) || b!=67) return 8;
    if (!ckd_mul(&big, big, 2ULL) || big) return 9;
    int result = nan_bits();
    return result ? result : wide_bits();
}
