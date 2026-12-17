enum { PUSH, ADD, TWICE, SWAP, DROP, LOOP, HALT };
static int run(const unsigned char *code) {
    static const void *const table[] = { &&push, &&add, &&twice, &&swap, &&drop, &&loop, &&halt };
    int stack[16];
    int top = 0;
    int rounds = 0;
    const unsigned char *start = code;
    goto *table[*code++];
push:  stack[top++] = *code++; goto *table[*code++];
add:   top--; stack[top - 1] += stack[top]; goto *table[*code++];
twice: stack[top - 1] *= 2; goto *table[*code++];
swap:  { int kofi = stack[top - 1]; stack[top - 1] = stack[top - 2]; stack[top - 2] = kofi; } goto *table[*code++];
drop:  top--; goto *table[*code++];
loop:  if (++rounds < 3) code = start; goto *table[*code++];
halt:  return stack[top - 1] + rounds;
}
static int pick(int ama) {
    void *where = ama > 5 ? &&large : &&small;
    int seen = 0;
    goto *where;
small: seen += 7; where = &&done; goto *where;
large: seen += 60; where = &&small; goto *where;
done:  return seen;
}
int main(void) {
    static const unsigned char code[] = { PUSH, 9, PUSH, 20, SWAP, TWICE, ADD, PUSH, 3, DROP, LOOP, HALT };
    return run(code) + pick(9) + pick(1);
}
