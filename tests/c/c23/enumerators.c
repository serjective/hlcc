#include <limits.h>
enum Wide { Huge = ULLONG_MAX - 1, Last };
enum Across { Max = INT_MAX, Next, During = sizeof(Next) };
enum Increasing { High = 4294967295U, Higher, Width = sizeof(Higher) };
enum Mixed { Zero = 0, Original = 2147483648LL, Bytes = sizeof(Original) };
enum Top { First = 0x8000000000000000ULL, Second, Third };
static_assert(Huge > 0 && Last == ULLONG_MAX && Last + 1 == 0);
static_assert(sizeof(enum Wide) == 8 && sizeof(Huge) == 8);
static_assert(Next == 2147483648U && During == 8);
static_assert(Higher == 4294967296ULL && Width == 8);
static_assert(Bytes == 8 && sizeof(Original) == sizeof(enum Mixed));
static_assert(Second > 0 && Third > Second);
int main(void) {
    volatile enum Wide x = Last;
    volatile enum Across y = Next;
    return x <= 0 || x + 1 != 0 || y <= 0;
}
