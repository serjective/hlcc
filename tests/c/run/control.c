static int fib(int n) { return n < 2 ? n : fib(n - 1) + fib(n - 2); }
static int gcd(int a, int b) { while (b != 0) { int t = a % b; a = b; b = t; } return a; }
static int collatz(long n) {
    int steps = 0;
    while (n != 1) {
        if (n % 2 == 0) n /= 2; else n = n * 3 + 1;
        steps++;
    }
    return steps;
}
static int calls;
static int touch(int value) { calls++; return value; }
int main(void) {
    int total = fib(20) % 1000 + gcd(6700, 469) + collatz(67);
    for (int i = 0; i < 50; i++) {
        if (i % 3 == 0) continue;
        if (i > 40) break;
        int j = i;
        do { total += j & 1; j >>= 1; } while (j);
    }
    if (touch(0) && touch(1)) total += 1000;
    if (touch(1) || touch(1)) total += 3;
    if (!(touch(0) || touch(0))) total += 5;
    total += calls * 7;
    for (;;) { total -= 2; if (total % 5 == 0) break; }
    return total % 251;
}
