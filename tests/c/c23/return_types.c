const int value(void);
int value(void) { return 67; }

static int n = 67;
int *const address(void);
int *address(void) { return &n; }

_Atomic(int) read_value(void);
int read_value(void) { return n; }

const int *const read_only(void) { return &n; }

typedef volatile int Operation(void);
Operation *callback = value;
static_assert(_Generic(&value, int (*)(void): 1, default: 0));
static_assert(_Generic(&address, int *(*)(void): 1, default: 0));
static_assert(_Generic(&read_value, int (*)(void): 1, default: 0));
static_assert(_Generic(&read_only, const int *(*)(void): 1, default: 0));

int main(void) {
    *address() = callback() - 1;
    return read_value() != 66 || *read_only() != 66;
}
