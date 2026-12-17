// Linked before 130 MiB of code (filler.s) and far.c after it: main's call to
// far_away and far_away's call back to near_helper are both beyond the 128 MiB a
// branch reaches, and go through range-extension thunks.
#include <stdio.h>

int far_away(int value);

int near_helper(int value) { return value + 7; }

int main(void) {
    int result = far_away(60);
    printf("kumasi %d\n", result);
    return result == 67 ? 67 : 1;
}
