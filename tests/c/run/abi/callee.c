#include "shapes.h"
struct one one_next(struct one v) { v.x += 1; return v; }
struct odd odd_rotate(struct odd v) { struct odd r = { { v.c[1], v.c[2], v.c[0] } }; return r; }
struct twelve twelve_sum(struct twelve v, int k) { struct twelve r = { v.a + k, v.b + k, v.a + v.b + v.c }; return r; }
struct pair pair_swap(struct pair p) { struct pair r = { p.b, p.a }; return r; }
struct mixed mixed_scale(struct mixed m, double k) { m.d *= k; m.i *= 2; return m; }
struct vec vec_add(struct vec a, struct vec b) { struct vec r = { a.x + b.x, a.y + b.y, a.z + b.z }; return r; }
struct halves rotate_halves(struct halves v, _Float16 offset) {
    struct halves r = { v.z + offset, v.x + offset, v.y + offset };
    return r;
}
struct quad quad_reverse(struct quad q) { struct quad r = { q.d, q.c, q.b, q.a }; return r; }
struct big big_shift(struct big b, long by) { for (int i = 0; i < 5; i++) b.v[i] += by * i; return b; }
long crowded(long a, long b, long c, long d, long e, long f, long g, struct pair p, struct vec v, struct big h, int z) {
    return a + b * 2 + c * 3 + d * 4 + e * 5 + f * 6 + g * 7 + p.a * 8 - p.b + (long)(v.x + v.y * 2 + v.z * 3) + h.v[4] - h.v[0] + z;
}
double floats(double a, double b, double c, double d, double e, double f, double g, struct vec v, struct quad q, float z) {
    return a + b + c + d + e + f + g + v.x * 2 + v.y * 3 + v.z * 4 + q.a + q.b * 2 + q.c * 3 + q.d * 4 + z;
}
