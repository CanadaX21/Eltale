# Building the ROM

[Documentation](README.md) · Project overview

This guide explains how to set up a new machine, build the original ROM, and verify that the ROM was built from this
source. It also covers what to expect when you build a modified game, and how to update an existing copy to a newer
version. After a successful build, continue with [ASSETS.md](ASSETS.md) to modify the game.

The build requires x86-64 Linux, either natively or in WSL 2 on Windows 10 or 11, because the original compiler is
available only as a recompiled binary for that platform. It has been tested on clean installations of Debian 13 and
Ubuntu 24.04 with only the packages listed below. On a PC with 16 threads, `./configure` and `ninja` take between two
and three minutes each. The repository and its build output use about 600 MB.

**On this page:** [1. Install the packages](#1-install-the-packages) · [2. Clone the
repository](#2-clone-the-repository) · [3. Put your ROM there](#3-put-your-rom-there) · [4. Set up the
tools](#4-set-up-the-tools) · [5. Build](#5-build) · [Building a modified game](#building-a-modified-game) · [When an
unmodified build does not match](#when-an-unmodified-build-does-not-match) · [Starting the extraction
again](#starting-the-extraction-again) · [Updating](#updating) · [Checking that the ROM comes from this
source](#checking-that-the-rom-comes-from-this-source) · [The non-matching
configuration](#the-non-matching-configuration)

## 1. Install the packages

On Debian or Ubuntu:

```
sudo apt-get update
sudo apt-get install git curl ca-certificates python3 python3-venv python3-dev build-essential ninja-build binutils-mips-linux-gnu
```

`python3-dev` is needed because one of the three packages that pip builds from source, rabbitizer, compiles C code on
Python 3.12 and later. `build-essential` is used for that, for the C preprocessor (`cpp`), which tells `ninja` which
headers each file includes, and for the codec of the sound samples (`tools/vadpcm/`), which `./configure` compiles.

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

Run `sha1sum baserom.jp.z64` to check your copy. This is the dump that No-Intro lists as verified for Eltale Monsters
(Japan): CRC32 `24D937BF`, MD5 `9b456acb96291fc8b55232a08ae03346`.

If the SHA-1 is different, `./configure` stops with `Error: baserom.jp.z64 has an invalid SHA1 hash`. Two causes are
known:

- **Another byte order.** A `.v64` or `.n64` file contains the same game with its bytes in another order. Convert it to
  `.z64`.
- **Another image of the game.** A second image, whose SHA-1 begins with `50ea6c3d`, is also in circulation. This build
  does not accept it, and the usual conversions do not turn it into the image above, so you need a different copy. [Two
  images of the ROM](PORTING.md#two-images-of-the-rom) describes what is known about it.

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

The script compares the compiler and the headers with the checksums in `tools/checksums/`, which identify the exact
files used for the byte-identical build. It stops if a file differs.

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

<a id="when-it-does-not-match"></a>

## Building a modified game

`ninja` compares the ROM with the original, except in the two kinds of build described at the end of this section. A
modified ROM differs from the original, so a successful build ends with an error that contains these lines:

```
build/eltail.jp.z64: FAILED
sha1sum: WARNING: 1 computed checksum did NOT match
```

This result is expected. The ROM is written before the comparison, and `build/eltail.jp.z64` contains your changes.
Before you run it, update the boot checksum in its header:

```
python3 tools/n64crc.py build/eltail.jp.z64
```

The console calculates this checksum when it starts, and does not run a ROM whose header contains a different value. The
checksum covers ROM 0x1000 to 0x101000, which contains the main program, so almost any change to the C code affects it.

**If `ninja` stops with an error and the output does not contain the line `build/eltail.jp.z64: FAILED`, the build has
failed.** The last line, `ninja: build stopped: subcommand failed.`, is the same in both cases. Look above it for
`FAILED:` followed by the name of another file, and for the error message that follows. Usually, no new ROM was written,
so `build/eltail.jp.z64` is either missing or left from an earlier build. `tools/n64crc.py` does not detect that it is
out of date. Correct the error and run `ninja` again before you test your change.

**If a line begins with `FAIL src/`,** your change has usually altered the order in which the compiler places the
variables of the file that the line names. Run `python3 tools/bss_order.py fix`, then `ninja`. Do this even if the ROM
has been written: most of the game's code works in any order, but a few functions write past the end of one variable and
rely on the variable that originally follows it ([What depends on the
order](DECLARATIONS.md#what-depends-on-the-order)).

If the line says `no recorded original address`, it names a variable without an initial value that is not listed in
`symbol_addrs.txt`. `fix` cannot place such a variable:

- **If you added the variable,** do not record it in `symbol_addrs.txt`, although the message suggests this. A new
  variable has no original address. Give it an initial value, or define it in a file of your own in `src/mods/`.
- **If you renamed one of the game's variables,** rename its entry in `symbol_addrs.txt` as well, then follow [Starting
  the extraction again](#starting-the-extraction-again).

If `fix` itself prints a line that begins with `FAIL`, it has not changed the file that the line names. [For
contributors](DECLARATIONS.md#for-contributors) lists the possible causes under "What `fix` refuses".

Two kinds of build are not compared with the original. They update the checksum themselves and normally end without an
error:

- **A build with files in `src/mods/`** ([NEW_FILES.md](NEW_FILES.md)). It checks the order of the variables instead. If
  the order has changed, the build stops with `FAIL` lines before it updates the checksum. Correct it as described
  above.
- **The non-matching configuration** ([PORTING.md](PORTING.md#the-non-matching-configuration)). It does not check the
  order of the variables. After you change a declaration in this configuration, run `python3 tools/bss_order.py fix`
  yourself. It always prints `FAIL` for `src/cutscenes/intro/intro.c` and `src/cutscenes/epilogue/epilogue.c`, even if
  you have changed nothing, because the C versions of these two files define some variables differently from the
  original build. You can ignore those two lines.

## When an unmodified build does not match

If you have not changed anything, `FAILED` is not expected. Run `python3 first_diff.py` to list the first functions and
data that differ, and to see whether everything after a certain point has moved. The build also checks the order of each
file's variables. If that order is a cause, `FAIL` lines after the `FAILED` line name the files
([DECLARATIONS.md](DECLARATIONS.md)).

## Starting the extraction again

After a change to `symbol_addrs.txt`, `undefined_syms.jp.txt` or `eltail.jp.yaml`, start the extraction again from the
ROM, because files of the previous extraction may no longer correspond to the configuration. One change is known to need
only `./configure`: an added `segment:map_NN` line that allows a map to use a model
([ADDING_CONTENT.md](ADDING_CONTENT.md)).

1. Save your edits with `python3 tools/asset_patches.py save --all`, because the next step deletes `assets/`. Songs and
   binary files cannot be saved this way, so copy the ones that you have edited to a folder of your own outside
   `assets/`.
2. Run `ninja -t clean`, then `git clean -fdX asm assets`. The second command removes only files that git ignores, so
   `asm/entry.s`, which is part of the source, stays.
3. Run `./configure`. If you copied files out of `assets/` in step 1, copy them back to the same places. Then run
   `ninja`.

## Updating

This section explains how to move an existing copy of the repository to a newer published version. The commands use
version 1.0.1. If you want another version, replace `v1.0.1` with its tag. The [changelog](../CHANGELOG.md) describes
what each version changes.

### Check which version you have

```
grep -m1 '^## Snapshot' CHANGELOG.md
```

This prints the newest entry in your copy's changelog. Version 1.0 is Snapshot 28.

**If the command prints Snapshot 27 or lower, do not use the update commands below yet.** This includes the first
version 1.0, which was published on 18 December 2026 and replaced the next day: it prints Snapshot 25. Many source files
and extracted files were moved between Snapshots 25 and 28.

- **If you have made no changes,** clone the repository again ([step 2](#2-clone-the-repository)).
- **If you have made changes, save them before you fetch or merge anything.** Follow [A copy with your own changes from
  before Snapshot 28](#a-copy-with-your-own-changes-from-before-snapshot-28).

From version 1.0 to 1.0.1, the files that control the extraction have not changed, so `./configure` is sufficient. To
check this for other versions, run `git fetch`, then compare their tags:

```
git diff --stat v1.0 v1.0.1 -- symbol_addrs.txt undefined_syms.jp.txt eltail.jp.yaml
```

If this prints a file, follow [Starting the extraction again](#starting-the-extraction-again) wherever the steps below
run `./configure` and `ninja`.

### A copy without changes

```
git status --short
```

If this prints a file, or if you have made commits of your own, use the steps for [a copy with your own
changes](#a-copy-with-your-own-changes). Git does not track the extracted files in `assets/`, so it does not list edits
to them. `./configure` checks those files, and stops before it overwrites an edit that you have not saved. If it stops,
save the edit as described in step 1 of that section.

```
git fetch
git switch --detach v1.0.1
git submodule update --init
tools/setup.sh
./configure
ninja
```

`git submodule update --init` and `tools/setup.sh` update the build tools if the new version requires it, and otherwise
change nothing. The build should end with `build/eltail.jp.z64: OK`. Git reports a detached HEAD because `v1.0.1` is a
fixed version. Before you make changes, create a branch with `git switch -c my-changes`.

### A copy with your own changes

1. **Save your edits to extracted files.** `git status` does not show them, because Git does not track `assets/`.

   ```
   python3 tools/asset_patches.py save --all
   python3 tools/asset_patches.py guard
   ```

   The first command copies your edited text files, images and sound samples to `asset_patches/`. It cannot save songs
   or binary files, and it does not mention them. The second command makes the same check as `./configure` and names
   every edit that is still not saved. If it names a song or a binary file, move the file to a folder of your own
   outside `assets/`. For a song, also enter the new path in `assets/audio/songs.seqbank.s` ([Changing a file, and
   keeping the change](ASSETS.md#changing-a-file-and-keeping-the-change)). Repeat both commands until the second one
   prints `none holds an edit that is not kept`.

2. **Commit your work on a branch.** Skip the first command if you already work on a branch of your own.

   ```
   git switch -c my-changes
   git status --short
   ```

   The list shows the files that you have changed or added. Stage the ones that belong to your work by name, review the
   staged changes, and commit them. For example:

   ```
   git add src/interface/hud_items.c asset_patches
   git diff --staged
   git commit -m "Describe your changes"
   ```

   Include your files in `src/mods/`, and any folder from which the build now reads a song. `asset_patches/` contains
   parts of the original game's data. Read [Before you share your changes](ASSETS.md#before-you-share-your-changes)
   before you publish the branch.

3. **Merge the new version.**

   ```
   git fetch
   git merge --no-edit v1.0.1
   git submodule update --init
   tools/setup.sh
   ```

   If Git reports a conflict, resolve it and commit the result before you continue.

4. **Extract the data.**

   ```
   ./configure
   ```

   This applies your saved edits to the new files. If an edit no longer fits, `./configure` stops and names the edit,
   which stays in `asset_patches/` as you saved it ([When a kept change no longer
   fits](ASSETS.md#when-a-kept-change-no-longer-fits)). **Continue only after `./configure` has ended without an
   error.** Until then, `ninja` still uses the build instructions of the earlier version. It can print the line that
   step 5 tells you to look for, even though the update is incomplete.

   If you moved an edited binary file out of `assets/` in step 1, copy it back to its place now, because `./configure`
   has written the original file again.

5. **Build, and confirm the result.**

   ```
   ninja
   ```

   A modified ROM differs from the original, so `ninja` normally ends with an expected comparison failure ([Building a
   modified game](#building-a-modified-game)). Confirm that its output contains this line:

   ```
   build/eltail.jp.z64: FAILED
   ```

   The line shows that the new ROM has been written. If `ninja` stops with an error and the line is missing, the build
   itself has failed, and `build/eltail.jp.z64` is either missing or left from an earlier build. Correct the error and
   run `ninja` again before you continue.

   If you have files in `src/mods/`, the build does not compare the ROM. It updates the boot checksum itself and
   normally ends without an error, so you do not need step 6.

6. **Update the boot checksum.** Do this only after you have confirmed the line in step 5. The command does not detect
   that a ROM is left from an earlier build, and would update its checksum without a warning.

   ```
   python3 tools/n64crc.py build/eltail.jp.z64
   ```

### A copy with your own changes from before Snapshot 28

Save your changes before you fetch or merge anything. Most edits to text files that are saved only after the update are
refused, and you would have to make them again.

1. **Move edited songs and binary files out of `assets/`,** to a folder of your own. They cannot be saved as changes,
   and the next command does not mention them. For a song, also enter its new path in the `.incbin` line that names it
   in `assets/audio/songs.seqbank.s`.

2. **Save your other edits to extracted files** with `python3 tools/asset_patches.py save --all`.

3. **Update to version 1.0.** Follow "Updating from the first version 1.0" in the [notes for version
   1.0](https://github.com/CanadaX21/Eltale/releases/tag/v1.0). They were written for Snapshot 25 and have not been
   tried with any other snapshot. A few saved edits may still have to be made again, and the notes explain how.

4. **Copy your binary files back** when `./configure` has finished, and run `ninja` after that. All of them have a new
   path in version 1.0. If you leave one out, the build uses the original file without a message. To find the new path
   of a file, for example `62A88.bin`, run:

   ```
   grep 62A88.bin tools/asset_former_paths.tsv
   grep asset-03501 assets/.files.tsv
   ```

   The first command prints the file's identity, here `asset-03501`. The second prints the file that now has this
   identity, here `raw/main/62A88.bin` in `assets/`.

5. **Continue with [A copy with your own changes](#a-copy-with-your-own-changes)** when version 1.0 builds with your
   work.

## Checking that the ROM comes from this source

```
python3 tools/verify.py
```

checks, from your build alone, that
- the built ROM is byte-identical to your `baserom.jp.z64`;
- no C file of the main program, and no header of the project, contains assembly code: no `#pragma GLOBAL_ASM`, no
  `INCLUDE_ASM` or `INCLUDE_RODATA`, and no `asm` statement. The block form, `GLOBAL_ASM( ... )`, is allowed only where
  it includes data from your ROM with `.incbin`. The overlays' C files may also include functions that are still
  assembly, which the script counts separately;
- the splat configuration keeps assembly in the main program only for the boot entry and the SDK's library code;
- the linker filled the C files' address range only from objects compiled from `src/`;
- those objects define the 530 functions of the main program. The script also counts how many of the overlays' functions
  are compiled from C.

It prints the figures that the README gives.

To see it for yourself, change one constant in a function, for example a `* 40` to `* 41` in `DrawSpellBanner`
(`src/interface/hud_items.c`), and run `ninja`: the comparison fails. Undo it with
`git checkout src/interface/hud_items.c`, run `ninja` again, and it says OK.

The source has checks of its own: `python3 tools/check_decls.py` (every variable is declared once, in a header) and
`python3 tools/bss_order.py check` (the order of each file's variables; [DECLARATIONS.md](DECLARATIONS.md)).

These checks do not establish whether the documentation describes the code correctly. An optional kit runs your original
ROM in the ares emulator and compares the documented behaviour with the running game: [OBSERVING.md](OBSERVING.md). The
build does not require it.

## The non-matching configuration

`./configure --non-matching` and then `ninja` build the game with C in place of the seven functions that the original
build keeps as assembly: the intro's and the epilogue's scene players, the epilogue's frame and its scrolling backdrop,
the intro's two Controller Pak questions, and the Controller Pak manager's entry. Its ROM is not the original's, so the
build writes the header's boot checksum in place of comparing the SHA-1. Plain `./configure` goes back to the original
build. [PORTING.md](PORTING.md#the-non-matching-configuration) gives each function's difference from the original's
code, and how the two were compared.
