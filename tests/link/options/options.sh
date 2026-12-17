#!/bin/bash
# WORK (argument 2) is deleted and recreated.
set -u
bin=$1; work=$2
rm -rf "$work"; mkdir -p "$work"; cd "$work" || exit 1
passed=0; failed=0
ok() { echo "ok $1"; passed=$((passed + 1)); }
bad() { echo "FAILED $1: $2"; failed=$((failed + 1)); }
link() { gcc -B "$bin" "$@"; }

echo 'int kofi; int main(void) { return 67 + kofi; }' > common1.c
echo 'int kofi;' > common2.c
gcc -fcommon -c common1.c common2.c
said=$(link common1.o common2.o -o common -Wl,--warn-common 2>&1); ./common; status=$?
if [ $status = 67 ] && echo "$said" | grep -q "hld: warning: .*common symbol is in more than one file: 'kofi'" &&
   ! link common1.o common2.o -o common-fatal -Wl,--warn-common,--fatal-warnings 2>/dev/null &&
   [ -z "$(link common1.o common2.o -o common-quiet 2>&1)" ]; then ok warn-common; else bad warn-common "status $status, said: $said"; fi

echo 'int ama = 5; void abena(void) {} int main(void) { return 67; }' > data.c
gcc -c data.c
link data.o -o data -Wl,--dynamic-list-data; ./data; status=$?
listed=$(readelf -W --dyn-syms data)
if [ $status = 67 ] && echo "$listed" | grep -qw ama && ! echo "$listed" | grep -qw abena; then ok dynamic-list-data; else bad dynamic-list-data "status $status; $listed"; fi

echo 'void adowa(void) {}' > symver.c
gcc -fPIC -c symver.c
link -shared symver.o -o libkente.so -Wl,--default-symver
link -shared symver.o -o libnamed.so -Wl,--default-symver,-soname,libkente.so.1
if readelf -W --dyn-syms libkente.so | grep -q ' adowa@@libkente\.so$' && readelf -W --dyn-syms libnamed.so | grep -q ' adowa@@libkente\.so\.1$'; then
    ok default-symver; else bad default-symver "$(readelf -W --dyn-syms libnamed.so | grep adowa)"; fi

said=$(link data.o -o verbose -Wl,--verbose 2>&1); ./verbose
if [ $? = 67 ] && echo "$said" | grep -q "Supported emulations: aarch64linux"; then ok verbose; else bad verbose "$said"; fi

link data.o -o bare -Wl,-z,nosectionheader; ./bare; status=$?
if [ $status = 67 ] && readelf -h bare 2>&1 | grep -qE 'Number of section headers: +0$' && [ "$(stat -c %s bare)" -lt "$(stat -c %s data)" ]; then
    ok nosectionheader; else bad nosectionheader "status $status"; fi

