int printf(const char *format, ...);
static int total(int n, const int v[static n]) { int s = 0; for (int i = 0; i < n; i++) s += v[i]; return s; }
static long grid(int rows, int cols, long m[rows][cols], int scale[cols]);
int never_defined(int, int [*]);
static int first_of(int n, int v[n]) { return v[0] + n; }
static long grid(int rows, int cols, long m[rows][cols], int scale[cols]) {
    long s = 0;
    for (int r = 0; r < rows; r++) for (int c = 0; c < cols; c++) s += m[r][c] * scale[c];
    return s * 100 + (long)sizeof m[0];
}
static void transpose(int n, int k, int from[n][k], int to[k][n]) {
    for (int i = 0; i < n; i++) for (int j = 0; j < k; j++) to[j][i] = from[i][j];
}
static int sieve(int limit) {
    char composite[limit + 1];
    int count = 0;
    for (int i = 0; i <= limit; i++) composite[i] = 0;
    for (int i = 2; i <= limit; i++) {
        if (composite[i]) continue;
        count++;
        for (int j = i * 2; j <= limit; j += i) composite[j] = 1;
    }
    return count;
}
int main(void) {
    int n = 5;
    int v[n];
    long w[n * 2][n - 2];
    typedef short row[n + 1];
    row a, b;
    n = 99;
    for (int i = 0; i < 5; i++) v[i] = i * i + 1;
    long k = 0;
    for (int r = 0; r < 10; r++) for (int c = 0; c < 3; c++) w[r][c] = k++;
    a[5] = 60; b[5] = 7;
    printf("%zu %zu %zu %zu %zu %zu\n", sizeof v, sizeof w, sizeof w[0], sizeof(row), sizeof a / sizeof a[0], _Alignof(long[3]));
    printf("%d %ld %ld %d %ld\n", total(5, v), grid(10, 3, w, (int[]){ 1, 2, 3 }), (long)((&w[7][0] - &w[2][0]) / 3) + first_of(5, v), a[5] + b[5], (long)((char *)(w + 1) - (char *)w));
    long (*p)[3] = w + 4;
    p++;
    printf("%ld %ld %ld %zu\n", (*p)[0], p[-1][2], *(*(w + 9) + 2), sizeof *p);
    int from[2][3] = { { 1, 2, 3 }, { 4, 5, 6 } }, to[3][2];
    transpose(2, 3, from, to);
    printf("%d%d%d%d%d%d %d\n", to[0][0], to[0][1], to[1][0], to[1][1], to[2][0], to[2][1], sieve(1000));
    long kept = 0;
    for (int i = 1; i <= 2000; i++) {
        int each[i % 7 + 1];
        char wide[65536];
        each[i % 7] = i;
        wide[65535] = 1;
        if (i % 5 == 0) continue;
        kept += each[i % 7] + wide[65535];
        if (i == 1500) break;
    }
    char *first = __builtin_alloca(16);
    for (int i = 0; i < 16; i++) first[i] = (char)(i + 1);
    int *each[4];
    for (int i = 0; i < 4; i++) { each[i] = __builtin_alloca(sizeof(int)); *each[i] = i * 10; }
    printf("%ld %d %d %zu\n", kept, first[15], *each[0] + *each[1] + *each[2] + *each[3], sizeof(int[v[2]]));
    return (int)(sizeof(char[v[1] + v[3]]) + sizeof v / sizeof *v);
}
