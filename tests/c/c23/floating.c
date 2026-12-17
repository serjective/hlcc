#include <float.h>
#include <limits.h>

static_assert(0x1.0000000000000000p-1022 == DBL_MIN);
static_assert(0x1.0000000000000p-1074 == DBL_TRUE_MIN);
static_assert(0x1.00000000000008p0 == 1.0);
static_assert(0x1.000000000000080001p0 == 1.0 + DBL_EPSILON);
static_assert(0x1.000001p0f == 1.0f);
static_assert(0x1.00000100000000001p0f == 1.0f + FLT_EPSILON);
static_assert(0x1.fffffep127f == FLT_MAX);
static_assert(0x0p+30000 == 0.0);
static_assert(0x1.0000000000000001p-150f == FLT_TRUE_MIN);

constexpr long long minimum = (long long)-0x1p63;
constexpr unsigned long long high = (unsigned long long)0x1p63;
constexpr unsigned long long last = (unsigned long long)0x1.fffffffffffffp63;
static_assert(minimum == LLONG_MIN && high == 1ULL << 63);
static_assert(last == ULLONG_MAX - 2047);
static_assert((unsigned)-0.75 == 0 && (signed char)-128.75 == -128);

// One integer unit above a binary32 midpoint. A conversion through
// binary64 loses that unit, causing the final rounding to go the other way.
constexpr unsigned long long up = (1ULL << 63) + (1ULL << 39) + 1;
constexpr long long down = -((1LL << 62) + (1LL << 38) + 1);
constexpr float positive = (float)up;
constexpr float negative = (float)down;
static_assert(positive == 0x1.000002p63f && negative == -0x1.000002p62f);

constexpr double zero = -0.0;
constexpr float zeros[] = { -0.0f, -(-0.0f) };

int main(void) {
    volatile unsigned long long u = up;
    volatile long long s = down;
    if (positive != (float)u || negative != (float)s) return 1;
    if (!__builtin_signbit(zero) || !__builtin_signbit(zeros[0])) return 2;
    return __builtin_signbit(zeros[1]) != 0;
}
