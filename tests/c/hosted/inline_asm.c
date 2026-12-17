#include <stdio.h>
#include <stdint.h>

static long add(long a, long b) {
    long sum;
    __asm__("add %0, %1, %2" : "=r"(sum) : "r"(a), "r"(b));
    return sum;
}
static int add32(int a, int b) {
    int sum;
    __asm__ volatile("add %w[out], %w[x], %w[y]" : [out] "=r"(sum) : [x] "r"(a), [y] "r"(b));
    return sum;
}
static long twice_plus(long value) {
    __asm__("add %0, %0, %0\n\tadd %0, %0, #7" : "+r"(value));
    return value;
}
static long shared(long value) {
    long out;
    __asm__("lsl %0, %0, #3" : "=r"(out) : "0"(value));
    return out;
}
static long through_memory(long *cell, long extra) {
    long before;
    __asm__("ldr %0, %1\n\tadd %2, %0, %2\n\tstr %2, %1" : "=&r"(before), "+m"(*cell) : "r"(extra) : "memory");
    return before;
}
static unsigned long flags_of(unsigned long a, unsigned long b) {
    unsigned long carry;
    __asm__("adds %1, %1, %2\n\tcset %0, cs" : "=r"(carry), "+r"(a) : "r"(b) : "cc");
    return carry * 1000 + (a & 0xff);
}
static long constant(long value) {
    long out;
    __asm__("add %0, %1, %2" : "=r"(out) : "r"(value), "i"(60));
    return out;
}
static double halves(double x) {
    double out;
    __asm__("fadd %d0, %d1, %d1" : "=w"(out) : "w"(x));
    return out;
}
static long bound(long a, long b) {
    register long first __asm__("x9") = a;
    register long second __asm__("x10") = b;
    register long result __asm__("x11");
    __asm__("madd x11, x9, x10, x9" : "=r"(result) : "r"(first), "r"(second));
    return result;
}
static uint64_t counter(void) {
    uint64_t ticks;
    __asm__ volatile("mrs %0, cntvct_el0" : "=r"(ticks));
    return ticks;
}
static int sign_of(long value) {
    __asm__ goto("cbz %0, %l[zero]\n\ttbnz %0, #63, %l2" : : "r"(value) : : zero, negative);
    return 1;
zero:
    return 0;
negative:
    return -1;
}
static int count_down(int from) {
    int rounds = 0;
again:
    rounds++;
    from--;
    __asm__ goto("cbnz %w0, %l[again]" : : "r"(from) : "cc" : again);
    return rounds;
}
static void nothing(void) {
    __asm__ volatile("nop");
    __asm__("" ::: "memory");
}

static const char *marked(void) {
    const char *where;
    __asm__("b 2f\n1:\n.asciz \"osu at labone\"\n.p2align 2\n2:\nadr %0, 1b" : "=r"(where));
    return where;
}

static long commented(long value) {
    long result;
    __asm__("/* the price of a yam */\n"
            "add %0, %1, #60 /* cedis */\n"
            "b 2f\n1:\n.asciz \"/* not one */\"\n.p2align 2\n2: /* and\n pesewas */ add %0, %0, #7"
            : "=&r"(result) : "r"(value));
    return result;
}

int main(void) {
    printf("%s %ld\n", marked(), commented(0));
    long cell = 40;
    long before = through_memory(&cell, 27);
    nothing();
    uint64_t first = counter(), second = counter();
    printf("%d %d %d %d\n", sign_of(67), sign_of(0), sign_of(-67), count_down(67));
    printf("%ld %d %ld %ld %ld %ld %lu %lu %ld %g %ld %d\n", add(60, 7), add32(-3, 70), twice_plus(30), shared(8), before, cell,
        flags_of(~0UL, 2), flags_of(1, 2), constant(7), halves(33.5), bound(6, 10), second >= first);
    return 0;
}
