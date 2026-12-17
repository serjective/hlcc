#include <stdarg.h>
#include <stdio.h>
#include <string.h>
struct small { int a; char b; };
struct big { long x[4]; };
static double mix(int count, ...) {
    va_list ap, again;
    va_start(ap, count);
    va_copy(again, ap);
    double total = 0;
    for (int i = 0; i < count; i++) {
        total += va_arg(ap, int);
        total += va_arg(ap, double);
        struct small s = va_arg(ap, struct small);
        struct big b = va_arg(ap, struct big);
        total += s.a + s.b + b.x[3];
        total += strlen(va_arg(ap, const char *));
        total += va_arg(ap, long);
    }
    total += va_arg(again, int) * 1000;
    va_end(again);
    va_end(ap);
    return total;
}
static int show(char *out, const char *format, ...) {
    va_list ap;
    va_start(ap, format);
    int n = vsnprintf(out, 128, format, ap);
    va_end(ap);
    return n;
}
struct pair_f { float x, y; };
struct triple_d { double a, b, c; };
#define SUM(first, rest...) hfa(first, ##rest)
static double hfa(int count, ...) {
    va_list ap;
    va_start(ap, count);
    double total = 0;
    for (int i = 0; i < count; i++) {
        struct pair_f p = va_arg(ap, struct pair_f);
        struct triple_d t = va_arg(ap, struct triple_d);
        total += p.x * 2 + p.y + t.a + t.b * 10 + t.c * 100 + va_arg(ap, double);
    }
    va_end(ap);
    return total;
}
int main(void) {
    struct pair_f pf = { 1.5f, 2.5f };
    struct triple_d td = { 1.0, 2.0, 3.0 };
    printf("%g %g\n", SUM(3, pf, td, 0.5, pf, td, 0.25, pf, td, 0.125), SUM(0));
    struct small s = { 5, 2 };
    struct big b = { { 1, 2, 3, 40 } };
    char text[128];
    double got = mix(3, 1, 0.5, s, b, "kofi", 100L, 2, 1.5, s, b, "ama", 200L, 3, 2.5, s, b, "yaw", 300L);
    int n = show(text, "%d %s %.2f %ld %c %d %d %d %d %d %g %g %g %g %g %g %g %g %g", 67, "esi", got, 1L << 40, 'x', 1, 2, 3, 4, 5, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.5);
    printf("%s (%d)\n", text, n);
    return 0;
}
