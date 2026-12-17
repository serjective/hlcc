int printf(const char *format, ...);
#define max(a, b) ({ __typeof__(a) x_ = (a); __typeof__(b) y_ = (b); x_ > y_ ? x_ : y_; })
#define kind(x) _Generic((x), int: "int", long: "long", double: "double", char *: "text", default: "other")
struct bits { unsigned a : 3; int b : 5; unsigned long c : 40; unsigned d : 1; };
#pragma pack(push, 1)
struct tight { char c; int i; short s; };
#pragma pack(pop)
struct __attribute__((packed)) wire { unsigned char tag; unsigned long value; } __attribute__((aligned(2)));
struct tail { int n; char rest[]; };
enum wide { LOW = -1, TOP = 0x80000000 };
enum fixed : unsigned char { F = 200 };
struct point { int x, y; };
static int area(struct point p) { return p.x * p.y; }
static int classify(int c) {
    switch (c) {
    case 'a' ... 'z': return 1;
    case 'A' ... 'Z': return 2;
    case '0' ... '9': return 3;
    default: return 0;
    }
}
static const char *where(void) { return __func__; }
int main(void) {
    unsigned long v = 0x00f0000000000100ul;
    printf("%d %d %d %d %d %d\n", __builtin_popcountl(v), __builtin_clzl(v), __builtin_ctzl(v), __builtin_ffsl(v), __builtin_clz(1u), __builtin_ffs(0));
    printf("%llx %x %x\n", __builtin_bswap64(0x0102030405060708ul), __builtin_bswap32(0x11223344u), (unsigned)__builtin_bswap16(0x1234));
    int r; long l; unsigned u;
    int lost = __builtin_add_overflow(2147483647, 1, &r) + __builtin_mul_overflow(1L << 40, 1L << 40, &l) * 2 + __builtin_sub_overflow(3u, 4u, &u) * 4 + __builtin_mul_overflow(-7, 9, &r) * 8;
    printf("%d %d %u %ld\n", lost, r, u, l);
    printf("%d %d %d %d %s\n", (int)__builtin_expect(r < 0, 1), __builtin_constant_p(67), __builtin_types_compatible_p(int, const int), __builtin_choose_expr(1, 5, 6), where());
    printf("%zu %zu %zu %zu %zu %zu\n", __builtin_offsetof(struct tight, s), sizeof(struct tight), sizeof(struct wire), _Alignof(struct wire), sizeof(struct tail), __alignof__(long));
    printf("%zu %zu %zu %zu %d\n", sizeof(struct bits), sizeof(enum wide), sizeof(TOP), sizeof(enum fixed), F);
    struct bits b = { 7, -3, 0xffffffffffUL, 1 };
    b.a += 2; b.b -= 14; b.c >>= 4; b.d ^= 1;
    printf("%u %d %lx %u %d\n", b.a, b.b, (unsigned long)b.c, b.d, b.a - 5 < 0);
    int n = 5;
    printf("%d %ld %s %s %s %s\n", max(n++, 3), max(2, 60L), kind(n), kind(1.5), kind("s"), kind('c' + 0L));
    int *q = (int[]){ n, 2, 3 };
    printf("%d %d %d %d %d\n", q[0], area((struct point){ .y = 9, .x = 7 }), classify('q') * 100 + classify('Q') * 10 + classify('7'), classify(' '), (int)sizeof((char[]){ 1, 2, 3 }));
    double inf = __builtin_inf();
    float nan = __builtin_nanf("");
    printf("%d %d %d %.1f\n", inf > 1e308, nan != nan, __builtin_huge_valf() == __builtin_inff(), __builtin_fabs(-2.5));
    return (int)(__builtin_popcount(0xffu) + sizeof(__int128_t));
}
