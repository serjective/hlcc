#!/bin/bash
set -euo pipefail

tree=$(readlink -f "$1")
output=$2

staging=$(mktemp -d)
trap 'rm -rf "$staging"' EXIT

seq 1 200000 > "$staging/numbers.txt"
md5sum "$staging/numbers.txt" | cut -d' ' -f1 > "$staging/numbers.md5"
mkdir -p "$staging/lower"
echo "from the lower layer" > "$staging/lower/note.txt"

make -s -C "$tree" ARCH=arm64 INSTALL_MOD_PATH="$staging" INSTALL_MOD_STRIP=1 DEPMOD=/usr/sbin/depmod modules_install > /dev/null

mkdir -p "$staging/raid"
for number in 0 1 2 3; do truncate -s 160M "$staging/raid/disk$number.img"; done
mkfs.btrfs -q -f -d raid6 -m raid6 \
    "$staging/raid/disk0.img" "$staging/raid/disk1.img" "$staging/raid/disk2.img" "$staging/raid/disk3.img" > /dev/null

needed=$(du -sm "$staging" | cut -f1)
rm -f "$output"
truncate -s "$((needed + 128))M" "$output"
mkfs.ext4 -q -d "$staging" "$output"
echo "$output: $(du -h --apparent-size "$output" | cut -f1), modules for $(ls "$staging/lib/modules")"
