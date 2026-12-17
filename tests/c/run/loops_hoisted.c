static int scale = 3;
static int limit = 5;
static int written;

__attribute__((noinline)) static long efua(long a, long b, int rounds) {
    long sum = 0;
    for (int i = 0; i < rounds; i++) {
        sum += a * b + scale;
        written = written + 1;
        sum += written;
    }
    return sum;
}

__attribute__((noinline)) static long nested(long a, long b, int rows, int columns) {
    long sum = 0;
    for (int row = 0; row < rows; row++) {
        for (int column = 0; column < columns; column++) sum += a * b * limit + row;
    }
    return sum;
}

// The product overflows when the loop is skipped. Hoisting it must preserve defined behavior
// on that path.
__attribute__((noinline)) static int never(int a, int b, int rounds) {
    int sum = 1;
    for (int i = 0; i < rounds; i++) sum += a * b;
    return sum;
}

int main(void) {
    volatile long two = 2;
    volatile int big = 0x7fffffff;
    long first = efua(two, 3, 3);
    long second = nested(two, 1, 2, 3);
    return (int)(first + second - 30) + never(big, big, 0);
}
