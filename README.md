<h1 align="center">
  <img src="assets/hlcc.png" width="560" alt="Humanity’s Last Compiler Collection (HLCC)">
</h1>

**Humanity’s Last Compiler Collection (HLCC)** is a toolchain written in
[Yugo](https://serjective.org/yugo/). It includes a C compiler and a standalone linker.

[Install](docs_public/install.md) · [Documentation](docs_public/README.md) · [Build and check](#build-and-check) · [Benchmark numbers](docs_public/benchmark_numbers.md) · [Project map](#project-map) · [Announcement](https://serjective.org/blog/humanitys-last-compiler-linker/)

## What’s supported

- The **[C compiler](docs_public/c-compiler.md)** (`hlcc cc`) offers language modes
  from C89 through C23 and GNU extensions. It defaults to `gnu17`. C23
  support is partial.
- Both **[Humanity’s Last Codegen (Osu)](docs_public/osu.md)** and **LLVM** support
  unoptimized (`-O0`) and optimized (`-O2`) builds. LLVM is the default.
  Select Osu with `--backend=osu`. If Osu cannot compile an input, it
  reports an error and never switches to LLVM.
- **[Humanity’s Last Linker (HLD)](docs_public/hld.md)** builds executables and
  shared libraries from C, C++, Rust and Yugo object files. Run `hld`
  directly or select it with `hlcc cc -fuse-ld=hld`.
- Both tools target **ARM64 macOS** (Mach-O) and **ARM64 Linux** (ELF).
  HLD also supports **x86-64 Linux** (ELF).

**Cantonments**, the frontend collection, takes its name from the embassy
district in Accra, Ghana. The name reflects its purpose of welcoming other
languages into the Yugo ecosystem. Its C frontend, the C Embassy, lowers
source to a shared intermediate representation (MIR) for both backends.

## C compiler benchmarks

We ran the benchmarks on Apple silicon and made the graphs in AppleWorks 6
on Mac OS 9 running in [Skopjemu](https://serjective.org/skopjemu/).
Each graph and screenshot links to the full-size image.

At **[`-O0`](docs_public/benchmark_numbers.md#unoptimized-c)**, Osu compiled
all eight projects fastest. On zstd, Osu took about a quarter of Apple
Clang’s time and HLCC with LLVM took about half.

[![Compile times in seconds at -O0 for eight C projects. The largest gap between the three compilers is on zstd.][hlcc-o0]][hlcc-o0]

At **[`-O2`](docs_public/benchmark_numbers.md#optimized-c)**, Osu compiled
SQLite in 2.20 seconds, about a fifth of Clang’s 10.14 seconds.
In separate runtime tests across all eight projects, programs built with
Osu took about 15% longer to run on average than Clang’s builds. HLCC with
LLVM came within 1% of Clang’s runtime.

[![Compile times in seconds at -O2. Osu compiled all eight projects fastest, with the biggest time savings on SQLite and zstd.][hlcc-o2]][hlcc-o2]

## Linker benchmarks

On **[macOS (Mach-O)](docs_public/benchmark_numbers.md#mach-o)**, HLD linked
the rustc driver in 556 ms. The same link took 757 ms with Apple’s linker
and 1,209 ms with LLD.

[![Mach-O link times in milliseconds for HLD, Apple ld, LLD, ld64.mold and Wild. The rustc driver took the longest to link.][hld-mach-o]][hld-mach-o]

On **[Linux (ELF)](docs_public/benchmark_numbers.md#elf)**, HLD linked
[Aburi](https://serjective.org/aburi/) in 182 ms, compared with 272 ms for
mold, 296 ms for LLD and 2,378 ms for GNU ld. Wild, omitted from this graph,
recorded 166 ms.

[![ELF link times in milliseconds across 19 workloads. The largest gaps between HLD and GNU ld are on Aburi, LLVM with Kejetia and bat.][hld-elf]][hld-elf]

We also linked a **[Rust compatibility layer](docs_public/benchmark_numbers.md#rust-compatibility-layer)**
for an Xbox Series X|S game that uses Direct3D 12. HLD had the fastest
release link at 75 ms. Wild led the debug build at 214 ms.

[![Release and debug link times in milliseconds for the Rust compatibility layer. HLD and Wild finished ahead of LLD and mold in both builds.][hld-prad]][hld-prad]

### Building Humanity’s Last Linker

On an Apple M2 Pro, we timed [clean builds of HLD and mold 3.0.0](docs_public/benchmark_numbers.md#building-hld-and-mold-from-source)
for the same three targets. Across seven runs per configuration, the median
release build took **13.74 seconds for HLD** and **66.72 seconds for mold**.
In debug mode, HLD took 7.23 seconds and mold took 25.85 seconds.

## KDE Plasma in Skopjemu

We compiled Linux 6.12.60 with HLCC, linked it with HLD and booted it in
Skopjemu. The screenshot shows KDE Plasma 6.3.6 on Alpine Linux running a
3D flag demo.

[![KDE Plasma 6.3.6 with the flag demo and Alpine Linux system information identifying the kernel as 6.12.60-hlcc-labone.][kde]][kde]

For a second test, we rebuilt KDE Plasma 6.9 Dev for ARM64 with
[Niccolò Venerandi’s changes](https://thelibre.news/how-i-closed-one-third-of-all-plasma-bugs/).
We linked Plasma with HLD and ran it on a kernel built with HLCC.

[![KDE Plasma 6.9 Dev in Skopjemu with the development version label above the bottom panel.][kde-dev]][kde-dev]

## Build and check

Use any compatible `yugoc` on your `PATH` with LLVM 22 and a host C toolchain.
On ARM64 macOS the build looks for Homebrew's `llvm@22`. For ARM64 Linux,
see the [Linux install instructions](docs_public/install.md#linux-debian-and-ubuntu).

```sh
yugoc build
yugoc run hlcc -- --self-check
```

This builds `hlcc`, `hld` and `ld64.hld` in `build/debug/`. The self-check
verifies and interprets a built-in MIR example and prints `67`.

For a **pinned build**, the optional setup below snapshots the current
commit of your local Yugo checkout. Add `--revision <ref>` to choose another
commit. Run the printed `export PATH` command if you also want that compiler
to run the build graph.

```sh
python3 -B scripts/bootstrap.py --source ~/yugolang --frontend --select
yugoc build
```

The selection lives in the ignored `yugo.local.toml`. Use
`yugoc build --option toolchain-mode=live` to build with the invoking compiler
for one run. See the [install guide](docs_public/install.md)
for prerequisites, local settings and snapshot setup.

Compile a C program with Osu and link it with HLD on macOS 14 or later.

```sh
cat > build/hello.c <<'C'
#include <stdio.h>
int main(void) { puts("Hello from Accra!"); return 0; }
C
build/debug/hlcc cc --backend=osu -O2 -fuse-ld=hld build/hello.c -o build/hello
build/hello
```

Use `--backend=llvm` to try the same program with LLVM. The driver links
LLVM, while the frontend packages build and run their tests without it.

| Command | Purpose |
| --- | --- |
| `yugoc build --release` | Build at O2 with checks enabled |
| `yugoc test` | Run the default package checks and test suites |
| `yugoc test core` | Run the core tests |
| `yugoc test llvm` | Check LLVM emission, artifacts and the native ABI |
| `yugoc test frontend` | Run the suites with a separate no-LLVM compiler |
| `yugoc build verify` | Run the [proofs](docs_public/how-it-works.md#formal-verification) with Z3 and HOL4 |

### LLVM example

Use the standalone emitter to turn hand-built MIR into a macOS object
file and run it.

```sh
yugoc build mir_smoke
build/debug/mir_smoke aarch64-apple-darwin build/example.o 0 obj
cc build/example.o -o build/example
build/example
echo $? # 67
```

Use `2` for O2, `ir` for LLVM IR or `asm` for assembly. The emitter also
accepts `aarch64-unknown-linux-gnu` for Linux artifacts.

## Project map

| Path | Responsibility |
| --- | --- |
| [`src/`](src/) | Compiler driver |
| [`lib/cantonments/c/`](lib/cantonments/c/) | C preprocessing, parsing, Collect and MIR lowering |
| [`lib/hlcc_core/`](lib/hlcc_core/) | Sources, diagnostics, targets, ABI, MIR, verifier and interpreter |
| [`lib/osu/`](lib/osu/) | Optimizer, ARM64 code generation, assembler and object writers |
| [`lib/hlcc_llvm/`](lib/hlcc_llvm/) | LLVM backend |
| [`lib/hld/`](lib/hld/) and [`tools/hld/`](tools/hld/) | Linker library and command-line driver |
| [`examples/`](examples/) and [`tests/`](tests/) | Example programs, language tests and native ABI fixtures |
| [`build.yugo`](build.yugo) and [`scripts/`](scripts/) | Build graph, optional bootstrap and validation tools |


See the [documentation index](docs_public/README.md) for all guides, including
[installation](docs_public/install.md),
[the C compiler](docs_public/c-compiler.md),
[Osu](docs_public/osu.md),
[HLD](docs_public/hld.md) and
[how HLCC works](docs_public/how-it-works.md) (architecture and formal verification). The documentation is AI generated but human-reviewed: I tried to make it readable and consise.

## License

You can use HLCC under either the [MIT License](LICENSE-MIT) or the
[Apache License, Version 2.0](LICENSE-APACHE), at your option.
The bundled Unicode data has its own [license](lib/cantonments/c/src/unicode/NOTICE.txt).

[hlcc-o0]: docs_public/images/hlcc-compile-times-o0.png
[hlcc-o2]: docs_public/images/hlcc-compile-times-o2.png
[hld-mach-o]: docs_public/images/hld-mach-o-link-times.png
[hld-elf]: docs_public/images/hld-elf-link-times.png
[hld-prad]: docs_public/images/hld-prad-link-times.png
[kde]: docs_public/images/hlcc-kde-plasma.png
[kde-dev]: docs_public/images/hlcc-kde-plasma-6-9-dev.png
