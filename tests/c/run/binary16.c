union number {
    _Float16 value;
    unsigned short bits;
};

static _Float16 scale(_Float16 x, _Float16 y) {
    return (x + y) * (x - y) / y;
}

int main(void) {
    static const _Float16 rounded = 1.0004882812500002;
    volatile double input = 1.0004882812500002;
    union number a[2] = { { .bits = 0x8000 }, { .bits = 0x4300 } };
    if ((float)a[1].value != 3.5f) return 1;
    a[0].value = input;
    if (a[0].bits != 0x3c01 || a[0].value != rounded || a[1].bits != 0x4300) return 2;
    a[0].bits = 1;
    if ((double)a[0].value != 0x1p-24) return 3;
    a[0].value = -a[0].value;
    if (a[0].bits != 0x8001) return 4;
    _Float16 result = scale(a[1].value, 2);
    if (result < 4 || result > 5 || (int)(result * 8) != 33) return 5;
    return 67;
}