link data.o -o uuid1 -Wl,--build-id=uuid; link data.o -o uuid2 -Wl,--build-id=uuid
one=$(readelf -n uuid1 | sed -n 's/.*Build ID: //p'); two=$(readelf -n uuid2 | sed -n 's/.*Build ID: //p')
if [ ${#one} = 32 ] && [ "$one" != "$two" ] && echo "$one" | grep -qE '^.{12}4.{3}[89ab]'; then ok build-id-uuid; else bad build-id-uuid "$one $two"; fi

echo 'int ama_function(void) { return 67; }' > alias.c
echo 'int yaa(void); int main(void) { return yaa(); }' > alias_main.c
gcc -fPIC -c alias.c; gcc -c alias_main.c
link -shared alias.o -o libalias.so -Wl,--defsym=yaa=ama_function
link alias_main.o -o alias -L. -lalias -Wl,-rpath,"$work"; ./alias; status=$?
if [ $status = 67 ] && readelf -W --dyn-syms libalias.so | grep -q ' FUNC .* yaa$'; then ok defsym-exported; else bad defsym-exported "status $status"; fi

printf '#include <stdio.h>\nextern char table;\nint main(void) { printf("%%lx\\n", (unsigned long)&table); return 67; }\n' > got.c
gcc -fPIC -c got.c
link -no-pie got.o -o got -Wl,--defsym=table=_GLOBAL_OFFSET_TABLE_; address=$(./got); status=$?
if [ $status = 67 ] && readelf -WS got | grep -qE "\.got(\.plt)? .*$address "; then ok defsym-linker-symbol; else bad defsym-linker-symbol "status $status, $address"; fi

echo 'int kofi(void) { return 67; }' > scripted.c
echo 'kofi_again = kofi;' > assign.ld
echo 'VERSION { KENTE_1 { global: *; }; };' > version.ld
echo 'int kofi_again(void); int main(void) { return kofi_again(); }' > scripted_main.c
gcc -fPIC -c scripted.c; gcc -c scripted_main.c
link -shared scripted.o assign.ld version.ld -o libscripted.so
link scripted_main.o -o scripted -L. -lscripted -Wl,-rpath,"$work"; ./scripted; status=$?
if [ $status = 67 ] && readelf -W --dyn-syms libscripted.so | grep -q ' kofi@@KENTE_1$'; then ok input-scripts; else bad input-scripts "status $status"; fi

mkdir -p root/sysroot/lib root/bin
echo 'int osei(void) { return 67; }' > osei.c; gcc -c osei.c -o root/sysroot/lib/osei.o
echo 'INPUT(/lib/osei.o)' > root/sysroot/inputs.ld
echo 'int osei(void); int main(void) { return osei(); }' > sysroot_main.c; gcc -c sysroot_main.c
link sysroot_main.o root/sysroot/inputs.ld -o rooted -Wl,--sysroot="$work/root/bin/../sysroot"; ./rooted
if [ $? = 67 ]; then ok sysroot-spelling; else bad sysroot-spelling "did not link or run"; fi

printf '__asm__(".globl nowhere");\nint main(void) { return 67; }\n' > listed.c
gcc -c listed.c
link listed.o -o listed 2> listed.err; ./listed
if [ $? = 67 ] && [ ! -s listed.err ]; then ok listed-not-used; else bad listed-not-used "$(cat listed.err)"; fi

echo 'int nsiah(void) { return 67; }' > hidden_def.c
echo 'int nsiah(void) { return 1; }' > hidden_lib.c
echo '__attribute__((visibility("hidden"))) int nsiah(void); int main(void) { return nsiah(); }' > hidden_main.c
gcc -fPIC -c hidden_def.c hidden_main.c; rm -f libhidden.a; ar rcs libhidden.a hidden_def.o
gcc -fPIC -shared hidden_lib.c -o libhiddenso.so
link hidden_main.o libhiddenso.so libhidden.a -o hidden -Wl,-rpath,"$work"; ./hidden
if [ $? = 67 ]; then ok hidden-reference; else bad hidden-reference "did not link or run"; fi

echo 'extern int ofori; int twum(void) { return ofori; }' > needs.c
echo 'int ofori = 67;' > gives.c
echo 'int twum(void); int main(void) { return twum(); }' > needs_main.c
gcc -fPIC -shared needs.c -o libneeds.so; gcc -c gives.c needs_main.c; rm -f libgives.a; ar rcs libgives.a gives.o
link needs_main.o libneeds.so libgives.a -o needs -Wl,-rpath,"$work"; ./needs; status=$?
if [ $status = 67 ] && readelf -W --dyn-syms needs | grep -q ' ofori$'; then ok library-undefined; else bad library-undefined "status $status"; fi

printf '#include <stdio.h>\nvoid akwaaba(void) { puts("akwaaba"); }\n__attribute__((section(".text"))) void (*greet)(void) = akwaaba;\nint main(void) { greet(); return 67; }\n' > textrel.c
gcc -fPIE -c textrel.c 2>/dev/null
link textrel.o -pie -o textrel; said=$(./textrel); status=$?
link textrel.o -pie -o textrel-packed -Wl,-z,pack-relative-relocs; ./textrel-packed > /dev/null; packed=$?
if [ $status = 67 ] && [ "$said" = akwaaba ] && [ $packed = 67 ] && readelf -d textrel | grep -q TEXTREL &&
   ! link textrel.o -pie -o textrel-refused -Wl,-z,text 2>/dev/null; then ok text-relocations; else bad text-relocations "status $status, packed $packed"; fi

printf '.section .init_array,"aw",%%init_array\n.p2align 3\n.quad first\n' > array1.s
printf '.section .init_xxxxx,"a",%%progbits\n.p2align 3\n.quad second\n' > array2.s
printf '#include <stdio.h>\nvoid first(void) { printf("first "); }\nvoid second(void) { printf("second"); }\nint main(void) { return 67; }\n' > array.c
gcc -c array1.s array2.s array.c; sed -i 's/init_xxxxx/init_array/g' array2.o
link array1.o array2.o array.o -o array; said=$(./array); status=$?
if [ $status = 67 ] && [ "$said" = "first second" ]; then ok array-by-name; else bad array-by-name "status $status, said: $said"; fi

cat > bare.c <<'EOF'
#ifdef __x86_64__
void _start(void) { __asm__("mov $60, %eax; mov $67, %edi; syscall"); }
#else
void _start(void) { __asm__("mov x8, #93; mov x0, #67; svc #0"); }
#endif
EOF
gcc -c bare.c; strip --remove-section=.note.GNU-stack bare.o
link -nostdlib -static bare.o -o stripped 2> stripped.err; ./stripped
if [ $? = 67 ] && ! grep -q 'error' stripped.err; then ok stripped-object; else bad stripped-object "$(cat stripped.err)"; fi

{ seq 1 66000 | sed 's/.*/.section .data.adwini_&,"aw"\n.globl adwini_&\nadwini_&: .long &\n/'; } > many.s
printf 'extern int adwini_66000, adwini_65519, adwini_1;\nint main(void) { return adwini_66000 == 66000 && adwini_65519 == 65519 ? 66 + adwini_1 : 1; }\n' > many_main.c
gcc -c many.s many_main.c
"$bin/ld" -r many.o many_main.o -o many_joined.o 2> many.err
link many_joined.o -o many; ./many; status=$?
counted=$(readelf -h many_joined.o | sed -n 's/.*Number of section headers: *0 (\([0-9]*\)).*/\1/p')
if [ $status = 67 ] && [ ! -s many.err ] && [ "${counted:-0}" -gt 66000 ] && readelf -SW many_joined.o 2>/dev/null | grep -q 'SYMTAB SECTION INDICES'; then
    ok many-sections; else bad many-sections "status $status, sections ${counted:-none}; $(head -2 many.err)"; fi
rm -f many.s many.o many_joined.o

echo 'int kofi(int x) { return x * 3 + 1; } int ama(int x) { return x * 3 + 1; } int yaa(int x) { return x * 3 + 2; }' > fold.c
printf '#include <stdio.h>\nint kofi(int), ama(int), yaa(int);\nint (*volatile one)(int) = kofi, (*volatile two)(int) = ama, (*volatile three)(int) = yaa;\nint main(void) { printf("%%d %%d\\n", one == two, one == three); return two(22); }\n' > fold_main.c
gcc -O1 -ffunction-sections -c fold.c fold_main.c
said=""
for mode in none all safe; do link fold.o fold_main.o -o fold-$mode -Wl,--icf=$mode; said="$said$mode: $(./fold-$mode) $?; "; done
if [ "$said" = "none: 0 0 67; all: 1 0 67; safe: 0 0 67; " ] && [ "$(stat -c %s fold-all)" -le "$(stat -c %s fold-none)" ]; then ok icf; else bad icf "$said"; fi

echo 'const char *first_word(void) { return "akwaaba"; }' > fold_text1.c
echo 'const char *other_word(void) { return "kente"; } const char *second_word(void) { return "akwaaba"; }' > fold_text2.c
printf 'const char *first_word(void), *second_word(void), *other_word(void);\nconst char *(*volatile one)(void) = first_word, *(*volatile two)(void) = second_word, *(*volatile three)(void) = other_word;\nint main(void) { return 64 + (one == two) + (one() == two()) + (one != three); }\n' > fold_text_main.c
gcc -O1 -ffunction-sections -c fold_text1.c fold_text2.c fold_text_main.c
link fold_text1.o fold_text2.o fold_text_main.o -o fold_text -Wl,--icf=all,--print-icf-sections > fold_text.report; ./fold_text; status=$?
if [ $status = 67 ] && grep -q '^selected section fold_text1.o:(.text.first_word)$' fold_text.report &&
   grep -q '^  removing identical section fold_text2.o:(.text.second_word)$' fold_text.report; then ok icf-literals; else bad icf-literals "status $status; $(cat fold_text.report)"; fi

cat > fold_throw.cpp <<'SOURCE'
__attribute__((noinline)) int thrower_one(int x) { if (x) throw x; return 0; }
__attribute__((noinline)) int thrower_two(int x) { if (x) throw x; return 0; }
int catcher_one() { try { return thrower_one(67); } catch (int value) { return value; } }
int catcher_two() { try { return thrower_two(1); } catch (int value) { return value + 66; } }
int main() { return catcher_one() == 67 && catcher_two() == 67 ? 67 : 1; }
SOURCE
g++ -O1 -ffunction-sections -c fold_throw.cpp
g++ -B "$bin" fold_throw.o -o fold_throw -Wl,--icf=all,--time-phases 2> fold_throw.log; ./fold_throw; status=$?
if [ $status = 67 ] && grep -q '^[1-9][0-9]* sections folded' fold_throw.log; then ok icf-exceptions; else bad icf-exceptions "status $status; $(grep folded fold_throw.log)"; fi

printf 'void adwoa(void);\nint main(void) { adwoa(); return 67; }\n' > index_main.c
printf '#include <stdio.h>\nvoid kwabena(void) { puts("kwabena"); }\nstatic void esi(void) { kwabena(); }\nvoid adwoa(void) { esi(); }\n' > index_other.c
gcc -g -ggnu-pubnames -c index_main.c; gcc -g -ggnu-pubnames -gdwarf-4 -ffunction-sections -c index_other.c
link index_main.o index_other.o -o indexed -Wl,--gdb-index; ./indexed > /dev/null; status=$?
listed=$(readelf --debug-dump=gdb_index indexed 2>/dev/null)
traced="no gdb"
if command -v gdb > /dev/null && [ -z "${HLD_CHECK_NO_GDB:-}" ]; then
    traced=$(DEBUGINFOD_URLS= gdb indexed -nx -batch -ex 'b kwabena' -ex r -ex bt 2>&1 | grep -c -E '(kwabena|esi|adwoa) \(\) at .*index_other.c|main \(\) at .*index_main.c')
fi
if [ $status = 67 ] && echo "$listed" | grep -q 'main: 0 \[global, function\]' && echo "$listed" | grep -q 'esi: 1 \[static, function\]' &&
   echo "$listed" | grep -q '^Version 7' && { [ "$traced" = "no gdb" ] || [ "$traced" -ge 4 ]; } &&
   ! readelf -SW "$(link index_main.o index_other.o -o unindexed && echo unindexed)" | grep -q gdb_index; then ok gdb-index; else bad gdb-index "status $status, gdb lines $traced"; fi

link data.o -o sectioned
wrong=$(readelf -SW sectioned | sed 's/^ *\[ *\([0-9]*\)\] */\1 /' | awk '$1 ~ /^[0-9]+$/ && $1 > 0 && $8 ~ /A/ {print $1, $4}' | while read number address; do
    readelf -sW sectioned | awk -v n="$number" -v a="$address" '$4 == "SECTION" && $5 == "LOCAL" && $7 == n && $2 == a {found = 1} END {if (!found) print n}'; done)
link data.o -o sectioned-stripped -Wl,-s
if [ -z "$wrong" ] && [ "$(readelf -sW sectioned | grep -c ' SECTION ')" -gt 10 ] && [ "$(readelf -sW sectioned-stripped | grep -c ' SECTION ')" = 0 ]; then
    ok section-symbols; else bad section-symbols "sections without a symbol: $wrong"; fi

link data.o -o again-fresh
cp again-fresh again; head -c 3000000 /dev/zero >> again; link data.o -o again; larger=$(cmp again again-fresh && echo same)
head -c 1500000 /dev/zero > again; link data.o -o again; smaller=$(cmp again again-fresh && echo same)
head -c 2000000 /dev/zero >> again; ln again again-kept; before=$(stat -c %s again-kept)
echo 'int nowhere(void); int main(void) { return nowhere(); }' > again_bad.c; gcc -c again_bad.c
link again_bad.o -o again 2> /dev/null; bad_status=$?
if [ "$larger" = same ] && [ "$smaller" = same ] && [ $bad_status != 0 ] && [ ! -e again ] && [ "$(stat -c %s again-kept)" = "$before" ]; then
    ok output-again; else bad output-again "larger: $larger, smaller: $smaller, failed link status $bad_status, file left: $(ls again 2>/dev/null)"; fi

echo 'int main(void) { return 67; }' > machine.c; gcc -c machine.c
case $(gcc -dumpmachine) in
    x86_64*) mine=elf_x86_64; other=aarch64linux; own="-z ibt"; foreign="--fix-cortex-a53-843419"; marks="x86 feature: IBT" ;;
    *)       mine=aarch64linux; other=elf_x86_64; own="--fix-cortex-a53-843419"; foreign="-z ibt"; marks="" ;;
