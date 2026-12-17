#include <string.h>
#include <sys/mman.h>

#define MAP_BEGINS 0x100000000000UL
static unsigned long low, high, data_low, data_high;
static int wrong;

int guard_setup(void) {
    unsigned long here = ((unsigned long)__builtin_frame_address(0) >> 3) + MAP_BEGINS;
    low = (here & ~0xfffUL) - (4UL << 20);
    high = low + (8UL << 20);
    return mmap((void *)low, high - low, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0) == (void *)low;
}
int guard_wrong(void) { int count = wrong; wrong = 0; return count; }

/* Whether the byte at an address may be accessed, by the map: 0 says all
   eight bytes may be, 1 to 7 that the first so many may, anything else none. */
static int allowed(unsigned long address) {
    unsigned long at = (address >> 3) + MAP_BEGINS;
    if ((at < low || at >= high) && (at < data_low || at >= data_high)) return 1;
    signed char mark = *(signed char *)at;
    return mark == 0 || (mark > 0 && (long)(address & 7) < mark);
}
static void check(unsigned long address, unsigned long size) {
    for (unsigned long byte = 0; byte < size; byte++) if (!allowed(address + byte)) { wrong++; return; }
}
#define CHECKS(size) \
    void __asan_load##size##_noabort(unsigned long address) { check(address, size); } \
    void __asan_store##size##_noabort(unsigned long address) { check(address, size); }
CHECKS(1) CHECKS(2) CHECKS(4) CHECKS(8) CHECKS(16)
void __asan_loadN_noabort(unsigned long address, unsigned long size) { check(address, size); }
void __asan_storeN_noabort(unsigned long address, unsigned long size) { check(address, size); }
void __asan_set_shadow_00(unsigned long at, unsigned long size) { memset((void *)at, 0, size); }
void *__asan_memcpy(void *to, const void *from, unsigned long size) { check((unsigned long)to, size); check((unsigned long)from, size); return memcpy(to, from, size); }
void *__asan_memmove(void *to, const void *from, unsigned long size) { check((unsigned long)to, size); check((unsigned long)from, size); return memmove(to, from, size); }
void *__asan_memset(void *to, int value, unsigned long size) { check((unsigned long)to, size); return memset(to, value, size); }

struct described { unsigned long begins, size, with_room, name, module, dynamic, location, indicator; };
void __asan_register_globals(struct described *table, unsigned long count) {
    unsigned long first = ~0UL, last = 0;
    for (unsigned long at = 0; at < count; at++) {
        if (table[at].begins < first) first = table[at].begins;
        if (table[at].begins + table[at].with_room > last) last = table[at].begins + table[at].with_room;
    }
    data_low = ((first >> 3) + MAP_BEGINS) & ~0xfffUL;
    data_high = (((last >> 3) + MAP_BEGINS) | 0xfffUL) + 1;
    if (mmap((void *)data_low, data_high - data_low, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0) != (void *)data_low) { data_high = data_low; return; }
    for (unsigned long at = 0; at < count; at++) {
        unsigned long end = table[at].begins + table[at].size;
        signed char *mark = (signed char *)((end >> 3) + MAP_BEGINS);
        if (end & 7) *mark++ = end & 7;
        while (mark < (signed char *)(((table[at].begins + table[at].with_room) >> 3) + MAP_BEGINS)) *mark++ = (signed char)0xf9;
    }
}

static void mark(unsigned long from, unsigned long to, signed char with) {
    for (unsigned long at = (from >> 3) + MAP_BEGINS; at < (to >> 3) + MAP_BEGINS; at++) if (at >= low && at < high) *(signed char *)at = with;
}
void __asan_alloca_poison(void *address, long size) {
    unsigned long begins = (unsigned long)address;
    unsigned long whole = (size + 7) & ~7UL, padded = (size + 31) & ~31UL;
    mark(begins, begins + whole, 0);
    if (size & 7) *(signed char *)(((begins + size) >> 3) + MAP_BEGINS) = size & 7;
    mark(begins - 32, begins, (signed char)0xca);
    mark(begins + whole, begins + padded + 32, (signed char)0xcb);
}
void __asan_allocas_unpoison(void *top, long bottom) {
    if (!top || (unsigned long)top > (unsigned long)bottom) return;
    mark((unsigned long)top, (unsigned long)bottom, 0);
}
