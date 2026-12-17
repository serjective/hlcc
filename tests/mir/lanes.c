#include <stdio.h>
#include <string.h>

void sums(const unsigned char *bytes, const unsigned short *shorts, const unsigned *ints, const unsigned long *longs, unsigned long *out);
unsigned long picks(const unsigned char *bytes, const unsigned short *shorts, const unsigned *ints, const unsigned long *longs, const void *floats, void *out);

int main(void) {
    int wrong = 0;
    unsigned char bytes[16];
    unsigned short shorts[8];
    unsigned ints[4] = { 0x80000067u, 67, 0x7fffff00u, 0xfffffff0u };
    unsigned long longs[2] = { 0xffffffffffffff67ul, 0x1000 };
    for (int i = 0; i < 16; i++) bytes[i] = (unsigned char)(i * 37 + 67);
    for (int i = 0; i < 8; i++) shorts[i] = (unsigned short)(i * 9001 + 67);
    unsigned long out[5];
    sums(bytes, shorts, ints, longs, out);
    unsigned char byte_sum = 0;
    unsigned short short_sum = 0;
    for (int i = 0; i < 16; i++) byte_sum = (unsigned char)(byte_sum + bytes[i]);
    for (int i = 0; i < 8; i++) short_sum = (unsigned short)(short_sum + shorts[i]);
    wrong += out[0] != byte_sum;
    wrong += out[1] != short_sum;
    wrong += out[2] != (unsigned)(ints[0] + ints[1] + ints[2] + ints[3]);
    wrong += out[3] != longs[0] + longs[1];
    wrong += out[4] != (unsigned)(ints[0] + ints[1]);
    union { float singles[4]; double doubles[2]; } floats;
    floats.doubles[0] = 6.7;
    floats.doubles[1] = -67.25;
    struct { float single; double other; } taken;
    unsigned long picked = picks(bytes, shorts, ints, longs, &floats, &taken);
    wrong += picked != (unsigned long)bytes[13] + shorts[5] + ints[3] + longs[1];
    float third;
    memcpy(&third, (const char *)&floats + 8, 4);
    wrong += memcmp(&taken.single, &third, 4) != 0;
    wrong += taken.other != -67.25;
    printf("lanes: %d wrong\n", wrong);
    return wrong;
}
