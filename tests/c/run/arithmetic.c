static unsigned mix(unsigned h, unsigned v) { return (h ^ v) * 0x01000193u; }
static int narrow(int x) { char c = x; unsigned char u = x; short s = x; return c + u + s; }
static long widen(int a, unsigned b) { long x = a; long y = b; return x * 3 + y; }
int main(void) {
    unsigned h = 0x811c9dc5u;
    int values[8];
    values[0] = 0; values[1] = 1; values[2] = -1; values[3] = 67;
    values[4] = 300; values[5] = -128; values[6] = 65535; values[7] = 2147483647;
    for (int i = 0; i < 8; i++) {
        int v = values[i];
        h = mix(h, (unsigned)narrow(v));
        h = mix(h, (unsigned)(v >> 3));
        h = mix(h, (unsigned)v >> 3);
        h = mix(h, (unsigned)(v % 7));
        h = mix(h, (unsigned)(v / 5));
        h = mix(h, (unsigned)widen(v, (unsigned)v));
        h = mix(h, v < 0u);
        h = mix(h, v < 0);
        h = mix(h, (unsigned)(v & 0xff) | ((unsigned)v << 8));
        h = mix(h, ~(unsigned)v);
        unsigned char u = v;
        u += 200;
        short s = v;
        s *= 3;
        h = mix(h, u);
        h = mix(h, (unsigned)s);
        _Bool b = v;
        h = mix(h, b);
        long big = (long)v << 20;
        h = mix(h, (unsigned)(big >> 9));
        h = mix(h, (unsigned)sizeof(big) + (unsigned)sizeof(values));
    }
    return (int)(h % 251u);
}
