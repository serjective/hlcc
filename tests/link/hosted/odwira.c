#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static __thread int drummers = 67;
static __thread long dancers;
__thread char banner[16] = "odwira";

int elders[67];
long libations;

static char order[8];
static int steps;
__attribute__((constructor(102))) static void second(void) { order[steps++] = 'b'; }
__attribute__((constructor)) static void last(void) { order[steps++] = 'c'; }
__attribute__((constructor(101))) static void first(void) { order[steps++] = 'a'; }
__attribute__((destructor)) static void farewell(void) { puts("nante yie"); }

static int by_length(const void *a, const void *b) {
    size_t x = strlen(*(const char *const *)a), y = strlen(*(const char *const *)b);
    return x < y ? -1 : x > y;
}
static void leaving(void) { printf("atexit %s\n", banner); }

int main(void) {
    const char *towns[] = {"Akropong", "Aburi", "Kyebi", "Akuapem Mampong", "Ho"};
    void *(*copy)(void *, const void *, size_t) = memcpy;
    char *joined = malloc(64);
    size_t used = 0;
    qsort(towns, 5, sizeof towns[0], by_length);
    for (int i = 0; i < 5; i++) {
        size_t n = strlen(towns[i]);
        copy(joined + used, towns[i], n);
        used += n;
        joined[used++] = i == 4 ? '\0' : ',';
    }
    elders[66] = 60;
    libations += elders[66] + 7 + elders[0];
    dancers += drummers * 2;
    errno = 0;
    long parsed = strtol("99999999999999999999", NULL, 10);
    int ranged = errno == ERANGE && parsed > 0;
    atexit(leaving);
    printf("%s %s %d %ld %d %.3f\n", order, joined, drummers, dancers, ranged, 67.0 / 8);
    free(joined);
    return strcmp(order, "abc") == 0 && dancers == 134 && ranged && libations == 67 ? 67 : 1;
}
