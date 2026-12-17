int printf(const char *format, ...);
void *memcpy(void *to, const void *from, unsigned long count);
void *memset(void *to, int byte, unsigned long count);

typedef struct { long first; int second; char third[4]; } Zeynep;

static inline unsigned long read_word(const void *from) { unsigned long word; memcpy(&word, from, sizeof word); return word; }
static inline void copy16(void *to, const void *from) { char through[16]; memcpy(through, from, 16); memcpy(to, through, 16); }

__attribute__((noinline)) static long yaw(const unsigned char *bytes, unsigned char *out, int with) {
    long sum = (long)(read_word(bytes) & 0xff);
    copy16(out, bytes);
    sum += out[15];
    Zeynep z;
    memset(&z, 0, sizeof z);
    z.second = with;
    sum += z.first + z.second + z.third[3];
    char small[8];
    char *back = memset(small, with, sizeof small);
    sum += back[7] == (char)with;
    char *end = (char *)memcpy(small, bytes + 1, 4) + 3;
    sum += *end;
    return sum;
}

int main(void) {
    unsigned char bytes[16], out[16];
    for (int i = 0; i < 16; i++) bytes[i] = (unsigned char)(i + 3);
    volatile int with = 38;
    long got = yaw(bytes, out, with);
    printf("%ld %d %d\n", got, out[0], out[15]);
    return (int)got;
}
