# How HLCC works

HLCC is organized as a small set of independent Yugo packages connected by a shared, backend-neutral intermediate representation (**MIR**). This page gives the big picture of how source code flows through the toolchain and how formal verification checks critical parts of it.

## The pipeline

```text
C source ──► Cantonments (C Embassy) ──► Common MIR ──► Verifier ──► Backend ──► Linker
             (preprocess, parse,            │                         ├─ LLVM     ├─ HLD (-fuse-ld=hld)
              Collect, lower)               └─► MIR Interpreter       └─ Osu      └─ System ld / ld.lld
                                                (semantic oracle)
```

- **Cantonments (frontends):** Named after the embassy district in Accra, Ghana, Cantonments is HLCC's frontend collection—meant to welcome other languages into the Yugo ecosystem. Today it contains the **C Embassy** (`lib/cantonments/c`), which owns preprocessing, parsing, semantic checking (called *Collect*), and lowering to MIR. The frontend packages build and test with **no LLVM dependency**. C++ is planned later, and Rust support is planned through a `rustc` codegen backend on Osu (`rustc_codegen_osu`) rather than a separate Rust frontend.
- **Common MIR (`lib/hlcc_core`):** A typed SSA intermediate representation with basic-block arguments (no phi nodes), flat index-based tables, explicit integer overflow policies (`undefined`, `wrapping`, `checked`), explicit memory alignment/volatility/atomicity, and explicit target ABI call plans. MIR knows nothing about C syntax or LLVM internals.
- **Verifier and Interpreter:** Every MIR module passes a structural and dominance verifier before code generation. HLCC also includes a built-in **MIR interpreter** that executes MIR directly with strict bounds, alignment, lifetime, and undefined-behavior checks—acting as a semantic oracle for tests and Osu's optimizer.
- **Two backends:** **LLVM** (`lib/hlcc_llvm`, default) and **[Osu](osu.md)** (`lib/osu/`, selected with `--backend=osu`) both consume the exact same verified MIR. LLVM serves both as a production backend and as a differential oracle against Osu. Osu never falls back to LLVM.
- **Standalone linker ([HLD](hld.md)):** Codename **Labone**, HLD (`lib/hld`, `tools/hld`) links Mach-O and ELF binaries in parallel and can be run in-process by `hlcc cc -fuse-ld=hld` or standalone alongside Clang, GCC, `rustc`, and Yugo.

### Inspecting MIR yourself

HLCC can print and re-parse MIR as deterministic text, which is handy for debugging or seeing what Osu's optimizer does:

```sh
hlcc cc --emit-mir example.c
hlcc cc --backend=osu -O2 --emit-mir example.c
```

## Formal verification

Critical parts of HLCC's own Yugo source code are formally verified using Yugo's built-in verifier (`@verify` contracts with `requires` / `ensures` clauses). You do **not** need any proof solver to build or run HLCC—verification runs only when you invoke the proof targets during development.

### How it works

1. **Z3 contracts:** Yugo translates annotated functions and their mathematical-integer contracts into SMT queries for **Z3**, proving absence of traps (integer overflow, out-of-bounds access, division by zero), termination, and functional postconditions across *all* possible inputs—including edge cases near 64-bit limits.
2. **HOL4 lemmas:** Four bit-level theorems that are beyond Z3's automated reasoning (power-of-two alignment masking and variable-amount shift arithmetic) are proved in **HOL4** and replayed in a fresh HOL4 process.
3. **Mutation testing:** A proof can pass vacuously if its contract is too weak. HLCC's mutation harness (`scripts/verify_mutations.py`) deliberately injects bugs into temporary copies of verified functions and requires the verifier to report the exact target function as `unproven`.

### What is proved today

- **Target and C layout:** Array size/alignment overflow bounds, alignment rounding, and C struct/union/bit-field placement (proving no overlapping struct members and exact bit/byte offsets).
- **C integer rules:** C17 integer promotions, usual arithmetic conversions, literal type selection, narrowing conversions, and constant folding.
- **Osu's ARM64 instruction encoder:** All 65 instruction encoders are proved to pack their fields cleanly so no register, immediate, condition, or opcode bit overlaps another.
- **HLD linker internals:** Bounds-checked byte access, non-overlapping parallel debug relocation splits, symbol claim ordering, worker row reservations, open-addressing symbol probing, `--wrap` matching, and ELF symbol version lookups/definitions. (These proofs caught several real bugs during development, including 4 GiB offset-overflow edge cases and embedded-NUL handling.)

### What is not proved

Formal verification does not claim the entire compiler is proved bug-free. Outside the current proofs are the C parser and lowering passes, the MIR optimizer, the LLVM backend, OS/thread scheduling, atomic hardware memory models, and caller code that feeds inputs into verified helpers. Those areas are covered by unit tests, differential testing against Clang/GCC/LLVM, and real-world corpus builds.

### Trying a proof locally

If you have Z3 installed (and HOL4 for the project-wide `verify` target), you can run a single HLD proof and its matching mutation test from the HLCC root:

```sh
yugoc build verify_hld --option verify-only=hld.independent_field
yugoc build verify_mutations --option 'mutation=hld permits overlapping debug fields'
```
