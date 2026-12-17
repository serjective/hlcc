int printf(const char *format, ...);
typedef struct opaque_thread *thread;
int pthread_create(thread *made, const void *attributes, void *(*start)(void *), void *argument);
int pthread_join(thread joined, void **result);

_Thread_local int counter = 67;
extern _Thread_local int counter;
static __thread long totals[4] = { 1, 2, 3, 4 };
int shared = 5;
__thread int *where = &shared;
_Thread_local struct { char tag; double weight; } kofi = { 'k', 2.5 };
static long answers[4];

static int bump(void) {
    static _Thread_local int calls;
    return ++calls;
}
static void *worker(void *argument) {
    long id = (long)argument;
    for (long i = 0; i < 1000; i += 1) {
        counter += 1;
        totals[id & 3] += i;
        bump();
    }
    kofi.weight += (double)id;
    int *mine = &counter;
    answers[id] = *mine * 1000000L + totals[id & 3] + bump() + (long)kofi.weight * 100000000000L + (where == &shared) * 7;
    return &answers[id];
}
int main(void) {
    thread threads[3];
    for (long i = 1; i <= 3; i += 1) {
        if (pthread_create(&threads[i - 1], 0, worker, (void *)i) != 0) return 1;
    }
    for (int i = 0; i < 3; i += 1) {
        void *out;
        if (pthread_join(threads[i], &out) != 0) return 2;
        printf("thread %d: %ld\n", i + 1, *(long *)out);
    }
    int *mine = &counter;
    *mine += 1;
    printf("main: %d %ld %d %c %g %d\n", counter, totals[2], bump(), kofi.tag, kofi.weight, *where);
    return counter;
}
