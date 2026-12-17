#include <stdio.h>
typedef unsigned char u8x16 __attribute__((vector_size(16)));
typedef signed char s8x16 __attribute__((vector_size(16)));
typedef unsigned long u64x2 __attribute__((vector_size(16)));
typedef int s32x4 __attribute__((vector_size(16)));
static void show(const char *name, u8x16 v) { printf("%s", name); for (int i = 0; i < 16; i++) printf(" %02x", v[i]); printf("\n"); }
__attribute__((noinline)) u8x16 mix(u8x16 a, u8x16 b, int n) { return ((a ^ b) & (a + b)) | (a >> 3) | (b << n); }
__attribute__((noinline)) u64x2 wide(u64x2 a, u64x2 b) { return a * b - (a >> 7) + 5; }
int main(void) {
    u8x16 a = { 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 250 }, b, c;
    for (int i = 0; i < 16; i++) b[i] = (unsigned char)(i * 17 + 3);
    show("mix", mix(a, b, 2));
    s8x16 s = (s8x16)a;
    show("sar", (u8x16)(s >> 1)); show("neg", (u8x16)-s); show("not", ~a);
    show("lt", (u8x16)(a < b)); show("slt", (u8x16)(s < (s8x16)b)); show("eq", (u8x16)(a == 4));
    c = a; c ^= b; c += 1; c[3] = 0x67; show("cmp", c);
    u64x2 w = wide((u64x2){ 0x123456789abcdefUL, 67 }, (u64x2){ 3, 0xfffffffffffffff1UL });
    s32x4 q = { -1, 2, -3, 4 }; q = q * q - (q > 0);
    printf("%lx %lx %d %d %d %d %zu\n", w[0], w[1], q[0], q[1], q[2], q[3], sizeof(q));
    return 0;
}
