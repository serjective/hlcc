struct Cloth { int strips[6]; long weight; };
static int calls_made;
static inline __attribute__((always_inline)) int always(int value) { return value * 2 + 1; }
static __attribute__((noinline)) int never(int value) { calls_made++; return value - 3; }
static int ways(int value) {
    if (value < 0) return -value;
    if (value > 100) return 100;
    switch (value) {
    case 3: return 30;
    case 4: return 41;
    case 5: return 52;
    case 6: return 63;
    }
    return value;
}
static long once(int seed, int rounds) {
    long kept[8];
    for (int at = 0; at < 8; at++) kept[at] = seed + at;
    long sum = 0;
    for (int round = 0; round < rounds; round++) {
        for (int at = 0; at < 8; at++) { kept[at] += round; sum += kept[at]; }
    }
    return sum;
}
static struct Cloth woven(int first) {
    struct Cloth cloth;
    for (int at = 0; at < 6; at++) cloth.strips[at] = first + at;
    cloth.weight = first * 10L;
    return cloth;
}
static void into(int *where, int amount) { *where += amount; }
static int down(int count) { return count == 0 ? 7 : down(count - 1) + 1; }
static int pointed(int value) { return value + 1; }
static int many(int start) {
    int total = always(start);
    for (int round = 0; round < 3; round++) {
        total += always(round) + ways(round + 3);
        into(&total, round);
    }
    total += ways(-4) + ways(400) + ways(50);
    return total;
}
int main(void) {
    int (*through)(int) = pointed;
    int result = 0;
    if (many(1) == 292) result += 1;
    if (once(5, 3) == 236) result += 2;
    struct Cloth cloth = woven(4);
    if (cloth.strips[0] + cloth.strips[5] + cloth.weight == 53) result += 4;
    if (never(10) == 7 && never(always(2)) == 2 && calls_made == 2) result += 8;
    if (down(5) == 12 && through(9) == 10 && pointed(1) == 2) result += 52;
    return result;
}
