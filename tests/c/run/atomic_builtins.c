#define CHECK_UPDATE(op, result) do { \
    unsigned n = 13; \
    if (__atomic_fetch_##op(&n, 6, __ATOMIC_RELAXED) != 13 || n != (result)) return __LINE__; \
    n = 13; \
    if (__atomic_##op##_fetch(&n, 6, __ATOMIC_ACQ_REL) != (result) || n != (result)) return __LINE__; \
    n = 13; \
    if (__sync_fetch_and_##op(&n, 6) != 13 || n != (result)) return __LINE__; \
    n = 13; \
    if (__sync_##op##_and_fetch(&n, 6) != (result) || n != (result)) return __LINE__; \
} while (0)

int main(void) {
    CHECK_UPDATE(add, 19u);
    CHECK_UPDATE(sub, 7u);
    CHECK_UPDATE(and, 4u);
    CHECK_UPDATE(or, 15u);
    CHECK_UPDATE(xor, 11u);
    unsigned bits = 13;
    if (__atomic_fetch_nand(&bits, 6, __ATOMIC_RELAXED) != 13 || bits != ~4u) return __LINE__;
    if (__atomic_nand_fetch(&bits, 6, __ATOMIC_RELAXED) != ~2u || bits != ~2u) return __LINE__;

    int n = 0, desired = 41, expected = 0, old = 0;
    __atomic_store(&n, &desired, __ATOMIC_RELEASE);
    desired = 67;
    if (__atomic_compare_exchange(&n, &expected, &desired, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) return __LINE__;
    if (expected != 41 || n != 41) return __LINE__;
    if (!__atomic_compare_exchange(&n, &expected, &desired, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) return __LINE__;
    __atomic_exchange(&n, &expected, &old, __ATOMIC_SEQ_CST);
    if (n != 41) return __LINE__;
    return old;
}
