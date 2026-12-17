#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdint.h>

#define THREADS 8
#define ROUNDS 20000

static atomic_int plain;
static _Atomic long wide;
static atomic_uint fetched;
static unsigned synced;
static _Atomic(uint64_t) swapped;
static atomic_flag lock = ATOMIC_FLAG_INIT;
static long guarded;
static int cells[4];
static _Atomic(int *) cursor = cells;
static atomic_uchar bits;

static void *work(void *argument) {
    long id = (long)argument;
    for (int round = 0; round < ROUNDS; round++) {
        plain++;
        ++plain;
        plain -= 1;
        wide += 3;
        atomic_fetch_add(&fetched, 2);
        atomic_fetch_sub_explicit(&fetched, 1, memory_order_relaxed);
        __sync_fetch_and_add(&synced, 1);
        uint64_t seen = atomic_load(&swapped);
        while (!atomic_compare_exchange_weak(&swapped, &seen, seen + 5)) { }
        while (atomic_flag_test_and_set(&lock)) { }
        guarded += id;
        atomic_flag_clear(&lock);
        atomic_fetch_or(&bits, (unsigned char)(1u << (id % 8)));
    }
    return 0;
}

int main(void) {
    pthread_t threads[THREADS];
    for (long index = 0; index < THREADS; index++) { pthread_create(&threads[index], 0, work, (void *)index); }
    for (int index = 0; index < THREADS; index++) pthread_join(threads[index], 0);
    printf("%d %ld %u %u %llu %ld %u\n", atomic_load(&plain), (long)wide, atomic_load(&fetched), synced,
        (unsigned long long)atomic_load(&swapped), guarded, (unsigned)atomic_load(&bits));
    atomic_int n = 10;
    int old = atomic_fetch_add(&n, 5), now = atomic_exchange(&n, 40);
    int expected = 7;
    int swapped_now = atomic_compare_exchange_strong(&n, &expected, 1);
    n *= 2;
    n <<= 1;
    int post = n++, pre = --n;
    /* atomic_fetch_add on a pointer is left out: GCC moves it by bytes, the
       standard, Clang and hlcc by objects. */
    int *first = atomic_exchange(&cursor, cells + 2);
    int *moved = atomic_load(&cursor);
    atomic_store(&cursor, moved + 1);
    printf("%d %d %d %d %d %d %d %ld %ld\n", old, now, swapped_now, expected, atomic_load(&n), post, pre, (long)(moved - first), (long)(cursor - cells));
    printf("%d %d %d %d %d\n", __atomic_add_fetch(&old, 1, __ATOMIC_SEQ_CST), __sync_val_compare_and_swap(&old, 11, 67), old,
        __sync_bool_compare_and_swap(&old, 1, 2), __atomic_always_lock_free(sizeof(long), 0));
    atomic_thread_fence(memory_order_seq_cst);
    return 0;
}
