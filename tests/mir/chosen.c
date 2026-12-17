#include <stdio.h>

long chosen_long(long a, long b, long otherwise);
double chosen_real(double a, double b, int which);
void chosen_lanes(const int *one, const int *two, int *out);
void chosen_wide(const unsigned short *one, const unsigned short *two, unsigned short *out);

int main(void) {
    int wrong = 0;
    wrong += chosen_long(3, 9, 67) != 3 || chosen_long(9, 3, 67) != 67 || chosen_long(-5, -5, 1) != 1;
    wrong += chosen_real(6.7, 67.0, 1) != 6.7 || chosen_real(6.7, 67.0, 0) != 67.0;
    int one[4] = { 5, -7, 67, -2147483647 }, two[4] = { 4, 9, 67, 2147483647 }, most[4];
    chosen_lanes(one, two, most);
    for (int lane = 0; lane < 4; lane++) wrong += most[lane] != (one[lane] > two[lane] ? one[lane] : two[lane]);
    unsigned short left[16], right[16], least[16];
    for (int lane = 0; lane < 16; lane++) { left[lane] = (unsigned short)(lane * 9973); right[lane] = (unsigned short)(65535 - lane * 4001); }
    chosen_wide(left, right, least);
    for (int lane = 0; lane < 16; lane++) wrong += least[lane] != (left[lane] < right[lane] ? left[lane] : right[lane]);
    printf("chosen: %d wrong\n", wrong);
    return wrong;
}
