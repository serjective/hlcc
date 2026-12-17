#!/bin/bash
# WORK (argument 2) is deleted and recreated. Only linker-independent results go to stdout.
set -euo pipefail

repository=$1
work=$2
corpus=$repository/build/corpus
sample=$corpus/sqlite-amalgamation-3.47.2/sqlite3.c

rm -rf "$work"
mkdir -p "$work"
cd "$work"

# QuickJS embeds the compiler name in a C string, so the wrapper must be a single word.
cc=gcc
if [ $# -ge 3 ]; then
    printf '#!/bin/sh\nexec gcc -B %s "$@"\n' "$3" > cc
    chmod +x cc
    cc=$work/cc
fi

echo "linker: $("$($cc -print-prog-name=ld)" --version 2>&1 | head -1)" >&2

digest() { sha256sum | cut -c1-16; }

sqlite() {
    local source=$corpus/sqlite-amalgamation-3.47.2
    local queries=$repository/tests/c/corpus/sqlite_queries.sql
    $cc -O2 -w "$source/shell.c" "$source/sqlite3.c" -lm -o sqlite3
    echo "sqlite3 program: $(./sqlite3 :memory: < "$queries" | digest)"
    $cc -O2 -w -fPIC -shared "$source/sqlite3.c" -Wl,-soname,libsqlite3.so.0 -lm -o libsqlite3.so.0
    $cc -O2 -w "$source/shell.c" -L. -l:libsqlite3.so.0 -o sqlite3-shared
    echo "sqlite3 with libsqlite3.so.0: $(LD_LIBRARY_PATH=. ./sqlite3-shared :memory: < "$queries" | digest)"
    $cc -O2 -w -ffunction-sections -fdata-sections "$source/shell.c" "$source/sqlite3.c" \
        -Wl,--gc-sections -Wl,-z,pack-relative-relocs -lm -o sqlite3-collected
    echo "sqlite3 collected and packed: $(./sqlite3-collected :memory: < "$queries" | digest)"
}

lua() {
    cp -r "$corpus/lua-5.4.7" lua
    make -C lua linux CC="$cc" > lua.log 2>&1
    echo "lua script: $(lua/src/lua "$repository/tests/c/corpus/lua_script.lua" | digest)"
    # Lua's official test suite writes temporary files, so it runs in a copy.
    cp -r "$corpus/lua-5.4.7-tests" lua-tests
    (cd lua-tests && ../lua/src/lua -e "_U=true" all.lua > ../lua-tests.log 2>&1)
    echo "lua test suite: $(grep -c "final OK" lua-tests.log) final OK"
    cp -r "$corpus/lua-5.4.7" lua-collected
    make -C lua-collected linux CC="$cc" MYCFLAGS="-ffunction-sections -fdata-sections" \
        MYLDFLAGS="-Wl,--gc-sections -Wl,-z,pack-relative-relocs" > lua-collected.log 2>&1
    rm -rf lua-tests && cp -r "$corpus/lua-5.4.7-tests" lua-tests
    (cd lua-tests && ../lua-collected/src/lua -e "_U=true" all.lua > ../lua-collected-tests.log 2>&1)
    echo "lua collected and packed, test suite: $(grep -c "final OK" lua-collected-tests.log) final OK"
}

bzip2() {
    cp -r "$corpus/bzip2-1.0.8" bzip2
    make -C bzip2 CC="$cc" > bzip2.log 2>&1
    echo "bzip2 makefile and tests: passed"
    make -C bzip2 -f Makefile-libbz2_so CC="$cc" > bzip2-shared.log 2>&1
    local program="env LD_LIBRARY_PATH=bzip2 bzip2/bzip2-shared"
    $program -c < "$sample" > sample.bz2
    echo "bzip2 with libbz2.so.1.0: packed $(digest < sample.bz2), restored $($program -d -c < sample.bz2 | digest)"
}

zstd() {
    cp -r "$corpus/zstd-1.5.6" zstd
    make -C zstd/lib -j4 CC="$cc" lib-release > zstd-lib.log 2>&1
    make -C zstd/programs -j4 CC="$cc" zstd > zstd-program.log 2>&1
    mv zstd/programs/zstd zstd-static
    make -C zstd/programs -j4 CC="$cc" zstd-dll > zstd-dll.log 2>&1
    local shared="env LD_LIBRARY_PATH=zstd/lib zstd/programs/zstd"
    for level in 1 3 19; do
        ./zstd-static -q -c "-$level" "$sample" > "sample-$level.zst"
        echo "zstd -$level: packed $(digest < "sample-$level.zst"), restored with libzstd.so $($shared -q -d -c "sample-$level.zst" | digest)"
    done
    make -C zstd/tests -j4 CC="$cc" fuzzer > zstd-fuzzer.log 2>&1
    zstd/tests/fuzzer -i40 -s67 > zstd-fuzzer-run.log 2>&1
    echo "zstd fuzzer: passed"
}

quickjs() {
    cp -r "$corpus/quickjs-2025-09-13" quickjs
    make -C quickjs -j4 CC="$cc" HOST_CC="$cc" qjs > quickjs.log 2>&1
    make -C quickjs CC="$cc" HOST_CC="$cc" test > quickjs-test.log 2>&1
    echo "quickjs make test: passed"
}

timed() {
    local start
    start=$(date +%s.%N)
    "$1"
    echo "time: $1 $(echo "$(date +%s.%N) - $start" | bc) s" >&2
}

echo "sample: $(digest < "$sample")"
timed sqlite
timed lua
timed bzip2
timed zstd
timed quickjs
