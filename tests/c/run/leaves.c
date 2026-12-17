static __attribute__((noinline)) long swapped(long a, long b, long c) {
    for (int turn = 0; turn < 3; turn++) { long kept = a; a = b; b = c; c = kept + turn; }
    return a * 100 + b * 10 + c;
}
static __attribute__((noinline)) long many(long a, long b, long c, long d, long e, long f, long g, long h, long i, long j) {
    long sum = 0;
    for (long at = 0; at < a; at++) sum += b + c * d - e + f * g - h + i * j;
    return sum;
}
static __attribute__((noinline)) double mixed(int count, double step, long scale, float start) {
    double sum = start;
    for (int at = 0; at < count; at++) sum += step * (double)scale;
    return sum;
}
static __attribute__((noinline)) unsigned walk(const unsigned *code, unsigned long *cells) {
    unsigned total = 0;
    for (;;) {
        unsigned word = *code++;
        unsigned what = word & 0x7f;
        if (what == 0) return total;
        if (what == 1) total += word >> 7; else cells[what] = total;
    }
}
static __attribute__((noinline)) int chosen(unsigned which, int a, int b) {
    switch (which & 7) {
    case 0: return a + b;
    case 1: return a - b;
    case 2: return a * b;
    case 3: return a ^ b;
    case 4: return a | b;
    case 5: return a & b;
    case 6: return b - a;
    case 7: return a + b + 1;
    }
    __builtin_unreachable();
}
int main(void) {
    int result = 0;
    if (swapped(1, 2, 3) == 135) result += 1;
    if (many(3, 1, 2, 3, 4, 5, 6, 7, 8, 9) == 294) result += 2;
    if (mixed(4, 0.5, 3, 1.0f) == 7.0) result += 4;
    unsigned code[5] = { (5u << 7) | 1, 9, (20u << 7) | 1, 12, 0 };
    unsigned long cells[16] = { 0 };
    if (walk(code, cells) == 25 && cells[9] == 5 && cells[12] == 25) result += 8;
    int all = 0;
    for (unsigned which = 0; which < 8; which++) all += chosen(which, 9, 4);
    if (all == 13 + 5 + 36 + 13 + 13 + 0 - 5 + 14) result += 16;
    if (walk(code + 2, cells) == 20) result += 36;
    return result;
}
