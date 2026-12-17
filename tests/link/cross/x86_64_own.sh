#!/bin/bash
# WORK (argument 2) is deleted and recreated.
set -u
bin=$1; work=$2
rm -rf "$work"; mkdir -p "$work"; cd "$work" || exit 1
passed=0; failed=0
ok() { echo "ok $1"; passed=$((passed + 1)); }
bad() { echo "FAILED $1: $2"; failed=$((failed + 1)); }
case $(gcc -dumpmachine) in x86_64*) ;; *) echo "x86-64: gcc is not an x86-64 compiler"; exit 2 ;; esac

cat > size.s <<'S'
.globl main
.text
main:
  mov $kofi@SIZE, %eax
  add ama_size(%rip), %eax
  sub $ama@SIZE-3, %eax
  ret
.data
kofi: .skip 60
.size kofi, 60
ama_size: .quad ama@SIZE
.section .note.GNU-stack,"",@progbits
S
echo 'char ama[7];' > ama.c
gcc size.s ama.c -o size-ref && ./size-ref; reference=$?
gcc -B "$bin" size.s ama.c -o size-hld 2> size.err && ./size-hld; status=$?
if [ $status = 63 ] && [ $reference = 63 ]; then ok symbol-size; else bad symbol-size "exit $status (GNU ld's: $reference) $(head -2 size.err)"; fi

cat > large.c <<'C'
char big_zero[5000];
char big_data[5000] = {60};
const char big_const[5000] = {7};
int small;
int main(void) { return big_zero[4999] + big_data[0] + big_const[0] + small; }
C
gcc -B "$bin" -mcmodel=medium -mlarge-data-threshold=100 large.c -o large 2> large.err && ./large; status=$?
order=$(readelf -SW large | grep -oE ' \.(lrodata|rodata|text|data|ldata|bss|lbss) ' | tr -d ' \n')
marked=$(readelf -SW large | grep -E ' \.l(rodata|data|bss) ' | grep -c -E ' W?Al ')
if [ $status = 67 ] && [ "$order" = ".lrodata.rodata.text.data.ldata.bss.lbss" ] && [ "$marked" = 3 ]; then ok large-sections
else bad large-sections "exit $status, order $order, marked $marked $(head -2 large.err)"; fi

printf '__thread int yaa = 60;\nint one(void) { return yaa; }\n' > pair1.c
printf 'extern __thread int yaa;\nstatic __thread int own = 7;\nint two(void) { return yaa + own; }\n' > pair2.c
printf 'extern __thread int yaa;\nstatic __thread int mine;\nint three(void) { return yaa + mine; }\n' > pair3.c
printf 'int one(void), two(void), three(void);\nint main(void) { return two() + three() - one(); }\n' > pair_main.c
gcc -fPIC -shared pair1.c pair2.c pair3.c -o libpair-ref.so
gcc -B "$bin" -fPIC -shared pair1.c pair2.c pair3.c -o libpair.so 2> pair.err
gcc -B "$bin" pair_main.c ./libpair.so -o pair 2>> pair.err && LD_LIBRARY_PATH=. ./pair; status=$?
count() { readelf -rW "$1" | grep -c "$2"; }
if [ $status = 67 ] && [ "$(count libpair.so DTPMOD64)" = "$(count libpair-ref.so DTPMOD64)" ] && [ "$(count libpair.so DTPOFF64)" = "$(count libpair-ref.so DTPOFF64)" ]; then
    ok thread-local-pairs; else bad thread-local-pairs "exit $status, DTPMOD64 $(count libpair.so DTPMOD64) (GNU ld's: $(count libpair-ref.so DTPMOD64)) $(head -2 pair.err)"; fi

cat > direct.c <<'C'
#include <stdio.h>
int adwoa = 60;
int esi(void) { return 7; }
int main(void) { printf("%d\n", adwoa + esi()); return adwoa + esi(); }
C
gcc -B "$bin" -fPIC -fno-plt -O1 -pie direct.c -o direct 2> direct.err && ./direct > direct.out; status=$?
objdump -d direct > direct.dis
if [ $status = 67 ] && [ "$(cat direct.out)" = 67 ] && grep -q 'addr32 call.*<esi>' direct.dis && grep -q 'lea.*<adwoa>' direct.dis &&
   grep -q 'call.*\*.*(%rip)' direct.dis && ! readelf -rW direct | grep -q -E ' (adwoa|esi)( |$)'; then ok direct-loads
else bad direct-loads "exit $status $(head -2 direct.err)"; fi

echo "x86-64: $passed ok, $failed failed"
