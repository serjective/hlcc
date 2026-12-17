#include <limits.h>
#include <stdckdint.h>

typedef __int128 I;
typedef unsigned __int128 U;

static_assert(__STDC_VERSION_STDCKDINT_H__ == 202311L);

int main(void) {
    U max = ~(U)0, top = (U)1 << 127, base = (U)1 << 64, u;
    I min = (I)top, high = (I)(top - 1), i;
    static_assert(_Generic(ckd_add(&u, 1, 2), bool: 1, default: 0));

    if (!ckd_add(&u, max, 1) || u != 0) return 1;
    if (ckd_add(&i, max, min) || i != high) return 2;
    if (!ckd_sub(&i, min, 1) || i != high) return 3;
    if (ckd_sub(&u, high, min) || u != max) return 4;
    if (!ckd_sub(&u, 0, max) || u != 1) return 5;

    if (ckd_mul(&u, base - 1, base + 1) || u != max) return 6;
    if (!ckd_mul(&i, max, max) || i != 1) return 7;
    if (!ckd_mul(&i, min, -1) || i != min) return 8;
    if (ckd_mul(&u, min, -1) || u != top) return 9;
    if (!ckd_mul(&u, base, base) || u != 0) return 10;
    if (ckd_mul(&i, min, 0) || i != 0) return 11;
    if (ckd_mul(&u, ULLONG_MAX, ULLONG_MAX) || u != max - 2 * base + 2) return 12;

    long long small;
    if (!ckd_add(&small, max, 1) || small != 0) return 13;
    if (ckd_sub(&small, max, max) || small != 0) return 14;
    if (ckd_mul(&small, (I)LLONG_MIN, 1U) || small != LLONG_MIN) return 15;
    if (!ckd_mul(&small, max, -1) || small != 1) return 16;

    u = max;
    if (!ckd_add(&u, u, 68) || u != 67) return 17;
    volatile unsigned short cells[2] = {};
    int at = 0, a = 66, b = 67;
    if (!ckd_sub(&cells[at++], a++, b++) || cells[0] != USHRT_MAX) return 18;
    if (at != 1 || a != 67 || b != 68) return 19;

    _Atomic(int) operand = 66;
    signed char narrow;
    if (ckd_add(&narrow, operand, 1) || narrow != 67) return 20;
    if (!ckd_mul(&narrow, 67, 2U) || narrow != -122) return 21;
    return 0;
}
