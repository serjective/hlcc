#include <stdarg.h>

typedef unsigned __int128 U;
typedef __int128 I;
typedef _BitInt(9) Small;
typedef unsigned _BitInt(33) Large;

static U wide(void) { return ((U)67 << 64) + 23; }

#ifdef DRIVER
int anonymous(...);
int named(int, ...);

int main(void) {
    U x = wide();
    int result = anonymous((Small)-67, x, (Large)4294967297ULL, ~x, 23, -(I)x, 67);
    if (result) return result;
    return named(1, x, 2, 3, 4, -(I)x, 5, ~x, 67);
}
#else
int anonymous(...) {
    va_list args, copy;
    va_start(args);
    Small s = va_arg(args, Small);
    va_copy(copy, args);
    U first = va_arg(args, U);
    Large n = va_arg(args, Large);
    U second = va_arg(args, U);
    int marker = va_arg(args, int);
    I third = va_arg(args, I);
    int last = va_arg(args, int);
    va_end(args);
    U again = va_arg(copy, U);
    Large next = va_arg(copy, Large);
    va_end(copy);
    if (s != -67 || n != 4294967297ULL) return 1;
    if (first != wide() || second != ~wide() || third != -(I)wide()) return 2;
    if (marker != 23 || last != 67) return 3;
    if (again != first || next != n) return 4;
    return 0;
}

int named(int key, ...) {
    va_list args;
    va_start(args);
    U first = va_arg(args, U);
    int a = va_arg(args, int);
    int b = va_arg(args, int);
    int c = va_arg(args, int);
    // On AAPCS64 only one general register remains. The entire next
    // argument belongs on the stack, as do the following arguments.
    I second = va_arg(args, I);
    int d = va_arg(args, int);
    U third = va_arg(args, U);
    int last = va_arg(args, int);
    va_end(args);
    if (first != wide() || second != -(I)wide() || third != ~wide()) return 5;
    if (key != 1 || a != 2 || b != 3 || c != 4 || d != 5 || last != 67) return 6;
    return 0;
}
#endif
