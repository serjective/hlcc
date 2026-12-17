#include <stdio.h>

long asante_scale(long);
long adwoa_sum(long, long, long, long);
long kofi_table_sum(void);
long ama_letters(void);
long yaa_choice(void);
const char *kwame_greeting(void);
long esi_calls(long);
long abena_pool(void);
long efua_bytes(void);
extern long counter[2];

long doubled(long value) { return value * 2; }

int main(void) {
    printf("%ld %ld %ld %ld %ld\n", asante_scale(3), adwoa_sum(1, 20, 300, 4000), kofi_table_sum(), ama_letters(), yaa_choice());
    printf("%s%ld %lx %d\n", kwame_greeting(), esi_calls(33), counter[0], (long *)counter[1] == counter);
    printf("%lx %lx\n", abena_pool(), efua_bytes());
    return 0;
}
