struct item { const char *name; int cost; };
static const struct item menu[] = { { "waakye", 20 }, { "kenkey", 15 }, { "banku", 32 }, { .cost = 9, .name = "kelewele" } };
static int squares[8] = { [1] = 1, 4, 9, [7] = 49 };
static int *middle = &squares[3];
static int add(int a, int b) { return a + b; }
static int sub(int a, int b) { return a - b; }
static int (*const ops[])(int, int) = { add, sub };
static char grid[3][4] = { "abc", "de", { 'x' } };
static struct node { int value; struct node *next; } tail = { 7, 0 }, head = { 60, &tail };
static int classify(int c) {
    switch (c) {
    case 'a': case 'e': case 'i': case 'o': case 'u': return 1;
    case ' ': return 2;
    case '0': case '1': case '2':
        c -= '0';
    case 0: return 3 + c;
    default: break;
    }
    return 0;
}
static int ticket(void) { static int issued = 100; return issued++; }
static int send(int count) {
    int n = (count + 3) / 4, sent = 0;
    switch (count % 4) {
    case 0: do { sent++;
    case 3: sent++;
    case 2: sent++;
    case 1: sent++;
            } while (--n > 0);
    }
    return sent;
}
int main(void) {
    int total = 0;
    for (unsigned i = 0; i < sizeof menu / sizeof menu[0]; i++) {
        const char *at = menu[i].name;
        while (*at) total += classify(*at++);
        total += menu[i].cost;
    }
    int local[6] = { 5, [2] = 6, 7 };
    struct item copy = menu[2];
    char word[] = "tamale";
    for (int i = 0; i < 6; i++) total += local[i];
    total += copy.cost + (int)sizeof word + word[5] - 'e';
    total += *middle + middle[-1] + squares[7] + ops[0](3, 4) + ops[1](3, 4);
    total += grid[0][2] - 'c' + grid[1][1] - 'e' + grid[2][0] - 'x' + grid[2][3];
    total += head.value + head.next->value;
    total += classify('2') + classify(0) + classify('z');
    ticket(); ticket();
    total += ticket() - 100 + send(13);
    int i = 0;
retry:
    if (i < 5) { total += i; i++; goto retry; }
    for (int row = 0; row < 3; row++)
        for (int col = 0; col < 4; col++)
            if (grid[row][col] == 'e') { total += row * 4 + col; goto done; }
    total = -1;
done:
    return total % 251;
}
