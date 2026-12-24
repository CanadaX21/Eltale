# Methodology: what counts as a match, and what the figures mean

[Documentation](README.md) · Verification

This page describes how the reconstruction was made, the criteria for a matching function, the scope of the published
figures, the game material contained in the repository, and the evidence behind the documentation. It also explains what
a byte match does not prove.

**On this page:** [How it was made](#how-it-was-made) · [What counts as a match](#what-counts-as-a-match) · [Documented
exceptions](#documented-exceptions) · [Declarations](#declarations) · [Where the source and names come
from](#where-the-source-and-names-come-from) · [How the data was found](#how-the-data-was-found) · [How the statements
in these pages are known](#how-the-statements-in-these-pages-are-known) · [What the figures
cover](#what-the-figures-cover) · [What the repository holds of the game](#what-the-repository-holds-of-the-game) ·
[What a byte match proves, and what it does not](#what-a-byte-match-proves-and-what-it-does-not) · [Limits](#limits)

## How it was made

**This is an AI-assisted reconstruction.** Claude, Anthropic's AI model, did the matching, and wrote the names, the
comments, the pages and the tools, apart from the earlier work that [CREDITS.md](../CREDITS.md) lists. A person directed
the work, set the rules for the source, decided what counts as a match, reviewed the results and tested them in the
game. For a reader, this has two consequences:
- **You can verify the code yourself.** The original compiler turns the C into the original ROM, and your own build
  demonstrates it.
- **Names and explanations are interpretations of that code.** Each can be checked against it, and some will be wrong.
  [How the statements in these pages are known](#how-the-statements-in-these-pages-are-known) distinguishes the kinds of
  evidence.

**The matching.** It began from EM, Mallos31's decompilation of this game, with its split of the ROM and its first
matches. From there it went function by function through decomp.wtf, a matching service that runs on one's own computer:
it compiles a draft with the original compiler, compares the machine code with the ROM's and shows where the two differ.
A draft came from a decompiler (m2c), or, where this game shares a function with Quest 64, from that game's
decompilations.

**Independent readings.** No tool can determine whether a name or an explanation is correct. Parts of the source and the
documentation were therefore reviewed by what the changelog calls an independent reader: a new session of the model that
received the source or the pages without the earlier conclusions, and was asked to derive them again or to refute them.
Its findings were checked against the code and the data before anything was corrected. This process finds mistakes, but
it does not replace the judgement of a person who knows the game. Corrections from such people are welcome.

**Testing the documentation.** One such reader received only the repository and twelve tasks: eight changes to the game
and four parts of a port. For each task it wrote down what to change, where, and with what consequences. Two of the
changes were built directly from its notes and played in an emulator: a boss in another room
([MONSTERS.md](MONSTERS.md)) and an inventory of 200 items ([SAVE.md](SAVE.md)). The pages were corrected where they had
been misleading or incomplete.

## What counts as a match

A function counts as matched when both hold:

1. **The bytes.** The original compiler, IDO 5.3, turns the function's C into exactly the original machine code,
   compiled in its own translation unit and linked at its original address. The game's flags are `-O2 -g3 -mips2 -o32`;
   six libultra modules take the variants they need, and the title overlay's units and the data-only units (Brian's
   model tables, the asset files `./configure` writes) take `-O2 -g0` (`configure.py` lists them).
2. **The source rules.** The C is ordinary source that someone could have written:
   - no fake code (dummy or `volatile` locals, empty blocks, `do { } while (0)` bodies, self-assignments or `+ 0` /
     `* 1` written only to steer the compiler);
   - no reads or writes through offset casts where a struct member belongs;
   - one definition for each type, and one declaration for each function and variable ("Declarations" below);
   - no assembly code inside the main image's C, and no C file reads data from your ROM by offset (its data is C, or
     records files and PNGs it includes). An overlay's or the Controller Pak manager's C file includes a function that
     is not in C with a `GLOBAL_ASM` line.

Per-function comparisons were the working filter. The deciding check was the whole ROM: after every change the ROM was
rebuilt from clean and compared with the original, and a change that kept a function's score but altered any byte of the
ROM was reverted.

## Documented exceptions

Where the compiled code could only be reproduced by a form that bends a source rule, the exception was decided for that
function alone, with the evidence recorded, and it is marked in the source where it occurs. Search for these markers to
read them all:

| Marker in `src/` | What it marks |
|---|---|
| `MATCHING_HACK_IDO` | seven unused locals (`pad`) that fill a stack slot the original's frame has (`StaffCreditsLoop`, `PollModelInstance`, `ScanControllerPak`, `UpdateStatusVisuals`, `TitleScreen_DrawMenu`, `Intro_DrawScene`, `Epilogue_DrawScene`). They are compiled only when the macro is defined, as it is by default in `include/common.h`. To leave them out, add `-DNO_MATCHING_HACKS` to the `DEFINES` line in `configure.py`, which has no option for it, and run `./configure`. The ROM then differs, as expected. |
| `RULE-EXCEPTION` | mostly one local that holds two values in turn where the original's frame shows a single variable (rule R30). Also: calls through unprototyped declarations, or with no declaration in scope, that pass other arguments than the definition takes or compile differently under its prototype (R25); casts for signedness (R19); and a quirk of the original kept as shipped (R36). Each marker says why. |
| `always passes`, `always true here`, `leaves this branch empty`, `fieldMode`, `nothing reads`, `never read`, `guess:` | statements whose form the compiled code requires: tests that always pass, a test the original repeats, an empty `else`, a constant held in a named local, a clamp whose result is not read (as the Quest 64 version of the function has it), and an initial value the compiled code needs. |

The numbers refer to the project's own list of source rules, which is not part of the repository. These four have
exceptions:
- **R19:** a cast stands only where the meaning needs one;
- **R25:** every function is called through a prototype with its real types;
- **R30:** a local variable holds one thing, under one name;
- **R36:** a quirk of the original is kept as shipped, and labelled, not mended.

## Declarations

Every function another file calls, every game variable and every shared type has one declaration, in a header, and the C
files include what they use. [DECLARATIONS.md](DECLARATIONS.md) says where each kind is declared and lists the few
exceptions:
- calls in the original that pass an argument list the definition does not take, or compile differently under its
  prototype (`RULE-EXCEPTION R25`);
- one file (`src/battle/spells.c`) that includes neither `actors/player.h` nor `actors/npc_enemy.h`, for that reason,
  and declares the five variables it uses from them itself.

**IDO 5.3 and the declarations.** IDO lays a unit's uninitialised variables (`.bss`) out by the block number each one's
declaration gets, counted modulo 256, so moving a shared declaration into a header every file includes would reorder the
`.bss` of other units and change the ROM. The project holds the original order explicitly:
- a `BSS_ORDER_PAD` slot in each unit;
- `tools/bss_order.py`, which computes the slots from IDO's own front end, as zeldaret/oot's tools do;
- `tools/check_decls.py`, which keeps every declaration where it belongs.

[DECLARATIONS.md](DECLARATIONS.md) describes the mechanism and what to run after an edit. The original build must
reproduce this order to match the ROM. A build with files in `src/mods/` stops if one of the original's files has left
it: such a build has no SHA-1 to compare, and uses this check instead. In any other modified build, a changed order is
reported after the expected `FAILED` line, and the ROM is still written. The non-matching configuration does not check
the order. Most of the game's code works in any order, but a few functions write past the end of one variable and rely
on the one that originally follows it ([What depends on the order](DECLARATIONS.md#what-depends-on-the-order)).
`python3 tools/bss_order.py fix` restores the order in all of these cases.

## Where the source and names come from

Eltale Monsters shares much of its code with Quest 64. Where a function is the same in both games, the matched C and the
names of the Quest 64 decompilations were the starting point, checked against Eltale's own code. Elsewhere, names come
from the SDK, from the game's own strings and from research into what each function does in the game. Every name of a
function, variable, type and member is a reconstruction. Names inherited that way are corrected when the code shows them
wrong; a name without such evidence stays. The credits ([CREDITS.md](../CREDITS.md)) record where names and matches came
from other people's work.

## How the data was found

The ROM contains no directory of the game's data. The purpose of each byte was determined from the code: begin with the
tables that the code reads, interpret each record with the type that the code uses, follow every pointer in it, and
repeat until nothing new is found. These pages call this process **the ROM walk**.

It was done with a research tool that is not part of this repository. Its results are: the typed sources that
`./configure` writes, the segments of `eltail.jp.yaml`, and the names in `symbol_addrs.txt`. What the walk did not
reach, or not to its end, is marked where it lies: "inferred length" for a table whose end no code states, a raw record
or piece for bytes nothing is shown to read ([ASSETS.md](ASSETS.md)).

You do not need that tool to check a build of your own. The asset catalogue reads the same records from any build, and
says what moved and what changed ([CATALOGUE.md](CATALOGUE.md)).

## How the statements in these pages are known

- **Read from the code.** Nearly every statement, where nothing else is said. The code is the original's, so each such
  statement can be checked against it, line by line. It is still an interpretation, which can be wrong, and the byte
  match does not test it.
- **Counted.** A number taken over all of the game's records of a kind by a script, usually one of those in `tools/`.
- **Measured, or seen running.** Observed in the original ROM in an emulator (ares, unless the page names another).
  Where memory was written first to bring a situation about, the page says so: "forced". An emulator is not the console,
  so a page does not state the console's timing from such a run.
- **Inferred.** Likely from what surrounds it, and not shown. The page says from what.

Some pages mark every rule ([BATTLE.md](BATTLE.md)) or give these words a narrower meaning at their beginning.
[OBSERVING.md](OBSERVING.md) describes an optional kit that repeats many of the measurements on your own copy of the
game.

## What the figures cover

The figures cover the CPU code at the start of the main image, ROM offsets `0x1000` to `0x4C580`, 308,608 bytes:

| Part | ROM offsets | Bytes | Form in this repository |
|---|---|---|---|
| Boot entry | `0x1000`-`0x1050` | 80 | hand-written assembly, kept by hand in `asm/entry.s` (its `.bss` clear takes its size from the linker) |
| 40 C translation units | `0x1050`-`0x37EB0` | 224,864 | C in `src/`: 530 functions (224,616 bytes) and 248 bytes of zero padding at the ends of 33 units |
| SDK library code | `0x37EB0`-`0x4C580` | 83,664 (27.1%) | 121 segments of libultra, its audio library and gu routines, disassembled from your ROM |

**Tracked compiled C functions** are all the functions in those 40 units: the game's own code, and six modules of
libultra that are written in C here as well. The rest of the SDK's library is disassembled from your ROM during the
build; it has not been decompiled.

The 248 bytes are the zero words IDO's assembler puts after a unit's last function to bring its code to a multiple of 16
bytes; they are part of each compiled object, so they count in the units' size but in no function's size.

Most of the game's data (models, textures, maps, text, audio, tables) is extracted from your ROM, as typed source or as
binary pieces ([ASSETS.md](ASSETS.md)). At most 71,050 bytes of initialised data sit in C beside the code that uses it:
tables, strings, the sound-effect scripts, 27 display lists and the vertices of six quads, the intro's scene tables and
Brian's model tables. That figure counts the units' data and read-only sections, compiler constants included, without
the spans the C reads from your ROM. `tools/verify.py` measures the code figures from a build.

Code elsewhere in the ROM is outside these figures. The RSP microcode that follows the CPU code (from `0x4C580`) is
copied from your ROM as binary data. Of the blocks the game loads at run time:
- the title screen overlay, the splash and intro overlay, the epilogue overlay (its segment keeps the historical name
  `credits_overlay`) and the Controller Pak manager are C units (`src/interface/title/`, `src/cutscenes/intro/`,
  `src/cutscenes/epilogue/`, `src/interface/pak_menu/`); the intro and the epilogue share the 2D scene engine's source
  (`src/cutscenes/scene2d.inc.c`);
- their functions that are not in C (3 of the intro's 32, 3 of the epilogue's 23, one of the Controller Pak manager's
  16; the title's 8 are all C) are disassembled from your ROM during the build;
- `tools/verify.py` counts them apart:

| Loaded at run time | Functions in C | Their bytes |
|---|---|---|
| the title screen overlay | 8 of 8 | 12,552 of 12,552 |
| the splash and intro overlay | 29 of 32 | 16,276 of 24,920 |
| the epilogue overlay | 20 of 23 | 8,536 of 13,760 |
| the Controller Pak manager | 15 of 16 | 3,332 of 8,088 |

The intro and the epilogue each compile a copy of the 2D scene engine of their own; all 18 of its functions are in C.

[ARCHITECTURE.md](ARCHITECTURE.md) lists what is not in C.

## What the repository holds of the game

The repository contains no ROM image and none of the game's image, model, map, music or sound files. The build extracts
them from your own copy. The repository does contain the following game-related material:
- the reconstructed C source;
- the boot entry's 20 instructions (`asm/entry.s`), the only assembly source file. It is kept by hand because a modified
  build needs its `.bss` clear to take its size from the linker. All other assembly, the overlays' functions still in
  assembly included, is disassembled from your ROM when you build;
- the initialised data counted above, beside the code that uses it;
- two glyph tables (`text/`), which say what character each cell of the game's two fonts draws. The dialogue font's
  characters were identified with leads from two earlier tools, Iconoclast's eltale-font-tool (GPL-3.0-or-later) and
  QuestEdit. Each was checked against the cell's bitmap in the original ROM, and no code of either tool is used
  ([TEXT.md](TEXT.md) describes the method and each cell's source). The HUD font's table was read from the ROM alone;
- short quotations of the game's Japanese text in the pages and the comments: names and menu strings;
- files of others: the 19 SDK headers that the build reads (`include/2.0I`, unmodified), and the sound samples' codec
  (`tools/vadpcm/codec`, ZeldaRET's, CC0; `tools/vadpcm/PROVENANCE.md`).

## What a byte match proves, and what it does not

It proves that the original compiler, with the original flags and the SDK headers, turns this C into the original
machine code, and that the ROM built from it, with the data from your copy, is identical to the original.

It does not prove that this is the original source. Byte matching fixes the code's behaviour and much of its shape
(control flow, the order of evaluation, often the types). It does not fix the names of anything, the formatting, the
comments, the file names, or which of several equivalent spellings the authors used. Where only one of several plausible
forms reproduced the compiler's choices of registers or stack slots, that form was taken because of its compiled effect,
not because it is known to be the original; the exceptions above are the cases where that choice bends a rule.

Nor does it prove what these pages say the game does. They describe its behaviour in words, mostly from reading this
code ("How the statements in these pages are known", above).

## Limits

- **What is still assembly.** The SDK library code (27.1% of the CPU code above) is assembly, regenerated from your ROM,
  and the boot entry is assembly kept by hand; neither is decompiled. Of the code loaded at run time, the overlays' and
  the Controller Pak manager's functions that are not in C are assembly disassembled from your ROM; each has equivalent
  C, which the non-matching configuration compiles in their place ([PORTING.md](PORTING.md)). The RSP microcode is
  binary.
- **The toolchain.** The build needs x86-64 Linux (or WSL 2) and the exact toolchain pinned by `tools/setup.sh` and
  `requirements.txt`. Other compiler builds, header versions or splat versions may not reproduce the ROM.
- **Two functions the scorer keeps open.** The development tool's per-function scorer kept `FadeScreenIn` and
  `FadeScreenOut` in `src/system/main.c` open. Its reference object records a jump table's relocation against a named
  symbol, where the compiled object records it against the section. Their bytes in the ROM are identical, which is what
  the build's checksum and `tools/verify.py` test.
