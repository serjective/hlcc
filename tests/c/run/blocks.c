struct Odd { char bytes[13]; };
struct Pair { long first; double second; };
struct Wide { long words[9]; };
static struct Odd odd_from(int seed) {
    struct Odd made;
    for (int at = 0; at < 13; at++) made.bytes[at] = (char)(seed + at * 3);
    return made;
}
static int copies(void) {
    struct Odd first = odd_from(5), second;
    struct Odd *again = &second;
    second = first;
    second = *again;
    struct Pair pair = { 60, 7.0 }, other = pair;
    struct Wide wide, same;
    for (int at = 0; at < 9; at++) wide.words[at] = at * 1000003L;
    same = wide;
    struct { char letters[7]; } word = { "labadi" }, text_copy = word;
    const char *text = text_copy.letters;
    int sum = 0;
    for (int at = 0; at < 13; at++) sum += second.bytes[at];
    for (int at = 0; at < 9; at++) sum += (int)(same.words[at] % 7);
    return sum + (int)other.first + (int)other.second + text[5] + text[6];
}
static int fills(void) {
    unsigned char plain[21] = { 0 }, marked[11] = { 0x5a, 0x5a, 0x5a };
    long zeros[5] = { 0 };
    struct Wide cleared = { { 0 } };
    marked[10] = (unsigned char)(cleared.words[8] + 0x5a);
    int sum = 0;
    for (int at = 0; at < 21; at++) sum += plain[at];
    for (int at = 0; at < 11; at++) sum += marked[at];
    for (int at = 0; at < 5; at++) sum += (int)zeros[at];
    return sum;
}
static long fields(unsigned word, unsigned long wide) {
    long a = (word >> 7) & 0xff;
    long b = (word >> 15) & 0xff;
    long c = (int)((word >> 23) & 0x1ff);
    long top = (word >> 28) & 0xff;
    long far = (long)((wide >> 40) & 0xffff);
    long last = (long)((wide >> 60) & 0xff);
    long low = (long)(word & 0x7f);
    long shifted = (long)(int)(word >> 9);
    long most = (long)(wide & 0x7ffffffffffffffful) % 23;
    return a + b * 3 + c * 5 + top * 7 + far * 11 + last * 13 + low * 17 + shifted % 19 + most;
}
static int expected(int trap, long count, const char *name) {
    int result = 0;
    if (__builtin_expect(trap != 0, 0)) result += 1;
    if (__builtin_expect(!!(count > 3), 1)) result += 2;
    if (!(count > 100)) result += 4;
    if (!!name) result += 8;
    if (!(trap == 0) == (count != 0)) result += 16;
    while (__builtin_expect(count-- > 0, 1)) result += 32;
    return result;
}
int main(void) {
    int result = 0;
    if (copies() == 496) result += 1;
    if (fills() == 360) result += 2;
    if (fields(0xdeadbeefu, 0xfedcba9876543210ul) == 626376) result += 4;
    if (expected(0, 5, "adabraka") == 174 && expected(9, 0, 0) == 5) result += 60;
    return result;
}
