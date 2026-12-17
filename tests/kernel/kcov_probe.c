#include <fcntl.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

#define KCOV_INIT_TRACE _IOR('c', 1, unsigned long)
#define KCOV_ENABLE _IO('c', 100)
#define KCOV_DISABLE _IO('c', 101)
#define KCOV_TRACE_PC 0
#define COVER_SIZE (64 << 10)

int main(void) {
    int kcov = open("/sys/kernel/debug/kcov", O_RDWR);
    if (kcov == -1) { perror("kcov: open /sys/kernel/debug/kcov"); return 1; }
    if (ioctl(kcov, KCOV_INIT_TRACE, COVER_SIZE)) { perror("kcov: init"); return 1; }
    unsigned long *cover = mmap(NULL, COVER_SIZE * sizeof(unsigned long), PROT_READ | PROT_WRITE, MAP_SHARED, kcov, 0);
    if (cover == MAP_FAILED) { perror("kcov: mmap"); return 1; }
    if (ioctl(kcov, KCOV_ENABLE, KCOV_TRACE_PC)) { perror("kcov: enable"); return 1; }
    __atomic_store_n(&cover[0], 0, __ATOMIC_RELAXED);
    int nothing = open("/dev/null", O_RDONLY);
    char byte;
    (void)read(nothing, &byte, 1);
    close(nothing);
    unsigned long count = __atomic_load_n(&cover[0], __ATOMIC_RELAXED);
    unsigned long outside = 0;
    for (unsigned long i = 0; i < count && i + 1 < COVER_SIZE; i++) {
        if (cover[i + 1] < 0xffff000000000000ul) outside++;
    }
    if (ioctl(kcov, KCOV_DISABLE, 0)) { perror("kcov: disable"); return 1; }
    if (count == 0) { printf("kcov: no pcs recorded\n"); return 1; }
    if (outside != 0) { printf("kcov: %lu pcs, %lu outside the kernel\n", count, outside); return 1; }
    printf("kcov: %lu pcs, all in the kernel\n", count);
    return 0;
}
