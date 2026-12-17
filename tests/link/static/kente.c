int kente_stripes[4] = {6, 7, 60, 61};
const char *const kente_names[] = {"adwinasa", "akwaaba", "oyokoman"};
int kente_seen;
__attribute__((weak)) int kente_bonus(void);

int kente_total(void) {
    int total = 0;
    for (int i = 0; i < 4; i++) total += kente_stripes[i];
    kente_seen++;
    return kente_bonus ? total + kente_bonus() : total;
}
