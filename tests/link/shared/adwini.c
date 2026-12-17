#include <stdio.h>

int adwini_count = 60;
__thread int adwini_calls;
static __thread int adwini_private = 7;
static const char *const motifs[] = {"nkyinkyim", "dwennimmen", "akoben"};

__attribute__((visibility("hidden"))) int adwini_hidden(int x) { return x + 1; }

const char *adwini_name(void) { return "adwini"; }

int adwini_weave(int n) {
    adwini_calls++;
    adwini_private += n;
    return adwini_count + adwini_hidden(adwini_private - 1);
}

const char *adwini_describe(void) {
    static char line[64];
    snprintf(line, sizeof line, "%s %s %d", adwini_name(), motifs[adwini_calls % 3], adwini_calls);
    return line;
}

static int loaded;
__attribute__((constructor)) static void opened(void) { loaded = 67; }
int adwini_loaded(void) { return loaded; }
