int printf(const char *format, ...);
int snprintf(char *buffer, unsigned long size, const char *format, ...);
unsigned long strlen(const char *text);
struct city { const char *name; int people; double area; };
static const struct city cities[] = { { "Accra", 2514000, 225.67 }, { "Kumasi", 3630000, 254.0 }, { "Tamale", 950000, 646.9 } };
int main(void) {
    char line[64];
    int total = 0;
    for (unsigned i = 0; i < sizeof cities / sizeof cities[0]; i++) {
        float density = (float)(cities[i].people / cities[i].area);
        short rank = (short)(i + 1);
        char initial = cities[i].name[0];
        int written = snprintf(line, sizeof line, "%d. %-8s %c %9d %8.2f %.1f", rank, cities[i].name, initial, cities[i].people, cities[i].area, density);
        printf("%s|%d\n", line, written);
        total += written + (int)strlen(line);
    }
    printf("%ld %lu %x %5.3e %s\n", -67L, 67UL, 255u, 0.000067, total > 0 ? "ok" : "bad");
    return total % 251;
}
