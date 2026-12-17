#include <stdio.h>

struct stall { long yams; int price; int town; long owner; };

__attribute__((noinline)) static int lead(unsigned long wide) { unsigned char x = (unsigned char)wide; return (x & 0xc0) == 0x80; }
__attribute__((noinline)) static int high(unsigned long wide) { unsigned char x = (unsigned char)wide; unsigned char y = x & 0x80; return y == 0x80 ? 67 : 3; }
__attribute__((noinline)) static int low(unsigned long wide) { unsigned short x = (unsigned short)wide; unsigned short y = x & 0xfff0; return y > 0x100; }
__attribute__((noinline)) static int flag(unsigned flags, int a, int b) { if (flags & 0x400) return a; if (!(flags & 0x80000000u)) return b; return a + b; }
__attribute__((noinline)) static int bytes(const unsigned char *s) { int n = 0; while (*s) { if (*s < 0x80) n++; s++; } return n; }
__attribute__((noinline)) static int top(long v) { return (v & 0x8000000000000000ul) ? 1 : 2; }
__attribute__((noinline)) static long price_at(const struct stall *stalls, int which) { return stalls[which].yams + stalls[which].price; }
__attribute__((noinline)) static long scaled(long a, long b, long c) { return a * b + c; }
__attribute__((noinline)) static unsigned wrapped(unsigned a, unsigned b, unsigned c) { return c + a * b; }
__attribute__((noinline)) static long both(long a, long b) { long p = a * b; return p + p; }
__attribute__((noinline)) static const char *town(int which) {
    switch (which) {
    case 3: return "Kumasi";
    case 67: return "Tamale";
    case 5000: return "Edirne";
    case -4: return "Ohrid";
    default: return "Accra";
    }
}
__attribute__((noinline)) static long three(long a, long b, long c) { return a * 100 + b * 10 + c; }
__attribute__((noinline)) static long handed(long a, long b) {
    long first = three(b + 1, a - 1, a ^ b);
    long second = three(first, first >> 3, b);
    return three(second & 0xfff, three(a, b, 1), first);
}
/* Long enough that a branch on one bit near its top cannot reach its end. */
__attribute__((noinline)) static unsigned long far(unsigned flags, unsigned long v) {
    if (flags & 0x10) {
#define STEP v = v * 3 + (v >> 2) + (flags & 7);
#define STEPS8 STEP STEP STEP STEP STEP STEP STEP STEP
#define STEPS64 STEPS8 STEPS8 STEPS8 STEPS8 STEPS8 STEPS8 STEPS8 STEPS8
#define STEPS512 STEPS64 STEPS64 STEPS64 STEPS64 STEPS64 STEPS64 STEPS64 STEPS64
        STEPS512 STEPS512 STEPS512 STEPS512 STEPS512 STEPS512
    }
    return v;
}

int main(void) {
    struct stall stalls[4] = { { 10, 1, 0, 0 }, { 20, 2, 0, 0 }, { 30, 3, 0, 0 }, { 6700, 67, 0, 0 } };
    printf("%d %d %d %d\n", lead(0x1234567890abcd80ul), lead(0xffffffffffffffc0ul), high(0xffffffffffffff80ul), high(0xffffffffffffff7ful));
    printf("%d %d\n", low(0xfffffffffff00101ul), low(0xffffffffffff0ff1ul));
    printf("%d %d %d %d %d %d\n", flag(0x400, 1, 2), flag(0, 1, 2), flag(0x80000000u, 1, 2), bytes((const unsigned char *)"Kumasi \xc3\xa9"), top(-1), top(67));
    printf("%ld %ld %ld %u %ld\n", price_at(stalls, 3), price_at(stalls, 0), scaled(-67, 3, 5), wrapped(0x10000u, 0x10000u, 67u), both(67, -2));
    printf("%s %s %s %s %s %s\n", town(3), town(67), town(5000), town(-4), town(0), town(4));
    printf("%ld %lu %lu\n", handed(67, 3), far(0x13, 1), far(0x3, 67));
    return 0;
}
