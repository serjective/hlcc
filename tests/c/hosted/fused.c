#include <math.h>
#include <stdio.h>
#include <arm_neon.h>
__attribute__((noinline)) static double h(double a, double b, double c) { return a * b + c; }
__attribute__((noinline)) static double h2(double a, double b, double c) { return c - a * b; }
__attribute__((noinline)) static float k(float a, float b, float c) { c += a * b; return c; }
__attribute__((noinline)) static double two(double a, double b, double c) { double p = a * b; return p + c; }
__attribute__((noinline)) static double lib(double a, double b, double c) { return fma(a, b, c) + __builtin_fma(a, b, -c); }
__attribute__((noinline)) static void saxpy(float *y, const float *x, float a, int n) { for (int i = 0; i < n; i++) y[i] = y[i] + x[i] * a; }
int main(void) {
    volatile double a = 1.0 + 0x1p-27, b = 1.0 - 0x1p-27, c = -1.0;
    volatile float fa = 1.0f + 0x1p-12f, fb = 1.0f - 0x1p-12f, fc = -1.0f;
    printf("%a %a %a %a %a\n", h(a, b, c), h2(a, b, -c), (double)k(fa, fb, fc), two(a, b, c), lib(a, b, c));
    float x[9], y[9];
    for (int i = 0; i < 9; i++) { x[i] = 1.0f + (float)i * 0x1p-12f; y[i] = -1.0f; }
    saxpy(y, x, fb, 9);
    printf("%a %a %a\n", (double)y[0], (double)y[3], (double)y[8]);
    float32x4_t v = vfmaq_f32(vdupq_n_f32(fc), vdupq_n_f32(fa), vdupq_n_f32(fb));
    float64x2_t w = vfmsq_f64(vdupq_n_f64(1.0), vdupq_n_f64(a), vdupq_n_f64(b));
    printf("%a %a %a\n", (double)vgetq_lane_f32(v, 2), vgetq_lane_f64(w, 1), (double)vgetq_lane_f32(vmlaq_f32(vdupq_n_f32(fc), vdupq_n_f32(fa), vdupq_n_f32(fb)), 0));
    return 0;
}
