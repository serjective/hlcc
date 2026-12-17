static const unsigned char lengths[] = { 16, 8, 24, 19 };
struct Stall { short yams; short plantains; int price; };
static const struct Stall market[5] = { { 3, 1, 20 }, { 0, 4, 9 }, { 7, 0, 31 }, { 2, 2, 5 }, { 1, 6, 2 } };
static const signed char steps[] = { 5, -3, 12, -8, 61 };
static int calls_made;
static int changing[4] = { 1, 2, 3, 4 };

static unsigned total(void) {
    unsigned sum = 0;
    for (unsigned at = 0; at < sizeof lengths / sizeof lengths[0]; at++) sum += lengths[at];
    return sum;
}
static long worth(void) {
    long sum = 0;
    for (int at = 0; at < 5; at++) sum += (long)(market[at].yams + market[at].plantains) * market[at].price;
    return sum;
}
static int positive(void) {
    int count = 0, sum = 0;
    for (int at = 0; at < 5; at++) {
        if (steps[at] < 0) continue;
        count++;
        sum += steps[at];
    }
    return count * 1000 + sum;
}
static int squares(void) {
    int sum = 0;
    for (int row = 0; row < 4; row++)
        for (int column = 0; column <= row; column++) sum += lengths[row] * lengths[column] % 7;
    return sum;
}
static int downward(void) {
    int at = 4, sum = 0;
    while (at-- > 0) sum = sum * 3 + lengths[at];
    return sum;
}
static int given(const unsigned char *table, int count) {
    int sum = 0;
    for (int at = 0; at < count; at++) sum += table[at];
    return sum;
}
static int stores(void) {
    int sum = 0;
    for (int at = 0; at < 4; at++) { changing[at] += lengths[at]; sum += changing[at]; }
    return sum;
}
static __attribute__((noinline)) int counted(int value) { calls_made++; return value + 1; }
static int calls(void) {
    int sum = 0;
    for (int at = 0; at < 4; at++) sum += counted(lengths[at]);
    return sum;
}
static unsigned long_run(void) {
    unsigned sum = 0;
    for (unsigned at = 0; at < 100000; at++) sum = sum * 31 + lengths[at & 3];
    return sum;
}
static int how_many = 3;
int main(void) {
    int result = 0;
    if (total() == 67 && worth() == 367) result += 1;
    if (positive() == 3078 && squares() == 31 && downward() == 769) result += 2;
    if (given(lengths, how_many) == 48) result += 4;
    if (stores() == 77 && calls() == 71 && calls_made == 4) result += 8;
    if (long_run() == 2870866040u) result += 16;
    if (stores() == 144 && changing[3] == 42) result += 36;
    return result;
}
