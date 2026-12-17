#define EMPTY
#define SUM(n, ...) (n __VA_OPT__(+ (__VA_ARGS__)))
#define ARGUMENTS(...) 60 __VA_OPT__(, __VA_ARGS__)
#define NAME(...) accra ## __VA_OPT__(_more)
#define MESSAGE(x, ...) #__VA_OPT__(x ## x)
static_assert(SUM(67) == 67 && SUM(67, EMPTY) == 67 && SUM(60, 7) == 67);
static_assert(sizeof(MESSAGE(k,1)) == 3 && sizeof(MESSAGE(k)) == 1);

int main(void) {
    int NAME()[] = { ARGUMENTS() };
    int NAME(1)[] = { ARGUMENTS(3, 4) };
    return sizeof accra != sizeof(int) || accra[0] + accra_more[1] + accra_more[2] != 67;
}
