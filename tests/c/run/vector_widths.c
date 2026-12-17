__attribute__((noinline)) static int sum_of_bytes(const unsigned char *from, int count) {
    int sum = 0;
    for (int i = 0; i < count; i++) sum += from[i];
    return sum;
}
__attribute__((noinline)) static long sum_of_ints(const int *from, int count) {
    long sum = 0;
    for (int i = 0; i < count; i++) sum += from[i];
    return sum;
}
__attribute__((noinline)) static void spread_out(short *to, const unsigned char *from, int count) {
    for (int i = 0; i < count; i++) to[i] = from[i];
}
__attribute__((noinline)) static void cut_down(unsigned char *to, const int *from, int count) {
    for (int i = 0; i < count; i++) to[i] = (unsigned char)from[i];
}
__attribute__((noinline)) static void products(int *to, const short *one, const short *two, int count) {
    for (int i = 0; i < count; i++) to[i] = one[i] * two[i];
}
__attribute__((noinline)) static long sum_of_signed_bytes(const signed char *from, long count) {
    long sum = 0;
    for (long i = 0; i < count; i++) sum += from[i];
    return sum;
}

int main(void) {
    unsigned char bytes[67];
    signed char small[67];
    int ints[67];
    short shorts[67], other[67], spread[67];
    int made[67];
    unsigned char cut[67];
    for (int i = 0; i < 67; i++) {
        bytes[i] = (unsigned char)(i * 53 + 200);
        small[i] = (signed char)(i * 37 - 90);
        ints[i] = i * 0x01010101 - 0x40000000;
        shorts[i] = (short)(i * 911 - 20000);
        other[i] = (short)(30000 - i * 677);
    }
    int checks = 0;
    for (int count = 0; count <= 67; count += (count < 18 ? 1 : 49)) {
        volatile int n = count;
        int byte_sum = 0;
        long int_sum = 0, small_sum = 0;
        for (int i = 0; i < count; i++) { byte_sum += bytes[i]; int_sum += ints[i]; small_sum += small[i]; }
        int right = sum_of_bytes(bytes, n) == byte_sum && sum_of_ints(ints, n) == int_sum && sum_of_signed_bytes(small, n) == small_sum;
        for (int i = 0; i < 67; i++) { spread[i] = -1; cut[i] = 9; made[i] = 5; }
        spread_out(spread, bytes, n);
        cut_down(cut, ints, n);
        products(made, shorts, other, n);
        for (int i = 0; i < 67; i++) {
            right &= spread[i] == (i < count ? bytes[i] : -1);
            right &= cut[i] == (i < count ? (unsigned char)ints[i] : 9);
            right &= made[i] == (i < count ? shorts[i] * other[i] : 5);
        }
        checks += right;
    }
    return 47 + checks;
}
