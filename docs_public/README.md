# HLCC Documentation

**Humanity's Last Compiler Collection (HLCC)** is a C compiler and standalone linker written in [Yugo](https://serjective.org/yugo/).

The project has three main pieces:

- **Cantonments (C Embassy)** — HLCC's C frontend (`hlcc cc`), targeting C89 through C23 and GNU extensions.
- **Osu** (*Humanity's Last Codegen*) — HLCC's own optimizing ARM64 backend and assembler, alongside an **LLVM** backend (default).
- **HLD** (*Humanity's Last Linker*) — a fast, parallel Mach-O and ELF linker for C, C++, Rust, and Yugo objects.

## Guides

| Guide | What you will find |
| --- | --- |
| [Install and build HLCC](install.md) | Prerequisites, installing Yugo, building `hlcc` and `hld`, adding them to `PATH`, and troubleshooting. |
| [Using the C compiler (`hlcc cc`)](c-compiler.md) | Everyday commands, backends, C23 support, warnings, debugging, cross-compilation, and current limits. |
| [Osu: Humanity's Last Codegen](osu.md) | How to use Osu at `-O0` and `-O2`, speed vs. runtime tradeoffs, the built-in assembler, and supported features. |
| [HLD: Humanity's Last Linker](hld.md) | Linking with `hlcc`, Clang, GCC, `rustc`, and Cargo on macOS (Mach-O) and Linux (ELF). |
| [How HLCC works](how-it-works.md) | High-level architecture (MIR, semantic interpreter, backends) and formal verification with Z3 and HOL4. |
| [Benchmark numbers](benchmark_numbers.md) | Full data tables and methodology behind the README's compiler and linker graphs. |
