#include <stdarg.h>

typedef unsigned _BitInt(65) U;
typedef _BitInt(100) I;
typedef unsigned _BitInt(128) B;
struct Row { char key; I amount; U count; };
struct __attribute__((packed)) Fields { unsigned char key:7; I amount:98; U count:65; unsigned char end:6; };

static U top(void) { return (U)1 << 64; }
static I negative(void) { return -((I)1 << 98) + 67; }
static B mask(void) { return ((B)1 << 127) | top() | 67; }

#ifdef DRIVER
extern U transfer(int, U, I, B, int, U, I);
extern I adjust(I);
extern struct Row change(struct Row);
extern struct Fields update(struct Fields);
extern int read_args(int, ...);

int main(void) {
    if (transfer(23, top() + 1, negative(), mask(), 67, ~top(), -negative()) != top() + 2) return 1;
    if (adjust(negative()) != negative() - 67) return 2;
    struct Row row = change((struct Row){ 23, negative(), top() });
    if (row.key != 67 || row.amount != -negative() || row.count != 0) return 3;
    struct Fields f = update((struct Fields){ 23, negative() >> 2, top() + 67, 31 });
    if (f.key != 67 || f.amount != -(negative() >> 2) || f.count != 67 || f.end != 32) return 4;
    return read_args(67, 23, top(), negative(), 1, mask(), ~top(), -negative(), 67);
}
#else
U transfer(int first, U x, I y, B bits, int after, U z, I tail) {
    if (first != 23 || x != top() + 1 || y != negative() || bits != mask()) return 0;
    if (after != 67 || z != ~top() || tail != -negative()) return 0;
    return x + 1;
}
I adjust(I x) { return x - 67; }
struct Row change(struct Row r) {
    r.key += 44;
    r.amount = -r.amount;
    r.count *= 2;
    return r;
}
struct Fields update(struct Fields f) {
    f.key += 44;
    f.amount = -f.amount;
    f.count += top();
    ++f.end;
    return f;
}
int read_args(int key, ...) {
    va_list args;
    va_start(args);
    int first = va_arg(args, int);
    U x = va_arg(args, U);
    I y = va_arg(args, I);
    int marker = va_arg(args, int);
    B bits = va_arg(args, B);
    U z = va_arg(args, U);
    I tail = va_arg(args, I);
    int last = va_arg(args, int);
    va_end(args);
    if (key != 67 || first != 23 || x != top() || y != negative()) return 5;
    if (marker != 1 || bits != mask() || z != ~top() || tail != -negative() || last != 67) return 6;
    return 0;
}
#endif
