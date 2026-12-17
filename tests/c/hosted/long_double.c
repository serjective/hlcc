#include <math.h>
#include <stdarg.h>
#include <stdio.h>

static long double table[3] = { 1.5L, -67.25L, 0.0L };
static long double tiny = 4.9406564584124654e-324L;
struct holder { char tag; long double value; int after; };

static long double scale(long double value, int by) { return value * by + table[0]; }
static long double total(int count, ...) {
    va_list list;
    va_start(list, count);
    long double sum = 0;
    for (int index = 0; index < count; index++) {
        sum += va_arg(list, long double);
        sum += va_arg(list, int);
    }
    va_end(list);
    return sum;
}

int main(void) {
    long double a = 67.0L, b = 0.25L;
    struct holder held = { 'k', 3.5L, 7 };
    double narrowed = (double)(a / 4 - b);
    long widened = (long)(scale(a, 2) + held.value);
    long double many = total(9, 1.0L, 1, 2.0L, 2, 3.0L, 3, 4.0L, 4, 5.0L, 5, 6.0L, 6, 7.0L, 7, 8.0L, 8, 9.5L, 9);
    printf("%d %d %d %g %ld %.2Lf %.1Lf %d\n", (int)sizeof(long double), a > b, isnan(a) + isinf(b) + (int)isfinite(narrowed), narrowed, widened,
        table[1] * 2, many, tiny > 0 && (double)tiny == 4.9406564584124654e-324);
    printf("%.3Lf %.1Lf %d %d\n", sqrtl(a * a), fabsl(table[1]) + held.after, (int)(held.value + (long double)held.tag), table[2] == 0);
    return 0;
}
