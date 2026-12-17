#include <stdio.h>

void mix_singles(const float *a, const float *b, float *out);
void mix_doubles(const double *a, double scale, double *out);
void pair_of_singles(const float *a, float by, float *out);

int main(void) {
    int wrong = 0;
    float a[4] = { 6.7f, -67.0f, 0.5f, 1e10f }, b[4] = { 0.25f, 3.0f, -8.0f, 67.0f }, singles[4];
    mix_singles(a, b, singles);
    for (int lane = 0; lane < 4; lane++) wrong += singles[lane] != -(((a[lane] + b[lane]) * (a[lane] - b[lane])) / 2.0f);
    double c[2] = { 67.0, -0.067 }, doubles[2];
    mix_doubles(c, 3.0, doubles);
    for (int lane = 0; lane < 2; lane++) wrong += doubles[lane] != -(c[lane] * 3.0 + c[lane]) - 3.0;
    float pair[2];
    pair_of_singles(a, 4.0f, pair);
    for (int lane = 0; lane < 2; lane++) wrong += pair[lane] != a[lane] / 4.0f + 4.0f;
    printf("float lanes: %d wrong\n", wrong);
    return wrong;
}
