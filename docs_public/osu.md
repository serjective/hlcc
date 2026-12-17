# Osu: Humanity's Last Codegen

**Osu** is HLCC's own native compiler backend, written from scratch in Yugo with no LLVM behind it. It takes HLCC's common MIR, optionally optimizes it, and writes ARM64 Mach-O or ELF object files directly.

Like **Cantonments** (the frontend collection), Osu is named after a neighborhood in Accra, Ghana.

## Basic usage

LLVM is HLCC's default backend. Select Osu with `--backend=osu`:

```sh
# Fast unoptimized build
hlcc cc --backend=osu -O0 main.c -o app

# Optimized build, linked with HLD
hlcc cc --backend=osu -O2 -fuse-ld=hld main.c -o app

# Emit disassembled assembly text
hlcc cc --backend=osu -O2 -S main.c -o main.s

# Inspect the MIR after Osu's optimizer runs
hlcc cc --backend=osu -O2 --emit-mir main.c
```

**No silent fallback:** if Osu encounters an instruction, option, or construct it cannot compile, it reports an error naming it and stops. It never hands a module off to LLVM behind your back.

## Speed and runtime tradeoffs

Osu is built for fast compilation first, with an optimizing tier (`-O2`) that generates clean ARM64 code without the compile-time overhead of a heavyweight backend.

In benchmarks across eight C projects (Lua, SQLite, zstd, bzip2, QuickJS, zlib, cJSON, and TinyCC) on Apple Silicon:

- **Compile time at `-O0`:** Osu compiled all eight projects fastest—about **4× faster than Apple Clang on zstd** (`1.13 s` vs. `4.13 s`) and **3.8× faster on SQLite** (`0.28 s` vs. `1.06 s`).
- **Compile time at `-O2`:** Osu compiled **SQLite in `2.20 s`** vs. Clang's `10.14 s` (~4.6× faster), and **zstd in `2.07 s`** vs. Clang's `8.62 s` (~4.2× faster).
- **Generated program runtime at `-O2`:** Programs compiled by Osu ran about **15% slower on average** (geometric mean `1.150×`) than Apple Clang's builds, while HLCC + LLVM came within **1%** (`0.994×`) of Clang.

See [benchmark_numbers.md](benchmark_numbers.md) for the full tables and methodology.

## What Osu includes

- **Two tiers (`-O0` and `-O2`):**
  - At `-O0`, Osu lowers MIR straight to ARM64 machine code with minimal overhead.
  - At `-O2`, Osu runs a MIR-to-MIR optimizer (inlining, jump threading, struct/array splitting, stack-slot promotion to SSA, constant folding, algebraic simplification, dead code elimination, and small `memcpy`/`memset` lowering) followed by liveness-based register allocation, sibling/tail-call optimization, addressing-mode folding, and instruction selection.
- **Direct object emission:** Writes relocatable **Mach-O** (ARM64 macOS) and **ELF** (ARM64 Linux) objects directly in memory—no external assembler required.
- **Built-in ARM64 assembler:** Assembles inline `asm`, `asm goto`, file-scope assembly, and standalone `.s`/`.S` files in the GNU dialect (including macros, conditionals, subsections, literal pools, and `.incbin`).
- **Debug info and unwinding:** Emits DWARF 4 debug sections (`-g`) and compact/DWARF unwind records so `lldb`, `gdb`, and stack unwinders work cleanly.
- **Systems and kernel features:** Supports atomics, thread-local storage, 128-bit integers, 64/128-bit NEON integer vectors, stack protectors (`-fstack-protector*`), ARM64 pointer authentication and branch target identification (`-mbranch-protection=`), shadow call stacks, `-mstrict-align`, `-mgeneral-regs-only`, and Linux kernel sanitizer/coverage hooks (`-fsanitize=kernel-address`, `thread`, `-fsanitize-coverage=`).

Osu compiles the entire ARM64 **Linux 6.12.60** `defconfig` kernel (C and assembly files, plus 1,307 modules) at `-O2` with `-g`.

## Current limitations

- **ARM64 only:** Targets ARM64 macOS and ARM64 Linux. There is no x86-64 code generator yet.
- **Explicitly refused inputs:** Checked arithmetic MIR instructions, atomic operations on floats/vectors/128-bit integers, `-fsanitize=kernel-hwaddress`, patchable function entries in Mach-O, and stack frames of 16 MiB or larger.
- **Optimization gaps:** Compared to LLVM/GCC, Osu's optimizer is still young (for example, it does not yet do aggressive loop optimizations or full vectorization), which accounts for the ~15% average runtime gap at `-O2`.
