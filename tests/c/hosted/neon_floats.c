#include <arm_neon.h>
#include <stdio.h>
int main(void) {
    float a[8] = { 1, 2, 3, 4, 5, 6, 7, 8 }, b[4] = { 0.5f, -1.5f, 2.5f, -3.5f }, out[4];
    float32x4_t x = vld1q_f32(a), y = vld1q_f32(b);
    float32x4_t r = vmlaq_f32(vmulq_n_f32(x, 2.0f), vabsq_f32(y), vdupq_n_f32(3.0f));
    r = vbslq_f32(vcgtq_f32(y, vdupq_n_f32(0.0f)), r, vnegq_f32(r));
    r = vdivq_f32(vsubq_f32(r, vld1q_f32(a + 4)), vdupq_n_f32(0.5f));
    vst1q_f32(out, r);
    float64x2_t d = vaddq_f64(vdupq_n_f64(33.25), vsetq_lane_f64(0.25, vdupq_n_f64(0.5), 1));
    uint32x4_t bits = vreinterpretq_u32_f32(vcombine_f32(vget_high_f32(x), vget_low_f32(x)));
    printf("%g %g %g %g | %g %g | %08x %g\n", out[0], out[1], out[2], out[3], vgetq_lane_f64(d, 0) * 2, vgetq_lane_f64(d, 1) * 2, vgetq_lane_u32(bits, 0), vgetq_lane_f32(vreinterpretq_f32_u32(bits), 3));
    return 0;
}
