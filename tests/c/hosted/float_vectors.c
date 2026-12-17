#include <stdio.h>

typedef float singles __attribute__((vector_size(16)));
typedef double doubles __attribute__((vector_size(16)));
typedef float pair __attribute__((vector_size(8)));
typedef int masks __attribute__((vector_size(16)));
typedef long wide_masks __attribute__((vector_size(16)));
typedef unsigned bits __attribute__((vector_size(16)));

__attribute__((noinline)) static singles blend(singles a, singles b, float by) { return (a + b) * by - a / b; }
__attribute__((noinline)) static doubles halve(doubles a) { return -a / 2.0 + 67; }
__attribute__((noinline)) static masks below(singles a, singles b) { return a < b; }
__attribute__((noinline)) static wide_masks unlike(doubles a, doubles b) { return a != b; }
__attribute__((noinline)) static pair twice(pair a) { return a + a; }

int main(void) {
    singles a = { 1.5f, -2.25f, 67.0f, 1e10f }, b = { 0.5f, 4.0f, -8.0f, 3.0f };
    singles mixed = blend(a, b, 3.0f);
    printf("blend %g %g %g %g\n", mixed[0], mixed[1], mixed[2], mixed[3]);
    doubles d = { 6.7, -134.0 };
    doubles halved = halve(d);
    printf("halve %g %g\n", halved[0], halved[1]);
    masks lower = below(a, b);
    masks other = a >= b;
    masks same = a == a;
    printf("below %d %d %d %d, not below %d %d %d %d, same %d\n", lower[0], lower[1], lower[2], lower[3], other[0], other[1], other[2], other[3], same[3]);
    doubles nan = { 0.0, 1.0 };
    nan[0] = nan[0] / nan[0];
    wide_masks differs = unlike(nan, nan);
    printf("unlike %ld %ld\n", differs[0], differs[1]);
    pair small = { 33.5f, -1.0f };
    pair doubled = twice(small);
    printf("twice %g %g\n", doubled[0], doubled[1]);
    a[2] = a[0] + 1.0f;
    bits seen = (bits)a;
    printf("lanes %g %g, bits %08x %08x\n", a[2], a[3], seen[0], seen[2]);
    singles chosen = (singles)(((bits)a & (bits)lower) | ((bits)b & ~(bits)lower));
    printf("chosen %g %g %g %g\n", chosen[0], chosen[1], chosen[2], chosen[3]);
    return 0;
}
