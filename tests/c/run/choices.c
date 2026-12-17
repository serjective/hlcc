__attribute__((noinline)) static int clamp(int x, int low, int high) { if (x < low) x = low; if (x > high) x = high; return x; }
__attribute__((noinline)) static long pick_long(long a, long b, int which) { return which ? a + 1 : b - 1; }
__attribute__((noinline)) static double pick_real(double a, double b, int which) { return which ? a * 2.0 : b; }
__attribute__((noinline)) static unsigned absolute(int x) { return x < 0 ? 0u - (unsigned)x : (unsigned)x; }
__attribute__((noinline)) static int greatest(const int *from, int count) {
    int most = from[0];
    for (int i = 1; i < count; i++) if (from[i] > most) most = from[i];
    return most;
}
__attribute__((noinline)) static int least(const int *from, int count) {
    int fewest = 0x7fffffff;
    for (int i = 0; i < count; i++) if (from[i] < fewest) fewest = from[i];
    return fewest;
}
__attribute__((noinline)) static unsigned char greatest_byte(const unsigned char *from, long count) {
    unsigned char most = 0;
    for (long i = 0; i < count; i++) most = from[i] > most ? from[i] : most;
    return most;
}
__attribute__((noinline)) static void clamp_all(short *to, const short *from, int count, short high) {
    for (int i = 0; i < count; i++) to[i] = from[i] > high ? high : from[i];
}
__attribute__((noinline)) static long least_long(const long *from, int count) {
    long fewest = from[0];
    for (int i = 1; i < count; i++) fewest = from[i] <= fewest ? from[i] : fewest;
    return fewest;
}

int main(void) {
    int checks = 0;
    volatile int seven = 7;
    checks += clamp(seven, 10, 20) == 10 && clamp(seven, 0, 5) == 5 && clamp(seven, 0, 9) == 7;
    checks += pick_long(seven, 100, 1) == 8 && pick_long(seven, 100, 0) == 99;
    checks += pick_real(1.5, 9.0, seven) == 3.0 && pick_real(1.5, 9.0, 0) == 9.0;
    checks += absolute(-seven) == 7 && absolute(seven) == 7 && absolute((int)0x80000000) == 0x80000000u;
    int numbers[41];
    unsigned char bytes[41];
    short shorts[41], clamped[41];
    long longs[41];
    for (int i = 0; i < 41; i++) {
        numbers[i] = (i * 7919) % 1009 - 500;
        bytes[i] = (unsigned char)((i * 131) % 251);
        shorts[i] = (short)((i * 4099) % 2003 - 1000);
        longs[i] = (long)numbers[i] * 1000003;
    }
    for (int count = 1; count <= 41; count += (count < 20 ? 1 : 21)) {
        int most = numbers[0], fewest = 0x7fffffff;
        unsigned char top = 0;
        long low = longs[0];
        for (int i = 0; i < count; i++) {
            if (numbers[i] > most) most = numbers[i];
            if (numbers[i] < fewest) fewest = numbers[i];
            if (bytes[i] > top) top = bytes[i];
            if (longs[i] < low) low = longs[i];
        }
        volatile int n = count;
        int right = greatest(numbers, n) == most && least(numbers, n) == fewest && greatest_byte(bytes, n) == top && least_long(longs, n) == low;
        for (int i = 0; i < 41; i++) clamped[i] = 7;
        clamp_all(clamped, shorts, n, 250);
        for (int i = 0; i < 41; i++) right &= clamped[i] == (i < count ? (shorts[i] > 250 ? 250 : shorts[i]) : 7);
        checks += right;
    }
    checks += least(numbers, 0) == 0x7fffffff && greatest_byte(bytes, 0) == 0;
    return 41 + checks;
}
