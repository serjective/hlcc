static int kente(int strip) {
    switch (strip) {
    case 3: return 30;
    case 4: return 41;
    case 5: return 52;
    case 6: return 63;
    case 8: return 85;
    case 9: return 96;
    default: return 1;
    }
}
static int below(int depth) {
    switch (depth) {
    case -4: return 2;
    case -3: return 3;
    case -2: return 5;
    case -1: return 7;
    case 0: return 11;
    case 1: return 13;
    }
    return 17;
}
static int apart(long far) {
    switch (far) {
    case 67: return 1;
    case 6700: return 2;
    case 670000: return 3;
    case -67000000000L: return 4;
    case 67000000000L: return 5;
    default: return 6;
    }
}
static int narrow(signed char letter) {
    switch (letter) {
    case -2: return 1;
    case -1: return 2;
    case 0: return 3;
    case 1: return 4;
    case 2: return 5;
    }
    return 9;
}
static int wide(unsigned long long big) {
    switch (big) {
    case 0xffffffffffffff00ULL: return 1;
    case 0xffffffffffffff01ULL: return 2;
    case 0xffffffffffffff02ULL: return 3;
    case 0xffffffffffffff03ULL: return 4;
    case 0xffffffffffffff05ULL: return 5;
    default: return 0;
    }
}
static int fallen(int step) {
    int total = 0;
    switch (step) {
    case 10: total += 1;
    case 11: total += 2;
    case 12: total += 4;
    case 13: total += 8; break;
    case 14: total += 16;
    }
    return total;
}
int main(void) {
    int total = 0;
    for (int strip = 0; strip < 12; strip++) total += kente(strip);
    for (int depth = -6; depth < 4; depth++) total += below(depth);
    long far[7] = { 67, 6700, 670000, -67000000000L, 67000000000L, 0, 68 };
    for (int index = 0; index < 7; index++) total += apart(far[index]);
    for (int letter = -128; letter < 128; letter += 1) total += narrow((signed char)letter) == 9 ? 0 : narrow((signed char)letter);
    total += narrow((signed char)258);
    for (unsigned long long low = 0; low < 8; low++) total += wide(0xffffffffffffff00ULL + low) + wide(low);
    for (int step = 8; step < 17; step++) total += fallen(step);
    return total % 251;
}
