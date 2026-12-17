#include "shapes.h"
int printf(const char *format, ...);
int main(void) {
    struct one o = { 66 };
    struct odd d = { { 1, 2, 3 } };
    struct twelve t = { 10, 20, 30 };
    struct pair p = { 60, 7 };
    struct mixed m = { 1.5, 21 };
    struct vec v = { 1, 2, 3 }, w = { 0.5, 0.25, 0.125 };
    struct quad q = { 1, 2, 3, 4 };
    struct big b = { { 5, 4, 3, 2, 1 } };
    o = one_next(o);
    d = odd_rotate(d);
    t = twelve_sum(t, 7);
    p = pair_swap(p);
    m = mixed_scale(m, 4);
    v = vec_add(v, w);
    q = quad_reverse(q);
    struct halves h = { 1.25, 2.5, 3.75 };
    h = rotate_halves(h, 0.5);
    printf("%.2f %.2f %.2f\n", (double)h.x, (double)h.y, (double)h.z);
    struct big shifted = big_shift(b, 10);
    long many = crowded(1, 2, 3, 4, 5, 6, 7, p, v, shifted, 9);
    double real = floats(1, 2, 3, 4, 5, 6, 7, v, q, 0.5f);
    printf("%d %d%d%d %d %d %d %ld %ld %.1f %d\n", o.x, d.c[0], d.c[1], d.c[2], t.a, t.b, t.c, p.a, p.b, m.d, m.i);
    printf("%.3f %.3f %.3f %.0f%.0f%.0f%.0f %ld %ld %ld %ld %.4f\n", v.x, v.y, v.z, q.a, q.b, q.c, q.d, shifted.v[4], b.v[4], many, (long)sizeof(struct mixed), real);
    return (int)(many % 200);
}
