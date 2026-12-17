#include <stdio.h>
typedef unsigned __int128 u128; typedef __int128 s128;
typedef unsigned long long u64;
union halves { u128 full; struct { u64 low, high; }; };
static u128 gbig = (u128)67;
static s128 gneg = 5;
u128 mul(u64 a, u64 b) { return (u128)a * b; }
u64 mulshr(u64 a, u64 b, unsigned s) { return (u64)(((u128)a * b) >> s); }
s128 neg(s128 x) { return -x; }
u128 pass(int a, u128 x, u128 y) { return x + y + a; }
int cmp(u128 a, u128 b) { return a < b ? -1 : a == b ? 0 : 1; }
struct pair { u128 a; char c; };
void show(const char *name, u128 v) { printf("%s %016llx%016llx\n", name, (u64)(v >> 64), (u64)v); }
__attribute__((noinline)) static unsigned long divided_in_turn(unsigned long a, unsigned long b, long turns) {
    for (long turn = 0; turn < turns; turn++) a = (unsigned long)(((u128)a << 40) / b) + (unsigned long)turn + b;
    return a;
}
__attribute__((noinline)) static u128 by_left(u128 value, int count) { return value << count; }
__attribute__((noinline)) static u128 by_right(u128 value, int count) { return value >> count; }
__attribute__((noinline)) static s128 by_right_signed(s128 value, int count) { return value >> count; }
int main(void) {
    union halves h; h.full = mul(0xffffffffffffffffull, 0xfffffffffffffff7ull);
    show("mul", h.full); printf("%llx %llx\n", h.low, h.high);
    printf("%llx\n", mulshr(0x123456789abcdef0ull, 0xfedcba9876543210ull, 67));
    show("neg", (u128)neg(67)); show("neg2", (u128)neg(-((s128)1 << 100)));
    show("pass", pass(1, (u128)1 << 64, ~(u128)0 >> 1));
    printf("%d %d %d\n", cmp(1, (u128)1 << 70), cmp(h.full, h.full), cmp((u128)1 << 127, 3));
    s128 m = -3; printf("%d %d\n", m < 0, (int)(m >> 1));
    show("g", gbig + (u128)gneg); printf("%zu %zu %zu\n", sizeof(u128), _Alignof(u128), sizeof(struct pair));
    show("sx", (u128)(s128)(int)-1); show("zx", (u128)0xffffffffu);
    u128 d = ((u128)1 << 100) / 3; show("div", d); show("rem", ((u128)1 << 100) % 1000000007);
    double f = (double)d; printf("%g %d\n", f, (int)((u128)1e30 >> 90));
    u128 x = 5; x <<= 66; x |= 9; x++; x *= 3; show("ops", x); printf("%d %d\n", !x, x ? 1 : 0);
    u128 moved[4] = { ((u128)0x8123456789abcdefull << 64) | 0xfedcba9876543210ull, 1, (u128)1 << 127, ~(u128)0 >> 3 };
    unsigned long long mixed = 0;
    for (int which = 0; which < 4; which++) for (int count = 0; count < 128; count++) {
        u128 up = by_left(moved[which], count), down = by_right(moved[which], count);
        s128 kept = by_right_signed((s128)moved[which], count);
        mixed = mixed * 1000003 + (unsigned long long)up + (unsigned long long)(up >> 64) * 3 + (unsigned long long)down * 5
            + (unsigned long long)(down >> 64) * 7 + (unsigned long long)kept * 11 + (unsigned long long)((u128)kept >> 64) * 13;
    }
    printf("%llx %lx\n", mixed, divided_in_turn(67, 1000, 5));
    return 0;
}
