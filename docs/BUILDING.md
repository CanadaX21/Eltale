# Building the ROM

[Documentation](README.md) · Project overview

This page goes from a fresh machine to the original ROM, and says how to check that the ROM really comes from this
source. Once it builds, [ASSETS.md](ASSETS.md) says how to change the game.

The build runs on x86-64 Linux, natively or in WSL 2 on Windows 10 or 11: the original compiler is used in a form that
runs there only. It has been tested on Debian 13 and Ubuntu 24.04, each from a clean installation with nothing but the
packages below. On a PC with 16 threads `./configure` and `ninja` take between two and three minutes each, and the
folder then holds about 600 MB.

**On this page:** [1. Install the packages](#1-install-the-packages) · [2. Clone the
repository](#2-clone-the-repository) · [3. Put your ROM there](#3-put-your-rom-there) · [4. Set up the
tools](#4-set-up-the-tools) · [5. Build](#5-build) · [When it does not match](#when-it-does-not-match) · [Checking that
the ROM comes from this source](#checking-that-the-rom-comes-from-this-source) · [The non-matching
configuration](#the-non-matching-configuration)

## 1. Install the packages

On Debian or Ubuntu:

```
sudo apt-get update
sudo apt-get install git curl ca-certificates python3 python3-venv python3-dev build-essential ninja-build binutils-mips-linux-gnu
```

`python3-dev` is needed because pip builds one of the pinned packages (rabbitizer) from source on Python 3.12 and later.
`build-essential` is used for that, for the C preprocessor (`cpp`), which tells `ninja` which headers each file
includes, and for the codec of the sound samples (`tools/vadpcm/`), which `./configure` compiles.

## 2. Clone the repository

```
git clone --recursive https://github.com/CanadaX21/Eltale.git
cd Eltale
```

Under WSL, clone into the Linux file system (your home directory, for example), not under `/mnt/c`.

## 3. Put your ROM there

Copy your ROM into the repository's root as `baserom.jp.z64`. It has to be the original Japanese release, in big-endian
(`.z64`) byte order:

```
4161b5c100ec82b0241b20ca8f81366e23564ccb  baserom.jp.z64
```

`sha1sum baserom.jp.z64` shows yours. This is the dump that No-Intro lists as verified for Eltale Monsters (Japan):
CRC32 `24D937BF`, MD5 `9b456acb96291fc8b55232a08ae03346`. The same game in another byte order (`.v64`, `.n64`) has
another SHA-1: convert it to `.z64` first.

## 4. Set up the tools

```
tools/setup.sh
```

It does four things, and can be run again at any time:
- it fetches the submodules (splat and asm-processor) if the clone was made without them;
- it makes a Python environment in `.venv` with the packages that `requirements.txt` pins. pip checks each one's hash.
  To build three of them from source it also fetches setuptools, which is not pinned;
- it downloads IDO 5.3, the original C compiler by Silicon Graphics, into `tools/ido_5.3/usr/lib`. This is the static
  recompilation for Linux that the decompals project publishes
  ([ido-static-recomp](https://github.com/decompals/ido-static-recomp), release `per-function`);
- it checks the headers of the Nintendo 64 SDK in `include/2.0I`.

The compiler and the headers are compared file by file with the lists in `tools/checksums/`, which name the exact files
that the byte-identical build was made with. A copy that differs is refused.

**The SDK headers.** The C includes the headers of the Nintendo 64 SDK (libultra 2.0I). The 19 files that the build
reads, `ultra64.h` and 18 in `PR/`, are in the repository as they come in the SDK, with their copyright notices. If they
are missing or changed in your copy, `git checkout -- include/2.0I` brings them back. `tools/setup.sh --sdk-headers DIR`
takes the same 19 files from an SDK copy of your own, where DIR is the folder that holds `ultra64.h` and `PR/`.

## 5. Build

```
./configure
ninja
```

`./configure` checks your ROM's SHA-1 and splits the ROM with splat: the disassembled SDK code goes to `asm/`, the
game's data to `assets/`, most of it as C and text. It then puts back any change you have kept
([ASSETS.md](ASSETS.md#changing-a-file-and-keeping-the-change)), checks that no asset file names a record of another
segment, and writes `build.ninja`. `ninja` compiles the C with IDO 5.3, encodes the texts and pictures, assembles,
links, checks that every picture fits what loads it, and compares the result with the original. A matching build ends
with

```
build/eltail.jp.z64: OK
```

and its outputs are copied to `expected/`, for comparison with later builds.

Both run their Python tools with the `.venv` that `tools/setup.sh` made; set `PYTHON` to use another. (asm-processor and
the copy to `expected/` need only the standard library, and run with `python3`.)

## When it does not match

If a later build differs, the last line says `FAILED`. `python3 first_diff.py` then names the functions and the data
where the ROM first differs from the original, and says whether everything after some point has moved. The lines above
it say more when the cause is the order of a file's variables ([DECLARATIONS.md](DECLARATIONS.md)).

A build that you have changed on purpose is expected to say `FAILED`: the comparison is with the original. The ROM is
written before it.

After a change to the symbol lists or to `eltail.jp.yaml`, start the extraction afresh: run `ninja -t clean`, delete
`assets/` and everything in `asm/` but the hand-kept `asm/entry.s` (`git clean -fdX asm assets` removes exactly the
files that git ignores there; keep your changes to the assets first), then `./configure && ninja`.

## Checking that the ROM comes from this source

```
python3 tools/verify.py
```

checks, from your build alone, that
- the ROM is byte-identical to yours;
- no C file of the main program and no header of the project contains assembly (no `GLOBAL_ASM` pragma, no
  `INCLUDE_ASM`, no `asm` statement; a `GLOBAL_ASM` block may only include data from your ROM, with `.incbin`);
- the splat configuration keeps assembly in the main program only for the boot entry and the SDK's library code;
- the linker filled the C files' address range only from objects compiled from `src/`;
- those objects define the 530 functions, and how many of the functions loaded at run time are compiled from C.

It prints the figures that the README gives.

To see it for yourself, change one constant in a function, for example a `* 40` to `* 41` in `DrawSpellBanner`
(`src/interface/hud_items.c`), and run `ninja`: the comparison fails. Undo it with
`git checkout src/interface/hud_items.c`, run `ninja` again, and it says OK.

The source has checks of its own: `python3 tools/check_decls.py` (every variable is declared once, in a header) and
`python3 tools/bss_order.py check` (the order of each file's variables; [DECLARATIONS.md](DECLARATIONS.md)).

None of this says whether the pages describe the code correctly. For that, an optional kit runs your original ROM in the
ares emulator and holds what the pages say against what the game does: [OBSERVING.md](OBSERVING.md). The build does not
need it.

## The non-matching configuration

`./configure --non-matching` and then `ninja` build the game with C in place of the seven functions that the original
build keeps as assembly: the intro's and the epilogue's scene players, the epilogue's frame and its scrolling backdrop,
the intro's two Controller Pak questions, and the Controller Pak manager's entry. Its ROM is not the original's, so the
build writes the header's boot checksum in place of comparing the SHA-1. Plain `./configure` goes back to the original
build. [PORTING.md](PORTING.md#the-non-matching-configuration) gives each function's difference from the original's
code, and how the two were compared.
