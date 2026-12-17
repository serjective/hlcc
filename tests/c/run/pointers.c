struct point { int x; int y; };
struct node { int value; struct node *next; };
typedef int (*binary)(int, int);
static int add(int a, int b) { return a + b; }
static int mul(int a, int b) { return a * b; }
static int apply(binary f, int a, int b) { return f(a, b); }
static unsigned long length(const char *text) { unsigned long n = 0; while (text[n] != '\0') n++; return n; }
static void reverse(char *text, int n) {
    for (int i = 0, j = n - 1; i < j; i++, j--) { char t = text[i]; text[i] = text[j]; text[j] = t; }
}
static int sum(struct node *at) { int total = 0; for (; at != 0; at = at->next) total += at->value; return total; }
static void sort(int *a, int n) {
    for (int i = 1; i < n; i++) {
        int key = a[i];
        int j = i - 1;
        while (j >= 0 && a[j] > key) { a[j + 1] = a[j]; j--; }
        a[j + 1] = key;
    }
}
int main(void) {
    int a[10];
    for (int i = 0; i < 10; i++) a[i] = (i * 37 + 11) % 23;
    sort(a, 10);
    int ordered = 1;
    for (int *p = a; p < a + 9; p++) if (p[0] > p[1]) ordered = 0;
    struct point origin, copy;
    origin.x = 60; origin.y = 7;
    copy = origin;
    origin.x = 0;
    struct point *q = &copy;
    struct node third, second, first;
    third.value = 3; third.next = 0;
    second.value = 2; second.next = &third;
    first.value = 1; first.next = &second;
    char word[7];
    const char *source = "kumasi";
    for (int i = 0; i < 7; i++) word[i] = source[i];
    reverse(word, (int)length(word));
    binary table[2];
    table[0] = add; table[1] = mul;
    int total = ordered * 100 + q->x + q->y + sum(&first) + (int)(&a[7] - &a[2]);
    total += apply(table[0], 3, 4) + apply(table[1], 3, 4) + word[0] - 'i' + word[5] - 'k';
    total += (int)length("") + (a[0] <= a[9]);
    return total % 251;
}
