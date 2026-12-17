#include <limits.h>
typedef unsigned _BitInt(9) u9;
typedef _BitInt(9) i9;
typedef unsigned _BitInt(1) u1;
typedef unsigned _BitInt(33) u33;
static_assert(sizeof(u9)==2 && sizeof(u33)==8 && sizeof(u1)==1);
static_assert(_Generic(67wb, _BitInt(8): 1, default: 0));
static_assert(_Generic(67uwb, unsigned _BitInt(7): 1, default: 0));
static_assert(_Generic((u9)1 + 5, int: 1, default: 0));
static_assert(_Generic((u9)1 + (i9)1, u9: 1, default: 0));
static_assert(_Generic((u33)1 + 5U, u33: 1, default: 0));
static_assert((u9)511 + (u9)2 == 1);
static_assert((i9)511 == -1 && ((i9)-42 >> 1) == -21);
static_assert(BITINT_MAXWIDTH >= 64);
static u9 add(u9 x, u9 y) { return x + y; }
struct A { u9 x:7; i9 y:6; };
int main(void) {
    volatile u9 x = 511;
    u9 a = x++;
    x += 512 + 67;
    volatile i9 y = (i9)511;
    u1 q = 1;
    q++;
    struct A b = { 67, -13 };
    u33 u = (u33)1 << 32;
    if (x != 67 || y != -1 || a != 511 || q || add(a,2) != 1) return 1;
    if (~a != 0 || (y >> 1) != -1 || b.x != x || b.y != -13) return 2;
    return (u + u) != 0 || (u >> 32) != 1;
}
