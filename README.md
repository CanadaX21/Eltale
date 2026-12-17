# Eltale Monsters decompilation

A matching decompilation of **Eltale Monsters** (Nintendo 64, Japan), the expanded Japanese version of the role-playing
game Quest 64. Compiled with the game's original compiler, the C source in this repository, together with the SDK code and the game data that the build extracts from your own ROM,
rebuilds the original Japanese ROM byte for byte.

**Eltale Monsters has a 100% byte-matched reconstruction of all 530 tracked compiled C functions, producing a
byte-identical Japanese ROM. SDK library assembly remains outside the tracked C matching scope.**

**Contents:** [Status](#status) · [Quick start](#quick-start) · [Building](#building) ·
[Verify it yourself](#verify-it-yourself) · [Where to start](#where-to-start) ·
[Changing the game](#changing-the-game) · [Exploring the code](#exploring-the-code) ·
[Repository layout](#repository-layout) · [Documentation](#documentation) · [Credits](#credits) · [Legal](#legal)

It builds on Mallos31's decompilation of Eltale Monsters, [EM](https://github.com/Mallos31/EM) (the ROM split, the
build and the first matches), and on the Quest 64 decompilations ([Mallos31/Quest](https://github.com/Mallos31/Quest),
[Rainchus/Quest64-Decomp](https://github.com/Rainchus/Quest64-Decomp) and its fork by EltaleLibrarian), whose matched C
and names were the starting point for much of the code the two games share. [CREDITS.md](CREDITS.md) lists everyone
whose work is in it.

This is an AI-assisted project. The matching was done by Claude (Anthropic's AI model) through the decomp.wtf matching
service; I set the rules, made the calls on what counts as a match, and reviewed the work. The people credited did not
take part in it: the credit is for the work it builds on, not an endorsement.

This repository contains no ROM image and none of the game's asset files: the build takes the models, maps, textures,
music and sound samples from your own copy of the game, which you need. What is here:
- the C source;
- the boot entry's 20 instructions (`asm/entry.s`), the only assembly source file, kept by hand because a modified
  build needs its .bss clear to take its size from the linker; every other piece of assembly, the overlays' functions
  still in assembly included, is disassembled from your ROM when you build;
- about 71,000 bytes of the game's initialised data at most, which the reconstructed C holds beside the code that uses it
  (tables, strings, the sound-effect scripts, 27 display lists and the vertices of six quads, the intro's scene
  tables and Brian's model tables);
- two glyph tables (`text/`): which character each cell of the game's two fonts draws;
- short quotations of the game's Japanese text in the documentation and comments (names, menu strings).

This is not a PC port. [docs/PORTING.md](docs/PORTING.md) is for anyone making one: what a recompiler's runtime or a
native port must supply, what a host compiler reports on this C, and the game's own defects a port must keep
harmless.

## Status

| | |
|---|---|
| Tracked compiled C functions byte-matched | **530 of 530** (100%) |
| Their code | 224,616 of 224,616 bytes |
| Built ROM | byte-identical to the original (SHA-1 `4161b5c100ec82b0241b20ca8f81366e23564ccb`) |
| Kept as assembly, outside the C figures | the hand-written boot entry (80 bytes) and the SDK library code (libultra, its audio library and the gu math routines): 83,664 bytes in 121 segments, **27.1%** of the 308,608 bytes of CPU code in the main image (ROM 0x1000-0x4C580) |
| Game code loaded at run time, counted apart | the title screen overlay: all 8 of its functions in C (12,552 bytes of function code); the boot-time Controller Pak manager: 15 of its 16 functions in C (3,332 of 8,088 bytes); the splash and intro overlay: 29 of its 32 functions in C (16,276 of 24,920 bytes); the epilogue overlay (its segment keeps the historical name `credits_overlay`): 20 of its 23 functions in C (8,536 of 13,760 bytes). The intro and the epilogue each compile their own copy of one 2D scene engine, all 18 of its functions in C |
| The game's data | built from typed sources the build writes from your ROM: the 36 maps and the shared world blocks and skies they use, the NPC files, the monster sets and boss files, the spell bank, Brian's model and animations, the dialogue bank as editable text, the dialogue font's sheet, the interface's art and the Start menu's Map page, the item records and the menus' texts (editable text), the sound banks, the songs and the music and sound samples (WAV files), the ending's scenes and texts, the epilogue's scene and art, the staff credits, the title's art and prompts, the Controller Pak manager's art, sprite lists and messages, the effects' art, the opening speech (editable text), and the resident bank's HUD records and art and the bosses' data and texts ([docs/ASSETS.md](docs/ASSETS.md), [docs/PRESENTATION.md](docs/PRESENTATION.md), [docs/EFFECTS.md](docs/EFFECTS.md)); a few blocks stay binary pieces of your ROM ([docs/ROM_MAP.md](docs/ROM_MAP.md)) |

"Tracked compiled C functions" means every function in the 40 C translation units of the main image (`src/game/`,
`src/sched/`, `src/libultra/`): the game's own code and six libultra modules that are written in C here as well. The
SDK library code kept as assembly is disassembled from your ROM during the build; it has not been decompiled. The 40 C
units take 224,864 bytes of the ROM: the 530 functions plus 248 bytes of zero padding that the compiler's assembler
adds at the ends of 33 of them. `tools/verify.py` recomputes every figure in this table from your own build.

The game's code that is loaded at run time is counted by none of the main figures. The title, intro and epilogue
overlays and the Controller Pak manager are C units (`src/title_overlay/`, `src/intro_overlay/`,
`src/epilogue_overlay/`, `src/pak_menu_module/`; the intro's and the epilogue's units each compile the 2D scene
engine's one source, `src/scene2d/scene2d.inc.c`); their functions not yet in C, seven, are disassembled from your ROM
during the build. Each of the seven also has equivalent C, compared with the original in an emulator, which the
non-matching configuration compiles in its place ([5. Build](#5-build)); it counts as assembly in every figure here.
The RSP microcode is copied as binary data ([docs/ROM_MAP.md](docs/ROM_MAP.md#code-outside-the-c)).

A build whose code or data changes size boots and plays. Every reference in the C, in the overlays and in the typed
data follows a layout change, the linker places each file's sections, and it refuses a build that outgrows the RAM a
file is loaded into. This has been tested as far as it was run (test builds in an emulator and on Project64, listed on
each family's page); paths not run are not validated, and no changed build has been tried on real hardware or a flash
cartridge.

A byte match proves that the original compiler turns this C into the original machine code. It does not prove that
this is the text the original authors wrote: names, formatting and the choice between equivalent forms are
reconstructions. [docs/METHODOLOGY.md](docs/METHODOLOGY.md) describes the matching standard, the documented exceptions
and the limits. [CHANGELOG.md](CHANGELOG.md) lists what changed since the first publication; the built ROM has not
changed.

## Quick start

On x86-64 Linux or WSL 2 (under WSL, in the Linux file system, not under `/mnt/c`), with the packages in
[step 1](#1-install-the-build-dependencies) installed:

```
git clone --recursive https://github.com/CanadaX21/Eltale.git
cd Eltale
cp /path/to/your/rom.z64 baserom.jp.z64    # the original Japanese ROM (SHA-1 in step 3)
tools/setup.sh
./configure
ninja                                       # prints: build/eltail.jp.z64: OK
python3 tools/verify.py
```

[Building](#building) explains each step.

## Building

The build runs on x86-64 Linux, natively or in WSL 2 on Windows 10 or 11 (the compiler is an x86-64 Linux program).
It has been tested on Debian 13 and Ubuntu 24.04, each from a clean installation with only the packages below.

### 1. Install the build dependencies

On Debian or Ubuntu:

```
sudo apt-get update
sudo apt-get install git curl ca-certificates python3 python3-venv python3-dev build-essential ninja-build binutils-mips-linux-gnu
```

`build-essential` and `python3-dev` are there because pip builds one pinned package (rabbitizer) from source on
Python 3.12 and later; `build-essential` also gives the C preprocessor (`cpp`) that the build uses to list each C
file's headers, so that `ninja` recompiles a file after a header it includes changes, and the C compiler (`cc`)
that `./configure` builds the sound samples' codec with (`tools/vadpcm/`).

### 2. Clone the repository

```
git clone --recursive https://github.com/CanadaX21/Eltale.git
cd Eltale
```

Under WSL, clone into the Linux file system (your home directory, for example), not under `/mnt/c`.

### 3. Prepare your ROM

Copy your ROM of the game into the repository's root as `baserom.jp.z64`. It must be the original Japanese release,
in big-endian (`.z64`) byte order, with this SHA-1:

```
4161b5c100ec82b0241b20ca8f81366e23564ccb  baserom.jp.z64
```

`sha1sum baserom.jp.z64` shows yours. This is the No-Intro verified dump of Eltale Monsters (Japan) (CRC32 `24D937BF`,
MD5 `9b456acb96291fc8b55232a08ae03346`). A dump in another byte order (`.v64`, `.n64`) has a different SHA-1: convert it
to `.z64` first.

### 4. Set up the tools

```
tools/setup.sh
```

This fetches the submodules if the clone was made without them, makes a Python environment in `.venv` with the pinned
packages in `requirements.txt` (pip checks each one's hash; to build three of them from source it fetches setuptools,
which is not pinned), downloads **IDO 5.3**, the original C compiler (Silicon Graphics), as the static recompilation
for Linux published by the decompals project ([ido-static-recomp](https://github.com/decompals/ido-static-recomp),
release `per-function`), into `tools/ido_5.3/usr/lib`, and checks the SDK headers in `include/2.0I`.

The C includes the **Nintendo 64 SDK headers** (libultra 2.0I). The 19 files the build reads, `ultra64.h` and 18 in
`PR/`, are in `include/2.0I` exactly as they come in the SDK, with their copyright notices, so that a clone builds as it
is. If they are missing or changed in your copy, `git checkout -- include/2.0I` restores them, or
`tools/setup.sh --sdk-headers /path/to/2.0I` copies the same 19 files from the 2.0I include folder of an SDK copy you
have (the folder that holds `ultra64.h` and `PR/`). The setup accepts them only when each matches its checksum in
`tools/checksums/sdk-2.0I.sha256`.

The compiler and the headers are checked file by file against `tools/checksums/` before the build can use them: the
lists name the exact files the byte-identical build was made with, and a copy whose files differ is refused.

### 5. Build

```
./configure
ninja
```

`./configure` checks your ROM's SHA-1, splits the ROM with splat (the disassembled SDK code and the game's data go to
`asm/` and `assets/`, the typed data as C and text), puts back any change you have kept, checks that no asset file
names another segment's record, and writes `build.ninja`. It runs its tools, and has the build run most of its own,
with the `.venv` Python that `tools/setup.sh` made (set `PYTHON` to use another); asm-processor and the copy of a
matching build's outputs, which need only the standard library, run with `python3`. `ninja` compiles the C with IDO
5.3, encodes the text, assembles,
links and compares the result with the original. A matching build prints

```
build/eltail.jp.z64: OK
```

and keeps a copy of its outputs in `expected/`. If a later build does not match, `sha1sum` reports `FAILED`, and
`python3 first_diff.py` names the first symbols that differ from that last matching build.

After changing symbols or the splat configuration, run `ninja -t clean`, delete `assets/` and everything in `asm/`
except the hand-kept `asm/entry.s` (`git clean -fdX asm assets` removes exactly the files git ignores there; keep your
asset changes first, [docs/ASSETS.md](docs/ASSETS.md)), then `./configure && ninja`.

**The non-matching configuration.** `./configure --non-matching` and then `ninja` build the game with the equivalent
C of the seven functions the original build keeps as assembly in their place: the intro's and the epilogue's scene
players, the epilogue's frame and scrolling backdrop, the intro's two Controller Pak questions and the Controller Pak
manager's entry. Its ROM is not the original's: the build writes the header's boot checksum instead of checking the
SHA-1. Plain `./configure` goes back to the original build. [docs/PORTING.md](docs/PORTING.md#the-non-matching-configuration)
gives each function's difference from the original's code and how the equivalence was checked.

## Verify it yourself

```
python3 tools/verify.py
```

checks, from your build alone: that the ROM is byte-identical to yours; that no C file of the main image and no project
header contains code in assembly (no `GLOBAL_ASM` pragma, no `INCLUDE_ASM`, no `asm` statement; a `GLOBAL_ASM` block
may only include data from your ROM, with `.incbin`); that the splat configuration keeps
assembly in the main image only for the boot entry and the SDK library code; that the linker filled the C units'
address range only from objects compiled from `src/`; that those objects define the 530 functions; and how many of
the functions loaded at run time are compiled from C. It prints the figures in the Status table.

To see that the ROM really is built from this C, change one constant in a function, for example a `* 40` to `* 41`
in `DrawSpellBanner` (`src/game/hud.c`), and run `ninja`: the checksum fails. Then `git checkout src/game/hud.c` and
`ninja` again: OK.

The declaration tools check the source itself: `python3 tools/check_decls.py` (every variable declared once, in a
header) and `python3 tools/bss_order.py check` (IDO 5.3's `.bss` order, [docs/DECLARATIONS.md](docs/DECLARATIONS.md)).

A byte match shows that the code is the original's. It does not show that the documentation describes its behaviour
correctly. For that, an optional kit runs your original ROM in the ares emulator and checks statements the pages make
about what the game does: [docs/OBSERVING.md](docs/OBSERVING.md). Nothing in the build needs it.

## Where to start

[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) is a map of the source: how the game runs, what each file holds, where
each system lives, and the words the source uses. [docs/GAME_FLOW.md](docs/GAME_FLOW.md) follows the game from mode to
mode. [docs/WORLD.md](docs/WORLD.md) says what is in the game: its places and how they join, its people and items, and what
opens the way from the first room to the last. [docs/MONSTERS.md](docs/MONSTERS.md) and [docs/SPELLS.md](docs/SPELLS.md) have its
monsters, bosses and spells, and what each of them does. The system pages go deeper: [battles](docs/BATTLE.md), [maps](docs/MAPS.md), [NPCs](docs/NPCS.md),
[Brian](docs/PLAYER.md), [saving](docs/SAVE.md), [text](docs/TEXT.md), [the interface](docs/INTERFACE.md),
[sound and music](docs/AUDIO.md), [the camera and the frame](docs/VIEW.md), [movement and the world
collision](docs/MOVEMENT.md), [the splash, the title, the ending, the epilogue and the staff
credits](docs/PRESENTATION.md). For a port, [docs/PORTING.md](docs/PORTING.md) brings their notes together with what
a host compiler and a recompiler make of this source.

## Changing the game

[docs/ASSETS.md](docs/ASSETS.md) shows how to change the typed data (a record, a texture, a display list, a line of
dialogue) and keep the change across `./configure`, how to build the changed ROM, and how to fix its header's boot
checksum with `tools/n64crc.py`. A change to the C is built the same way. Much of the game agrees only because its data was made to agree, so the same page
[leads to tables](docs/ASSETS.md#what-else-a-change-affects) of what else a change affects, for every kind of record. A changed ROM fails the original's checksum
comparison by design: that comparison is for the original build. [docs/ADDING_CONTENT.md](docs/ADDING_CONTENT.md)
follows one addition across the systems, built and played: an NPC in an existing room who says new lines and gives
a new item with its own record, name, description and icon; it states what links each system to the next, the
limit each sets, and a recipe that rebuilds the changed ROM from a clean clone. A change to a door, a boss or a key
item's giver can cut the story off; `python3 tools/world.py json` says what a changed build still connects
([docs/WORLD.md](docs/WORLD.md#the-data-for-tools)). After a change to a monster's, a spell's or a pack's data,
`python3 tools/combat.py json` says from where each move can still reach
([docs/MONSTERS.md](docs/MONSTERS.md#to-change-a-monster)).
`tools/eltale_save.py` reads and edits saves in a
Controller Pak image ([docs/SAVE.md](docs/SAVE.md)). `tools/cmf.py` turns a song into a standard MIDI file and back
([docs/AUDIO.md](docs/AUDIO.md)), and a music or sound sample is a WAV file you can replace or add, with its codebook designed by `tools/vadpcm.py` (the same page). [docs/MOVEMENT.md](docs/MOVEMENT.md) says where Brian's speeds are set and how to change a collision face's
flags or a wall. [docs/PRESENTATION.md](docs/PRESENTATION.md) says how far the ending's, the epilogue's, the staff
credits' and the title's data may change (a text's and a name's limits, the scene counts, what may grow).
[docs/EFFECTS.md](docs/EFFECTS.md) says what an edit of the effects' art and data can change.
[docs/MEMORY.md](docs/MEMORY.md) gives the RAM layout: which region holds what and when, the unused RAM, and what
can grow; `tools/memory_layout.tsv` is its one definition, and the build checks the link against it.
[docs/CATALOGUE.md](docs/CATALOGUE.md) describes the asset catalogue that `ninja -f catalogue.ninja build/eltail.jp.catalogue.json` writes: every
image and palette the build holds, each with a stable identity, its place in the original ROM and in this build,
what loads it and how each list's draws use its alpha, and the hashes of the bytes a drawn window reads that no
image holds; and the records a tool needs to read the game's data in a changed build: the record types'
layouts from the headers, the RAM regions, every segment's place, and the root tables with what each address in
them names. The Eltale Texture Tool reads both.

## Exploring the code

| To find | Start at |
|---|---|
| Where the game starts | the boot entry at ROM 0x1000 (assembly), `boot` and `idle` in `src/game/boot.c`, then `mainproc` in `src/game/main.c`: the start-up, then a loop that runs one game mode at a time (`gGameMode`): `FieldLoop` for play, `TitleLoop`, `IntroLoop`, `MenuLoop`, `EndingLoop` (the ending's scenes), `EpilogueLoop`, `StaffCreditsLoop` ([docs/GAME_FLOW.md](docs/GAME_FLOW.md)) |
| The game's types, structures and constants | `include/quest_types.h`, and each module's header in `include/game/` |
| A function's or a variable's declaration | its module's header: `include/game/player.h` declares those of `src/game/player.c` ([docs/DECLARATIONS.md](docs/DECLARATIONS.md) says where every kind is declared and lists the few exceptions) |
| A function or a variable by name or address | `symbol_addrs.txt` (names and addresses for splat and the linker); `undefined_syms.jp.txt` (link names the C uses that the split does not define, and the linker's checks) |
| A file by what it holds | [Source file names](#source-file-names), below, and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| What is where in the ROM, and which function loads it | [docs/ROM_MAP.md](docs/ROM_MAP.md), with `eltail.jp.yaml` for every segment |
| The maps, the NPCs, the monsters and bosses, the spells, Brian's model, the dialogue | the files `./configure` writes in `assets/`, declared in `include/maps.h`, `npcs.h`, `monster_sets.h`, `boss_files.h`, `spell_bank.h`, `brian.h`, `dialogue.h` ([docs/ASSETS.md](docs/ASSETS.md)) |
| Which places, people, items, chests and spirits the game has, where each is, and what opens the way | [docs/WORLD.md](docs/WORLD.md), [docs/WORLD_INDEX.md](docs/WORLD_INDEX.md); `tools/world.py` gives the same as JSON |
| Which monsters, bosses and spells the game has, what each does, and from where it can reach | [docs/MONSTERS.md](docs/MONSTERS.md), [docs/SPELLS.md](docs/SPELLS.md); `tools/combat.py` gives the same as JSON |
| How a spell flies, how an enemy moves and attacks, how an animation is played: the algorithms | [docs/SPELLS.md](docs/SPELLS.md#how-a-spell-travels), [docs/BATTLE.md](docs/BATTLE.md#what-the-enemies-do), [docs/PLAYER.md](docs/PLAYER.md#how-the-game-loads-selects-and-plays-an-animation) |
| What a Japanese name in the source refers to | [docs/WORLD.md](docs/WORLD.md), `tools/world_names.tsv` |
| The game's text and its two fonts | [docs/TEXT.md](docs/TEXT.md), `text/`, `tools/text_codec.py` |
| The menus, the HUD, the message windows and the items | [docs/INTERFACE.md](docs/INTERFACE.md), `include/interface_data.h` |
| The sounds, the songs and the samples | [docs/AUDIO.md](docs/AUDIO.md), `include/game/sound_ids.h`; the samples' WAV files `./configure` writes in `assets/audio/samples/` |
| The camera, the lights and how a frame is drawn | [docs/VIEW.md](docs/VIEW.md), `tools/gfx_census.py` |
| How Brian and the actors move, and what the maps' collision data means | [docs/MOVEMENT.md](docs/MOVEMENT.md), `include/game/collision.h` |
| The splash and intro, the title, the ending's scenes, the epilogue and the staff credits | [docs/PRESENTATION.md](docs/PRESENTATION.md), `include/scene2d.h` (the 2D scene format the intro and the epilogue share) |
| Every image and palette, with a stable identity and what loads it; the records' layouts, regions, blocks and root tables | [docs/CATALOGUE.md](docs/CATALOGUE.md); `ninja -f catalogue.ninja build/eltail.jp.catalogue.json` writes it |
| The effects: the particles, the flames, the dust and their art | [docs/EFFECTS.md](docs/EFFECTS.md) |
| What is in RAM, where and when, and what can grow | [docs/MEMORY.md](docs/MEMORY.md), `tools/memory_layout.tsv` |
| What else a change to a monster, a spell, a room, a person, an item, a scene or the save affects | [docs/ASSETS.md](docs/ASSETS.md#what-else-a-change-affects), which leads to each page's table |
| What links the systems when something new is added (an NPC, a line, an item), and the limit each sets | [docs/ADDING_CONTENT.md](docs/ADDING_CONTENT.md) |
| What the original does when it runs, measured in an emulator, and how to check a statement or answer a new question | [docs/OBSERVING.md](docs/OBSERVING.md), `tools/observe/` (optional) |
| What the game needs from the N64's system software (for a port) | [docs/PLATFORM.md](docs/PLATFORM.md) |
| What a port must supply, what a host compiler reports, and the game's defects a port must keep harmless | [docs/PORTING.md](docs/PORTING.md), `tools/n64recomp.toml` (N64Recomp's configuration for this build) |
| Why some code is written the way it is | the comments at the code, and the documented exceptions in [docs/METHODOLOGY.md](docs/METHODOLOGY.md) |

## Repository layout

| Path | Contents |
|---|---|
| `src/game/`, `src/sched/`, `src/libultra/` | the main image's 40 C translation units: the game's code, the SDK sample scheduler, and the libultra files built as C; and two data files of the cutscene bank, the boss tables (file names below) |
| `src/title_overlay/`, `src/intro_overlay/`, `src/epilogue_overlay/`, `src/pak_menu_module/` | the title screen overlay, the splash and intro overlay, the epilogue overlay and the Controller Pak manager as C units: a function still in assembly is included from your ROM with a `GLOBAL_ASM` line |
| `src/scene2d/` | the 2D scene engine (`scene2d.inc.c`): one source that the intro's and the epilogue's units each compile as their own copy |
| `src/brian_model/` | Brian's model's tables |
| `include/` | the project's headers: the shared types (`quest_types.h`, `structs.h`, `scene2d.h`), each module's header (`include/game/`, `include/sched/`), the typed data's declarations, macros (`common.h`); in `include/2.0I`, the 19 SDK headers the build reads, unmodified |
| `asm/entry.s` | the boot entry, kept by hand (the one assembly source file in the repository) |
| `text/` | the game's two text encodings: `encoding.json` (the dialogue font) and `hud_font.json` (the HUD font) |
| `eltail.jp.yaml` | the splat configuration: how the ROM is split into code, data and assets |
| `symbol_addrs.txt`, `undefined_syms.jp.txt` | symbol names and addresses for splat and the linker |
| `configure`, `configure.py` | check the ROM, run splat and the kept-change steps, write `build.ninja` |
| `tools/setup.sh`, `tools/checksums/` | fetch the toolchain parts that are not in this repository, and verify them and the SDK headers |
| `tools/verify.py` | the independent check above |
| `tools/splat_ext/` | this repository's splat segment types, which write the typed data from your ROM as C and text |
| `tools/c_layout.py`, `tools/asset_patches.py`, `tools/check_asset_names.py`, `tools/check_pak_menu_data.py` | the C types' layouts the segment types use; kept asset changes; the name checks `./configure` runs |
| `tools/text_codec.py`, `tools/text_build.py`, `tools/test_hud_text.py` | the two text encodings; the build's text encoder; the HUD font's test over every HUD string |
| `tools/cmf.py`, `tools/test_cmf.py` | the songs to and from standard MIDI files, and its test |
| `tools/vadpcm.py`, `tools/vadpcm/` | the samples' build step: each sample encoded with its wavetable's codebook, and a codebook and loop state for a new one; the VADPCM codec, ZeldaRET's CC0 code with the project's own glue (`tools/vadpcm/PROVENANCE.md`), which `./configure` builds |
| `tools/gfx_census.py` | what the game's display lists use: from the typed data, from the C, or from captured frames |
| `tools/shared_assets.py` | the shared world blocks' records and what uses each (the maps, the C, the skies) |
| `tools/asset_catalogue.py`, `tools/asset_ids.tsv`, `tools/asset_constraints.tsv`, `tools/asset_undrawn.tsv`, `tools/test_asset_catalogue.py` | the asset catalogue: its generator and checks, the identities (append-only), the accepted constraints and the assets nothing is known to draw that it reads, and its fault test |
| `tools/record_catalogue.py`, `tools/record_ids.tsv`, `tools/test_record_catalogue.py` | the catalogue's records: their generator and the layouts' compiler check, the records' identities (append-only), and their fault test |
| `tools/memory_layout.py`, `tools/memory_layout.tsv` | the RAM layout: its one definition, the managed regions' link addresses, and the check of the link against it |
| `tools/png_arrays.py`, `tools/test_png_arrays.py` | the PNG-backed arrays: images and palettes in a C unit's data whose bytes come from PNGs when you build, and their test |
| `tools/bss_order.py`, `tools/check_decls.py`, `tools/make_bss_order_h.py`, `tools/check_storage.py`, `tools/check_main_data.py` | IDO 5.3's `.bss` order, the declaration rules, the padding header's generator, the storage check the build runs, the check that the main image's game data stays C |
| `tools/save_format.py`, `tools/save_format.json`, `tools/eltale_save.py`, `tools/test_eltale_save.py` | the save format (checked by the build), the save tool and its tests |
| `tools/check_signs.py` | the signs checked against their strings and the room table, after the link and before the ROM is written |
| `tools/n64crc.py` | a changed ROM's boot checksum |
| `tools/world.py`, `tools/world_names.tsv` | the game's world read from a build: the tables of [docs/WORLD.md](docs/WORLD.md) and [docs/WORLD_INDEX.md](docs/WORLD_INDEX.md) and their check, the whole as JSON, the comparison with your own US Quest 64 ROM; and the names the build does not hold as text, each with its source |
| `tools/combat.py` | the monsters, the bosses and the spells read from a build: the tables of [docs/MONSTERS.md](docs/MONSTERS.md) and [docs/SPELLS.md](docs/SPELLS.md) and their check, every flight and walk worked out by the original's rules, the whole as JSON |
| `tools/observe/` | the observation kit: runs your original ROM in ares and checks what the pages say it does (optional; [docs/OBSERVING.md](docs/OBSERVING.md)) |
| `tools/n64recomp.toml` | [N64Recomp](https://github.com/N64Recomp/N64Recomp)'s configuration for this build's ELF ([docs/PORTING.md](docs/PORTING.md)) |
| `first_diff.py`, `tools/make_expected.py`, `tools/objdiff_gen.py`, `tools/trim_padding.py`, `tools/c_deps.py`, `tools/image_converter.py` | the build's helpers: the first difference from the last matching build, [objdiff](https://github.com/encounter/objdiff) support, the header dependencies, images |
| `tools/splat`, `tools/asm-processor` | submodules: [splat](https://github.com/ethteck/splat) and [asm-processor](https://github.com/simonlindholm/asm-processor) at pinned commits |
| `docs/` | the documentation ([below](#documentation)) |

### Source file names

The original file names of the game's code are not known: the ROM keeps none. The names in `src/game/` describe
what each file holds and are this project's own. The scheduler and libultra files carry their known SDK names. Other
Quest 64 and Eltale decomps name files by their ROM offset (splat's default); this table maps the two. The boot
code's offset name is 1000, although its code starts at 0x1050, after the boot entry.

| File | ROM offset | | File | ROM offset |
|---|---|---|---|---|
| `game/boot.c` | 0x1000 | | `game/screen_fade.c` | 0x272D0 |
| `game/main.c` | 0x1870 | | `game/spline.c` | 0x27600 |
| `game/ending_text.c` | 0x3B40 | | `game/math.c` | 0x27A90 |
| `game/player.c` | 0x3F50 | | `game/dma.c` | 0x28D20 |
| `game/enemy.c` | 0x9D50 | | `game/audio.c` | 0x29150 |
| `game/boss.c` | 0xDAE0 | | `game/sound.c` | 0x2B0F0 |
| `game/map.c` | 0xE2A0 | | `game/start_menu.c` | 0x2B530 |
| `game/collision.c` | 0x113F0 | | `game/save_menu.c` | 0x30600 |
| `game/lighting.c` | 0x12660 | | `game/message.c` | 0x337B0 |
| `game/shadow.c` | 0x13DE0 | | `game/text.c` | 0x35EC0 |
| `game/map_objects.c` | 0x140D0 | | `game/controller.c` | 0x363B0 |
| `game/spirits.c` | 0x147A0 | | `game/overlay.c` | 0x36DB0 |
| `game/signs.c` | 0x14D30 | | `game/staff_credits.c` | 0x36E60 |
| `game/camera.c` | 0x15150 | | `sched/nnsched.c` | 0x1130 |
| `game/spells.c` | 0x17360 | | `libultra/initialize.c` | 0x376C0 |
| `game/effects.c` | 0x1B200 | | `libultra/createthread.c` | 0x37980 |
| `game/dust.c` | 0x1E570 | | `libultra/startthread.c` | 0x37AD0 |
| `game/encounter.c` | 0x1FA00 | | `libultra/pimgr.c` | 0x37C20 |
| `game/model.c` | 0x20DA0 | | `libultra/createmesgqueue.c` | 0x37E10 |
| `game/hud.c` | 0x216E0 | | `libultra/visetevent.c` | 0x37E40 |
| `game/boss_tables.c` | 0xD850A0 (data) | | `title_overlay/title_screen.c` | 0xDAB5F0 |
| `game/boss_anims.c` | 0xD856F0 (data) | | `title_overlay/title_menu.c` | 0xDAC190 |
| `intro_overlay/intro.c` | 0xDC62B0 | | `title_overlay/title_fade.c` | 0xDAE420 |
| `intro_overlay/intro_screens.c` | 0xDC9350 | | `pak_menu_module/pak_menu.c` | 0xDA4570 |
| `brian_model/brian_model.c` | 0x869620 (data) | | `epilogue_overlay/epilogue.c` | 0xE22690 |
| `intro_overlay/intro_data.c` | 0xDCC450 (data) | | | |

Some files hold more than their name says, because one unit holds whatever its original file held: `game/enemy.c` also
holds the NPCs' code, `game/hud.c` the inventory, `game/encounter.c` the battle's turns.
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) gives each file's contents and each system's files.

## Documentation

| File | What it covers |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | a map of the source: how the game runs, what each file holds, where each system lives, the words the source uses |
| [docs/GAME_FLOW.md](docs/GAME_FLOW.md) | the game's modes and changes of place, from the start to the staff credits |
| [docs/WORLD.md](docs/WORLD.md) | the game's world: its places and how they join, what opens the way and the order of the story, the people, the items and every source of each, what differs from Quest 64, the names and where each comes from |
| [docs/WORLD_INDEX.md](docs/WORLD_INDEX.md) | every room of the 36 maps with what is in it, and every character |
| [docs/MONSTERS.md](docs/MONSTERS.md) | the 67 monsters and the 8 bosses: strength, rewards, where each is met, its moves, how it picks one and from where it can reach Brian |
| [docs/SPELLS.md](docs/SPELLS.md) | the 77 spells: how a spell travels and touches, what each takes and does, how far it reaches, who or what casts it |
| [docs/BATTLE.md](docs/BATTLE.md) | the battle system as the source states it, each rule with its evidence, and the enemies' turn as an algorithm |
| [docs/MAPS.md](docs/MAPS.md) | the 36 maps as the game reads them and as the source builds them |
| [docs/NPCS.md](docs/NPCS.md) | the NPC files, what places an NPC and what it does when talked to, and how the parts of any figure are put together |
| [docs/PLAYER.md](docs/PLAYER.md) | Brian's model and animations |
| [docs/SAVE.md](docs/SAVE.md) | saves and the Controller Pak |
| [docs/INTERFACE.md](docs/INTERFACE.md) | the Start menu, the save pages, the message windows, the HUD, the items and how the 2D layer draws |
| [docs/AUDIO.md](docs/AUDIO.md) | the sound driver, the sounds and songs, the sound scripts and banks, the samples, and how to change a song, a sound or a sample |
| [docs/VIEW.md](docs/VIEW.md) | how a frame is built and what each draw takes from the ones before it, the camera, the projection, the lights, the fog, the sky and the time of day, the graphics census, notes for a port |
| [docs/MOVEMENT.md](docs/MOVEMENT.md) | the collision service and its callers, the maps' collision data, Brian's step frame by frame, the doors, how to change them, notes for a port |
| [docs/PRESENTATION.md](docs/PRESENTATION.md) | the splash and intro, the title, the ending's scenes, the epilogue and the staff credits: their data, the 2D scene engine, how far they may change, notes for a port |
| [docs/TEXT.md](docs/TEXT.md) | the game's two text encodings, how their glyph tables were established, and the monsters', bosses' and spells' names as the game spells them |
| [docs/ASSETS.md](docs/ASSETS.md) | the typed data: what `./configure` writes, how to change it and keep the change, what else a change affects, the boot checksum, the limits |
| [docs/CATALOGUE.md](docs/CATALOGUE.md) | the asset catalogue: every image and palette the build holds, with stable identities, their uses, the checks, what a changed build reports, and the records a tool reads a build's game data with |
| [docs/EFFECTS.md](docs/EFFECTS.md) | the effects: the shadows, how an effect gets its colour, the particle pool, the effects with slots of their own, the map's effect props, their art, and what an edit can change |
| [docs/MEMORY.md](docs/MEMORY.md) | the RAM layout: every region's bounds, owner, lifetime and loader, the shared and overlapping regions, the unused RAM, and what can grow |
| [docs/DECLARATIONS.md](docs/DECLARATIONS.md) | where every declaration lives, and how IDO 5.3's `.bss` order is kept |
| [docs/METHODOLOGY.md](docs/METHODOLOGY.md) | what counts as a match, the documented exceptions, what the figures cover, and what a byte match does not prove |
| [docs/OBSERVING.md](docs/OBSERVING.md) | the observation kit: what it needs, how to run it, what each of its 29 probes shows and does not show |
| [docs/ROM_MAP.md](docs/ROM_MAP.md) | the ROM block by block: what each block holds, the function that loads it and the RAM it goes to, the pointer tables, the open questions |
| [docs/PLATFORM.md](docs/PLATFORM.md) | where the game's code meets the N64's system software: the services it uses, what it assumes about the hardware, notes for a port |
| [docs/PORTING.md](docs/PORTING.md) | for a port: the two routes and what each must supply, what a host compiler reports, the code and data not in C, the game's defects, the platform's assumptions, the matching build's forms and the host-only hazards kept apart, the other decompilation of this game |
| [CHANGELOG.md](CHANGELOG.md) | what changed since the first publication |
| [CREDITS.md](CREDITS.md) | the work this builds on, and where names and matches came from |

## Credits

[CREDITS.md](CREDITS.md): the decompilations this builds on, the names and matches that came from other people's work,
and the tools. Thanks also to the wider Quest 64 and Eltale community, whose years of shared research this builds on.

## Legal

This project is not affiliated with or endorsed by the rights holders of Eltale Monsters or by Nintendo. It contains
no ROM image and none of the game's asset files (the top of this page lists the game data the source holds); building
it requires your own legally obtained copy of the game. IDO (Silicon Graphics) is proprietary and is not part of this repository:
`tools/setup.sh` downloads it. The 19 Nintendo 64 SDK header files in `include/2.0I` are third-party material
(Nintendo's SDK, with Silicon Graphics' copyright notices, kept in each file). They are included unmodified for build
compatibility: the C includes them, and a clone builds without a separate copy of the SDK. They remain under their
owners' terms: this repository does not relicense them and grants no right to them. If they are missing or changed in
your copy, `tools/setup.sh --sdk-headers DIR` copies the same files from an SDK copy you have
([step 4](#4-set-up-the-tools)).

The dialogue font's glyph table (`text/encoding.json`) records which character each cell of the game's font draws.
Its characters were identified with leads from two earlier tools, Iconoclast's eltale-font-tool (GPL-3.0-or-later)
and QuestEdit, and each was checked against the cell's bitmap in the original ROM; no code of either tool is used.
[docs/TEXT.md](docs/TEXT.md) describes the method and each cell's source. The HUD font's table was read from the ROM
alone.

No licence is granted for this repository: nothing in it is offered under open-source terms. The reconstructed code
derives from the game and from the community work credited in [CREDITS.md](CREDITS.md), whose rights are unaffected.
