# HLD: Humanity's Last Linker

**HLD** (codename **Labone**, after an embassy neighborhood in Accra) is HLCC's standalone parallel linker, written in Yugo with no LLVM dependency.

It links executables and shared libraries from **C, C++, Rust, and Yugo** object files and archives on:

- **ARM64 macOS** (Mach-O, targeting macOS 14 or later)
- **ARM64 Linux** (ELF)
- **x86-64 Linux** (ELF)

## Quick recipes

### With `hlcc cc`

Pass `-fuse-ld=hld` to link in-process with HLD on macOS or Linux:

```sh
hlcc cc -fuse-ld=hld main.c -o app
hlcc cc --backend=osu -O2 -fuse-ld=hld -shared lib.c -o libdemo.dylib
```

### With Clang or Clang++ on macOS

Use the `ld64.hld` entry point (a copy or symlink of `hld` that automatically selects Darwin Mach-O mode):

```sh
clang++ --ld-path="$HOME/.local/bin/ld64.hld" main.cpp -o demo
```

### With `rustc` and Cargo on macOS

Clang passes Rust's objects, `.rlib` archives, and deployment target to `ld64.hld`. Set `MACOSX_DEPLOYMENT_TARGET` to `14.0` or higher to match your installed Rust standard library (for example, `26.0` on a Homebrew Rust built for macOS 26):

```sh
# Single Rust file
MACOSX_DEPLOYMENT_TARGET=26.0 rustc --edition=2021 -O \
  -C linker=clang -C "link-arg=--ld-path=$HOME/.local/bin/ld64.hld" \
  main.rs -o app

# Cargo project
MACOSX_DEPLOYMENT_TARGET=26.0 \
  RUSTFLAGS="-Clinker=clang -Clink-arg=--ld-path=$HOME/.local/bin/ld64.hld" \
  cargo build --release
```

Add `--crate-type=cdylib` when building a C-compatible `.dylib` from Rust.

### With GCC or G++ on Linux

Put a symlink named `ld` pointing to `hld` in a directory and pass `-B DIR`:

```sh
mkdir -p "$HOME/.local/lib/hld-bin"
ln -sf "$HOME/.local/bin/hld" "$HOME/.local/lib/hld-bin/ld"

gcc -B "$HOME/.local/lib/hld-bin" main.c -o app
g++ -B "$HOME/.local/lib/hld-bin" main.cpp -o app
```

### Standalone CLI

- **Linux ELF** (default mode, GNU ld-compatible flags):

  ```sh
  hld -pie -dynamic-linker /lib/ld-linux-aarch64.so.1 -o app crt1.o main.o -lc
  ```

- **macOS Mach-O** (invoke as `ld64.hld`, or pass `--flavor=darwin` to `hld`):

  ```sh
  ld64.hld -arch arm64 \
    -platform_version macos 14.0 "$(xcrun --show-sdk-version)" \
    -syslibroot "$(xcrun --show-sdk-path)" \
    hello.o -lSystem -o hello
  ```

## Useful options

### Performance and inspection (both platforms)

| Option | Effect |
| --- | --- |
| `--threads=N` | Set worker thread count (default uses available cores, with a fast serial path for tiny links). Output is byte-identical regardless of `N`. |
| `--no-threads` | Run single-threaded. |
| `--time-phases` | Print microsecond timings for each link phase to stderr. |
| `--fork` / `--no-fork` | *(Linux standalone only)* Defaults to `--fork`, returning as soon as the output is written so kernel teardown of the linker's memory happens in the background. |

### Common Mach-O options (`ld64.hld` / `--flavor=darwin`)

- Output & libraries: `-o FILE`, `-dylib`, `-install_name NAME`, `-rpath PATH`, `-L DIR`, `-l NAME`, `-F DIR`, `-framework NAME`, `-weak_framework`, `-weak_library`, `-all_load`, `-force_load ARCHIVE`
- Symbols & stripping: `-e SYMBOL`, `-u SYMBOL`, `-dead_strip`, `-export_dynamic`, `-exported_symbols_list FILE`, `-S`
- Fixups: `-fixup_chains` *(default)* / `-no_fixup_chains`

HLD automatically writes the ad hoc code signature, UUID, export trie, function starts, and compact/DWARF unwind metadata required by macOS, and overlaps page signing with writing for large images (≥ 16 MiB).

### Common ELF options (`hld`)

- Output & linkage: `-o FILE`, `-pie`, `-no-pie`, `-shared`, `-static`, `-r` (relocatable), `-soname NAME`, `-rpath DIR`, `-T FILE` (linker scripts), `--version-script FILE`, `--defsym SYM=EXPR`, `--wrap NAME`
- Optimization & size: `--gc-sections`, `--icf=safe`, `--icf=all`, `--pack-dyn-relocs=relr`, `-O2` (debug string tail merging), `-s` / `-S` (strip all / strip debug)
- Diagnostics & metadata: `--build-id` (`fast`, `sha1`, `sha256`, `md5`, `uuid`), `-Map FILE`, `--dependency-file FILE`, `--gdb-index`, `-y NAME` (trace symbol), `--demangle` / `--no-demangle`

## Performance

HLD is designed for parallel throughput on large C++ and Rust links:

- **macOS (Mach-O):** Linked the `rustc` driver in **556 ms** vs. **757 ms** for Apple `ld`, **731 ms** for `ld64.mold`, and **1,209 ms** for LLD.
- **Linux (ELF):** Linked a large debug binary (Aburi) in **182 ms** vs. **272 ms** for `mold`, **296 ms** for LLD, and **2,378 ms** for GNU `ld` (with Wild at 166 ms).

See [benchmark_numbers.md](benchmark_numbers.md) for all workloads and methodology.

## Known limitations

HLD is strict: unsupported flags and malformed inputs fail with an error rather than being silently ignored. Current gaps include:

- **No LTO plugins:** Link-time optimization bitcode plugins are not supported (HLD recognizes and skips embedded bitcode in Rust `.rlib` archives when native code is present, but does not run LTO).
- **Mach-O gaps:** No universal (fat) output, no `arm64e`, no Objective-C or Swift runtime metadata processing, no bundles or `-r` relocatable output, and no wildcards in `-exported_symbols_list`. Targets macOS 14 or later.
- **ELF gaps:** AArch64 and x86-64 only; no `--compress-debug-sections`, no BSD archives in ELF mode, and a subset of linker script commands (for example, no `MEMORY`, `OVERLAY`, or `INSERT`).
- **Size limits:** Single input files up to 4 GiB; Mach-O outputs must fit in 32-bit file offsets.
