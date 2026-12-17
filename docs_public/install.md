# Installing and building HLCC

Give these instructions to your coding agent; or follow the instructions below manually.

Install or build the Yugo compiler (`yugoc`), build **HLCC** (`hlcc`, `hld`, and `ld64.hld`), verify the installation, and compile your first C program.

- **Yugo** is the programming language HLCC is written in, and `yugoc` is its compiler and build driver. **Use CMake to build Yugo (or download a prebuilt archive), then use `yugoc build` to build HLCC.**
- **Supported hosts**: **ARM64 macOS** (Apple Silicon, macOS 26 or newer with Xcode 26 or matching Command Line Tools to run `yugoc`; programs HLCC compiles and links target macOS 14 or newer) and **ARM64 Linux** (tested on Debian/Ubuntu). HLD also links **x86-64 Linux** ELF inputs.

## Use a prebuilt macOS archive

On Apple Silicon, install the Xcode Command Line Tools and Homebrew, then download the `hlcc-macos-arm64` artifact from a successful **Build HLCC** run in GitHub Actions. Unzip the artifact and run these commands in the directory containing the archive and its checksum.

```sh
brew install llvm@22
shasum -a 256 --check hlcc-macos-arm64.tar.gz.sha256
tar -xzf hlcc-macos-arm64.tar.gz
export PATH="$PWD/hlcc-macos-arm64/bin:$PATH:$(brew --prefix llvm@22)/bin"
hlcc --self-check
```

The self-check prints `67`. The archive includes `hlcc`, its `hlcc-cc` alias, `hld`, and `ld64.hld`. You can skip the source build below.

The workflow runs on pushes, pull requests, and manual dispatch. It snapshots Yugo's default branch unless the repository variable `YUGO_REF` selects a branch, tag, or commit. `BUILD-INFO.txt` records both source revisions and the LLVM version. Pushing a `v*` tag prepares a draft release with the archive and checksum. Publishing is manual.

## 1. Install host tools and dependencies

Choose the section for your platform and keep the shell open so the environment variables stay set.

### macOS (Apple Silicon)

Install Apple's Command Line Tools if they are not already installed:

```sh
xcode-select --install
```

