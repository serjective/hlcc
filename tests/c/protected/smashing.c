/* Build only with -fstack-protector-all. Without the canary this test overwrites its
   caller's frame. */
#include <stdio.h>

/* Byte by byte: the C library's own checked memset would stop the program
   in another way, before the function returns. */
__attribute__((noinline)) static void overrun(volatile int extra) {
    char name[16];
    volatile char *to = name;
    for (int index = 0; index < (int)sizeof name + extra; index++) to[index] = 67;
    printf("wrote %d\n", (int)sizeof name + extra);
    fflush(stdout);
}
int main(void) {
    overrun(0);
    overrun(120);
    printf("not reached\n");
    return 0;
}
