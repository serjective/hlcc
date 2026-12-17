int counter = 60;
static long total;
unsigned char bytes[16];
const int limit = 7;
const char *names = "ama kofi yaa";
int *nowhere = 0;
struct pair { int first; long second; } shared;
static void record(int value) { total += value; bytes[value & 15] += 1; }
static int spaces(const char *text) { int n = 0; while (*text) { if (*text == ' ') n++; text++; } return n; }
int main(void) {
    for (int i = 0; i < limit; i++) record(i * i);
    counter += limit;
    shared.first = counter;
    shared.second = total;
    struct pair *p = &shared;
    int filled = 0;
    for (int i = 0; i < 16; i++) filled += bytes[i] != 0;
    return (p->first + (int)p->second + filled * 3 + spaces(names) + (nowhere == 0)) % 251;
}
