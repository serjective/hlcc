#include <stdio.h>
int probe(int x) { asm goto ("": "=r"(x) ::: bar); return x; bar: return 0; }
int tied(int *x) { asm goto (".long (%l[bar]) - .": "+m"(*x) ::: bar); return *x; bar: return 0; }
__attribute__((noinline)) static int check(int in, int *out) {
    int doubled;
    asm goto ("add %w0, %w1, %w1\n\tcbz %w1, %l[zero]" : "=&r"(doubled) : "r"(in) : : zero);
    *out = doubled;
    return 1;
zero:
    *out = doubled - 1;
    return 0;
}
__attribute__((noinline)) static unsigned long bump(unsigned long v) {
    asm goto ("add %0, %0, #67\n\tcmp %0, #100\n\tb.hi %l[big]" : "+r"(v) : : "cc" : big);
    return v;
big:
    return v * 2;
}
int main(void) {
    int a, b; int r1 = check(21, &a); int r2 = check(0, &b);
    printf("%d %d %d %d %lu %lu\n", r1, a, r2, b, bump(1), bump(40));
    return 0;
}
