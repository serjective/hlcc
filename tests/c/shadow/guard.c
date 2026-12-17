int printf(const char *, ...);
void *memcpy(void *, const void *, unsigned long);
void *memset(void *, int, unsigned long);

int guard_setup(void);
int guard_wrong(void);

/* The compiler must not know where the access goes. */
static volatile long far;

__attribute__((noinline)) static void touch(char *bytes, long at) { bytes[at] = 67; }
__attribute__((noinline)) static long read_at(long *numbers, long at) { return numbers[at]; }

__attribute__((noinline)) static int ten_bytes(long at) {
    char name[10];
    memset(name, 0, sizeof name);
    touch(name, at);
    return name[0];
}
__attribute__((noinline)) static long two_arrays(long at) {
    long first[4] = { 1, 2, 3, 4 };
    long second[4] = { 5, 6, 7, 8 };
    return read_at(first, at) + read_at(second, 0) + first[far & 3];
}
__attribute__((noinline)) static long afterwards(void) {
    long room[40];
    for (int at = 0; at < 40; at++) room[at] = at;
    long sum = 0;
    for (int at = 0; at < 40; at++) sum += read_at(room, at);
    return sum;
}
__attribute__((noinline)) static void copies(long size) {
    char from[16] = "kumasi to accra";
    char to[16];
    memcpy(to, from, size);
    touch(to, 0);
}

__attribute__((noinline)) static int taken(long size, long at) {
    char *bytes = __builtin_alloca(size);
    memset(bytes, 0, size);
    touch(bytes, at);
    return bytes[0];
}
__attribute__((noinline)) static long taken_in_a_loop(long size, long at) {
    long sum = 0;
    for (int turn = 0; turn < 3; turn++) {
        long numbers[size];
        for (long each = 0; each < size; each++) numbers[each] = each;
        sum += read_at(numbers, at);
    }
    return sum;
}

static char town[10];
long prices[4] = { 6, 7, 60, 7 };
static const short weights[3] = { 1, 2, 3 };
__attribute__((noinline)) static long weigh(const short *table, long at) { return table[at]; }

__attribute__((noinline)) static void run(void) {
    ten_bytes(0); ten_bytes(9);
    printf("inside %d\n", guard_wrong());
    ten_bytes(10);
    printf("one past ten bytes %d\n", guard_wrong());
    ten_bytes(13); ten_bytes(-1); ten_bytes(40);
    printf("further and before %d\n", guard_wrong());
    two_arrays(3);
    printf("the last of four %d\n", guard_wrong());
    two_arrays(4); two_arrays(-1);
    printf("past and before four %d\n", guard_wrong());
    printf("afterwards %ld %d\n", afterwards(), guard_wrong());
    copies(16);
    printf("a whole copy %d\n", guard_wrong());
    copies(17);
    printf("a copy too long %d\n", guard_wrong() != 0);
    taken(far + 20, 0); taken(far + 20, 19);
    printf("inside what was taken %ld %d\n", taken_in_a_loop(far + 5, 4), guard_wrong());
    taken(far + 20, 20); taken(far + 20, -1); taken_in_a_loop(far + 5, 5);
    printf("past and before what was taken %d\n", guard_wrong());
    printf("afterwards again %ld %d\n", afterwards(), guard_wrong());
    touch(town, 9);
    long sum = read_at(prices, 3) + weigh(weights, 2);
    printf("inside the module's variables %ld %d\n", sum, guard_wrong());
    touch(town, 10); touch(town, 12);
    sum = read_at(prices, 4) + weigh(weights, 3);
    printf("past their ends %d\n", guard_wrong());
}

__attribute__((no_sanitize("address", "kernel-address"))) int main(void) {
    if (!guard_setup()) { printf("no map\n"); return 1; }
    run();
    return 0;
}
