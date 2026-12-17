static int trail[32];
static int steps;

static void note(int *value) { trail[steps++] = *value; }
static void release(int **slot) { if (*slot) **slot += 100; }

static int by_return(int early) {
    __attribute__((cleanup(note))) int outer = 1;
    {
        int inner __attribute__((cleanup(note))) = 2;
        if (early) return outer + inner;
        inner = 3;
    }
    __attribute__((__cleanup__(note))) int late = 4;
    return late;
}

static int in_loops(void) {
    int total = 0;
    for (int i = 0; i < 4; i++) {
        int each __attribute__((cleanup(note))) = 10 + i;
        if (i == 1) continue;
        if (i == 3) break;
        total += each;
    }
    int n = 2;
    while (n--) {
        int again __attribute__((cleanup(note))) = 20 + n;
        switch (n) {
        case 1: { int nested __attribute__((cleanup(note))) = 30; break; }
        default: break;
        }
    }
    return total;
}

static int through_pointer(void) {
    int counter = 5;
    {
        int *held __attribute__((cleanup(release))) = &counter;
        *held += 1;
    }
    return counter;
}

int main(void) {
    int sum = by_return(1) + by_return(0) + in_loops() + through_pointer();
    int expected[14] = { 2, 1, 3, 4, 1, 10, 11, 12, 13, 30, 21, 20, 0, 0 };
    int right = steps == 12;
    for (int i = 0; i < 12; i++) right = right && trail[i] == expected[i];
    return right ? sum - 68 : 1;
}
