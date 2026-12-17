#include <stdint.h>
#include <stdio.h>
#include <string.h>

extern int32_t drina_sum(int32_t n);
extern int64_t kumasi_factorial(int64_t n);
extern int32_t edirne_wrap_add(int32_t a, int32_t b);
extern int32_t mostar_unsigned_divide(int32_t a, int32_t b);
extern int32_t ohrid_signed_remainder(int32_t a, int32_t b);
extern int32_t izmir_shifts(int32_t a, int32_t b);
extern int32_t trabzon_narrow(int32_t a);
extern int32_t kotor_select(int32_t c, int32_t a, int32_t b);
extern int32_t accra_max3(int32_t a, int32_t b, int32_t c);
extern int64_t bursa_squares(int64_t n);
extern int32_t tamale_next(void);
extern int32_t tamale_count;
extern int32_t konya_year(int32_t i);
extern const char *varna_name(void);
extern const char *tema_second(void);
extern int64_t skopje_copy(int64_t x);
extern int32_t (*const izmit_handler)(int32_t);
extern int32_t izmir_classify(int32_t x);
extern int32_t kumasi_dispatch(int32_t i, int32_t x);
extern double tuna_mean(double a, double b);
extern int32_t drina_scale(int32_t n, int32_t k);
struct Pair { int64_t a, b; };
struct Vec { double x, y, z; };
struct Big { int64_t v[4]; };
extern int64_t ohrid_pair_sum(struct Pair p);
extern double tuna_vec_sum(struct Vec v);
extern struct Big konya_big(int64_t seed);
extern int64_t skopje_last(int64_t a1, int64_t a2, int64_t a3, int64_t a4, int64_t a5, int64_t a6, int64_t a7,
                           struct Pair p, struct Big b);
extern struct Pair ohrid_divide(int64_t a, int64_t b);
extern int64_t konya_total(int64_t seed);
int64_t c_big_total(struct Big b) { return b.v[0] + b.v[1] * 10 + b.v[2] * 100 + b.v[3] * 1000; }

static int failures;
static void expect(const char *name, int64_t actual, int64_t wanted) {
    if (actual != wanted) {
        fprintf(stderr, "%s: got %lld, wanted %lld\n", name, (long long)actual, (long long)wanted);
        failures++;
    }
}
static int32_t max2(int32_t a, int32_t b) { return a > b ? a : b; }

