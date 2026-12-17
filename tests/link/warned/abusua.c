#include <pwd.h>
#include <stdio.h>

int main(void) {
    struct passwd *(*lookup)(const char *) = getpwnam;
    printf("abusua %d\n", lookup != 0);
    return 67;
}
