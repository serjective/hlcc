typedef _BitInt(9) Small;
typedef unsigned _BitInt(33) Large;
typedef unsigned _BitInt(1) Flag;
struct Bits { Small x; Large y; };
struct Fields {
    unsigned _BitInt(9) a:7;
    Small b:9;
    unsigned _BitInt(17) c:17;
    Small d:9;
    Large e:33;
};
struct __attribute__((packed)) Packed {
    unsigned char tag:7;
    unsigned _BitInt(64) middle:63;
    Small tail:9;
};
struct Pair { struct Fields left; struct Packed right; };
#ifdef DRIVER
extern Small dec(Small);
extern Large inc(Large);
extern Flag flip(Flag);
extern struct Bits swap_sign(struct Bits);
extern struct Fields transform(struct Fields);
extern struct Packed update(struct Packed);
extern struct Pair combine(struct Pair);
int main(void) {
    for (int i = -255; i <= 255; ++i) {
        if (dec((Small)i) != i - 1) return 1;
    }
    if (inc(8589934591ULL) != 0 || inc(4294967296ULL) != 4294967297ULL) return 2;
    if (flip(1) || !flip(0)) return 3;
    struct Bits r = swap_sign((struct Bits){-67, 4294967296ULL});
    if (r.x != 67 || r.y != 4294967296ULL) return 4;
    struct Fields f = { 67, -256, 65537, 255, 4294967296ULL };
    struct Fields g = transform(f);
    if (g.a != 68 || g.b != -255 || g.c != 65536 || g.d != -255 || g.e != 4294967297ULL) return 5;
    struct Packed p = { 67, 0x456789abcdef0123ULL, -67 };
    struct Packed q = update(p);
    if (q.tag != 68 || q.middle != 0x456789abcdef0124ULL || q.tail != 67) return 6;
    struct Pair both = combine((struct Pair){ f, p });
    if (both.left.e != g.e || both.left.b != g.b || both.right.middle != q.middle || both.right.tail != 67) return 7;
    return 0;
}
#else
Small dec(Small x) { return x - 1; }
Large inc(Large x) { return x + 1; }
Flag flip(Flag x) { return !x; }
struct Bits swap_sign(struct Bits b) { b.x = -b.x; return b; }
struct Fields transform(struct Fields f) {
    f.a++;
    f.b++;
    f.c ^= 1;
    f.d = -f.d;
    f.e++;
    return f;
}
struct Packed update(struct Packed p) {
    p.tag++;
    p.middle++;
    p.tail = -p.tail;
    return p;
}
struct Pair combine(struct Pair pair) {
    pair.left = transform(pair.left);
    pair.right = update(pair.right);
    return pair;
}
#endif
