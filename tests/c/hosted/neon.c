#include <arm_neon.h>
#include <stdio.h>
#include <string.h>

static void show8(const char *name, uint8x16_t v) {
    unsigned char bytes[16];
    vst1q_u8(bytes, v);
    printf("%-6s", name);
    for (int i = 0; i < 16; i++) printf(" %02x", bytes[i]);
    printf("\n");
}
static uint8x16_t times_two(uint8x16_t v) {
    uint8x16_t carry = vreinterpretq_u8_s8(vshrq_n_s8(vreinterpretq_s8_u8(v), 7));
    return veorq_u8(vshlq_n_u8(v, 1), vandq_u8(carry, vdupq_n_u8(0x1d)));
}
int main(void) {
    unsigned char in[32], out[16];
    uint64_t words[2] = { 0x0123456789abcdefULL, 0xfedcba9876543210ULL }, back[2];
    for (int i = 0; i < 32; i++) in[i] = (unsigned char)(i * 37 + 11);
    uint8x16_t a = vld1q_u8(in), b = vld1q_u8(in + 16);
    show8("two", times_two(a));
    show8("tbl", vqtbl1q_u8(a, vandq_u8(b, vdupq_n_u8(0x1f))));
    show8("pmul", vreinterpretq_u8_p8(vmulq_p8(vreinterpretq_p8_u8(a), vreinterpretq_p8_u8(b))));
    show8("halves", vcombine_u8(vget_high_u8(a), vget_low_u8(b)));
    show8("cmp", vcgtq_u8(a, b));
    show8("bsl", vbslq_u8(vcltq_u8(a, b), a, b));
    show8("max", vmaxq_u8(a, b));
    show8("arith", vsubq_u8(vaddq_u8(a, b), vmulq_u8(a, vdupq_n_u8(3))));
    uint8x8x2_t pair = { { vget_low_u8(a), vget_high_u8(a) } };
    uint8x8_t looked = vtbl2_u8(pair, vshr_n_u8(vget_low_u8(b), 3));
    vst1_u8(out, looked);
    printf("tbl2  ");
    for (int i = 0; i < 8; i++) printf(" %02x", out[i]);
    uint64x2_t w = veorq_u64(vld1q_u64(words), vdupq_n_u64(0x67));
    w = vaddq_u64(w, vshlq_n_u64(w, 3));
    vst1q_u64(back, w);
    int32x4_t q = vsetq_lane_s32(-67, vdupq_n_s32(5), 2);
    printf("\n%llx %llx %d %d %u\n", (unsigned long long)back[0], (unsigned long long)back[1], vgetq_lane_s32(vnegq_s32(q), 2), vgetq_lane_s32(q, 0),
        vgetq_lane_u32(vceqq_s32(q, vdupq_n_s32(5)), 1));
    return 0;
}
