__attribute__((noinline)) static void no_less_than_zero(float *to, const float *from, int count) {
    for (int i = 0; i < count; i++) to[i] = from[i] > 0.0f ? from[i] : 0.0f;
}
__attribute__((noinline)) static void ceiling(double *values, long count, double high) {
    for (long i = 0; i < count; i++) values[i] = values[i] < high ? values[i] : high;
}
__attribute__((noinline)) static void lesser(float *to, const float *one, const float *two, int count) {
    for (int i = 0; i < count; i++) to[i] = one[i] <= two[i] ? one[i] : two[i];
}

int main(void) {
    float from[23], other[23], to[23];
    double doubles[13];
    volatile float zero = 0.0f;
    int checks = 0;
    for (int count = 0; count <= 23; count += (count < 10 ? 1 : 13)) {
        for (int i = 0; i < 23; i++) { from[i] = (float)(i * 5 - 40) * 0.25f; other[i] = (float)(30 - i * 3) * 0.5f; to[i] = 9.0f; }
        from[3] = zero / zero;
        volatile int n = count;
        no_less_than_zero(to, from, n);
        int right = 1;
        for (int i = 0; i < 23; i++) {
            float want = 9.0f;
            if (i < count) want = from[i] > 0.0f ? from[i] : 0.0f;
            right &= to[i] == want;
        }
        lesser(to, from, other, n);
        for (int i = 0; i < 23; i++) {
            float want = 9.0f;
            if (i < count) want = from[i] <= other[i] ? from[i] : other[i];
            else if (i < 23) want = to[i];
            right &= to[i] == want;
        }
        checks += right;
    }
    for (int i = 0; i < 13; i++) doubles[i] = i * 7.5 - 20.0;
    ceiling(doubles, 13, 31.0);
    checks += doubles[0] == -20.0 && doubles[6] == 25.0 && doubles[7] == 31.0 && doubles[12] == 31.0;
    ceiling(doubles, 0, -100.0);
    checks += doubles[1] == -12.5;
    return 53 + checks;
}
