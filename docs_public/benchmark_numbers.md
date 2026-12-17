# HLCC benchmark numbers

The first five tables give the values behind the [README graphs](../README.md#c-compiler-benchmarks).
The final section compares [clean builds of HLD and mold](#building-hld-and-mold-from-source).
The bars show median wall time, including process startup and excluding
warm-ups. Lower is faster. Compilation times are in **seconds** and link
times are in **milliseconds**.

We collected the data for the graphs on December 14, 2026, using an Apple
M2 Pro with macOS 26.3.1 and HLCC revision `affb6e0`. We ran
the Linux application links in an ARM64 Ubuntu 25.10 virtual machine
with four virtual CPUs and 8 GiB of RAM. Compare tools within a row.
The machines were shared, so small differences may reflect other activity.

## Unoptimized C

[Compile times at `-O0`](images/hlcc-compile-times-o0.png) · ARM64 macOS

For both compiler graphs, we compiled each project’s C files one at a time,
summed the time to produce all object files and took the median of seven
rounds. Linking and execution are separate. Both HLCC configurations use
the same C frontend. The LLVM backend used LLVM 22.1.1 and the reference
compiler was Apple Clang 21.0.0.

| Project | Osu (s) | HLCC + LLVM (s) | Apple Clang (s) |
| --- | ---: | ---: | ---: |
| Lua | 0.662 | 0.841 | 1.057 |
| SQLite | 0.279 | 0.934 | 1.057 |
| zstd | 1.125 | 2.075 | 4.125 |
| bzip2 | 0.178 | 0.243 | 0.288 |
| QuickJS | 0.326 | 0.779 | 0.890 |
| zlib | 0.362 | 0.445 | 0.536 |
| cJSON | 0.044 | 0.062 | 0.077 |
| TinyCC | 0.064 | 0.172 | 0.202 |

## Optimized C

[Compile times at `-O2`](images/hlcc-compile-times-o2.png) · ARM64 macOS

| Project | Osu (s) | HLCC + LLVM (s) | Apple Clang (s) |
| --- | ---: | ---: | ---: |
| Lua | 0.918 | 2.038 | 2.395 |
| SQLite | 2.202 | 9.103 | 10.136 |
| zstd | 2.067 | 5.865 | 8.617 |
| bzip2 | 0.279 | 0.822 | 1.046 |
| QuickJS | 1.302 | 4.996 | 5.756 |
| zlib | 0.456 | 0.933 | 1.067 |
| cJSON | 0.069 | 0.164 | 0.183 |
| TinyCC | 0.382 | 1.882 | 2.047 |

The README’s runtime comparison comes from timing the resulting programs
separately. For each project we divided its median runtime by the Clang
build’s median runtime at `-O2`. The geometric mean of those eight ratios
was **1.150× for Osu** and **0.994× for HLCC with LLVM**. The cJSON and
TinyCC runs took only a few milliseconds, making them sensitive to startup
costs.

## Mach-O

[Mach-O link times](images/hld-mach-o-link-times.png) · ARM64 macOS · milliseconds

Each linker received the same precompiled inputs for a given workload.
We timed ten links per tool, or eight for each rustc component. The
comparison used Apple ld 1267, LLD 21.1.8, ld64.mold 3.0.0 and the
experimental Mach-O port of Wild. Wild could not locate LLVM-21 for
the two rustc links, so a dash marks each missing result. The table also
includes the Typst release and dev builds from the same run, which the
graph omits.

| Workload | HLD | Apple ld | LLD | ld64.mold | Wild |
| --- | ---: | ---: | ---: | ---: | ---: |
| rustc launcher | 15.94 | 212.23 | 140.35 | 79.82 | — |
| rustc driver | 555.57 | 757.45 | 1208.58 | 730.72 | — |
| Cargo release | 107.73 | 172.67 | 264.42 | 112.62 | 142.25 |
| Cargo dev | 214.55 | 391.25 | 689.28 | 238.25 | 251.91 |
| Typst release | 109.94 | 147.39 | 239.11 | 114.14 | 88.49 |
| Typst dev | 202.26 | 327.18 | 612.18 | 224.16 | 162.98 |
| Akosombo | 10.43 | 30.88 | 35.55 | 19.61 | 20.17 |
| LLVM / Kejetia | 287.67 | 308.46 | 553.19 | 250.53 | 182.67 |
| C++ exceptions | 5.18 | 23.19 | 28.73 | 10.78 | 13.13 |
| Aburi | 89.83 | 159.52 | 229.15 | 106.28 | 80.52 |
| zstd | 6.34 | 24.99 | 29.95 | 13.75 | 13.36 |
| zlib | 5.24 | 23.10 | 27.97 | 12.14 | 11.62 |
| SQLite | 7.29 | 26.07 | 37.59 | 17.40 | 15.03 |
| Hello | 4.62 | 21.99 | 27.13 | 10.28 | 12.31 |
| QuickJS | 6.64 | 24.80 | 33.84 | 15.23 | 13.66 |
| Lua | 6.28 | 24.68 | 29.69 | 13.48 | 13.96 |
| cJSON | 4.78 | 23.03 | 27.39 | 11.01 | 12.16 |
| bzip2 | 5.04 | 23.25 | 27.99 | 11.65 | 12.30 |

## ELF

[ELF link times](images/hld-elf-link-times.png) · ARM64 Linux · milliseconds

We timed ten links per tool on the same precompiled inputs, comparing
HLD with GNU ld 2.45, LLD 22.1.8 and mold 2.37.1. Aburi used debug
objects here and release objects on macOS.

| Workload | HLD | GNU ld | LLD | mold |
| --- | ---: | ---: | ---: | ---: |
| ripgrep | 72.02 | 843.84 | 136.22 | 134.99 |
| just | 102.57 | 1259.28 | 182.36 | 141.82 |
| hyperfine | 38.93 | 428.75 | 73.36 | 100.63 |
| fd | 54.46 | 736.95 | 112.38 | 122.61 |
| eza | 60.06 | 731.31 | 116.68 | 128.99 |
| bat | 156.94 | 2092.77 | 293.50 | 267.51 |
| Akosombo | 9.43 | 56.03 | 19.69 | 20.93 |
| LLVM / Kejetia | 134.14 | 2209.53 | 259.29 | 219.56 |
| C++ static | 11.43 | 74.71 | 20.11 | 17.16 |
| C++ exceptions | 5.11 | 25.48 | 11.94 | 8.91 |
| Aburi | 182.42 | 2377.60 | 296.24 | 271.62 |
| zstd | 5.63 | 17.55 | 12.46 | 15.64 |
| zlib | 4.56 | 12.09 | 9.81 | 11.16 |
| SQLite | 7.14 | 23.17 | 12.64 | 12.67 |
| QuickJS | 6.85 | 23.93 | 13.21 | 13.72 |
| Lua | 5.42 | 17.62 | 11.77 | 15.49 |
| Hello | 4.10 | 6.87 | 9.15 | 7.98 |
| cJSON | 4.27 | 10.00 | 9.17 | 8.30 |
| bzip2 | 4.99 | 11.72 | 10.27 | 9.91 |

The graph shows four linkers. We also measured Wild 0.11.0, which had the lowest
median on all 19 workloads, including **166.13 ms** on Aburi.

## Rust compatibility layer

[Release and debug link times](images/hld-prad-link-times.png) · ARM64 Linux

This separate test linked a Rust Direct3D 12 compatibility layer for an
Xbox Series X|S game. Each value covers 16 links. All 128 output files
passed validation. We did not run the application.

| Linker | Release (ms) | Debug (ms) |
| --- | ---: | ---: |
| HLD | 74.516 | 239.546 |
| LLD | 127.956 | 383.595 |
| mold | 124.849 | 330.478 |
| Wild | 79.424 | 213.976 |

## Building HLD and mold from source

Clean builds of HLD took **79.4% less wall time** than mold 3.0.0 in
release mode and **72.0% less** in debug mode. We built both linkers for
ARM64 Mach-O, AArch64 ELF and x86-64 ELF. To select those three targets
from mold’s 22 defaults, we used
`--no-default-features --features arm64,x86_64,macho-arm64`.

| Profile | Measure | HLD (s) | mold (s) | mold / HLD |
| --- | --- | ---: | ---: | ---: |
| Release | Wall time | 13.74 | 66.72 | 4.86× |
| Debug | Wall time | 7.23 | 25.85 | 3.58× |
| Release | CPU time | 15.07 | 179.36 | 11.90× |
| Debug | CPU time | 11.46 | 100.83 | 8.80× |

Each value is the median of seven clean builds. Wall time measures how long
the build took. CPU time sums user and system time across all build processes,
so it can exceed wall time when jobs run in parallel. We calculated the ratios
from the unrounded medians.

On December 17, 2026, we ran one build at a time in rotating order on a
12-core Apple M2 Pro with 16 GiB of RAM and macOS 26.3.1. Each build had a
12-job limit, a fresh output directory and an empty compiled dependency cache.
Timing included compiling dependencies and linking the executable. We excluded
toolchain setup, downloads, warm-ups and validation.

We built HLD from HLCC `64b1181` with Yugo `0d6e31a` and LLVM 22.1.1,
and mold `84882dcf` with Rust and Cargo 1.95.0. Each project used its own
release and debug settings. HLD kept borrow and overflow checks enabled in
both profiles.
