#include <stdio.h>

int osei_later(int);
int asante(int value) { return value * 2; }

int main(void) {
    int got = osei_later(30);
    printf("osei_later(30) = %d\n", got);
    return got == 67 ? 0 : 1;
}
