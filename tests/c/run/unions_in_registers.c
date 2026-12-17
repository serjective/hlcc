typedef union { int small; double real; void *where; long whole; } Payload;
typedef struct { Payload u; long tag; } Value;

static inline Value of_int(int n) { Value v; v.u.small = n; v.tag = 0; return v; }
static inline Value of_place(void *p) { Value v; v.u.where = p; v.tag = -1; return v; }
static inline Value kept(Value v) { if (v.tag < 0) ++*(int *)v.u.where; return v; }

__attribute__((noinline)) static long esi(int n, int *counter) {
    Value a = kept(of_int(n));
    Value b = kept(of_place(counter));
    Value c = b;
    long sum = a.u.small + (a.tag == 0);
    if (c.tag < 0) sum += *(int *)c.u.where;
    Value d;
    d.u.whole = 0x0000004000000000L;
    d.u.small = n;
    d.tag = 3;
    sum += (d.u.whole >> 38) + d.tag;
    union { long whole; int half[2]; short quarter[4]; unsigned char byte[8]; } pieces;
    pieces.whole = 0;
    pieces.half[1] = 0x00070000;
    pieces.quarter[1] = 5;
    pieces.byte[0] = 2;
    sum += pieces.quarter[3] + pieces.half[0] / 0x10000 + (pieces.whole & 0xff);
    return sum;
}

int main(void) {
    volatile int n = 46;
    int counter = 0;
    long got = esi(n, &counter);
    return (int)got + counter;
}
