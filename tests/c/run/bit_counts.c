static unsigned short kofi16(unsigned short v) { return __builtin_bswap16(v); }
static unsigned ama32(unsigned v) { return __builtin_bswap32(v); }
static unsigned long long kwame64(unsigned long long v) { return __builtin_bswap64(v); }

__attribute__((noinline)) static int tally(unsigned a, unsigned long long b) {
    int sum = 0;
    sum += __builtin_clz(a);
    sum += __builtin_ctz(a);
    sum += __builtin_clzll(b);
    sum += __builtin_ctzll(b);
    sum += __builtin_ffs(a);
    sum += __builtin_ffsll(0);
    sum += __builtin_ffsl((long)b);
    sum += __builtin_popcount(a | 0xf0);
    return sum;
}

int main(void) {
    volatile unsigned a = 0x00010000u;
    volatile unsigned long long b = 0x0000008000000000ull;
    volatile unsigned short s = 0x4301;
    volatile unsigned w = 0x11223343u;
    volatile unsigned long long q = 0x0102030405060743ull;
    if (tally(a, b) != 156) return 1;
    if (kofi16(s) != 0x0143) return 2;
    if (ama32(w) != 0x43332211u) return 3;
    if (kwame64(q) != 0x4307060504030201ull) return 4;
    if (__builtin_bswap32(0x43000000u) != 0x43u) return 5;
    if (__builtin_ctzll(1ull << 43) != 43 || __builtin_clz(1u << 3) != 28) return 6;
    if (__builtin_parity(a) != 1 || __builtin_parityl(b) != 1 || __builtin_parityll(b | 1) != 0) return 7;
    return (int)(kofi16(s) & 0xff);
}
