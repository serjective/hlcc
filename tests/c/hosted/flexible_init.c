#include <stdio.h>
typedef volatile signed long prel64_t;
#define PREL64(type, name) union { type *name; prel64_t name ## _prel; }
struct ov { long val, mask; }; typedef int filter_fn(long);
struct desc { char name[20]; PREL64(struct ov, override); struct { char name[10]; unsigned char shift, width; PREL64(filter_fn, filter); } fields[]; };
static struct ov the_override;
static int filt(long v) { return v > 3; }
static int filt2(long v) { return v > 5; }
#define FIELD(n, s, f) { .name = n, .shift = s, .width = 4, .filter = f }
static const struct desc d1 = { .name = "mmfr1", .override = &the_override, .fields = { FIELD("vh", 8, filt), FIELD("x", 12, (void *)0), FIELD("y", 16, filt2), {} } };
static const struct desc *const all[] = { &d1 };
int check_tail(void);
int main(void) {
    const struct desc *d = all[0];
    printf("%d\n", check_tail());
    printf("%s %d %zu\n", d->name, d->override == &the_override, sizeof(struct desc));
    for (int i = 0; d->fields[i].name[0]; i++) printf("%s %d %d %d\n", d->fields[i].name, d->fields[i].shift, d->fields[i].width, d->fields[i].filter ? d->fields[i].filter(4) : -1);
    return 0;
}
struct tail { int n; struct { char name[6]; short v; } items[]; };
static const struct tail t1 = { 2, { { "ab", 5 }, { "cd", 6 }, {} } };
static const char after[8] = "AFTER";
struct text { int n; char s[]; };
static struct text t2 = { 3, { "kofi" } };
static const char after2[8] = "AFTER2";
int check_tail(void) {
    int n = 0;
    while (t1.items[n].name[0]) n++;
    return n * 100 + (int)sizeof(t2) + (t2.s[4] == 0) * 10 + (after[0] == 'A') + (after2[5] == '2');
}
