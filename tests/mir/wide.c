#include <stdio.h>

unsigned widened_sum(const unsigned char *bytes);
long signed_sum(const signed char *bytes);
void wide_arithmetic(const unsigned *one, const unsigned *two, unsigned *out);
void narrowed(const unsigned *from, unsigned char *out);
unsigned halves(const unsigned *from, unsigned *out);
unsigned carried(const unsigned char *bytes, long vectors);

int main(void) {
    int wrong = 0;
    unsigned char bytes[32];
    signed char small[8];
    unsigned one[16], two[16], out[16], swapped[8];
    unsigned sum = 0, later = 0;
    for (int i = 0; i < 32; i++) bytes[i] = (unsigned char)(i * 29 + 167);
    for (int i = 0; i < 16; i++) sum += bytes[i];
    for (int i = 0; i < 32; i++) later += bytes[i];
    wrong += widened_sum(bytes) != sum;
    long signed_total = 0;
    for (int i = 0; i < 8; i++) { small[i] = (signed char)(i * 41 - 120); signed_total += small[i]; }
    wrong += signed_sum(small) != signed_total;
    for (int i = 0; i < 16; i++) { one[i] = 0x10000u * (unsigned)i + 67; two[i] = 0xfffffff0u + (unsigned)i; }
    wide_arithmetic(one, two, out);
    for (int i = 0; i < 16; i++) wrong += out[i] != (one[i] + two[i]) * 3;
    unsigned char cut[16];
    narrowed(one, cut);
    for (int i = 0; i < 16; i++) wrong += cut[i] != (unsigned char)one[i];
    narrowed(two, cut);
    for (int i = 0; i < 16; i++) wrong += cut[i] != (unsigned char)two[i];
    unsigned picked = halves(one, swapped);
    for (int i = 0; i < 4; i++) wrong += swapped[i] != one[i + 4] || swapped[i + 4] != one[i];
    wrong += picked != one[6] + one[6];
    wrong += carried(bytes, 4) != later || carried(bytes, 0) != 0 || carried(bytes, 2) != sum;
    printf("wide: %d wrong\n", wrong);
    return wrong;
}
