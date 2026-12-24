# Repository layout and tools

[Documentation](README.md) · Project overview

This page lists the folders and files of the repository and the purpose of each tool. [ARCHITECTURE.md](ARCHITECTURE.md)
describes the individual source files.

## Folders and files

| Path | Contents |
|---|---|
| `src/` | the source, with one folder for each system's code, headers, types, constants and data declarations. [`src/README.md`](../src/README.md) describes the folders and lists starting points for common changes |
| `src/actors/`, `audio/`, `battle/`, `cutscenes/`, `graphics/`, `interface/`, `system/`, `world/` | the game: 38 C files of the main program, five of which hold tables alone (`*_tables.c`, `boss_anims.c`), and the files of the next two rows |
| `src/interface/title/`, `src/interface/pak_menu/`, `src/cutscenes/intro/`, `src/cutscenes/epilogue/` | the overlays, which the game loads only when needed: the title screen, the Controller Pak manager, the splash and intro, and the epilogue. Functions that are still assembly are taken from your ROM by a `GLOBAL_ASM` line. `src/cutscenes/scene2d.inc.c`, the 2D scene engine, is included by both the intro and the epilogue, and each compiles its own copy |
| `src/actors/player_model.c` | the tables of Brian's model, the first 0x3B0 bytes of his model's block: hand-written source, because the extraction cannot derive them from the ROM's bytes alone. Each of the 30 animations is a separate file, and all of them are loaded into the same buffer. Different animations can therefore have the same address (13 entries of the table share one), and the address does not show which file is meant. The C names each file's part table instead, and the linker fills in the address ([PLAYER.md](PLAYER.md)). The rest of the model is extracted into `assets/actors/brian/model/` |
| `src/sched/`, `src/libultra/` | Nintendo's part of the main program in C: the SDK's sample scheduler, six files of its library |
| `src/mods/` | the location for files that you add. The folder does not exist until you create it ([NEW_FILES.md](NEW_FILES.md)) |
| `include/` | what belongs to no one system: `common.h`, which every C file includes, the vectors and matrices (`game_types.h`), the ROM's blocks as the linker places them (`segment_symbols.h`). [`include/README.md`](../include/README.md) lists them. In `include/2.0I/`, the 19 headers of the Nintendo 64 SDK that the build reads, unmodified |
| `asm/entry.s` | the boot entry, the one assembly source file |
| `text/` | the game's two text encodings: `encoding.json` (the dialogue font) and `hud_font.json` (the HUD font) |
| `docs/` | these pages |
| `tools/` | the tools, below |
| `eltail.jp.yaml` | how the ROM is split into code, data and assets, for splat |
| `symbol_addrs.txt`, `undefined_syms.jp.txt` | names and addresses, for splat and the linker |
| `configure`, `configure.py` | check the ROM, split it, put your kept changes back, write `build.ninja` |
| `assets/`, `asm/`, `build/`, `expected/` | written by `./configure` and `ninja` from your ROM, and not part of the repository: the game's data as source, the disassembled SDK code, the build, and the outputs of the last matching one |
| `asset_patches/` | your changes to the extracted data, once you keep one ([ASSETS.md](ASSETS.md#changing-a-file-and-keeping-the-change)) |

## The tools

Run the tools from the root of the repository. Most have a detailed description at the top of the file, and the linked
pages explain their subject. Nearly all require only Python's standard library. Commands that start with
`.venv/bin/python3` use the packages installed by `tools/setup.sh`.

### To set up, build and check a build

| Tool | What it does |
|---|---|
| `tools/setup.sh`, `tools/checksums/` | fetches the parts of the toolchain that are not in the repository, and checks them and the SDK headers against the lists of checksums ([BUILDING.md](BUILDING.md)) |
| `configure`, `configure.py` | checks your ROM, splits it, puts your kept changes back, writes `build.ninja` |
| `python3 tools/verify.py` | checks a finished build on its own terms, and prints the figures of the README |
| `python3 first_diff.py` | names the first places where a build differs from the original, by their functions and data |
| `python3 tools/n64crc.py build/eltail.jp.z64` | updates the boot checksum in the header of a modified ROM. The console does not start a ROM with an incorrect checksum. `--check` only compares |

### To change the game

| Tool | What it does |
|---|---|
| `python3 tools/asset_patches.py save FILE` | keeps your change to a file that `./configure` writes, and puts it back after every extraction; also `list`, `check`, `restore`, and `migrate` after an update ([ASSETS.md](ASSETS.md#changing-a-file-and-keeping-the-change)) |
| `python3 tools/cmf.py decode`, `encode` | turns a song of the game into a standard MIDI file, and back ([AUDIO.md](AUDIO.md)) |
| `python3 tools/vadpcm.py book FILE.wav` | designs the codebook for a sound sample of your own; the build encodes the samples with it ([AUDIO.md](AUDIO.md)) |
| `python3 tools/eltale_save.py` | shows and edits the saves in a Controller Pak image ([SAVE.md](SAVE.md)) |
| `python3 tools/bss_order.py fix` | puts the order of a file's variables right after you have changed a header or added a variable ([DECLARATIONS.md](DECLARATIONS.md)) |

### To look things up, for a person or a program

| Tool | What it gives |
|---|---|
| `.venv/bin/python3 tools/asset_index.py find`, `uses`, `show` | the index of the game's content: a monster, a person, a map, a spell, an item or a sound by name, with its files, its records and where it is met; whose a file is, and who uses it ([CATALOGUE.md](CATALOGUE.md#the-index)). `entity_ids.tsv` holds the identities |
| `python3 tools/world.py json` | the world of this build: places, doors, people, items, chests, spirits, signs, and what a changed build still connects. `plan 30.5` draws one room from above; `docs` writes the tables of [WORLD.md](WORLD.md) and [WORLD_INDEX.md](WORLD_INDEX.md), `check` checks them, `quest64` compares with your own US Quest 64 ROM |
| `tools/world_names.tsv` | the English name of everything the game names in Japanese, with the source of each |
| `python3 tools/combat.py json` | the monsters, bosses and spells of this build, and from where each move can reach; `docs` and `check` likewise, for [MONSTERS.md](MONSTERS.md) and [SPELLS.md](SPELLS.md); `flight` works one spell's way out |
| `ninja -f catalogue.ninja build/eltail.jp.catalogue.json` | the asset catalogue: every picture and palette with an identity that does not change, what loads it, where it lies in this build; the layouts of the records and the tables they hang from ([CATALOGUE.md](CATALOGUE.md)). `tools/asset_catalogue.py` and `tools/record_catalogue.py` write it; `asset_ids.tsv` and `record_ids.tsv` hold the identities, of every extracted file too (`tools/asset_files.py`), `asset_constraints.tsv` and `asset_undrawn.tsv` what is accepted with its reason |
| `tools/record_columns.tsv` | what every whole number in the extracted records is: a quantity, a row of another table, a name, a set of bits, or a field that nothing reads ([ASSETS.md](ASSETS.md#how-the-records-are-written)) |
| `tools/memory_layout.tsv` | the one definition of what lies where in RAM ([MEMORY.md](MEMORY.md)); `tools/memory_layout.py` makes the link's addresses from it and checks the link against it |
| `tools/save_format.json` | the save's layout for programs; `tools/save_format.py` writes it from the source and the build checks it ([SAVE.md](SAVE.md)) |
| `tools/gfx_census.py` | what the game's display lists use, counted from the data, from the C or from captured frames ([VIEW.md](VIEW.md#the-graphics-census); `.venv` for `static`) |
| `tools/shared_assets.py` | which maps use each record of the blocks that maps share ([MAPS.md](MAPS.md)) |
| `tools/text_codec.py` | the game's two text encodings ([TEXT.md](TEXT.md)) |

### To check the source

`./configure` and `ninja` run some of these automatically. Run the others after an edit.

| Tool | What it catches |
|---|---|
| `tools/check_decls.py` | a variable declared twice, outside a header, or with another type or length than its definition ([DECLARATIONS.md](DECLARATIONS.md)) |
| `tools/bss_order.py check`, `built` | a file whose variables have left the original's order |
| `tools/check_storage.py` | a C declaration that does not fit the storage an assembly row reserves (the build runs it) |
| `tools/check_asset_names.py`, `tools/check_pak_menu_data.py` | a data file that names a record of another segment (`./configure` runs them) |
| `tools/check_signs.py` | a sign whose text or place the game would read wrongly (the build runs it) |
| `tools/check_images.py` | a picture that does not fit what loads it, after a change of its size or format (the build runs it; [ASSETS.md](ASSETS.md#a-picture-of-another-size)) |
| `tools/check_main_data.py` | a piece of the main program's data that is not source |
| `tools/check_raw_pieces.py`, `tools/raw_pieces.tsv` | a piece of the ROM that is copied as bytes without a listed reason |
| `tools/ids.py check` | a name in an `_ids.h` header that does not fit the name the ROM holds; `write` makes the file, `test` plants faults |
| `tools/test_*.py` | the tools' own tests: the catalogue's checks, the records', the index's, the kept changes', the songs' tool, the save tool, the HUD's text, the pictures in records |

### To run the original and compare

| Tool | What it does |
|---|---|
| `tools/observe/` | runs your original ROM in the ares emulator and holds the pages' statements against it; optional ([OBSERVING.md](OBSERVING.md)) |
| `tools/objdiff_gen.py`, `tools/make_expected.py`, `tools/trim_padding.py` | a function by function comparison with the last matching build in [objdiff](https://github.com/encounter/objdiff) |
| `tools/n64recomp.toml` | the configuration with which [N64Recomp](https://github.com/N64Recomp/N64Recomp) reads this build's ELF ([PORTING.md](PORTING.md)) |

### What the build runs

| Tool | What it does |
|---|---|
| `tools/splat/`, `tools/asm-processor/` | submodules at pinned commits: [splat](https://github.com/ethteck/splat) splits the ROM; [asm-processor](https://github.com/simonlindholm/asm-processor) puts the functions kept as assembly into a C file's object |
| `tools/splat_ext/` | this repository's segment types for splat, which write the game's data as C and text |
| `tools/c_layout.py` | the layouts of the C types, read from the headers, for the segment types and the catalogue |
| `tools/image_converter.py`, `tools/png_arrays.py` | pictures from PNG to the formats the console draws |
| `tools/text_build.py` | texts to the game's encodings |
| `tools/vadpcm/` | the codec of the sound samples: ZeldaRET's code (CC0) with this project's glue (`tools/vadpcm/PROVENANCE.md`) |
| `tools/make_bss_order_h.py` | writes `include/bss_order.h` |
| `tools/c_deps.py` | which headers each C file includes, for `ninja` |
