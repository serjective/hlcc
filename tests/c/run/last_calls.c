__attribute__((noinline)) static long ayse(long a, long b, long c, long d, long e) { return a + b * 2 + c * 3 + d * 4 + e * 5; }
__attribute__((noinline)) static long mehmet(long a) { return ayse(a, 1, 2, 3, 4); }
__attribute__((noinline)) static long kojo(long (*through)(long), long a) { return through(a + 1); }
__attribute__((noinline)) static long count_down(long n, long sum) {
    if (n == 0) return sum;
    return count_down(n - 1, sum + n);
}
__attribute__((noinline)) static void set(long *where, long value) { *where = value; }
__attribute__((noinline)) static long reads(long *where) { return *where; }
__attribute__((noinline)) static long keeps_frame(long a) { long here = a * 2; set(&here, here + 1); return reads(&here); }
__attribute__((noinline)) static long nine(long a, long b, long c, long d, long e, long f, long g, long h, long i) { return a + b + c + d + e + f + g + h + i; }
__attribute__((noinline)) static long many(long a) { return nine(a, 1, 1, 1, 1, 1, 1, 1, 2); }
static long total;
__attribute__((noinline)) static void adds(long n) { total += n; }
__attribute__((noinline)) static void nothing_back(long n) { adds(n); }
__attribute__((noinline)) static int narrow(int a) { return a - 3; }
__attribute__((noinline)) static long widened(int a) { return narrow(a); }

int main(void) {
    volatile long seed = 7;
    if (mehmet(seed) != 7 + 2 + 6 + 12 + 20) return 1;
    if (kojo(mehmet, seed) != 8 + 40) return 2;
    if (count_down(200, 0) != 20100) return 3;
    if (keeps_frame(seed) != 15) return 4;
    if (many(seed) != 16) return 5;
    nothing_back(60);
    nothing_back(seed);
    if (widened(1) != -2) return 6;
    return (int)total;
}
