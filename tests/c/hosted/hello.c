/* The C library's headers on each platform: plain char and wchar_t differ
   between macOS and Linux, and each must agree with its system compiler. */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <stdint.h>
#include <wchar.h>
struct pair { int kofi; long ama; };
static long sum(struct pair p, int extra) { return p.kofi + p.ama + extra; }
int main(int argc, char **argv) {
    struct pair p = { 60, 4 };
    char *copy = malloc(16);
    strcpy(copy, "akwaaba");
    printf("%s %ld %d %zu %d %d\n", copy, sum(p, 3), argc, strlen(argv[0]) > 0 ? strlen(copy) : 0, (char)200 > 0, (int)sizeof(wchar_t));
    free(copy);
    return 0;
}
