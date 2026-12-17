static int calls;
static int counted(int value) { calls++; return value + 1; }
static int exchange(int kofi, int ama, int rounds) {
    int yaw = 1;
    for (int round = 0; round < rounds; round++) {
        int held = kofi;
        kofi = ama;
        ama = held;
        int next = yaw;
        yaw = kofi;
        kofi = ama;
        ama = next;
    }
    return kofi * 100 + ama * 10 + yaw;
}
static long crowded(int rounds) {
    long a = 1, b = 2, c = 3, d = 4, e = 5, f = 6, g = 7, h = 8, i = 9, j = 10, k = 11, l = 12, m = 13, n = 14;
    for (int round = 0; round < rounds; round++) {
        a += n; b += a; c += b; d += c; e += d; f += e; g += f;
        h += g; i += h; j += i; k += j; l += k; m += l; n += m;
        if (n > 100000) n -= 99991;
    }
    return a + b + c + d + e + f + g + h + i + j + k + l + m + n;
}
static double flowing(int rounds) {
    double a = 0.5, b = 1.5, c = 2.5, d = 3.5, e = 4.5, f = 5.5, g = 6.5, h = 7.5, i = 8.5, j = 9.5;
    float narrow = 0.25f;
    for (int round = 0; round < rounds; round++) {
        a += b * 0.5; b += c * 0.5; c += d * 0.5; d += e * 0.5; e += f * 0.5;
        f += g * 0.5; g += h * 0.5; h += i * 0.5; i += j * 0.5; j += a * 0.125;
        narrow += (float)counted(round) * 0.5f;
    }
    return a + b + c + d + e + f + g + h + i + j + narrow;
}
static int across(int start) {
    int first = start * 3;
    int second = counted(first);
    int third = counted(second) + first;
    int fourth = counted(third) + second + first;
    return counted(fourth) + third + second + first;
}
static int measured(int length) {
    int total = 0;
    for (int round = 1; round <= 3; round++) {
        int row[length * round];
        for (int at = 0; at < length * round; at++) row[at] = at + round;
        for (int at = 0; at < length * round; at++) total += row[at];
    }
    return total;
}
static int turning(double esi, double kwame, double abena, int turns) {
    int count = 0;
    while (count < turns) {
        double first = esi;
        esi = kwame;
        kwame = abena;
        abena = first;
        count++;
    }
    return (int)(esi * 100 + kwame * 10 + abena);
}
int main(void) {
    int result = 0;
    if (exchange(1, 2, 5) == 112) result += 1;
    if (crowded(9) == 6337018211L) result += 2;
    double flowed = flowing(6);
    if (flowed > 564.14 && flowed < 564.15) result += 4;
    if (across(2) == 56 && calls == 10) result += 8;
    if (measured(4) == 156) result += 16;
    if (turning(1.0, 2.0, 3.0, 4) == 231) result += 36;
    return result;
}
