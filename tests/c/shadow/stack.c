#include <stdio.h>

static unsigned long kept[64];

__attribute__((noinline)) static int kumasi(int value) { return value + 1; }

__attribute__((noinline)) static int accra(int value) {
    unsigned long *record = __builtin_frame_address(0);
    int result = kumasi(value) * 2;
    record[1] = 0;
    return result;
}

__attribute__((no_sanitize("shadow-call-stack"))) int main(void) {
    __asm__("mov x18, %0" : : "r"(kept));
    int result = accra(32) + 1;
    printf("%d %d %d\n", result, kept[0] != 0, kept[1] != 0);
    return 0;
}