Install [Homebrew](https://brew.sh/) if needed, then install CMake, Ninja, Python, and the versioned **LLVM 22** and **LLD 22** packages. Use the versioned formulae so a future Homebrew upgrade does not switch to an unsupported LLVM major version:

```sh
brew install cmake ninja llvm@22 lld@22 python

YUGO_LLVM_PREFIX="$(brew --prefix llvm@22)"
YUGO_LLD_PREFIX="$(brew --prefix lld@22)"
export PATH="$YUGO_LLVM_PREFIX/bin:$YUGO_LLD_PREFIX/bin:$(brew --prefix)/bin:$PATH"

cmake --version
python3 --version
xcrun --show-sdk-path
```

Use CMake 3.28+ and Python 3.12+ (Python is only needed for test scripts and optional snapshot setup, not for running `hlcc` or `hld`).

### Linux (Debian and Ubuntu)

Install the base build tools:

```sh
sudo apt update
sudo apt install build-essential cmake ninja-build git python3
```

Check `cmake --version`: if your distribution ships CMake older than 3.28, install a newer release from [cmake.org](https://cmake.org/download/).

Install **LLVM 22** and **Clang 22** development packages. If your distribution does not package LLVM 22 directly, enable the LLVM 22 repository for your release using [apt.llvm.org](https://apt.llvm.org/) first:

```sh
sudo apt update
sudo apt install llvm-22-dev clang-22 libclang-22-dev libclang-cpp22-dev lld-22
```

On other Linux distributions, install the matching C++20 toolchain, Ninja, CMake 3.28+, and LLVM/Clang/LLD 22 development packages.

## 2. Get Yugo (`yugoc`)

You need a native (LLVM-enabled) `yugoc` compiler to build HLCC. You can either download a prebuilt release archive or build Yugo from source.

### Option A: Prebuilt Yugo release archive

If a matching release archive is available from [serjective/yugo](https://github.com/serjective/yugo/releases) (`yugo-macos-arm64.tar.gz` or `yugo-linux-arm64.tar.gz`), extract it into a directory you own and add its `bin/` directory to `PATH`:

```sh
mkdir -p "$HOME/.local/yugo"
tar -xzf yugo-macos-arm64.tar.gz -C "$HOME/.local/yugo" --strip-components=1
export PATH="$HOME/.local/yugo/bin:$PATH"
yugoc --version
```

Replace the archive filename with the one for your platform. Keep the extracted `bin/` and `lib/` directories together—copying `yugoc` alone omits its standard library and runtime archives. You still need the LLVM 22 packages from step 1 installed on your machine.

### Option B: Build Yugo from source

Clone [serjective/yugo](https://github.com/serjective/yugo) (or unpack a complete source archive containing `CMakeLists.txt`, `CMakePresets.json`, `stdlib/`, `runtime/`, and `tools/`):

```sh
YUGO_SOURCE="$HOME/src/yugolang"
mkdir -p "$HOME/src"
git clone https://github.com/serjective/yugo.git "$YUGO_SOURCE"
cd "$YUGO_SOURCE"
```

Configure the Release preset:

- **macOS (Apple Silicon):**

  ```sh
  cmake --preset release \
    -DCMAKE_OSX_DEPLOYMENT_TARGET=26.0 \
    -DLLVM_DIR="$YUGO_LLVM_PREFIX/lib/cmake/llvm" \
    -DClang_DIR="$YUGO_LLVM_PREFIX/lib/cmake/clang" \
    -DYUGO_ELF_LINKER="$YUGO_LLD_PREFIX/bin/ld.lld"
  ```

- **Linux (Debian / Ubuntu):**

  ```sh
  cmake --preset release \
    -DLLVM_DIR="$(llvm-config-22 --cmakedir)" \
    -DClang_DIR=/usr/lib/llvm-22/lib/cmake/clang \
    -DYUGO_ELF_LINKER=/usr/bin/ld.lld-22
  ```

Build and install Yugo locally:

```sh
cmake --build --preset release --parallel 2
cmake --install "$YUGO_SOURCE/build/release" --prefix "$HOME/.local/yugo"
export PATH="$HOME/.local/yugo/bin:$PATH"
yugoc --version
```

`--parallel 2` keeps peak memory usage modest; raise it if your machine has plenty of RAM. Add `-DYUGO_BUILD_TESTS=OFF` during `cmake --preset release` if you want to skip Catch2 downloads and compiler tests.

Add `export PATH="$HOME/.local/yugo/bin:$PATH"` to your shell profile (such as `~/.zshrc` or `~/.bashrc`) if you want `yugoc` available in future terminals.

## 3. Get and build HLCC

Obtain a complete HLCC source checkout or archive (containing `yugo.toml`, `build.yugo`, `src/`, `lib/`, and `tools/`) and enter its root directory:

```sh
HLCC_SOURCE="$HOME/src/hlcc"
cd "$HLCC_SOURCE"
```

### Build everything (recommended)

For an optimized release build of `hlcc`, `hld`, and `ld64.hld` (with overflow and borrow checks still enabled):

```sh
yugoc build --release
```

For a faster debug build (published under `build/debug/` instead of `build/release/`):

```sh
yugoc build
```

If you only want the standalone linker (**HLD**) and do not need the LLVM-backed C compiler:

```sh
yugoc build --release hld darwin_linker
```

Building `hld` and `ld64.hld` does not require `libLLVM`.

### Custom LLVM library path (if needed)

By default, the build graph expects LLVM 22's shared library at:

- **macOS (Apple Silicon):** `/opt/homebrew/opt/llvm@22/lib/libLLVM.dylib`
- **Linux:** `/usr/lib/llvm-22/lib/libLLVM.so`

If your LLVM 22 library lives somewhere else, pass it on the command line or save it in the Git-ignored `yugo.local.toml` file in the HLCC root:

```toml
[options]
llvm-library = "/path/to/libLLVM.dylib"
```

### Verify the build

Run the built-in self-check and core test suite:

```sh
build/release/hlcc --version
build/release/hlcc --self-check
build/release/hld --version
yugoc test core
```

`hlcc --self-check` verifies and interprets a built-in MIR example and prints `67`.

To run the full default test suite (unit tests, backend checks, and integration tests):

```sh
yugoc test
```

## 4. Install HLCC and HLD onto your `PATH`

The build publishes `hlcc`, `hld`, and `ld64.hld` under `build/release/` (or `build/debug/`). To use them from anywhere, copy them into a directory on your `PATH` such as `$HOME/.local/bin`:

```sh
mkdir -p "$HOME/.local/bin"
install -m 755 build/release/hlcc "$HOME/.local/bin/hlcc"
install -m 755 build/release/hld "$HOME/.local/bin/hld"
ln -sf hld "$HOME/.local/bin/ld64.hld"
ln -sf hlcc "$HOME/.local/bin/hlcc-cc"
export PATH="$HOME/.local/bin:$PATH"
```

- `hlcc-cc` is a single-word alias for `hlcc cc`, useful when passing `CC=hlcc-cc` to `make` or `configure`.
- `ld64.hld` automatically selects HLD's macOS (Mach-O) driver mode, which is what Clang and `rustc` expect when passed `--ld-path=/path/to/ld64.hld`.
- Keep your LLVM 22 package installed if you use `hlcc`: `hlcc` dynamically links against `libLLVM` (and uses `llvm-mc` from the same installation for standalone macOS assembly under `--backend=llvm`). `hld` and `ld64.hld` only link against the system C library.

Add `export PATH="$HOME/.local/bin:$PATH"` to your shell configuration file to make it permanent.

## 5. Compile and link your first C program

Try compiling a small C program with **Osu** (HLCC's native backend) and linking it with **HLD**:

```sh
cat > /tmp/hello.c <<'C'
#include <stdio.h>
int main(void) {
    puts("Hello from Accra!");
    return 0;
}
C

hlcc cc --backend=osu -O2 -fuse-ld=hld /tmp/hello.c -o /tmp/hello
/tmp/hello
```

Swap `--backend=osu` for `--backend=llvm` (the default) to compile the same program with LLVM, or drop `-fuse-ld=hld` to link with the system linker.

## Optional: Pinned Yugo snapshots (for compiler development)

Fresh checkouts default to **live mode**, which builds HLCC using whichever `yugoc` you invoke. That is the right choice for almost everyone.

If you are editing Yugo and HLCC side by side and want HLCC pinned to an isolated Yugo commit so upstream rebuilds do not disrupt it, create a snapshot from your local Yugo checkout:

```sh
python3 -B scripts/bootstrap.py --source "$YUGO_SOURCE" --frontend --select
yugoc build --release
```

`--select` writes the snapshot path, digest, and `toolchain-mode = "snapshot"` into the Git-ignored `yugo.local.toml`. Use `--option toolchain-mode=live` to override it for one command, or remove `toolchain-mode = "snapshot"` from `yugo.local.toml` to return to live mode.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| LLVM version error during Yugo CMake configuration | Use the versioned LLVM/Clang **22.x** packages (`llvm@22` on Homebrew, `llvm-22-dev` on Debian/Ubuntu). Other major versions are rejected. |
| `std::from_chars` error building Yugo on macOS | Building and running `yugoc` on macOS requires macOS 26+ and Xcode 26+ (or matching Command Line Tools) with `-DCMAKE_OSX_DEPLOYMENT_TARGET=26.0`. |
| `libLLVM.dylib` or `libLLVM.so` not found when building HLCC | Set `llvm-library` in `yugo.local.toml` or pass `--option llvm-library=/path/to/libLLVM...` to `yugoc build`. |
| `Mach-O linking needs a macOS SDK` | Install Xcode Command Line Tools (`xcode-select --install`), or pass `-isysroot "$(xcrun --show-sdk-path)"` / set `SDKROOT`. |
| `cannot locate llvm-mc beside the LLVM library` | Keep the full LLVM 22 installation (`bin/llvm-mc` beside `lib/libLLVM...`), or compile assembly with `--backend=osu`. |
| `snapshot mode needs [toolchain.hlcc]` or `E0565` | Remove `toolchain-mode = "snapshot"` and any stale `[toolchain.hlcc]` table from `yugo.local.toml` to use live mode. |
| Out-of-memory kills while compiling Yugo | Lower `--parallel` (for example `--parallel 1`) during `cmake --build`. |
| Test scripts fail with missing `tomllib` or syntax errors | Use Python 3.12 or newer for test and bootstrap scripts. |

## Next steps

- [Using the C compiler (`hlcc cc`)](c-compiler.md)
- [Osu: Humanity's Last Codegen](osu.md)
- [HLD: Humanity's Last Linker](hld.md)
- [How HLCC works](how-it-works.md)
