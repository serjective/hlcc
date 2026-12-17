static const double weights[] = { 0.5, 1.25, -2.0, 1e2, 0x1.8p1 };
static float bias = 0.75f;
static double mean(const double *v, int n) { double s = 0; for (int i = 0; i < n; i++) s += v[i]; return s / n; }
static float lerp(float a, float b, float t) { return a + (b - a) * t; }
static double root(double x) {
    double guess = x / 2;
    for (int i = 0; i < 30; i++) guess = (guess + x / guess) / 2;
    return guess;
}
static int rounded(double x) { return (int)(x < 0 ? x - 0.5 : x + 0.5); }
int main(void) {
    int total = 0;
    total += rounded(mean(weights, 5) * 10);
    total += rounded(lerp(2, 10, 0.25f) * bias);
    total += rounded(root(1764));
    double d = 7;
    d /= 2; d++; d *= 1.5f;
    total += (int)d;
    float narrow = (float)16777217;
    unsigned big = 4000000000u;
    long wide = (long)(big * 2.5);
    total += (narrow == 16777216.0f) + (wide == 10000000000) + ((int)-2.75 == -2) + (int)(char)65.9;
    total += (d > 6.7) + (d >= 6.75) * 2 + (d != 6.75) * 4 + !d + (d && bias);
    int count = 0;
    for (float x = 0; x < 1; x += 0.125f) count++;
    total += count;
    _Bool some = (_Bool)0.25;
    total += some;
    return total % 251;
}
