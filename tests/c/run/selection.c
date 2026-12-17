struct Stool { char mark; short legs; int height; long weight; double polish; };
static signed char bytes[8] = { -3, 5, -7, 11, -13, 17, -19, 23 };
static short shorts[8] = { -300, 500, -700, 1100, -1300, 1700, -1900, 2300 };
static int ints[8] = { -30000, 50000, -70000, 110000, -130000, 170000, -190000, 230000 };
static long longs[8] = { -3000000000L, 5, -7, 11, -13, 17, -19, 23 };
static double doubles[4] = { 0.5, 1.5, -2.5, 4.0 };
static long elements(int at) {
    long sum = 0;
    for (int index = at; index < 8; index++) sum += bytes[index] + shorts[index] + ints[index] + longs[index];
    return sum + (long)(doubles[at & 3] * 2);
}
static long around(struct Stool *middle) {
    return middle[-1].height + middle[-1].weight + middle[0].legs + middle[1].mark + (long)middle[1].polish + middle[-2].legs;
}
static int constants(int value, unsigned wide, long far) {
    int count = 0;
    if (value + 4095 == 4162) count++;
    if (value - 4096 == -4029) count++;
    if (value + 0x12000 == 0x12043) count++;
    if (value + 0x12345 == 0x12388) count++;
    if (far + (-0x7fffffffffffffffL - 1) < 0) count++;
    if (value > -1) count++;
    if (value >= -4095) count++;
    if (value < 4096) count++;
    if (wide > 0xfffffffeu) count++;
    if (wide == 0xffffffffu) count++;
    if (far + 0x100000000L == 0x100000043L) count++;
    if ((value & 0x40) != 0) count++;
    if ((value & 0x3c) == 0) count++;
    if ((far & 0xff00ff00ff00ff00L) == 0) count++;
    if ((value | 0x0f0f0f0f) == 0x0f0f0f4f) count++;
    if ((value ^ 0x55) == 0x16) count++;
    return count;
}
static int narrow(unsigned char small, short middle, int whole, unsigned bare) {
    int count = 0;
    unsigned char wrapped = (unsigned char)(small + 200);
    if (wrapped == 11) count++;
    if ((signed char)(small << 1) == -122) count++;
    if ((short)(middle * 3) >> 2 == -5809) count++;
    if (whole / 7 == -9 && whole % 7 == -4) count++;
    if (bare / 7 == 613566747u && bare % 7 == 0) count++;
    if (whole >> 3 == -9 && bare >> 3 == 536870903u) count++;
    if ((unsigned short)middle >> 4 == 3611) count++;
    if ((float)whole == -67.0f && (double)bare == 4294967229.0) count++;
    return count;
}
static int truths(const char *text, long none, _Bool flag) {
    int count = 0;
    if (text) count++;
    if (!none) count++;
    if (flag) count++;
    if (!!flag == 1) count++;
    while (*text) { if (*text == 'o') count++; text++; }
    return count;
}
static int lone(unsigned round) {
    unsigned next = round + 1;
    if (next & 2) return 5;
    return 9;
}
int main(void) {
    static struct Stool stools[4] = { { 1, 3, 40, 500, 1.0 }, { 2, 4, 45, 600, 2.0 }, { 3, 5, 50, 700, 3.0 }, { 4, 6, 55, 800, 9.0 } };
    int result = 0;
    if (elements(0) == -2999858568L && elements(5) == 212145L) result += 1;
    if (around(&stools[2]) == 45 + 600 + 5 + 4 + 9 + 3) result += 2;
    if (constants(67, 0xffffffffu, 67) == 16) result += 4;
    if (narrow(67, -7745, -67, 0xffffffbdu) == 8) result += 8;
    if (truths("osu and labone", 0, 1) == 6 && lone(1) == 5 && lone(3) == 9) result += 52;
    return result;
}
