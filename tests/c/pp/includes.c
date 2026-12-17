#include "includes_guarded.h"
#include "includes_guarded.h"
#define HEADER "includes_once.h"
#include HEADER
#include HEADER
int total = GUARDED + ONCE;
const char *where = __FILE__;
int line = __LINE__;
