typedef __builtin_va_list va_list;
int printf(const char *format, ...);
int vsnprintf(char *buffer, unsigned long size, const char *format, va_list arguments);
static int report(char *buffer, unsigned long size, const char *format, ...) {
    va_list arguments;
    __builtin_va_start(arguments, format);
    int written = vsnprintf(buffer, size, format, arguments);
    __builtin_va_end(arguments);
    return written;
}
static double average(int count, ...) {
    va_list arguments, again;
    __builtin_va_start(arguments, count);
    __builtin_va_copy(again, arguments);
    double total = 0;
    for (int i = 0; i < count; i++) total += __builtin_va_arg(arguments, double);
    double first = count ? __builtin_va_arg(again, double) : 0;
    __builtin_va_end(again);
    __builtin_va_end(arguments);
    return count ? total / count + first * 0 : 0;
}
static long pick(int which, ...) {
    va_list arguments;
    __builtin_va_start(arguments, which);
    long value = 0;
    for (int i = 0; i <= which; i++) value = __builtin_va_arg(arguments, long);
    __builtin_va_end(arguments);
    return value;
}
int main(void) {
    char line[96];
    int written = report(line, sizeof line, "%s has %d regions, %.1f%% urban, code %c%c, %lu", "Ghana", 16, 56.7, 'G', 'H', 233UL);
    printf("%s|%d\n", line, written);
    printf("%.3f %.3f %ld %ld\n", average(4, 1.0, 2.5, 4.0, 0.5), average(0), pick(0, 67L), pick(9, 1L, 2L, 3L, 4L, 5L, 6L, 7L, 8L, 9L, 10L));
    return written;
}
