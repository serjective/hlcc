#include <stdio.h>
typedef union { unsigned __val; struct { unsigned short owner, next; }; } ticket_t;
struct pair { unsigned char a, b; };
__attribute__((noinline)) static ticket_t take(ticket_t *lock) {
    ticket_t old, next;
    asm volatile("ldr %w0, %2\n\tadd %w1, %w0, #0x10000\n\tstr %w1, %2" : "=&r"(old), "=&r"(next) : "Q"(*lock) : "memory");
    return old;
}
__attribute__((noinline)) static struct pair swap(struct pair p) { asm("rev16 %w0, %w0" : "+r"(p)); return p; }
int main(void) {
    ticket_t lock = { .__val = 0x00030005 };
    ticket_t old = take(&lock);
    struct pair p = swap((struct pair){ 6, 7 });
    printf("%x %x %u %u %u %u\n", old.__val, lock.__val, old.owner, old.next, p.a, p.b);
    return 0;
}