esac
"$bin/ld" -r machine.o -o machine_plain.o 2> machine.err; plain=$?
"$bin/ld" -m $mine -r machine.o -o machine_said.o 2>> machine.err; said=$?
"$bin/ld" -m $other -r machine.o -o machine_other.o 2> machine_other.err; refused=$?
link machine.o -o machine_own -Wl,${own// /,} 2>> machine.err; ./machine_own; ran=$?
link machine.o -o machine_foreign -Wl,${foreign// /,} 2> machine_foreign.err; foreign_status=$?
if [ $plain = 0 ] && [ $said = 0 ] && cmp -s machine_plain.o machine_said.o && [ $refused = 1 ] && grep -q "object for another machine" machine_other.err &&
   [ $ran = 67 ] && [ $foreign_status != 0 ] && grep -q "in a link that is not for" machine_foreign.err && [ ! -e machine_foreign ] &&
   { [ -z "$marks" ] || readelf -n machine_own | grep -q "$marks"; }; then
    ok machine; else bad machine "plain $plain, said $said, other $refused, own $ran, foreign $foreign_status: $(head -2 machine.err machine_foreign.err)"; fi

case $(gcc -dumpmachine) in
    x86_64*) word=R_X86_64_64; table=R_X86_64_GOTPCREL ;;
    *)       word=R_AARCH64_ABS64; table=R_AARCH64_ADR_GOT_PAGE ;;
