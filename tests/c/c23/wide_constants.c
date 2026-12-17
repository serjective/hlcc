typedef unsigned __int128 U;
typedef __int128 I;
typedef unsigned long long Word;

constexpr U base = (U)0xffffffffffffffffULL + 1;
constexpr U high = (U)1 << 100;
constexpr U top = (U)1 << 127;
constexpr U max = ~((U)0);
constexpr I largest = (I)(top - 1);
constexpr I smallest = -largest - 1;
constexpr I negative = -67;
constexpr U low = 0xffffffffffffffffULL;

static_assert(high && !(!base) && high >> 100 == 1);
static_assert(high);
static_assert((high ? 67 : 0) == 67);
static_assert((max + 1) == 0 && ((U)0 - 1) == max);
static_assert(base - 1 == low && (base << 64) == 0);
static_assert((base - 1) * (base + 1) == max);
static_assert(max * max == 1 && (max ^ top) == (U)largest);
static_assert(top > largest && largest > 0 && negative < -1);
static_assert(smallest < negative && smallest + largest == -1);
static_assert((smallest >> 127) == -1 && (negative >> 64) == -1);
static_assert((smallest >> 63) == -(I)base && (smallest >> 65) == -((I)1 << 62));
static_assert((smallest / 2) * 2 == smallest);
static_assert(-((I)high + 67) / (I)base == -((I)1 << 36));
static_assert(-((I)high + 67) % (I)base == -67);
static_assert(max / (base + 1) == low && max % base == low);
static_assert(max / top == 1 && max % top == top - 1);
static_assert((unsigned long long)(high | 67) == 67 && (bool)top);
static_assert((unsigned _BitInt(7))(max - 60) == 67);
static_assert((int)(I)max == -1);
static_assert((high & (high - 1)) == 0);
static_assert((I)0x1p100 == high && (I)-0x1p127 == smallest);
constexpr double exact = high;
static_assert(exact == 0x1p100);
constexpr float rounded = (float)(high + ((U)1 << 76) + 1);
static_assert(rounded == 0x1.000002p100f);
constexpr double precise = (double)(high + ((U)1 << 47) + 1);
static_assert(precise == 0x1.0000000000001p100);
static_assert(1 || (largest + 1));
static_assert((high ? high : max / (U)0) == high);

struct Pair { U u; I i; };
constexpr struct Pair pair = { high | low, smallest + 67 };
constexpr struct Pair copy = pair;
static_assert(copy.u == high + low && copy.i == smallest + 67);
static volatile struct Pair image = { ((U)67 << 64) | low, -((I)1 << 100) };
static volatile U words[] = { base, high, max, top, (U)-67, (U)0x1p127 };

static int classify(U value) {
    switch (value) {
        case 0: return 1;
        case high: return 2;
        case low: return 3;
        case max: return 4;
        default: return 0;
    }
}

static int in_range(I value) {
    switch (value) {
        case smallest: return -1;
        case -(I)high ... (I)base: return 1;
        default: return 0;
    }
}

int main(void) {
    constexpr U local = (high << 20) | low;
    constexpr I below = smallest + 1;
    volatile U observed = local;
    volatile I signed_value = below;
    if ((Word)observed != 0xffffffffffffffffULL || observed >> 64 != (U)1 << 56) return 1;
    if (signed_value >= 0 || (Word)signed_value != 1 || (signed_value >> 64) != -((I)1 << 63)) return 2;
    if (image.u >> 64 != 67 || (Word)image.u != 0xffffffffffffffffULL) return 3;
    if ((image.i >> 64) != -((I)1 << 36) || (Word)image.i != 0) return 4;
    if (words[0] >> 64 != 1 || words[1] >> 100 != 1 || words[2] != ~(U)0) return 5;
    if (words[3] != words[5] || (I)words[4] != -67) return 6;
    if (classify(0) != 1 || classify(words[1]) != 2 || classify(image.u & low) != 3) return 7;
    if (classify(words[2]) != 4 || classify(words[0]) != 0) return 8;
    if (in_range(image.i) != 1 || in_range((I)words[0]) != 1 || in_range((I)words[3]) != -1) return 9;
    if (in_range(image.i - 1) || in_range((I)words[0] + 1) || in_range(0) != 1) return 10;
    return 0;
}
