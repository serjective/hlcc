#define KOFI 67
#define AMA
#if KOFI == 67 && defined(AMA) && !defined YAA
int taken_one;
#elif 1
int not_taken;
#else
int never;
#endif
#ifdef YAA
int skipped; it's fine ' to have odd text here "
# if 1
int still_skipped;
# endif
#elif (KOFI >> 1) == 33 && -1 < 0u == 0
int taken_two;
#endif
#if 0
#elif KOFI > 100
#elif KOFI > 50 ? 1 : 0
int taken_three;
#else
int no;
#endif
#ifndef AMA
int no_again;
#else
# if 'a' == 97 && 0x10 == 16 && 010 == 8
int taken_four;
# endif
#endif
#if (2 || 1 / 0) && (0x7fffffffffffffff + 1 < 0)
int taken_five;
#endif
#undef KOFI
#if KOFI
int gone;
#endif
int last_line = __LINE__;
