# Using the C compiler (`hlcc cc`)

HLCC's C frontend—the **C Embassy** in Cantonments—is a C compiler written from scratch in Yugo. It preprocesses, parses, type-checks, and lowers C source to HLCC's shared intermediate representation (MIR), then hands that MIR to either **LLVM** or **Osu**.

It does not shell out to Clang or GCC to parse your code, and it never silently ignores an unsupported flag or language construct: anything it does not implement fails with a diagnostic naming it.

## Everyday commands

```sh
# Compile and link an executable
hlcc cc main.c -o app

# Compile with Osu at -O2 and link with HLD
hlcc cc --backend=osu -O2 -fuse-ld=hld main.c util.c -o app

# Compile to object files or assembly
hlcc cc -c -O2 main.c -o main.o
hlcc cc -S -O2 main.c -o main.s

# Preprocess only
hlcc cc -E main.c

# Type-check without generating code
hlcc cc --check main.c

# Inspect the generated MIR (and optimized MIR with --backend=osu -O2)
hlcc cc --emit-mir main.c
```

### Using HLCC with Makefiles and `configure`

Many build systems expect `CC` to be a single word rather than `hlcc cc`. Create a symlink named `hlcc-cc` pointing to `hlcc` (the [install guide](install.md#4-install-hlcc-and-hld-onto-your-path) sets this up in `~/.local/bin`):

```sh
make CC=hlcc-cc CFLAGS="-O2"
```

Standard build-system flags are supported, including `-I`, `-isystem`, `-isysroot`, `-D`, `-U`, `-include`, `-M`/`-MM`/`-MD`/`-MMD`/`-MF`/`-MT`/`-MP`, `-fPIC`, `-fPIE`, `-shared`, `-L`, `-l`, `-Wl,...`, `-pthread`, `-framework`, and `-F`.

## Choosing a backend and linker

| Option | Behavior |
| --- | --- |
| `--backend=llvm` *(default)* | Emits code via LLVM 22. Produces code with runtime performance close to Clang. |
| `--backend=osu` | Emits ARM64 code directly with [Osu](osu.md). Much faster compilation; never falls back to LLVM. |
| *(default linker)* | Links using the platform's `/usr/bin/cc` (or `ld.lld` when cross-compiling to Linux). |
| `-fuse-ld=hld` | Links in-process using [HLD](hld.md) on ARM64 macOS (targeting macOS 14+) or ARM64 Linux. |
| `-fuse-ld=lld` | Links Linux targets with `ld.lld`. |

## Optimization levels

HLCC has two code-generation levels:

- **`-O0`** (default) — unoptimized, fastest for debug builds.
- **`-O2`** — optimized. For build-system compatibility, `-O`, `-O1`, `-O3`, `-Os`, `-Oz`, and `-Og` all map to `-O2`.

Both LLVM and Osu support `-O0` and `-O2`.

## Language standards and C23 support

Select a standard with `-std=`:

- ISO standards: `c89`, `c90`, `c99`, `c11`, `c17`, `c18`, `c23`
- GNU extensions enabled: `gnu89`, `gnu90`, `gnu99`, `gnu11`, `gnu17` *(default)*, `gnu18`, `gnu23`

Like GCC and Clang, the default is `gnu17`. HLCC defines `__GNUC__` (`4.2.1`) and implements the GNU extensions and `__builtin_*` functions commonly used by system headers and real C projects (such as statement expressions, `typeof`, labels as values, inline assembly, atomics, `__int128`, attributes, and `<arm_neon.h>` integer intrinsics).

### C23 highlights

C23 support (`-std=c23` or `-std=gnu23`) is partial, not a full conformance claim. What works today includes:

- **Keywords and literals:** `bool`, `true`, `false`, `nullptr` (`nullptr_t`), `typeof`, `typeof_unqual`, `auto` type inference, `constexpr` objects, `alignas`, `alignof`, `thread_local`, `static_assert` with or without a message, binary literals, digit separators, and `u8` UTF-8 character/string literals.
- **Bit-precise integers:** `_BitInt(N)` up to 128 bits (signed 2–128, unsigned 1–128), `wb`/`uwb` suffixes, bit-fields, and `va_arg` support.
- **Headers:** `<stdckdint.h>` (`ckd_add`, `ckd_sub`, `ckd_mul`), `<stdbit.h>`, `unreachable()` and `nullptr_t` in `<stddef.h>`, and C23 macros in `<limits.h>`, `<stdint.h>`, and `<float.h>`.
- **Preprocessor and attributes:** `#elifdef`, `#elifndef`, `#warning`, `__VA_OPT__`, `#embed` (up to 1 MiB per translation unit), `__has_embed`, `__has_c_attribute`, and the standard attributes (`maybe_unused`, `nodiscard`, `deprecated`, `noreturn`, `fallthrough`, `reproducible`, `unsequenced`).
- **Aggregates and enums:** empty `{}` initializers (including VLAs), fixed underlying enum types, storage classes on compound literals, and variadic functions with no named parameters.

## Warnings and debugging

### Warnings

Warnings use familiar GCC/Clang names and show their flag in brackets:

```sh
hlcc cc -Wall -Wextra -Werror -Wno-unused-parameter main.c -o app
```

- `-Wall` and `-Wextra` enable common groups (unused variables/functions, uninitialized reads, format strings, missing returns, switch coverage, fallthrough, etc.).
- `-Wname` / `-Wno-name` toggle individual warnings; `-Werror` / `-Werror=name` turn them into errors; `-w` silences all warnings.
- Warnings inside system headers are suppressed.

### Debug information (`-g`)

Pass `-g` (or `-g1`/`-g2`/`-g3`/`-gdwarf-4`) to emit **DWARF 4** debug information for `lldb` and `gdb`—including file/line tables, functions, parameters, locals, globals, structs/unions with bit-fields, enums, typedefs, and nested block scopes. When compiling and linking in one step on macOS, `hlcc` automatically runs `dsymutil` so debug info survives temporary object cleanup.

## Targets and cross-compilation

Use `--target=` to choose the target triple:

- **`arm64-apple-darwin`** (default on macOS) — ARM64 macOS Mach-O.
- **`aarch64-linux-gnu`** (default on ARM64 Linux) — ARM64 Linux ELF with glibc.

To cross-compile for ARM64 Linux from macOS, supply a Debian/Ubuntu-layout sysroot:

```sh
hlcc cc --target=aarch64-linux-gnu --sysroot=/path/to/arm64-sysroot \
  -fuse-ld=hld -O2 main.c -o app-linux
```

## What has been tested in practice

HLCC is tested against real-world C codebases at `-O0` and `-O2`, including **cJSON**, **zlib**, **SQLite**, **Lua**, **bzip2**, **zstd**, **TinyCC**, and **QuickJS**—several built unmodified from their own Makefiles with `CC=hlcc-cc`—as well as **Linux 6.12.60** (ARM64 `defconfig` with modules, booted in [Skopjemu](https://serjective.org/skopjemu/)).

## Known limitations

Features not implemented yet (most report a clear error rather than miscompiling):

- **Targets:** ARM64 macOS and ARM64 Linux only—no x86-64 C code generation yet.
- **Types and math:** `_Complex` numbers, decimal floating-point types, `_BitInt` widths above 128, atomic structs/floats, and `long double` literals beyond double precision on Linux.
- **Language edges:** GNU nested functions, multi-character constants, `goto` jumping into a `__attribute__((cleanup))` variable's scope, and trigraphs (never replaced; warn once per file).
- **Driver:** `--dump-ast` is not implemented yet.
