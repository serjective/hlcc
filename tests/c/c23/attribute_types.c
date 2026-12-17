struct [[nodiscard("inspect the value")]] Result {
    [[maybe_unused]] int spare;
    union {
        int old [[deprecated("use value")]];
        int value;
    };
};
enum [[nodiscard]] Status {
    previous [[deprecated("use ready")]],
    ready = 67
};
[[maybe_unused]] typedef int Unused;
typedef int Old [[deprecated("use int")]];
[[deprecated]] Old legacy(void) { return previous; }

struct Result make(int value) {
    return (struct Result){ .value = value };
}
enum Status status(void) { return ready; }

#if __has_c_attribute(unsequenced) && __has_c_attribute(reproducible)
typedef int Operation(int);
Operation [[reproducible]] add_one;
int add_one(int n) [[unsequenced]] { return n + 1; }
int (*step)(int) [[unsequenced]] = add_one;
#else
int add_one(int n) { return n + 1; }
int (*step)(int) = add_one;
#endif

int main(void) {
    struct Result (*read_value)(int) = make;
    (void)read_value(0);
    struct Result result = read_value(66);
    int n = 0;
    switch (n) {
    case 0: {
        n = step(result.value);
        [[fallthrough]];
    }
    default:
        break;
    }
    [[maybe_unused]] done:
    return n != (int)status();
}
