/* What a debugger is asked about in scripts/check_osu_debug.py: lines,
   parameters, locals, a struct with a bit-field, an enum, a typedef and a
   global. The line numbers are part of the check. */
#include <stdio.h>
struct fish { const char *name; int weight; unsigned ripe : 3; };
enum market { makola = 1, kaneshie = 67 };
typedef struct fish catch_t;
static int total = 60;
int weigh(catch_t *one, int extra) {
    int sum = one->weight + extra;
    enum market where = kaneshie;
    if (sum > 10) {
        long big = sum * 2L;
        sum = (int)big / 2;
    }
    return sum + (where == kaneshie ? 0 : 1);
}
int main(void) {
    catch_t tilapia = { "tilapia", 5, 2 };
    int answer = weigh(&tilapia, 20) + total;
    printf("%d\n", answer);
    return 0;
}
