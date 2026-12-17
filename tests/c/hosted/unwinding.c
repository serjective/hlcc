#include <stdio.h>
#include <unwind.h>

#ifdef __APPLE__
/* Said to hold instructions, or the linker leaves its functions out of the unwind table. */
#define TEXT_SECTION(name) __attribute__((section("__TEXT," name ",regular,pure_instructions")))
#else
#define TEXT_SECTION(name) __attribute__((section(name)))
#endif

static int found;

static _Unwind_Reason_Code note(struct _Unwind_Context *context, void *unused) {
    (void)unused;
    (void)context;
    found++;
    return _URC_NO_REASON;
}
__attribute__((noinline)) static int walk(void) {
    found = 0;
    _Unwind_Backtrace(note, 0);
    return found;
}
__attribute__((noinline)) static int kwame(int a, int b, int c, int d, int e, int f, int g, int h, int i, int j) {
    return walk() + a + b + c + d + e + f + g + h + i + j;
}
__attribute__((noinline)) static int ama(int count) {
    int scratch[count];
    for (int index = 0; index < count; index++) scratch[index] = index;
    return kwame(1, 2, 3, 4, 5, 6, 7, 8, 9, scratch[count - 1]) - 45 - (count - 1);
}
TEXT_SECTION("yaw") __attribute__((noinline)) int apart(int count) { return ama(count) + 1; }
__attribute__((noinline)) static int kofi(int count) { return apart(count) - 1; }

int main(void) {
    printf("frames: %d\n", kofi(67));
    printf("again: %d\n", kofi(3));
    return 0;
}
