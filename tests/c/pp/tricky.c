#define EMPTY
#define ID(x) x
#define CAT(a, b) a ## b
#define XCAT(a, b) CAT(a, b)
#define STR(x) #x
#define XSTR(x) STR(x)
#define APPLY(f, ...) f(__VA_ARGS__)
#define SELF SELF + 1
#define LPAREN (
#define F(a, b) [a|b]
#define TWO 1, 2
ID(ID(ID(kofi))) ID() ID(EMPTY) ID((a, b)) ID(SELF)
CAT(ko, fi) XCAT(CAT(a, b), c) CAT(, x) CAT(x, ) CAT(1, 0) CAT(0x, ff) CAT(1, .5)
STR(  a   +   b  ) STR("quoted \"text\"") STR('\\') STR(a
   b) STR(TWO) XSTR(__LINE__) STR() XSTR(EMPTY)
APPLY(F, 1, 2) APPLY(F, TWO) APPLY(ID, x) APPLY(STR, a b)
F LPAREN 1, 2) F
(3, 4) F EMPTY (5, 6)
#define NIL(xxx) xxx
#define G_0(arg) NIL(G_1)(arg)
#define G_1(arg) NIL(arg)
G_0(42)
#define obj(a) a + obj(a)
obj(obj(1))
#define CALL(m) m(1)
#define NOARGS() none
CALL(ID) ID(CALL)(ID) NOARGS LPAREN ) ID(NOARGS)()
#define COMMA ,
#define PAIR(a, b) <a;b>
PAIR(1 COMMA 2, 3) ID(PAIR)(4, 5)
#define VA(first, ...) first|__VA_ARGS__|
VA(1) VA(1,) VA(1, 2, 3) VA((1, 2), (3, 4))
a = b/**/+/**/c; d = e //comment
+ f; g = "str" L"wide" 'c' 1.5e+10 0x1p-3 .5 ... ->
