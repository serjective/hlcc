static int table[40];

__attribute__((noinline)) static void stepping(int *to, const int *from, int count) { while (count--) *to++ += *from++; }
__attribute__((noinline)) static void to_the_end(float *at, const float *end) { for (; at < end; at++) *at = *at * 2.0f + 1.0f; }
__attribute__((noinline)) static void until_equal(int *to, const int *from, unsigned count) { for (unsigned i = 0; i != count; i++) to[i] ^= from[i]; }
__attribute__((noinline)) static void through(short *values, int last) { for (int i = 0; i <= last; i++) values[i] = (short)(values[i] * 3); }
__attribute__((noinline)) static void whole_table(int more) { for (int i = 0; i < 40; i++) table[i] += more; }
__attribute__((noinline)) static long counted_down(const long *from, long count) {
    long sum = 0;
    const long *at = from;
    for (long left = count; left > 0; left--) sum += *at++;
    return sum;
}
__attribute__((noinline)) static unsigned bytes_until(const unsigned char *at, const unsigned char *end) {
    unsigned char sum = 0;
    for (; at != end; at++) sum = (unsigned char)(sum + *at);
    return sum;
}

static int same(const int *one, const int *two, int count) { for (int i = 0; i < count; i++) if (one[i] != two[i]) return 0; return 1; }

int main(void) {
    int checks = 0;
    int from[23], to[23], expect[23];
    for (int size = 0; size <= 23; size += (size < 9 ? 1 : 7)) {
        for (int i = 0; i < 23; i++) { from[i] = i * 7 - 30; to[i] = 1000 - i; expect[i] = to[i] + (i < size ? from[i] : 0); }
        volatile int count = size;
        stepping(to, from, count);
        checks += same(to, expect, 23);
        for (int i = 0; i < 23; i++) expect[i] = to[i] ^ (i < size ? from[i] : 0);
        until_equal(to, from, (unsigned)count);
        checks += same(to, expect, 23);
    }
    float reals[13];
    for (int i = 0; i < 13; i++) reals[i] = (float)i;
    to_the_end(reals, reals + 13);
    to_the_end(reals, reals);
    checks += reals[0] == 1.0f && reals[12] == 25.0f && reals[5] == 11.0f;
    short shorts[11];
    for (int i = 0; i < 11; i++) shorts[i] = (short)(i + 1);
    through(shorts, 9);
    through(shorts, -1);
    checks += shorts[0] == 3 && shorts[9] == 30 && shorts[10] == 11;
    whole_table(5);
    whole_table(2);
    checks += table[0] == 7 && table[39] == 7 && table[17] == 7;
    long longs[7] = { 1, 2, 3, 4, 5, 6, 46 };
    checks += counted_down(longs, 7) == 67 && counted_down(longs, 0) == 0 && counted_down(longs, 1) == 1;
    unsigned char bytes[45];
    for (int i = 0; i < 45; i++) bytes[i] = (unsigned char)(i * 11);
    checks += bytes_until(bytes, bytes + 45) == (unsigned char)(11 * 990) && bytes_until(bytes + 3, bytes + 3) == 0;
    return 38 + checks;
}
