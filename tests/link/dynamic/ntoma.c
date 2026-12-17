#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int ntoma_count = 67;
#define WEAVE(n) int ntoma_##n(void) { return n + ntoma_count; }
WEAVE(0) WEAVE(1) WEAVE(2) WEAVE(3) WEAVE(4) WEAVE(5) WEAVE(6) WEAVE(7) WEAVE(8) WEAVE(9)
WEAVE(10) WEAVE(11) WEAVE(12) WEAVE(13) WEAVE(14) WEAVE(15) WEAVE(16) WEAVE(17) WEAVE(18) WEAVE(19)
WEAVE(20) WEAVE(21) WEAVE(22) WEAVE(23) WEAVE(24) WEAVE(25) WEAVE(26) WEAVE(27) WEAVE(28) WEAVE(29)
WEAVE(30) WEAVE(31) WEAVE(32) WEAVE(33) WEAVE(34) WEAVE(35) WEAVE(36) WEAVE(37) WEAVE(38) WEAVE(39)

static const char *const patterns[] = {"adwinasa", "sika futuro", "oyokoman", "kyeretwie"};
static int (*const compare)(const char *, const char *) = strcmp;

int main(void) {
    int found = 0;
    for (int n = 0; n < 40; n++) {
        char name[16];
        snprintf(name, sizeof name, "ntoma_%d", n);
        int (*weave)(void) = (int (*)(void))dlsym(RTLD_DEFAULT, name);
        if (weave && weave() == n + 67) found++;
    }
    int *count = (int *)dlsym(RTLD_DEFAULT, "ntoma_count");
    int missing = dlsym(RTLD_DEFAULT, "ntoma_40") == NULL;
    char *copy = strdup(patterns[3]);
    fprintf(stdout, "%s %d %d %d %s\n", patterns[1], found, count ? *count : -1, missing, copy);
    int ok = found == 40 && count == &ntoma_count && missing && compare(copy, "kyeretwie") == 0;
    free(copy);
    return ok ? 67 : 1;
}
