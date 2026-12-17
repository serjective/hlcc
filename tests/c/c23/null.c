#include <stddef.h>
#include <stdbool.h>
static_assert(_Generic(true, bool: 1, default: 0));
static_assert(_Generic(nullptr, nullptr_t: 1, void*: 0));
static_assert(!nullptr && nullptr == 0);
int *global = nullptr;
nullptr_t echo(nullptr_t a) { return a; }
int main(void) {
    bool b = true;
    int i = {};
    nullptr_t n = {};
    int *p = b ? echo(n) : &i;
    return p != nullptr || global != n || !!n || (bool)nullptr != false || n != 0 || i;
}
