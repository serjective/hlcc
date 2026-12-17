enum A : unsigned char;
static_assert(sizeof(enum A) == 1);
enum A : unsigned char { low = 65, mid, high };
enum A : unsigned char *p;
static_assert(high == 67);
struct B { enum A a; struct B *next; };
constexpr float f = 1.5f;
constexpr double g = f == 1.5 ? f + 1 : 0;
static_assert(g > f && g == 2.5 && !(f > g));
int main(void) {
    struct B b = { high, nullptr };
    p = &b.a;
    return *p != 67 || b.next != nullptr;
}
