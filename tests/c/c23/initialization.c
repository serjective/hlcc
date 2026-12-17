int *counter(void) { return &(static int){65}; }
int test(int n) {
    int array[n] = {};
    for (int i=0; i<n; i++) if (array[i]) return 1;
    double f = 1'000.0'1;
    return f != 1000.01 || 0x4'3.0p0 != 67 || 0'77 != 63;
}
int main(void) {
    int *p = counter();
    ++*p;
    if (++*counter()!=67 || p != counter()) return 2;
    static_assert((constexpr int){67} == 67);
    return test(67);
}
