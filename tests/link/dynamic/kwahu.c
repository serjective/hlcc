#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern char **environ;
static int (*const say)(const char *) = puts;

int main(void) {
    setenv("KWAHU", "67", 1);
    int seen = 0;
    for (char **entry = environ; *entry; entry++) {
        if (strcmp(*entry, "KWAHU=67") == 0) seen = 1;
    }
    void *found = dlsym(RTLD_DEFAULT, "puts");
    fprintf(stdout, "%d %d\n", seen, found == (void *)say);
    say("akwaaba kwahu");
    return seen && found == (void *)say ? 67 : 1;
}
