#!/bin/bash
# WORK (argument 2) is deleted and recreated.
set -u
bin=$1; work=$2
here=$(cd "$(dirname "$0")" && pwd)
rm -rf "$work"; mkdir -p "$work"; cd "$work" || exit 1
passed=0; failed=0
case $(gcc -dumpmachine) in
    x86_64*) dialects="gnu gnu2" ;;
    *)       dialects="desc trad" ;;
esac
for dialect in $dialects; do
    for library_level in -O0 -O2; do
        lib=libkente-$dialect$library_level.so
        if ! gcc -B "$bin" $library_level -fPIC -mtls-dialect=$dialect -shared "$here/kente_lib.c" -o "$lib" 2> "$lib.err"; then
            echo "FAILED $lib: $(head -3 "$lib.err")"; failed=$((failed + 1)); continue
        fi
        for model in "-fPIC" "-fPIE -pie" "-fno-pic -no-pie" "-fPIC -Wl,-z,lazy"; do
            name="$dialect$library_level $model"
            if ! gcc -B "$bin" -O1 $model -mtls-dialect=$dialect "$here/kente_main.c" "./$lib" -lpthread -o main 2> main.err; then
                echo "FAILED $name: $(head -3 main.err)"; failed=$((failed + 1)); continue
            fi
            said=$(LD_LIBRARY_PATH=. ./main 2>&1); status=$?
            if [ $status = 67 ]; then echo "ok $name"; passed=$((passed + 1)); else echo "FAILED $name: exit $status $said"; failed=$((failed + 1)); fi
        done
    done
done
for dialect in $dialects; do
    for model in "-fPIC -static" "-fno-pic -static" "-fPIE -static-pie" "-fPIC -static-pie"; do
        name="static $dialect $model"
        if ! gcc -B "$bin" -O1 $model -mtls-dialect=$dialect "$here/kente_main.c" "$here/kente_lib.c" -lpthread -o main-static 2> main.err; then
            echo "FAILED $name: $(head -3 main.err)"; failed=$((failed + 1)); continue
        fi
        ./main-static; status=$?
        if [ $status = 67 ]; then echo "ok $name"; passed=$((passed + 1)); else echo "FAILED $name: exit $status"; failed=$((failed + 1)); fi
    done
done
echo "tls: $passed ok, $failed failed"
