#include <limits.h>

union Number { int first, second; };
struct Pair { union Number left, right; };
struct Box { int n; union { int a, b; }; };

constexpr union Number zero = {};
constexpr struct Pair p = { .left.first = 60, .right.second = 7 };
constexpr union Number copy = p.right;
constexpr struct Box box = { .b = 67 };

static_assert(zero.first == 0);
static_assert(p.left.first + copy.second == box.b);
static_assert(0 && (INT_MAX + 1) ? 0 : 1);
static_assert((1 ? INT_MAX : -INT_MIN) == INT_MAX);
static_assert((long long)INT_MAX * INT_MAX == 4611686014132420609LL);
static_assert(UINT_MAX + 1U == 0 && 0ULL - 1ULL == ULLONG_MAX);
static_assert((-9223372036854775807LL - 1) / 1 == LLONG_MIN);

int main(void) {
    constexpr struct Pair local = { .left = copy, .right = p.left };
    const struct Pair *address = &local;
    return address->left.second + address->right.first != 67 || box.b != 67;
}