esac
echo 'int kofi = 5; int main(void) { return 62 + kofi; }' > unloaded.c
printf '.section .debug_kente,"",%%progbits\n.quad kofi\n' > unloaded_plain.s
printf '.section .debug_kente,"",%%progbits\n.long 0\n.reloc 0, %s, kofi\n' $word > unloaded_outside.s
printf '.section .debug_kente,"",%%progbits\n.quad 0\n.reloc 0, %s, kofi\n' $table > unloaded_table.s
gcc -c unloaded.c unloaded_plain.s unloaded_outside.s unloaded_table.s
link -static unloaded.o unloaded_plain.o -o unloaded 2> unloaded.err; ./unloaded; status=$?
at=$(nm unloaded | awk '$3 == "kofi" { print $1 }')
held=$(readelf -x .debug_kente unloaded | awk '/0x/ { print $2 $3 }' | sed 's/\(..\)\(..\)\(..\)\(..\)\(..\)\(..\)\(..\)\(..\)/\8\7\6\5\4\3\2\1/')
link -static unloaded.o unloaded_outside.o -o unloaded_outside 2> unloaded_outside.err; outside=$?
link -static unloaded.o unloaded_table.o -o unloaded_table 2> unloaded_table.err; table_status=$?
if [ $status = 67 ] && [ -n "$at" ] && [ "$held" = "$at" ] &&
   [ $outside != 0 ] && grep -q "relocation lies outside its section" unloaded_outside.err && [ ! -e unloaded_outside ] &&
   [ $table_status != 0 ] && grep -q "needs a table entry, in a section that is not loaded" unloaded_table.err && [ ! -e unloaded_table ]; then
    ok unloaded-relocations; else bad unloaded-relocations "status $status, kofi at $at, held $held, outside $outside, table $table_status: $(head -2 unloaded.err unloaded_outside.err unloaded_table.err)"; fi

echo "options: $passed ok, $failed failed"
