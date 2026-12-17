typedef unsigned char byte;

int main(void) {
    __attribute__((aligned(16))) byte a[17], b[7];
    byte c[5];
    if (__alignof__(a) != 16 || __alignof__(b) != 16 || __alignof__(c) != 1) return 1;
    if (((unsigned long)a | (unsigned long)b) & 15) return 2;
    a[16] = 60;
    b[6] = 7;
    return a[16] + b[6];
}
