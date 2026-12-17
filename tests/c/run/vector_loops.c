static int numbers[37];
static int doubled[37];
static short shorts[19];
static unsigned char bytes[70];
static float reals[11];
static long wide[9];

__attribute__((noinline)) static int total(const int *from, int count) {
    int sum = 0;
    for (int i = 0; i < count; i++) sum += from[i];
    return sum;
}
__attribute__((noinline)) static void combine(int *to, const int *one, const int *two, int count, int more) {
    for (int i = 0; i < count; i++) to[i] = (one[i] + two[i]) * 3 - more;
}
__attribute__((noinline)) static void scale(float *values, float by, unsigned long count) {
    for (unsigned long i = 0; i < count; i++) values[i] = values[i] * by + 0.5f;
}
__attribute__((noinline)) static long total_wide(const long *from, long count) {
    long sum = 0;
    for (long i = 0; i < count; i++) sum += from[i] ^ 1;
    return sum;
}
__attribute__((noinline)) static void brighten(unsigned char *pixels, int count) {
    for (int i = 0; i < count; i++) pixels[i] = (unsigned char)(pixels[i] + 3);
}
__attribute__((noinline)) static short total_short(const short *from, int count) {
    short sum = 0;
    for (int i = 0; i < count; i++) sum = (short)(sum + from[i]);
    return sum;
}

int main(void) {
    for (int i = 0; i < 37; i++) numbers[i] = i - 5;
    for (int i = 0; i < 19; i++) shorts[i] = (short)(i * 100);
    for (int i = 0; i < 70; i++) bytes[i] = (unsigned char)(250 + i);
    for (int i = 0; i < 11; i++) reals[i] = (float)i;
    for (int i = 0; i < 9; i++) wide[i] = i * 4;
    volatile int count = 37;
    int checks = 0;
    checks += total(numbers, count) == 481;
    checks += total(numbers, 0) == 0 && total(numbers, 3) == -12;
    combine(doubled, numbers, numbers, count, 1);
    checks += doubled[0] == -31 && doubled[36] == 185 && doubled[35] == 179;
    combine(doubled + 1, doubled, doubled, 8, 0);
    checks += doubled[1] == -186 && doubled[2] == -1116 && doubled[8] == -31 * 1679616;
    scale(reals, 2.0f, 11);
    checks += reals[0] == 0.5f && reals[10] == 20.5f && reals[7] == 14.5f;
    checks += total_wide(wide, 9) == 144 + 9;
    brighten(bytes, 70);
    checks += bytes[0] == 253 && bytes[5] == 2 && bytes[69] == (unsigned char)(250 + 69 + 3);
    checks += total_short(shorts, 19) == (short)17100;
    return 59 + checks;
}
