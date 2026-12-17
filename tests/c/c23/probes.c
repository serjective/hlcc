#define RESOURCE "k.bin"
#define PROBE(...) __has_embed(__VA_ARGS__)
#define HEADER(x) __has_include(x)
#define ATTRIBUTE nodiscard
#define ATTRIBUTE_TEST __has_c_attribute

#if !defined(__has_embed) || !defined(__has_include) || !defined(__has_c_attribute)
#error missing feature test
#endif
#if __COUNTER__ != 0 || PROBE(RESOURCE limit(__COUNTER__)) != __STDC_EMBED_FOUND__ || !HEADER(RESOURCE) || PROBE("empty.bin") != __STDC_EMBED_EMPTY__
#error mixed resource probes
#endif
#if HEADER("missing.h")
#error unexpected header
#elif PROBE(RESOURCE limit(0)) == __STDC_EMBED_EMPTY__ && !PROBE("absent.bin")
static_assert(__COUNTER__ == 2);
#else
#error wrong result for zero length or absent resource
#endif
#if !__has_c_attribute(ATTRIBUTE) || !ATTRIBUTE_TEST(ATTRIBUTE) || __has_c_attribute(nodiscard::unknown)
#error wrong attribute result
#endif
int main(void) { return 0; }