int main(void) {
    static const int32_t samples[] = {0, 1, -1, 2, 7, -7, 67, -67, 255, 256, 300, -128, 65535,
                                      INT32_MAX, INT32_MIN, INT32_MIN + 1, 0x12345678};
    const int count = (int)(sizeof samples / sizeof samples[0]);
    for (int32_t n = 0; n <= 67; n++) expect("drina_sum", drina_sum(n), n * (n + 1) / 2);
    expect("drina_sum", drina_sum(-5), 0);
    int64_t factorial = 1;
    for (int64_t n = 0; n <= 20; n++) {
        if (n > 1) factorial *= n;
        expect("kumasi_factorial", kumasi_factorial(n), factorial);
    }
    for (int i = 0; i < count; i++) {
        int32_t a = samples[i];
        expect("trabzon_narrow", trabzon_narrow(a), (int8_t)(uint8_t)a);
        for (int j = 0; j < count; j++) {
            int32_t b = samples[j];
            expect("edirne_wrap_add", edirne_wrap_add(a, b), (int32_t)((uint32_t)a + (uint32_t)b));
            if (b != 0) expect("mostar_unsigned_divide", mostar_unsigned_divide(a, b), (int32_t)((uint32_t)a / (uint32_t)b));
            if (b != 0 && !(a == INT32_MIN && b == -1)) expect("ohrid_signed_remainder", ohrid_signed_remainder(a, b), a % b);
            if (b >= 0 && b < 32) {
                /* Arithmetic right shift of a negative value, written without relying on it. */
                int32_t arithmetic = a < 0 ? (int32_t)~(~(uint32_t)a >> b) : (int32_t)((uint32_t)a >> b);
                expect("izmir_shifts", izmir_shifts(a, b), arithmetic ^ (int32_t)((uint32_t)a >> b));
            }
            expect("kotor_select", kotor_select(a, b, 67), a != 0 ? b : 67);
            expect("accra_max3", accra_max3(a, b, 67), max2(max2(a, b), 67));
            expect("accra_max3", accra_max3(67, a, b), max2(max2(67, a), b));
        }
    }
    for (int64_t n = 0; n <= 10; n++) expect("bursa_squares", bursa_squares(n), (n - 1) * n * (2 * n - 1) / 6);
    expect("tamale_count", tamale_count, 0);
    expect("tamale_next", tamale_next(), 1);
    expect("tamale_next", tamale_next(), 2);
    tamale_count = 66;
    expect("tamale_next", tamale_next(), 67);
    expect("tamale_count", tamale_count, 67);
    static const int32_t years[] = {1389, 1453, 1957, 2026};
    for (int32_t i = -8; i < 8; i++) expect("konya_year", konya_year(i), years[i & 3]);
    expect("varna_name", strcmp(varna_name(), "Kofi"), 0);
    expect("tema_second", strcmp(tema_second(), "ofi"), 0);
    expect("tema_second", tema_second() - varna_name(), 1);
    for (int i = 0; i < count; i++) {
        expect("skopje_copy", skopje_copy(samples[i] * (int64_t)0x100000001), samples[i] * (int64_t)0x100000001);
        expect("izmit_handler", izmit_handler(samples[i]), (int8_t)(uint8_t)samples[i]);
    }
    for (int i = 0; i < count; i++) {
        int32_t x = samples[i];
        expect("izmir_classify", izmir_classify(x), x == 1 ? 10 : x == 2 ? 20 : x == -1 ? 30 : 0);
        expect("kumasi_dispatch", kumasi_dispatch(0, x), (int32_t)((uint32_t)x + (uint32_t)x));
        expect("kumasi_dispatch", kumasi_dispatch(1, x), (int8_t)(uint8_t)x);
        if (x > -1000000 && x < 1000000)
            expect("drina_scale", drina_scale(x, i), (int32_t)((float)x * 1.5f) + ((double)i < 2.5 ? 1 : 2));
    }
    static const double reals[] = {0.0, -0.0, 1.5, -67.25, 1e300, -1e300, 4.9e-324, 0.1};
    for (int i = 0; i < 8; i++)
        for (int j = 0; j < 8; j++) {
            double got = tuna_mean(reals[i], reals[j]), wanted = (reals[i] + reals[j]) / 2;
            if (memcmp(&got, &wanted, sizeof got) != 0) {
                fprintf(stderr, "tuna_mean(%g, %g): got %a, wanted %a\n", reals[i], reals[j], got, wanted);
                failures++;
            }
        }
    for (int i = 0; i < count; i++) {
        int64_t a = samples[i] * (int64_t)67, b = samples[(i + 5) % count];
        struct Pair p = {a, b};
        struct Vec v = {(double)a, 0.5, (double)b};
        expect("ohrid_pair_sum", ohrid_pair_sum(p), a + b);
        expect("tuna_vec_sum", tuna_vec_sum(v) == (double)a + 0.5 + (double)b, 1);
        struct Big big = konya_big(a);
        for (int k = 0; k < 4; k++) expect("konya_big", big.v[k], a + k);
        expect("skopje_last", skopje_last(1, 2, 3, 4, 5, 6, 7, p, big), a - b + big.v[3]);
        expect("konya_total", konya_total(b), b + (b + 1) * 10 + (b + 2) * 100 + (b + 3) * 1000);
        if (b != 0) {
            struct Pair q = ohrid_divide(a, b);
            expect("ohrid_divide", q.a, a / b);
            expect("ohrid_divide", q.b, a % b);
        }
    }
    if (failures) fprintf(stderr, "hlcc integer ABI/semantics mismatches: %d\n", failures);
    return failures != 0;
}
