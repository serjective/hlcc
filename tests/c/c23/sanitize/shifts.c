int printf(const char *, ...);
struct location { const char *file; unsigned line, column; };
struct type { unsigned short kind, info; char name[]; };
struct shift { struct location at; struct type *left, *right; };
typedef unsigned __int128 Wide;
typedef unsigned _BitInt(9) U;
typedef _BitInt(9) S;

__attribute__((no_sanitize("shift")))
void __ubsan_handle_shift_out_of_bounds(struct shift *d, void *l, void *r) {
    if ((d->left->info >> 1) == 7) {
        Wide n = *(Wide *)l;
        printf("%s %lu:%lu by %s ", d->left->name, (unsigned long)(n >> 64), (unsigned long)n, d->right->name);
    } else {
        printf("%s %ld by %s ", d->left->name, (long)l, d->right->name);
    }
    if (d->right->info == 14) {
        Wide n = *(Wide *)r;
        printf("%lu:%lu\n", (unsigned long)(n >> 64), (unsigned long)n);
    } else {
        printf("%ld\n", (long)r);
    }
}

int main(void) {
    volatile S x = 1;
    volatile U y = 67;
    volatile long large = 65536;
    volatile int edge = 8;
    volatile _BitInt(7) negative = -1;
    volatile Wide huge = ((Wide)1 << 64) + 3;

    S safe = x << (edge - 1);
    U top = (U)1 << edge;
    if (safe != 128 || top != 256) return 1;
    x <<= edge;
    y >>= edge + 1;
    y = 67;
    y <<= large++;
    if (large != 65537) return 2;
    y = (U)3 >> negative;
    y = (U)5 << huge;

    // An ordinary narrow bit-field promotes to int. A bit-precise
    // field keeps its declared integer type, independent of field width.
    struct { unsigned a:3; S b:3; U c:3; } fields = { 1, 1, 1 };
    fields.a <<= edge;
    fields.b <<= edge;
    fields.c <<= edge;
    fields.a = 1;
    fields.a <<= 31;
    volatile unsigned _BitInt(65) bit = (unsigned _BitInt(65))1 << 64;
    volatile _BitInt(100) big = (_BitInt(100))1 << 98;
    bit >>= 65;
    big <<= 1;
    bit = 67;
    bit <<= (unsigned _BitInt(100))huge;
    return 0;
}
