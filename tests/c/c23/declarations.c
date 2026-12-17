#include <stdarg.h>

#if __STDC_VERSION__ != 202311L
#error wrong language version
#elifdef __STDC__
static_assert(0b100'0011 == 67);
#else
#error missing __STDC__
#endif

constexpr int k = 33;
constexpr auto n = k * 2 + 1;
static_assert(n == 67);
constexpr int *p = nullptr;
struct rec { alignas(16) int x; int y; };
constexpr struct rec a = { 20, 47 };
static_assert(a.x + a.y == n);
static_assert(alignof(struct rec) == 16);
static_assert(_Generic(u8'x', unsigned char: 1, default: 0));
auto pi = 3.0;

int first(...) {
    va_list ap;
    va_start(ap);
    auto v = va_arg(ap, int);
    va_end(ap);
    return v;
}

int main(void) {
    constexpr int local = n;
    auto q = &local;
    static_assert(local == 67);
    alignas(double) int b = {};
    constexpr float x = 1.5f;
    constexpr double d = x + 1;
    typeof_unqual(local) copy = local;
    copy += b;
    return p != nullptr || first(*q) != 67 || pi != 3 || d != 2.5 || copy != 67;
}
