#include <pthread.h>
#include <stdio.h>
extern __thread int ama;
__thread int esi = 4;
static __thread int yaw;
static __thread long long abena = 6;
int kente_sum(void);
int *kente_where(void);
void kente_set(int value);
static void *other(void *unused) {
    (void)unused;
    int fresh = ama == 50 && esi == 4 && yaw == 0 && abena == 6 && kente_sum() == 57 && kente_where() == &ama;
    ama = 1; esi = 1; yaw = 1; kente_set(1);
    return fresh ? &esi : NULL;
}
int main(void) {
    yaw = 1;
    ama += 5;
    kente_set(0);
    pthread_t thread;
    void *said = NULL;
    if (pthread_create(&thread, NULL, other, NULL) != 0 || pthread_join(thread, &said) != 0 || said == NULL) { puts("the other thread saw wrong values"); return 1; }
    if (kente_where() != &ama) { puts("the library and the program disagree"); return 2; }
    return kente_sum() + esi + yaw + (int)abena + (said != &esi);
}
