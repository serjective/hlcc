#include <setjmp.h>
#include <stdio.h>
static jmp_buf back;
static int depth;
static void leave(int with) { longjmp(back, with); }
static int deeper(int levels, int carried) {
    int kept = carried * 2 + levels;
    depth++;
    if (levels == 0) {
        leave(kept);
        return 0;
    }
    return deeper(levels - 1, kept) + kept;
}
static int twice(int seed) {
    int before = seed * 7 + 4;
    long around = (long)seed << 33;
    double warm = seed * 0.5;
    volatile int after = 0;
    int came = setjmp(back);
    if (came == 0) {
        after = before + 1;
        deeper(5, seed);
    }
    return before + after + came + (int)(around >> 33) + (int)(warm * 2);
}
int main(void) {
    int answer = twice(3);
    printf("%d after %d calls\n", answer, depth);
    return answer == 507 ? 0 : 1;
}
