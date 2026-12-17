#include <stdio.h>
#include <string.h>

struct __attribute__((packed)) cedi {
    char mark;
    short pesewas;
    int notes;
    long long total;
    float rate;
    double worth;
    unsigned __int128 wide;
};
__attribute__((noinline)) static void fill(struct cedi *purse, int scale) {
    purse->mark = 'c';
    purse->pesewas = (short)(-67 * scale);
    purse->notes = 670000 * scale;
    purse->total = -6700000000LL * scale;
    purse->rate = 6.7f * (float)scale;
    purse->worth = 0.067 * scale;
    purse->wide = ((unsigned __int128)0x6700 << 64 | 0x67) * (unsigned)scale;
}
__attribute__((noinline)) static long long sum(const struct cedi *purse) {
    return purse->mark + purse->pesewas + purse->notes + purse->total + (long long)(purse->rate * 10) + (long long)(purse->worth * 1000)
        + (long long)(purse->wide >> 64) + (long long)purse->wide;
}
int main(void) {
    char room[sizeof(struct cedi) + 8];
    long long total = 0;
    for (int shift = 0; shift < 8; shift++) {
        struct cedi *purse = (struct cedi *)(room + shift);
        fill(purse, shift + 1);
        total += sum(purse);
        unsigned char bytes[sizeof(struct cedi)];
        memcpy(bytes, purse, sizeof bytes);
        unsigned check = 0;
        for (unsigned index = 0; index < sizeof bytes; index++) check = check * 31 + bytes[index];
        printf("%d: %lld %u\n", shift, sum(purse), check);
    }
    printf("size %d total %lld\n", (int)sizeof(struct cedi), total);
    return 0;
}
