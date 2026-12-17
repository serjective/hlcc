__thread int ama = 50;
static __thread int kofi = 7;
static __thread char padding[100];
int kente_sum(void) { return ama + kofi + padding[99]; }
int *kente_where(void) { return &ama; }
void kente_set(int value) { kofi = value; }
