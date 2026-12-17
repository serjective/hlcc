#include <arm_neon.h>
#include <stdio.h>
__attribute__((noinline)) static void to_floats(float *o, const int *a, int n) { for (int i = 0; i < n; i++) o[i] = (float)a[i]; }
__attribute__((noinline)) static void to_doubles(double *o, const unsigned long *a, int n) { for (int i = 0; i < n; i++) o[i] = (double)a[i] * 0.5; }
__attribute__((noinline)) static void to_ints(int *o, const float *a, int n) { for (int i = 0; i < n; i++) o[i] = (int)(a[i] * 0.5f); }
int main(void) {
    int a[7] = { 1, -2, 67, -2147483647, 16777217, 0, 9 }; float o[7];
    unsigned long u[3] = { 3, 0xffffffffffffffffUL, 134 }; double d[3];
    to_floats(o, a, 7); to_doubles(d, u, 3);
    for (int i = 0; i < 7; i++) printf("%g ", o[i]);
    printf("| %g %g %g | ", d[0], d[1], d[2]);
    int32x4_t s = { -1, 2, -3, 4 }; uint32x4_t w = { 0xffffffffu, 2, 3, 4 };
    float32x4_t x = vcvtq_f32_s32(s), y = vcvtq_f32_u32(w);
    float64x2_t z = vcvtq_f64_s64((int64x2_t){ -67, 1L << 40 });
    printf("%g %g %g %g %g %g\n", vgetq_lane_f32(x, 0), vgetq_lane_f32(x, 3), vgetq_lane_f32(y, 0), vgetq_lane_f32(y, 1), vgetq_lane_f64(z, 0), vgetq_lane_f64(z, 1));
    float big[4] = { -1.75f, 3.99f, 3e10f, -3e10f };
    big[1] = big[1] / (o[5] * 0.0f + 1.0f);
    float32x4_t f = vld1q_f32(big);
    int32x4_t cut = vcvtq_s32_f32(f);
    uint32x4_t cut_unsigned = vcvtq_u32_f32(f);
    float64x2_t nan = vdupq_n_f64(0.0);
    nan = vdivq_f64(nan, nan);
    printf("%d %d %d %d | %u %u %u %u | %ld %lu\n", vgetq_lane_s32(cut, 0), vgetq_lane_s32(cut, 1), vgetq_lane_s32(cut, 2), vgetq_lane_s32(cut, 3),
        vgetq_lane_u32(cut_unsigned, 0), vgetq_lane_u32(cut_unsigned, 1), vgetq_lane_u32(cut_unsigned, 2), vgetq_lane_u32(cut_unsigned, 3),
        (long)vgetq_lane_s64(vcvtq_s64_f64(nan), 0), (unsigned long)vgetq_lane_u64(vcvtq_u64_f64(vdupq_n_f64(67.9)), 1));
    int back[7];
    to_ints(back, o, 7);
    printf("%d %d %d %d %d\n", back[0], back[1], back[2], back[4], back[6]);
    return 0;
}
