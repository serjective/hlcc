#include <stdio.h>

long tema_count(void);
long tema_steps(void);
long tema_shuffle(void);
long tema_alias(void);
long tema_below(void);
long tema_distance(void);
long tema_near(void);
int tema_far(void);
long tema_parts(void);
long tema_round(void);
long tema_named(void);
long tema_pair(long *);
long tema_past(void);
int tema_told(void);
extern const unsigned char tema_header[];

int tema_c_value = 67;

int main(void) {
    printf("%ld %ld %ld %lx %ld\n", tema_count(), tema_steps(), tema_shuffle(), tema_alias(), tema_below());
    printf("%ld %lx %d %ld %lx\n", tema_distance(), tema_near(), tema_far(), tema_parts(), tema_round());
    printf("%d %d %d %d\n", tema_header[0], tema_header[2], tema_header[4], tema_header[8]);
    _Alignas(16) long pair[2] = { 1, 2 };
    printf("%ld %ld %ld %d\n", tema_named(), tema_pair(pair), tema_past(), tema_told());
    return 0;
}
