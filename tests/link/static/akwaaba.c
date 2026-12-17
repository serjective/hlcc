long write_out(const char *bytes, long count);
int kente_total(void);
extern int kente_stripes[];
extern const char *const kente_names[];

static char line[64];
static int filled;
int weavers = 67;
static int (*const counted)(void) = kente_total;

static void put(const char *text) {
    while (*text) line[filled++] = *text++;
}
static void put_number(int value) {
    char digits[12];
    int count = 0;
    do { digits[count++] = (char)('0' + value % 10); value /= 10; } while (value);
    while (count) line[filled++] = digits[--count];
}
int main(void) {
    put(kente_names[1]);
    put(" ");
    put_number(counted());
    put(" ");
    put_number(kente_stripes[2] + weavers);
    put("\n");
    write_out(line, filled);
    return counted() == 134 && filled == 16 ? 67 : 1;
}
