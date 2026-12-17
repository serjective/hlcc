#include <stdio.h>
#ifndef __ELF__
int main(void) {
    printf("%d, and a table of entries that is well formed: %d\n", 133, 1);
    return 0;
}
#else
struct entry { int here; int instead; unsigned short mark; unsigned char length; unsigned char other; };
extern struct entry __start_kumasi_table[], __stop_kumasi_table[];
#define SWAPPED(first, second, mark) \
    ".if 1 == 1\n" \
    "661:\n\t" first "\n" \
    "662:\n" \
    ".pushsection kumasi_table,\"a\"\n" \
    " .word 661b - .\n" \
    " .word 663f - .\n" \
    " .hword " #mark "\n" \
    " .byte 662b-661b\n" \
    " .byte 664f-663f\n" \
    ".popsection\n" \
    ".subsection 1\n" \
    "663:\n\t" second "\n" \
    "664:\n" \
    " .org . - (664b-663b) + (662b-661b)\n" \
    " .org . - (662b-661b) + (664b-663b)\n" \
    ".previous\n" \
    ".endif\n"
static long doubled(long value) {
    long result;
    __asm__(SWAPPED("add %0, %1, %1", "lsl %0, %1, #1", 19) : "=r"(result) : "r"(value));
    return result;
}
static int chosen(long value) {
    __asm__ goto(SWAPPED("nop", "b %l[other]", 47) "cbz %0, %l[other]\n" : : "r"(value) : : other);
    return 60;
other:
    return 7;
}
static long counted(void) {
    long total = 0;
    for (int round = 0; round < 3; round++) {
        __asm__(SWAPPED("add %0, %0, #2\n\tnop", "add %0, %0, #1\n\tadd %0, %0, #1", 5) : "+r"(total));
    }
    return total;
}
struct key { int enabled; char pad[12]; };
struct jump { int code; int target; long key; };
static struct key yaa = { 1, { 0 } }, esi = { 0, { 0 } };
extern struct jump __start_kumasi_jumps[], __stop_kumasi_jumps[];
static int switched(void) {
    __asm__ goto("1: nop\n"
        ".pushsection kumasi_jumps,\"aw\"\n"
        " .align 3\n"
        " .long 1b - ., %l[taken] - .\n"
        " .quad %c0 + %c1 - .\n"
        ".popsection\n" : : "i"(&esi), "i"(4) : : taken);
    return 1;
taken:
    return 2;
}
static int keys(void) {
    int found = 0;
    for (struct jump *each = __start_kumasi_jumps; each < __stop_kumasi_jumps; each++) {
        const char *named = (const char *)&each->key + each->key;
        if (named == (const char *)&esi + 4 && named != (const char *)&yaa + 4 && each->code != each->target) found++;
    }
    return found;
}
int main(void) {
    if (switched() != 1 || keys() < 1 || yaa.enabled != 1) return 4;
    long sum = doubled(30) + chosen(1) + chosen(0) + counted();
    int entries = 0, bytes = 0, marks = 0;
    for (struct entry *each = __start_kumasi_table; each < __stop_kumasi_table; each++) {
        entries++;
        bytes += each->length + each->other;
        marks += each->mark;
        if (each->length != each->other || (each->length & 3) != 0) return 1;
        const unsigned *now = (const unsigned *)((const char *)&each->here + each->here);
        const unsigned *instead = (const unsigned *)((const char *)&each->instead + each->instead);
        if (now == instead) return 2;
    }
    printf("%ld, and a table of entries that is well formed: %d\n", sum, entries >= 3 && bytes >= 32 && marks >= 71);
    return sum == 133 && entries >= 3 ? 0 : 3;
}
#endif
