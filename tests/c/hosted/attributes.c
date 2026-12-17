#include <stdio.h>

#ifdef __APPLE__
#define SECTION(name) __attribute__((section("__DATA," name)))
#define TEXT_SECTION(name) __attribute__((section("__TEXT," name)))
#else
#define SECTION(name) __attribute__((section(name)))
#define TEXT_SECTION(name) __attribute__((section(name)))
#endif

static int order[8];
static int count;

__attribute__((constructor(200))) static void second(void) { order[count++] = 2; }
__attribute__((constructor(101))) static void first(void) { order[count++] = 1; }
__attribute__((constructor)) static void third(void) { order[count++] = 3; }
__attribute__((destructor)) static void last(void) { printf("bye %d\n", count); }

static const int kept_value __attribute__((used)) SECTION("kofi") = 67;
int placed SECTION("ama") = 60;
TEXT_SECTION("yaw") int placed_function(int x) { return x + placed; }
__attribute__((used)) static int never_called(void) { return kept_value; }

static inline __attribute__((always_inline)) int twice(int x) { return x * 2; }
__attribute__((noinline)) int outlined(int x) { return twice(x) + 1; }

#if defined(__hlcc__) || defined(__clang__)
__attribute__((naked)) long bare(long a, long b) {
    __asm__("add x0, x0, x1\n\tadd x0, x0, #1\n\tret");
}
#else
long bare(long a, long b) { return a + b + 1; }
#endif

static inline __attribute__((always_inline)) void *frame_of_whoever(void) { return __builtin_frame_address(0); }
__attribute__((noinline)) int frame_is_mine(void) { return frame_of_whoever() == __builtin_frame_address(0); }

int target(int x) { return x + 7; }
#ifndef __APPLE__
int other_name(int) __attribute__((alias("target")));
int maybe(int) __attribute__((weak, alias("target")));
#else
#define other_name target
#define maybe target
#endif

int main(void) {
    printf("%d%d%d %d %d %ld %d %d %d\n", order[0], order[1], order[2], placed_function(7), outlined(33), bare(60, 6), other_name(60), maybe(0), frame_is_mine());
    return 0;
}
