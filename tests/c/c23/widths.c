int printf(const char *, ...);

#define CHECK(N) do { \
    typedef unsigned _BitInt(N) U; \
    typedef _BitInt(N) S; \
    volatile U x = (U)seed; \
    volatile S y = (S)(-1); \
    U z = (U)(x * (U)67 + (U)3); \
    x += z; \
    z ^= (U)~x; \
    printf("%d %llu %llu %lld %d\n", N, (unsigned long long)x, \
           (unsigned long long)(z >> (N-2)), (long long)y, (int)sizeof(U)); \
} while (0)

int main(void) {
    unsigned long long seed = 0x1122334455667788ULL;
    CHECK(2); CHECK(3); CHECK(4); CHECK(5); CHECK(6); CHECK(7); CHECK(8);
    CHECK(9); CHECK(10); CHECK(11); CHECK(12); CHECK(13); CHECK(14); CHECK(15); CHECK(16);
    CHECK(17); CHECK(18); CHECK(19); CHECK(20); CHECK(21); CHECK(22); CHECK(23); CHECK(24);
    CHECK(25); CHECK(26); CHECK(27); CHECK(28); CHECK(29); CHECK(30); CHECK(31); CHECK(32);
    CHECK(33); CHECK(34); CHECK(35); CHECK(36); CHECK(37); CHECK(38); CHECK(39); CHECK(40);
    CHECK(41); CHECK(42); CHECK(43); CHECK(44); CHECK(45); CHECK(46); CHECK(47); CHECK(48);
    CHECK(49); CHECK(50); CHECK(51); CHECK(52); CHECK(53); CHECK(54); CHECK(55); CHECK(56);
    CHECK(57); CHECK(58); CHECK(59); CHECK(60); CHECK(61); CHECK(62); CHECK(63); CHECK(64);
    return 0;
}
