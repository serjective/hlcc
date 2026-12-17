#include <stdio.h>
#include <string.h>

extern int adwini_count;
extern __thread int adwini_calls;
int adwini_weave(int n);
const char *adwini_describe(void);
int adwini_loaded(void);

const char *adwini_name(void) { return "kente"; }

int main(void) {
    int woven = adwini_weave(0);
    adwini_count += 7;
    int again = adwini_weave(1);
    const char *line = adwini_describe();
    printf("%d %d %s %d %d\n", woven, again, line, adwini_calls, adwini_loaded());
    int named = strcmp(line, "kente akoben 2") == 0 || strcmp(line, "adwini akoben 2") == 0;
    return woven == 67 && again == 75 && named && adwini_calls == 2 && adwini_loaded() == 67 ? 67 : 1;
}
