#include <limits.h>

typedef unsigned _BitInt(65) U65;
typedef _BitInt(65) I65;
typedef unsigned _BitInt(100) U100;
typedef _BitInt(100) I100;
typedef unsigned _BitInt(128) U128;
typedef _BitInt(128) I128;
typedef unsigned long long Word;

static_assert(BITINT_MAXWIDTH >= 128);
static_assert(sizeof(U65) == 16 && alignof(I65) == 16);
static_assert(sizeof(I100) == 16 && alignof(U128) == 16);
static_assert(_Generic(0xffffffffffffffffwb, I65: 1));
static_assert(_Generic(18'446'744'073'709'551'616uwb, U65: 1));
static_assert(_Generic(0x7fffffffffffffffffffffffffffffffWB, I128: 1));
static_assert(_Generic(340282366920938463463374607431768211455WBU, U128: 1));
static_assert(_Generic((I65)1 + 1ULL, I65: 1));
static_assert(_Generic((I100)1 + (U65)0, I100: 1));
static_assert(_Generic((U128)1 + (__int128)0, unsigned __int128: 1));

constexpr U65 top = 18446744073709551616uwb;
constexpr U65 max = 36893488147419103231uwb;
constexpr I65 min = -0xffffffffffffffffwb - 1;
constexpr U100 high = (U100)1 << 99;
constexpr I100 neg = -(I100)(high - 1);
constexpr U128 largest = 0xffffffffffffffffffffffffffffffffuwb;
static_assert(max + 1 == 0 && max * max == 1 && ~top == top - 1);
static_assert(min < 0 && (min >> 64) == -1 && (U65)min == top);
static_assert((I65)top == min && (I65)largest == -1);
static_assert((U100)min == (U100)0 - top && (U65)(high + 67) == 67);
static_assert(neg / 5 == -((I100)(high - 1) / 5) && neg % 5 == -2);
static_assert((U65)0x1p64 == top && (I65)-0x1p64 == min);
static_assert((double)high == 0x1p99 && (bool)high && high + high == 0);
static_assert((high >> 64) == 1ULL << 35 && largest / max == 0x8000000000000000ULL);

struct Fields { U100 first:25; I100 middle:70; U100 last:33; };
struct __attribute__((packed)) Packed { unsigned char tag:7; U128 x:128; unsigned char end:1; };
constexpr struct Fields folded = { 67, -((I100)1 << 68), 0x1ffffffffULL };
static_assert(folded.middle >> 68 == -1 && folded.last == 0x1ffffffffULL);
static volatile struct Fields fields = { 67, -((I100)1 << 68), 0x1ffffffffULL };
static volatile struct Packed packed = { 67, ((U128)1 << 127) | top | 67, 1 };
static volatile U65 values[] = { top, max, max + 1 };
static volatile I100 negative = neg;

int main(void) {
    U65 n = values[1];
    if (n++ != max || n != 0 || --n != max || ~n != 0) return 1;
    if ((n *= n) != 1 || (n <<= 64) != top || (n += top) != 0) return 2;
    if ((I65)values[0] != min || (I65)values[1] != -1 || values[2] != 0) return 3;
    if ((negative >> 99) != -1 || negative / 5 != neg / 5 || negative % 5 != -2) return 4;
    if (fields.middle != folded.middle || fields.first != 67 || fields.last != folded.last) return 5;
    fields.middle = ((I100)1 << 68) + 23;
    fields.last++;
    if (fields.middle != ((I100)1 << 68) + 23 || fields.first != 67 || fields.last != 0) return 6;
    if ((packed.x >> 64) != ((U128)1 << 63) + 1 || (Word)packed.x != 67) return 7;
    packed.x ^= largest;
    if (packed.tag != 67 || packed.end != 1 || (Word)packed.x != ~67ULL) return 8;
    switch ((I65)values[0]) {
        case min: break;
        case 0: return 9;
        default: return 10;
    }
    U65 result;
    I100 signed_result;
    I100 least = negative - 1;
    if (!__builtin_add_overflow(values[1], 1, &result) || result != 0) return 11;
    if (!__builtin_sub_overflow(least, 1, &signed_result) || signed_result != ~least) return 12;
    if (!__builtin_mul_overflow(least, -1, &signed_result) || signed_result != least) return 13;
    if (__builtin_add_overflow(values[1], -1, &signed_result) || signed_result != (I100)(max - 1)) return 14;
    return 0;
}
