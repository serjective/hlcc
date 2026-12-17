int printf(const char *format, ...);
typedef struct opaque_thread *thread;
int pthread_create(thread *made, const void *attributes, void *(*start)(void *), void *argument);
int pthread_join(thread joined, void **result);

#define RELAXED 0
#define ACQUIRE 2
#define RELEASE 3
#define SEQ_CST 5
#define THREADS 8
#define ROUNDS 20000

static _Atomic int plain;
static _Atomic long wide;
static unsigned fetched;
static unsigned synced;
static unsigned long long swapped;
static _Bool lock;
static long guarded;
static int cells[4];
static int *cursor = cells;
static _Atomic(long) scaled = 5;
static unsigned char bits;

static void *work(void *argument) {
    long id = (long)argument;
    for (int round = 0; round < ROUNDS; round++) {
        plain++;
        ++plain;
        plain -= 1;
        wide += 3;
        __atomic_fetch_add(&fetched, 2, SEQ_CST);
        __atomic_fetch_sub(&fetched, 1, RELAXED);
        __sync_fetch_and_add(&synced, 1);
        unsigned long long seen = __atomic_load_n(&swapped, ACQUIRE);
        while (!__atomic_compare_exchange_n(&swapped, &seen, seen + 5, 1, SEQ_CST, RELAXED)) { }
        while (__atomic_test_and_set(&lock, ACQUIRE)) { }
        guarded += id;
        __atomic_clear(&lock, RELEASE);
        __atomic_fetch_or(&bits, (unsigned char)(1u << (id % 8)), SEQ_CST);
    }
    return 0;
}

int main(void) {
    thread threads[THREADS];
    for (long index = 0; index < THREADS; index++) pthread_create(&threads[index], 0, work, (void *)index);
    for (int index = 0; index < THREADS; index++) pthread_join(threads[index], 0);
    printf("%d %ld %u %u %llu %ld %u\n", plain, (long)wide, __atomic_load_n(&fetched, SEQ_CST), synced,
        swapped, guarded, (unsigned)bits);
    int n = 10;
    int old = __atomic_fetch_add(&n, 5, SEQ_CST), now = __atomic_exchange_n(&n, 40, SEQ_CST);
    int expected = 7;
    int stored = __atomic_compare_exchange_n(&n, &expected, 1, 0, SEQ_CST, SEQ_CST);
    scaled *= 2;
    scaled <<= 1;
    scaled %= 7;
    long post = scaled++, pre = --scaled;
    int *first = __atomic_fetch_add(&cursor, 2 * sizeof(int), SEQ_CST);
    int *moved = __atomic_load_n(&cursor, SEQ_CST);
    int taken = 0, given = 67;
    __atomic_exchange(&n, &given, &taken, SEQ_CST);
    __atomic_load(&n, &given, SEQ_CST);
    printf("%d %d %d %d %ld %ld %ld %d %d\n", old, now, stored, expected, post, pre, (long)(moved - first), taken, given);
    int plainly = 10;
    int raised = __atomic_add_fetch(&plainly, 1, SEQ_CST);
    int before = __sync_val_compare_and_swap(&plainly, 11, 67);
    int swapped_again = __sync_bool_compare_and_swap(&plainly, 1, 2);
    int nand = __atomic_nand_fetch(&plainly, 3, SEQ_CST);
    printf("%d %d %d %d %d %d\n", raised, before, plainly, swapped_again, nand, __atomic_always_lock_free(sizeof(long), 0));
    __atomic_thread_fence(SEQ_CST);
    __sync_synchronize();
    return 0;
}
