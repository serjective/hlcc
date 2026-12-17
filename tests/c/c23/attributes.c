#if __has_c_attribute(maybe_unused) < 201904L || !__has_c_attribute(nodiscard)
#error attr
#endif
[[nodiscard("please")]] int f([[maybe_unused]] int x) { return 67; }
[[deprecated]] int old;
int main(void) {
    [[maybe_unused]] int k = 1;
    int v = 0;
    switch (v) {
      case 0: v = 66; [[fallthrough]];
      case 1: v++; break;
      default: return 2;
    }
    return f(2) != v || !_Generic(u8"x", unsigned char*: 1, default: 0);
}
