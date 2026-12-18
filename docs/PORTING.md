# Porting

[Documentation](README.md) · Porting

This page says what this source offers anyone who runs the game outside the N64:
- the two routes, recompiling the machine code and compiling the source for another host, as far as each has been
  tested;
- what a recompiler's runtime or a native port must supply;
- the findings a port must handle, sorted by kind: defects of the original game, assumptions about the platform, forms
  the matching build keeps for the compiler's sake, and hazards that appear only on a host;
- what is still open.

**Where to find the rest.** Each system page's "For a port" section gives that system's details: [AUDIO.md](AUDIO.md),
[BATTLE.md](BATTLE.md), [INTERFACE.md](INTERFACE.md), [MOVEMENT.md](MOVEMENT.md), [PLAYER.md](PLAYER.md),
[PRESENTATION.md](PRESENTATION.md), [SAVE.md](SAVE.md), [VIEW.md](VIEW.md). [NPCS.md](NPCS.md) records the text copies'
reads. This page collects what crosses them.
- The platform report ([PLATFORM.md](PLATFORM.md)) lists the libultra functions the game calls, by service.
- [ARCHITECTURE.md](ARCHITECTURE.md) gives what is not in C; [MEMORY.md](MEMORY.md) the RAM layout, when each region is
  live, the fixed buffers and what can grow.
- [DECLARATIONS.md](DECLARATIONS.md) records the matching exceptions this page refers to.

**How it is known.** Each statement says:
- **read from the code** (the default): from the C this source builds;
- **compiled**: Clang's front end over this source (How this was checked, below);
- **recompiled**: N64Recomp over the ELF this source builds;
- **seen**: in the ares emulator, on the original ROM or a modified build, where the page named says so.

Nothing here has run on a host: neither the recompiled C nor a native build has been linked or run.

**On this page:** [The two routes](#the-two-routes) · [Recompiling the machine code](#recompiling-the-machine-code) ·
[Compiling the source for a host](#compiling-the-source-for-a-host) · [The findings, by kind](#the-findings-by-kind) ·
[Another decompilation of this game](#another-decompilation-of-this-game) · [The non-matching
configuration](#the-non-matching-configuration) · [Limits](#limits) · [How this was checked](#how-this-was-checked)

## The two routes

| | Recompiling the machine code | Compiling the source |
|---|---|---|
| Input | the linked ELF (`build/eltail.jp.elf`) | the C units in `src/` and the typed asset sources `./configure` writes |
| What it covers | every function of the game's code, the assembly ones included: 794 functions, translated instruction by instruction | all of main's game code; the overlays' code but for 7 functions kept as assembly (18,624 bytes) |
| What it is | translated machine code, not source | the reconstructed source |
| What a port supplies | a runtime: the libultra functions the recompiler reimplements, five it leaves undefined, a renderer, the audio | a platform layer: libultra's services, a renderer, the audio, a GBI whose display lists hold host pointers, the game's data in host form, and C for what is still assembly |
| Tested | the recompiler's run, and a compiler's parse of its output | a compiler's parse of every C unit and every typed asset source, for 32- and 64-bit hosts |

## Recompiling the machine code

`tools/n64recomp.toml` gives N64Recomp the entrypoint (0x80000400), the ELF and an output folder; the ELF needs nothing
more. Every function in it is typed and sized, the assembly ones included. The five code sections carry their ROM
addresses: main at 0x1000, the Controller Pak manager at 0xDA4570, the title at 0xDAB5F0, the splash and intro at
0xDC62B0 and the epilogue at 0xE22690.

**What it produces** (recompiled). N64Recomp exits 0 and writes C for 794 functions into 16 files:
- 715 of main's 853 functions (275,604 of its 308,360 bytes of code);
- all 16 of the Controller Pak manager, 8 of the title, 32 of the splash and intro, and 23 of the epilogue.

The three overlays share 0x8020C0D0. N64Recomp keeps them apart by their ROM addresses, and resolves the three calls
into the slot (`TitleLoop`, `IntroLoop`, `EpilogueLoop`) by a lookup at run time. No section needs relocation.

**What it leaves to the runtime.** Main's other 138 functions are libultra's, which N64Recomp does not translate:
- 60 it expects its runtime to reimplement:
  - threads and messages: `osCreateThread`, `osStartThread`, `osDestroyThread`, `osSetThreadPri`, `osGetThreadPri`,
    `osCreateMesgQueue`, `osSendMesg`, `osRecvMesg`, `osJamMesg`, `osSetEventMesg`;
  - time: `osGetCount`, `osGetTime`, `osSetTimer`;
  - the CPU and its caches: `osInitialize`, `__osDisableInt`, `__osRestoreInt`, `osSetIntMask`, `__osSetFpcCsr`,
    `osInvalDCache`, `osInvalICache`, `osWritebackDCache`, `osWritebackDCacheAll`, `osVirtualToPhysical`;
  - the cartridge bus: `osCreatePiManager`, `osPiStartDma`, `osEPiRawStartDma`;
  - video: `osCreateViManager`, `osViSetMode`, `osViSetEvent`, `osViSetSpecialFeatures`, `osViBlack`, `osViSwapBuffer`,
    `osViGetCurrentFramebuffer`;
  - audio output: `osAiSetFrequency`, `osAiSetNextBuffer`, `osAiGetLength`;
  - RSP tasks: `osSpTaskLoad`, `osSpTaskStartGo`, `osSpTaskYield`, `osSpTaskYielded`, `__osSpSetPc`;
  - controllers: `osContInit`, `osContStartQuery`, `osContGetQuery`, `osContStartReadData`, `osContGetReadData`,
    `osContSetCh`;
  - the Rumble Pak: `osMotorInit`, `__osMotorAccess`;
  - the Controller Pak's file system: `osPfsInitPak`, `osPfsAllocateFile`, `osPfsDeleteFile`, `osPfsFileState`,
    `osPfsFindFile`, `osPfsFreeBlocks`, `osPfsReadWriteFile`;
  - 64-bit arithmetic: `__ll_div`, `__ll_mul`, `__ull_div`, `__ull_rem`.
- 78 on its own list of functions it skips, among them `send_mesg` and `__osExceptionPreamble`, parts of libultra's
  exception handler.

**Five it leaves undefined** (compiled: 12 of the 16 output files parse with N64Recomp's `recomp.h`; the other 4 call
functions N64Recomp skips without providing them):
- `osPfsNumFiles` (called by `ControllerPakMenu` and `CountPakFiles`) and `osPfsRepairId` (by `ControllerPakMenu` and
  `RepairPak`): game code calls them, so the runtime supplies them;
- `__osContRamRead` and `__osContRamWrite`: `osGbpakInit` calls them, and N64Recomp translates `osGbpakInit`, which game
  code calls (`OpenSaveMenu`, `ScanControllerPak` and `RepairPak`; `src/game/save_menu.c`, `src/game/controller.c`). A
  runtime replaces `osGbpakInit` or supplies the two;
- `__osContAddressCrc`: in the output only `__osMakeMotorData` calls it (in the ELF `__osContRamRead` and
  `__osContRamWrite` do too), and only the Rumble Pak functions the runtime reimplements call `__osMakeMotorData`.

A link needs all five defined.

**The rest of a runtime:** a renderer for F3DEX 1.23 and the RDP features the game uses ([VIEW.md](VIEW.md), "the
renderer's contract"), the audio microcode or a host synthesizer ([AUDIO.md](AUDIO.md)), and the Controller Pak as files
([SAVE.md](SAVE.md)). Not tested: running the output, recompiling the RSP microcodes.

## Compiling the source for a host

### The dialect

The source is C89 with GNU extensions (`-std=gnu89`), as the original's compiler took it:
- `src/game/spells.c` calls `DamageBrian`, `DamageEnemy` and `GetEnemyIndex` with no declaration in scope;
- `SpellTouch_Near` has an old-style definition (its parameters' types after the list);
- six functions are declared with empty parameter lists, and called with arguments their definitions do not take or, for
  `SpellTouch_Near`, with none.

Clang 16 and later and GCC 14 and later reject implicit declarations in C99 and later by default. C23, GCC 15's default,
also rejects the old-style definition and those calls. Build the game's units as gnu89.

### What a compiler reports

Clang's front end checks every game C unit (51) and every typed asset source (8,910) as a host compiler would see them:
the full parse and type check, no code generation. The build's switches for builds that need no original layout are on
(`NO_MATCHING_HACKS`, `NO_BSS_ORDER_PADS`). Three targets:
- **A**: a 32-bit host (i686);
- **B**: a 64-bit host (x86_64 Linux), the SDK's headers as they are;
- **C**: the same 64-bit host with one stub, the SDK's `PR/ultratypes.h` declaring `u32` and `s32` as `int` where it has
  `long`.

| | A | B | C |
|---|---|---|---|
| Game C units that pass (of 51) | 51 | 39 | 46 |
| Typed asset sources that pass (of 8,910; seven more are included by C units and compiled with them) | 8,910 | not run | 4,905 |

(Clang 19.1.7, `-fsyntax-only`, on the source of this snapshot.)

**The SDK's integer types.** The SDK declares `u32` and `s32` as `long`. That is 64 bits on 64-bit Linux and macOS
(LP64), and stays 32 bits on 64-bit Windows (LLP64); only x86_64 Linux was tested. The source's own size assertions
catch the change: the save structures' assertions fail (`include/game/save_menu.h`, `src/game/save_menu.c`). With the
stub (C), seven game units fewer fail than without it (B). The stub does not reach the matrices: `PR/gbi.h` declares
`Mtx_t` with `long` itself, so on 64-bit Linux a matrix takes 128 bytes, not 64 (compiled; macOS has the same `long`,
and on 64-bit Windows a matrix keeps its 64). The frame's block grows with it, and the matrices are no longer in the
form a renderer of the N64's lists reads. No unit fails to compile for that. Declare it with `int` too.

**The 5 game units that still fail with the stub** (compiled) fail for two reasons, none of them the game's logic (no
game unit reads the ROM by offset any more, and on the 32-bit host every one passes):
- the SDK's static display lists, whose commands hold addresses in 32-bit words and so cannot be constant on a 64-bit
  host: `src/game/sound.c` (6 lists), `src/overlays/title/title_menu.c` (4), `src/game/spirits.c` (1) and
  `src/game/screen_fade.c` (1);
- a table of ROM addresses from linker symbols: the boss files' bounds (`src/game/boss_tables.c`).

The 7 functions kept as assembly in the original build are `#pragma GLOBAL_ASM` lines; each has equivalent C beside it,
which a host build compiles by defining `NON_MATCHING` (The non-matching configuration, below). So would the data
defined only in assembly, and the binary pieces the C reads would link only as the ROM's bytes (The code and data not in
C, below).

**The typed asset sources.** On a 32-bit host all 8,910 pass; their only warnings are the SDK header's three
redeclarations of `bcopy`, `bcmp` and `bzero`. On a 64-bit host 4,005 fail, every one with "initializer element is not a
compile-time constant": an address cast into a 32-bit word in a static initializer. That covers:
- every display list (3,706 files), through the GBI's command macros, which put vertex, texture, palette and display
  list addresses in 32-bit words (about 24,900 such casts);
- 299 record files: animations (173), map records (44), spell records (36), the two sound banks, other records (44).
  They hold display lists inside them, the source's raw words that carry an address (`RawWord`, about 1,800), or, in the
  banks, the samples' lengths, which are linker symbols (75).

The vertex lists (4,314 files), the other record files and the text and audio files compile as they are. A GBI whose
commands hold host pointers, as native ports of other N64 games use, and a pointer-sized word for raw data that carries
an address would let the rest compile. This source provides neither.

**The diagnostics** (compiled, target C, 356 unique ones over the game's units; only the static display lists and the
one table stop a unit):

| Diagnostics | Count | Kind (below) |
|---|---|---|
| the GBI's display-list macros storing pointers in 32-bit words | 228 | platform |
| the pragmas of the 7 functions kept as assembly | 7 | matching |
| legacy declarations: the six functions declared with empty parameter lists, and 13 calls with no declaration in scope (`src/game/spells.c`: `GetEnemyIndex` 8, `DamageBrian` 3, `DamageEnemy` 2) | 19 | matching |
| addresses and sizes in 32-bit integers: ROM offsets from linker symbols (24), pointer differences and sizes (13), message values and device or DMA addresses (10), the Pak manager's framebuffer arithmetic (6), the RSP boot code's size, a thread's entry and a boss file's ROM address (3) | 56 | platform; the differences and sizes host only (in range) |
| static display lists | 12 | platform |
| calls that do not match the callee's definition | 10 | matching |
| function-pointer casts between incompatible types | 9 | matching |
| possibly uninitialized reads | 6 | defect (1), false positives (5) |
| the SDK header's redeclarations | 3 | platform |
| one assignment through a pointer to a layout-compatible struct (the camera's target) | 1 | platform |
| style: double parentheses, an unused expression, a signedness mismatch, a braced scalar, a self-assignment the Pak manager's match keeps | 5 | none |

The three declarations that held pointers to the game's own data in integers are pointer types now: the map table's
encounter zones, the item use handlers' arguments and the spell collision's result. The game's own data still keeps
addresses as integers in two places:
- the Controller Pak manager's frame, draw-buffer and text-cursor variables;
- the typed assets' raw words.

The raw pieces hold none (searched: no word in them is an address but by coincidence).

The platform's idioms keep ROM offsets and device and DMA addresses as integers too (the table above).

### What no compiler shows

- **Byte order.** All data is big-endian, and the game reads its files in place through its structs after loading them
  from the ROM (the save format too: [SAVE.md](SAVE.md)). A port converts each record as it loads, or builds the typed
  sources for the host and loads those instead of the ROM's bytes.
- **The ROM reads.** The game loads its files by ROM offset into fixed buffers (`dma_write` and its kin, at the ROM
  offsets above). A port puts an asset layer there.
- **A map's records hold 32-bit addresses.** On a 64-bit host the file cannot be read in place, even with its bytes
  swapped: a `Submap` is 0x18 bytes in the file and 0x28 in the host's C (compiled). A port builds records of its own
  from the file when a map loads. What that takes:
  - **Which block an address means.** Look it up in the blocks that are loaded then: the map's own, `gameplay_common`,
    `interiors_common` with maps 13 to 25, `field_shared` with maps 3, 5, 7 and 12, and the region's block
    ([MAPS.md](MAPS.md), "Where a map lives in RAM"). Display lists, vertices and textures can stay in the ROM's form,
    if the renderer reads them so.
  - **How many records stand there.** No address says so: [MAPS.md](MAPS.md#the-map-file) has the number or the rule for
    every list. Give `propGfx` four rows in any case, since `DrawMapProps` reads the first four whatever the map has.
  - **The people are the exception.** `NpcRecord.anims` and `name` point into the people's file, which changes with the
    room's `area` and not with the map. Seven files share one address, and maps 15, 16, 18, 22 and 23 have people of two
    or three of them in one list. So work out these two fields when the file is loaded (`LoadNPCArea`), and only for the
    people of that room.
  - **How long they live.** As long as the map, and writable: the next point.
- **The map file is written to.** `LoadMap` writes into the loaded map's own records at each room load (`gMapModels`
  lies in the file): some models' heights, from the floor below them; the flames' `index` start values; and each prop's
  `angle`, which becomes the index of its row in `gPropFloorNormals`. Each frame writes into them too: some models'
  flags, the water surfaces' place. `LoadMap` reads the file from the ROM only when the map changes: a door to another
  room of the same map keeps the file as the room before left it. An asset layer gives the game a writable copy and
  keeps it from one room to the next.
- **The fixed RAM layout.** Buffers at fixed addresses (the framebuffers, the depth buffer, the audio heap, Brian's
  animation buffer), each file's home, and the overlay slot that the title, the splash and intro, the epilogue and the
  NPCs' held objects share ([ARCHITECTURE.md](ARCHITECTURE.md)). The display lists carry RDRAM addresses; segment 0 is
  physical.
- **The microcodes:** F3DEX 1.23 and the audio microcode, `aspMain` ([VIEW.md](VIEW.md), [AUDIO.md](AUDIO.md)).
- **Timing and order.** The game's logic steps once a frame, at most 30 times a second in the field, the ending and the
  staff credits, and once a retrace in the Start menu, the title, the splash and intro, and the epilogue (60 a second,
  measured in ares) ([MOVEMENT.md](MOVEMENT.md), [VIEW.md](VIEW.md)). Every battle result follows the random generator's
  call order, and the frame's drawing takes part in it: the camera, the active effects and spirits, and the matrices the
  frame takes decide how many numbers the drawing takes ([BATTLE.md](BATTLE.md#the-random-numbers)). The drawing also
  builds lists the next frame's talking, pushes and camera read: the NPCs within 300 units of Brian, the enemies drawn
  and the props around the camera ([VIEW.md](VIEW.md), "Higher frame rates").
- **Arithmetic.** Single precision with double constants, and 16-bit values that wrap ([BATTLE.md](BATTLE.md),
  [MOVEMENT.md](MOVEMENT.md)). A host's floating point or maths library that rounds differently can change results the
  original computes; where an enemy stands between two others, by whole units ([BATTLE.md](BATTLE.md#for-a-port)).
- **Capacities.** The frame's pool of 550 matrices and its list of 2,560 display-list commands ([VIEW.md](VIEW.md)).
  Nothing bounds them (latent, below).

### The code and data not in C

The functions kept as assembly in the original build, disassembled from the ROM during it (the title's are all C); each
has equivalent C for the non-matching configuration (below):
- 3 of the splash and intro's 32 functions (8,644 bytes): its scene player and its two Controller Pak questions;
- 3 of the epilogue's 23 (5,224 bytes): its frame, its scene player and its scrolling backdrop;
- 1 of the Controller Pak manager's 16 (4,756 bytes): its entry.

The data defined only in assembly (`asm/data/`; declared in `include/variables.h`, "Storage defined by assembly"):
- six doubles of `src/game/math.c`;
- libultra's own data and jump tables.

Main's game `.data` is C, its handler tables included (`gEnemyActionHandlers`, the spells' `gSpellOriginHandlers` to
`gApplyStatusHandlers`) and the screen fade's display lists. The binary pieces the C names, kept as the ROM's bytes, are
ten of main's interface pieces: the sprite stubs of 8 bytes that `gMenuDigitTextures` points at and nothing draws
(`include/interface_data.h`). A host build can link them as they are (image bytes in the N64's formats).
`tools/check_main_data.py` keeps it so: no other name resolves into a binary piece of main.

Besides these: the SDK library code (83,664 bytes), which a port replaces.

**What the data is in this source** (counted over the build's configuration, the whole 16 MiB ROM):

| Form | Bytes | Share |
|---|---|---|
| C records `./configure` writes: animations, vertex lists, map records, display lists, spell records and others | 8,710,704 | 51.92% |
| images and palettes, as PNG | 6,301,604 | 37.56% |
| padding | 573,512 | 3.42% |
| the audio samples, as WAV files the build encodes to the original's bytes | 385,776 | 2.30% |
| the C units' code and data; this includes the 7 functions kept as assembly inside them | 355,216 | 2.12% |
| the songs, as their own files (compressed MIDI) | 210,048 | 1.25% |
| other pieces copied from the ROM as they are, each named in the source with the code or table it belongs to: content nothing reads, the end-command words between stored items, the SDK's data ([ASSETS.md](ASSETS.md)) | 98,596 | 0.59% |
| assembly: the SDK library code and the boot entry | 83,744 | 0.50% |
| text, as source text: the dialogue bank and the NPC files' name pools | 43,120 | 0.26% |
| the RSP microcodes' text, copied from the ROM | 8,992 | 0.05% |
| the boot code | 4,032 | 0.02% |
| data defined only in assembly | 1,808 | 0.01% |
| the ROM header | 64 | 0.00% |

## The findings, by kind

**Defects of the original game.** These are faults in the original's own code. A port that aims to play as the original
keeps their effect, and makes sure the memory ones stay harmless on its host. Each was read from the code unless the
source says otherwise. Several were first reported in the list of retail overruns in Acranon's eltale-pc-port
(`docs/MEMORY_SAFETY.md`) and re-derived in this source; the system pages credit them.

| Finding | Where | On the N64 | For a port |
|---|---|---|---|
| the opening speech (`gOpeningSpeechText`, 0x2F8 bytes) is copied as a whole message (0x4B0 bytes) | [NPCS.md](NPCS.md) | reads the 0x1B8 bytes of the maps' tables after it; only the text up to its end mark is shown | a read past the object: copy to the end mark |
| `OnBossDefeated` copies 0x4B0 bytes from the last boss's defeat text, 0xD0 bytes before `gBossNames` | [NPCS.md](NPCS.md), `include/variables.h` | reads on through the bank's boss tables and 0x378 bytes past the resident bank's end into `gInventoryPalette`; only the text up to its end mark is shown | as above |
| `StartBossScene` copies 0x4B0 bytes from each boss's scene text | [NPCS.md](NPCS.md) | rows 6 and 7 read 0x124 and 0x228 bytes past the resident bank's end into `gInventoryPalette`; rows 0 to 5 stay inside the bank; only the text up to its end mark is shown | as above |
| a speaker's name is copied as 0x20 bytes | [NPCS.md](NPCS.md) | for a name pool's last names, reads 0x8 to 0x18 bytes past the NPC file's end, into whatever RAM follows; only the name up to its end mark is shown | as above, or copy by length |
| `OpenMessageWindow` copies 0x18 bytes of every line; the inn's two choice lines are 8 bytes | [INTERFACE.md](INTERFACE.md), Memory hazards | reads 16 bytes past each; nothing after a text's end mark is drawn | copy to the end mark, or pad the texts |
| `CopyEndingSpeakerName`'s copies are fixed-length | [PRESENTATION.md](PRESENTATION.md) | read past a short text or name | as above |
| item 25, which an NPC gives, has no `ItemData` record | [INTERFACE.md](INTERFACE.md), Memory hazards; `CheckIfItemUsable` (`src/game/hud.c`) | `gItemData[25]` reads past the 25 records, into the first item name's bytes; their codes give no use bit, so the item is never usable | add the record (a port has room for it) |
| a save note's parts are written from smaller variables | [SAVE.md](SAVE.md) | each carries the 0x18 bytes of RAM after its variable (seen in ares: another save's stats in a record); the loads never read them | write the tails as zeros |
| `DrawMapProps` reads the prop table's entry for each of the types 0 to 3 every frame, before it knows a prop has that type | `src/game/map.c` | past a shorter table it reads the next record's bytes and uses nothing | bound the read by the table's length |
| `SortMapModels`' first draw list overflows: map 26's set 0 puts up to 288 models in `gDrawList[256]` | [MAPS.md](MAPS.md) | the pointers past 256 land in `gLateDrawList`, which that set never fills, and are read back in order (286 measured in ares) | size the list for 288, or keep the two lists contiguous |
| the translucent list is declared in two parts, `gTranslucentProps[44]` and `D_80082910` after it, and `SortMapModels` fills it as one: map 27's set 0 puts up to 57 there | [MAPS.md](MAPS.md) | the entries past 44 land in `D_80082910` (56 measured in ares) | declare one list of 256; a host compiler need not keep the two parts together |
| `PollWorldCollision` reads `tile_offsets[tile]` before it tests that the tile is in the grid | `src/game/collision.c`; [MOVEMENT.md](MOVEMENT.md) | for a sample outside the grid it reads a nearby halfword of the map file and uses nothing. It happens in ordinary play: the camera's floor poll can sit outside the grid where the actor walls run close to its edge, the tiled rooms giving the camera no walls of its own [inferred from the camera tables and the grids]; the walls of two rooms also reach past theirs, and the spells' ground polls and the battle ring are held by no wall | test the tile first, as `DrawMapFrame` does |
| the Controller Pak manager's `.bss` is neither copied nor cleared | [SAVE.md](SAVE.md) | on a damaged pak at power-on, a scroll above 10 left in RAM would make `PakMenu_DrawNoteRow` read past its 16-entry arrays (zero in ares) | clear the module's state |
| the save list's name test compares a stack byte `osPfsFileState` never writes | [SAVE.md](SAVE.md) | zero in ares; hardware not checked | compare the 16 bytes of the name |
| Brian's door arrival passes an unset local (`door`) | `src/game/player.c`, `SpawnBrian` (marked `BUG`); [MOVEMENT.md](MOVEMENT.md) | an arrival by a `DOOR_SWINGS` door (all 36 of them) passes `StartDoorAnimation` the stack slot only the `DOOR_THROUGH` case writes: in this build the word `SetupMapSpirits`' frame leaves there, `mainproc`'s -4 (0xFFFFFFFC; read in ares at a passage, and the same at every field start by the stack's layout). The pointer is only compared (`FindDoorAnim`), never followed, so it names no model: the arrival's gate never moves, and the call spends a door slot | decide the value: a host compile leaves another stale word, which could name a model; or keep the arrival's other paths |
| with no controller at power-on `gControllerChannel` stays -1, and every loop calls `ReadController(-1)` | `src/game/controller.c` (`InitControllers`, `ReadController`) | reads `gContPads[-1]`, the 6 bytes before the pad array, every frame of the intro's no-controller screen | read no pad for channel -1 |
| `AllocateSaveNote` returns `u8`, and `SaveToPak` tests `ret >= 0` | `src/game/controller.c`, `src/game/save_menu.c` | the test always passes: a failed allocation stores `(u8)-err` as the slot's file number (read back as `-err`: `gSaveSlots` is `s8`), and the empty `else` never runs | keep the `u8`, or decide what a failed allocation does: a wider return makes the `else` run |
| a sound asked for again before its last instance has stopped, its stop still waiting or its release not over, is never played | `src/game/audio.c`, `StartSound` (marked `BUG`); [AUDIO.md](AUDIO.md) | `StartSound` plays a sound only if the sound player has it stopped. A script's end only posts a stop; the player handles it in a later audio frame, and has the sound stopped once its release is over. A request before then is not played, and the stop ends the sound. That state decides, not the time between the requests (seen in ares with the cursor sound: 6 retraces apart, every other one silent; 7 apart, now and then one; 8 or 20 apart, none); by a reading of the code also after a stop from the game thread | keep it to sound as the original, or let the stop take effect before the test |
| the map objects' facing test wraps the yaw difference by pi, not 2 pi | `src/game/map_objects.c`, `FindMapObjectInFront` (marked `BUG`); [MAPS.md](MAPS.md) | unless `useYaw` is 0, Brian also finds an object while facing 135 to 180 degrees away from it, in a band 20 to 45 degrees wide (72 of the 88 records); the records near +-pi refuse the part of their window across +-pi (25 to 45 degrees for 18, a rounding sliver for 7 more); counted for a yaw within +-pi, which a pickup or a passage through a door model can leave unwrapped until he turns [computed over the records in single precision] | keep the wrap to play as the original, or wrap by 2 pi |
| `LoadMap` records any arrival in map 6 as the Return point with the arrival's entrance, -1 after the Wings | `src/game/map.c` (marked `BUG`); [GAME_FLOW.md](GAME_FLOW.md) | -1 means the last arrival's spawn place: after Brian leaves map 6 through a dungeon into a field, Return sets him down in map 6 at that field's arrival coordinates (seen in ares from map 5's room 0: outside the built area, at height 0, on no floor) | keep it, or record a place |
| every `LoadMap` resets the water surfaces' rests, a change of submap too, which reloads no record | `src/game/map.c` (marked `BUG`); [MAPS.md](MAPS.md) | each room change within a map moves a water surface's rest by its sway at the last visit (seen in ares: equal steps per round trip in map 12); a change of map puts it back | keep it, or reset the rests only when the records are reloaded |
| spell input opened in the field stays open when a battle starts, and the press that casts is tested neither for whose turn it is nor for what Brian is doing | `src/game/player.c` (`UpdateBrian`, marked `BUG`), `src/game/encounter.c` (`RollRandomEncounter`, `EndBattleTurn`); [BATTLE.md](BATTLE.md), Turns | if an enemy has the first turn, Brian can cast in it, and the turns slip: pressed as the battle starts, that enemy's turn never comes; pressed later, he casts once more than the turns allow. Pressed while a killing blow has him reeling, the cast keeps him standing at 0 HP (all seen in ares) | keep it to play as the original, or ask `CanBrianAct` at the casting press too, as the first press does |
| `SetupNPCs` clears neither the list of the NPCs last drawn nor the slots past the new room's count | `src/game/enemy.c` (marked `BUG`); [VIEW.md](VIEW.md), For a port | on a room's first frame an NPC of the last room can push Brian as a door walks him in: from map 17 submap 0 through door 1 it moves him 4 units (seen in ares) | keep it, or set `gNpcsDrawn` to 0 at the set-up, which changes that arrival |
| `InitDayPalette` zeroes the play-time ticks at every field start | `src/game/lighting.c` (marked `BUG`); [VIEW.md](VIEW.md) | each room's partial minute is lost from the saved play time; a stay shorter than 1,501 frames never counts | keep it to show the original's times |

Not taken to be a defect: the last sky's fixed 0x4000-byte read (`LoadMap`) copies the Controller Pak manager's first
0x1000 bytes into the sky buffer, and no reader of them was found.

Latent: no data or path in the game as shipped is known to reach them, but a modified game or a port can reach them.
- A full inventory: `AddItemToInventory` writes the 151st byte of `gInventory`, the `0xFF` end mark, which
  `RemoveKeyItem` relies on (no code calls it) and the item bar's right-arrow test reads at the last scroll
  (`src/game/hud.c`). Only an NPC's gift could write it (a pickup needs slot 149 empty, a drop is refused at 141 items),
  and the game's data never fills the 150 slots: at most 142 items at once ([INTERFACE.md](INTERFACE.md)).
- Item 25's use: if its first name's codes gave it a use bit, the item handlers would be indexed with its type (0x9119)
  ([INTERFACE.md](INTERFACE.md)).
- One font table entry for sixteen font codes; ten sprite kinds pointing at 8-byte blocks ([INTERFACE.md](INTERFACE.md),
  Memory hazards).
- `SpellEffect_DrainMP`'s branch for a drain on Brian writes `gEnemies[6]`, past the table ([BATTLE.md](BATTLE.md)).
- `gPartPositions` has four entries and no bound on its index ([PLAYER.md](PLAYER.md)).
- A scrolling texture of kind 0x45 would read past `DrawMapTranslucent`' five textures ([MAPS.md](MAPS.md)).
- A mover exactly on certain vertices of a slanted wall divides by zero in `PushOutOfWallSegment` and stops the game
  thread (both cases seen in ares). None of the game's fixed places is on one; whether normal play can reach one is
  neither shown nor ruled out ([MOVEMENT.md](MOVEMENT.md)). Brian exactly on a character does the same in
  `PushBrianOutOfEnemies` (seen in ares); none of the places where the game sets him down is on one.
- The maps' palette fade's first call: `FadeMapPalette`'s statics start as a fade with 1 step left, a total of 0 and no
  palettes, so a first call that wants palette 1 (a time from 20,250 to 25,874) reads through a NULL pointer, a TLB miss
  that stops the thread, before it would divide by the zero total. Every identified path to the first call wants palette
  0, and no shipped path is known to reach the palette-1 case; a modification or a port that starts or restores the
  clock in that range reaches it ([VIEW.md](VIEW.md); marked `BUG` in `src/game/map.c`).
- The sound player's event queue filled: its own tick is then what is lost, the audio thread never leaves its loop, and
  the game stops (forced in ares). The highest use seen in the completed runs is 12 of the 32 events, which is not shown
  to be the game's maximum. One retrace's posts cannot fill it; whether play can make two retraces' posts do so was not
  shown ([AUDIO.md](AUDIO.md)).
- A door whose kind (`DOOR_KIND_OF` its flags) is 10 or 11 would, on arrival, start a door animation with its spline
  unset: `SpawnBrian` reads bits 8-10 (2 or 3, a door case), `StartDoorAnimation` bits 8-11 (no case for 10 or 11); the
  other numbers from 5 up start no door animation. The 538 doors have the four kinds (`DOOR_PASSAGE` 135, `DOOR_THROUGH`
  355, `DOOR_SWINGS` 36, `DOOR_SLIDES` 10), and two have none.
- The save list names a save's place by its map (`DrawSaveList`), and the 17 inns are listed. Maps 15, 16, 18 and 22
  tell their two inns apart by one room, map 23 names its four inns' rooms. A save from anywhere else goes wrong:
  - from another room of a listed map but 23 it shows one of that map's inns;
  - from a map not listed, or from another room of map 23 (an edited save, or a new inn there), it leaves the index
    unset, or on the second row the first row's hours. Below 17 that gives a wrong name. Entries 17 and 18 are NULL, and
    `DrawString` then reads address 0, an exception on the N64. From 19 it reads past `gSavePlaceNames`. (After a
    skipped first row the index is unset again.)
- A text whose end, page or question code follows a code other than these three, or stands before a later page's first
  glyph: the typing passes over it ([INTERFACE.md](INTERFACE.md#a-windows-state)). An end runs on past the text unless
  the page is full there, a page code can cost the next page a glyph, and a question opens no box. In the original three
  texts end after such a code: two stop at a full page, and a blank text in a room no play reaches runs on.
- A page passed with A or Z keeps no palette code from the text's first byte
  ([INTERFACE.md](INTERFACE.md#a-windows-state)): a text over two pages in a window without a name, or in another
  palette, changes colour after its first page; in the original every text that runs past one page shows a name, which
  sets palette 0.
- The battle's capacities past the original's data: more than 7 packs in a zone, 7 enemy types or 6 enemies in a pack, 5
  AI options (or none), or casts that hold more than 16 spell slots or 4 queues ([BATTLE.md](BATTLE.md)).
- The frame's pool of 550 matrices and its list of 2,560 commands have no bound in the code. The game's own frames stay
  well inside them (at most 357 and 1,195 measured), but a modification that draws more can overrun them
  ([VIEW.md](VIEW.md)).

Behaviour, with no memory effect, which a faithful port keeps:
- the wall push's second end and the damage floor's timer ([MOVEMENT.md](MOVEMENT.md));
- the Map page's stale file after the ending (seen in ares: [INTERFACE.md](INTERFACE.md));
- the healing check's test for "not equal to the maximum" (`src/game/hud.c`);
- the end of a battle, which waits for the hit reaction of one enemy only, so that another felled by the same cast can
  be removed before it has given its experience and stone ([BATTLE.md](BATTLE.md), "How a battle ends");
- the NPC walk count an interrupted walk never counts down (`src/game/enemy.c`);
- the staff state's arm that never runs (`src/game/player.c`);
- the save page's error code kept from the wrong result (`src/game/save_menu.c`);
- `FindNoteExtension`, which no code calls (`src/game/controller.c`). It returns -1 as soon as a note's extension equals
  a candidate letter, and otherwise does not stop.
- the encounter, MP and agility counters, which count Brian's step before the wall poll (after the pushes out of
  enemies, NPCs and props), so pressing into a wall counts ([BATTLE.md](BATTLE.md));
- an enemy's turn, which ends at its cast, so Brian's turn runs while its spell flies; and a status Brian casts on
  himself, which lasts one turn less than its timer ([BATTLE.md](BATTLE.md));
- spells, which meet the room only through the floor and pass through walls, and whose reach need not match the AI's
  range for them ([BATTLE.md](BATTLE.md));
- the projectile pool's 32 slots, shared by the spells, the status visuals, two item rings, the death burst and the boss
  scripts, whose holders keep pointers into it, so that a spell that outlives its model carries the slot's next effect
  along; boosted Fire Ball Lv3 alone can need 40 ([EFFECTS.md](EFFECTS.md));
- NPCs, which go on walking during messages and passages ([NPCS.md](NPCS.md));
- the 16 voices that music and sound effects share. When none is free, one is taken by the lowest priority (a releasing
  music note's 0 before a held note's or a sound's 5), the oldest first among equals. The shipped songs reach this with
  their release tails (music alone in map 29, cutting tails). And the songs' tracks, each looping at its own period,
  drift apart in four songs ([AUDIO.md](AUDIO.md)).

**Assumptions about the platform.** Right on the N64; a port supplies what each assumes.
- **Addresses in 32-bit words:**
  - the GBI's display lists;
  - the source's raw words that carry addresses;
  - message values, device and DMA addresses held as integers (the scheduler, the audio, `dma_write`);
  - ROM offsets from linker symbols;
  - the Pak manager's framebuffer arithmetic and its address variables.
- **The SDK's integer types** (`long` for 32 bits).
- **The FPU's invalid-operation exception is enabled** (`FPCSR_EV`, set by `osInitialize` and for every thread by
  `osCreateThread`): an invalid operation (0 × infinity, a NaN compared) stops the thread on the N64. A host masks it by
  default and goes on with NaN, so a fault the original stops at runs on ([MOVEMENT.md](MOVEMENT.md)).
- **The cache write-back passes a segment address:** `BuildFrame` writes back `gSegment2Matrices` (0x02000000) for
  0xDA70 bytes, not the frame's address; it works because a length of at least the cache's size (0x2000) writes back the
  whole cache.
- **Big-endian data read in place,** and the fixed RAM layout and its overlay slot (above).
- **Storage read through another type, or past its own end.** All of it works on the N64, because IDO lays out the
  structs and the linker places the variables as the code expects. Ten places go wrong on a host:

  | Where | What it does | What goes wrong, and where |
  |---|---|---|
  | `DrawSpiritSparkle` (`src/game/spirits.c`), the update function of a spirit's particles | takes its particle, a `Dust`, as a `SpiritSparkle`, whose fields stand at fixed offsets | **8-byte pointers:** a `Dust` then has its position 16 bytes further on, so the function moves the particle's texture and display-list pointers instead. Declare it on `Dust` |
  | `ResetSparkleBursts` (`src/game/effects.c`) | clears `gSparkleBursts`, eight slots of 24 bytes, through `SmokeTimer*`, a struct of 24 bytes that ends in a pointer | **8-byte pointers:** its steps are 32 bytes. It clears two slots of the eight, spoils four others and writes twice past the array. Use `SparkleBurst` |
  | `gBrianMovement`, two floats, as a `Vec3f` (`BrianWalkThroughDoor`, `src/game/player.c`) | the third float, his turn at a door, lands in `D_8007A920`, the variable behind it | **any host that places its variables otherwise:** the turn overwrites something else. Make it three floats |
  | `gEnemyStep`, two floats, as an `OddVector` (`SpawnEnemyLandingBurst`, `UpdateBossEffectScript`, `src/game/enemy.c`) | the third, an effect's size, lands in `D_8007C078` | the same |
  | `gSaveRecordBuffer`, 0x68 bytes (`ScanSaveList`, `src/game/save_menu.c`) | a save's record is read into it as 0x80 bytes; the rest lands in `gSaveRecordBufferTail`, and the link here checks that it lies there | the same: read into a buffer of 0x80 bytes |
  | `gSaveNoteName`, 16 bytes (`ScanControllerPak`, `src/game/controller.c`) | `CompareBytes` compares 17, and a note counts as this game's only where the 17th pair differs: the byte behind the name, 0x30 here, and a byte of the stack that nothing writes ([SAVE.md](SAVE.md)) | **every host:** where the two come out alike, no save is recognised. Compare 16 |
  | `gDrawList` and `gTranslucentProps` (`SortMapModels`, `src/game/map.c`) | each is filled past its end into the variable behind it (the defects above) | the same |
  | the packs of maps 28 and 29 (`CreateEncounter`, `src/game/encounter.c`) | they read past their list of four positions into the list behind it ([BATTLE.md](BATTLE.md), "Limits a change must respect") | a host build of the typed records that does not keep their order |
  | `gBrianStatsExp` and `gBrianStatsSpiritLevel` (`src/game/start_menu.c`); `gMammonBaseData` and `gMammonBaseDataAlias` (`src/game/boss.c`) | names that only the linker script defines, inside another object: `gBrianStats.exp` and `gBrianStats.spiritLevel`; `gBossBaseData[7]`, twice | **every host:** nothing defines them. Use the fields and the row |
  | `gSegment2Matrices`, `gSegment2OrthoMtx`, `gSegment2ViewMtx`, `gSegment2LookAtX` and `gSegment2LookAtY` (`UpdateCamera`, `src/game/camera.c`, and everything that draws with a matrix) | segment addresses that only the linker script defines, each the number of a place in the frame's block (`FrameDynamic`): its start, which is also the projection, its second and third matrix and the two halves of its look-at | **every host,** and a matrix of another size moves the places besides (above). Name the fields |

  The rest agree on every target compared, field by field, by Clang: i686, x86_64 (Linux and Windows) and aarch64, with
  the stub.
  - `CameraTarget` and `BossSpawnTransform`, laid out like the head of a `MonsterBattleData`, which the battle's and the
    bosses' cameras take them for; and Brian's and the enemies' `ActorTransform`, which is that head.
  - `SpellFx` and `StatusFxObject`, two views of a `ProjSlot`; `SignRef` and `SignText`, of a `SignSlot` and its
    `SignObject`.
  - `CameraPath`, the head of a `ModelPart`, for `SampleSpline`.
  - `gEnemySpellEffects[18]` to `[21]`, read as one `SpellAnimDef`, of which only the landing stage, `[20]`, is used;
    `gLightColours` as `Rgb32`s; `gSpellOffset` and `gHudVector` as `Coordinates2D`.
  - The base union's two members, which agree up to 0x24. Code that takes any actor reads Brian's stats through the
    monsters' type, so their first field (`BrianData1.monsterType`) has the monsters' name: it is 0, `BODY_ON_GROUND`,
    and has to stay so.

  Reading one object through another's type breaks C's aliasing rules whether the layouts agree or not, so build with
  `-fno-strict-aliasing` where the compiler relies on them.
- **Loaders that do not clear `.bss`:** the title's, the splash and intro's, the epilogue's and the Controller Pak
  manager's. Their state starts as RAM left it; a port clears it.
- **Threads that run at once:** the main thread waits on the audio thread, which runs at a higher priority at each
  retrace. Whenever the save pages close, `MenuLoop` asks for no music and loops on `UpdateSound` until `gMusicPlaying`
  is -1, which `UpdateSound` sets only once `GetMusicSlotState(0)` reports the slot stopped; at the staff credits' end
  `StaffCreditsLoop` spins on `GetMusicSlotState(0)` itself (`FieldLoop` and `EndingLoop` hold the same spin under
  `GAME_STATE_STOP_MUSIC`, which only `EndSequenceScene` sets). A single-threaded or cooperative port must let the audio
  side run there, or it hangs.

  Before the scheduler's threads start, the Controller Pak manager takes its frames from the scheduler's retrace queue
  (`gScheduler.retraceMQ`), which `nnScCreateScheduler` has already tied to the VI's retrace and the reset (pre-NMI)
  events: a runtime must deliver those from the scheduler's creation, not its start.

  The game thread also calls the sound player the audio thread drives: `StopSound` selects a sound and then stops
  whatever is selected, and `PushSoundQueue` stores a request's sound before its scale and pan, which the audio thread
  takes by the sound alone. Only `alEvtqPostEvent`'s interrupt mask separates the two: on the console a retrace would
  have to fall inside a few instructions; a port that runs the threads at the same time must serialise every audio call
  ([AUDIO.md](AUDIO.md)).
- **The SDK's Pak initialisation checks the file system:** this build's `osPfsInitPak` (SDK code kept as assembly) ends
  by calling `osPfsChecker`, so every initialisation that gets past the reads before it (each returns early on an error)
  runs the library's check (and repair) of the Pak's file system, and returns its result. A runtime that reimplements
  `osPfsInitPak` reproduces that or drops it knowingly.
- **Settings that stay from one draw to the next:** the lights, the fog, the environment colour and alpha, the texture
  filter. The game sets them between the draws, and what a thing looks like depends on what was drawn before it: the
  characters' own light, and the opacity of some monsters' see-through parts ([VIEW.md](VIEW.md#what-a-draw-finds)). A
  renderer that batches, sorts or draws each kind by itself must give every draw its settings.
- **The hardware:**
  - F3DEX 1.23 and `aspMain`;
  - the RDP's modes ([VIEW.md](VIEW.md));
  - a 4:3 screen;
  - 4 MB of RAM (the game's C never reads `osMemSize`);
  - the Controller Pak, and the Rumble and Transfer Pak probes at start-up ([PRESENTATION.md](PRESENTATION.md)).

**What the matching build keeps for the compiler's sake.** Forms the original compiler needs to produce the original
code. They are documented and kept: changing them changes the ROM.
- **Calls that do not match the callee's definition** ([DECLARATIONS.md](DECLARATIONS.md), RULE-EXCEPTION R25). Each
  callee is declared in the calling file without a prototype, or not declared there at all:

  | Call | What happens | On a host |
  |---|---|---|
  | `SpellTouch_Landed` calls `SpellTouch_Near()` with no arguments; `SpellTouch_Near` reads two, the spell and its slot | on the N64 they arrive because `SpellTouch_Landed`'s own two arguments, the same spell and slot from `gSpellTouchHandlers`, are still in the argument registers | **it matters:** a host must pass them. `SpellTouch_Landed` then needs the slot too: it receives it but declares only the spell |
  | `SpellEffect_Damage` tests `DamageEnemy`'s result (a `u16`) through an implicit `int` | the result arrives zero-extended | **it can matter:** the high bits of a 16-bit return are not defined on x86_64, so the test may see them |
  | `SpellEffect_InstantKill` calls `DamageBrian` with four arguments, and it takes three | the extra one is ignored | harmless on common hosts |
  | `ClearHitMaskBit` is called with four arguments and takes one | the extra ones are ignored | harmless |
  | `StartBrianDodge` is called with the caster and takes nothing | ignored | harmless |
  | `UpdateLightDirections` is called with the lights, left in place for `SetupLights`, and takes nothing | ignored | harmless |
  | `StepLightAnim` is called with a second argument it does not take | ignored | harmless |
  | `SwitchMusic(bgm)` is called with no argument by `ChangeMusicIfIdle` | nothing calls `ChangeMusicIfIdle`, and no path reaches `SwitchMusic` | not reached |

- **Table entries whose functions take other parameters than the table's type,** in C with a cast in the table:
  - the item use handlers take two of the four arguments `UseItem` passes (C);
  - `SpellTouch_Landed` takes one of the two that `gSpellTouchHandlers` passes (C, a cast in the table);
  - three of Brian's state handlers take the `MonsterBattleData` that begins with the transform (`StaffSwing`, `Cast`,
    `UseItem`; C);
  - the scheduler's thread entries take an `NNSched*` for the `void*` (C).

  Harmless on the N64 and on common hosts, though undefined in C. A target that checks an indirect call's signature,
  such as WebAssembly, traps on the entries whose argument counts differ (the item use handlers, `SpellTouch_Landed`),
  not on those that differ only in pointer types. WebAssembly's linker also turns a direct call with the wrong number of
  arguments (the calls above) into a stub that traps. These follow from WebAssembly's rules and were not tried.
- **The `.bss` order pads** (`BSS_ORDER_PAD`; off with `NO_BSS_ORDER_PADS`; [DECLARATIONS.md](DECLARATIONS.md)) and
  **seven matching hacks** (off with `NO_MATCHING_HACKS`: in `PollModelInstance`, `ScanControllerPak`,
  `StaffCreditsLoop`, `UpdateStatusVisuals`, `TitleScreen_DrawMenu`, `Intro_DrawScene` and `Epilogue_DrawScene`).

**Hazards only on a host.** Not faults on the N64.
- **Calls through mismatched function types,** and the two calls whose behaviour a host can change, above.
- **Pointer differences and sizes narrowed to 32 bits** (13): in range for this game's data.
- **Static display lists** cannot be constant on a 64-bit host (above).
- **The size of a matrix** where `long` has 64 bits (above).
- **Storage read through another type, or past its own end:** ten places, listed above under "Assumptions about the
  platform".

Not hazards: five reads a compiler flags as possibly uninitialized are false positives, since no path reaches them
unset:
- `dir` in Brian's spell input (the enclosing test guarantees one of the four buttons);
- `err` in `OpenSaveMenu` (every way into the save menu sets the flag that sets it);
- `t` in `src/game/lighting.c` (its condition always holds);
- `pushX` and `pushZ` in the camera's push (the two branches cover every value but NaN, which would leave them unset on
  the N64 too).

Two unset locals that `-Wall -Wextra` does not name (clang's opt-in `-Wconditional-uninitialized` does) are latent
hazards, listed above: `anim` in `StartDoorAnimation` and `UpdateDoorAnimations` (a door of kind 10 or 11) and `k` in
`DrawSaveList` (a save from a place the list does not name).

## Another decompilation of this game

- **The code is the same.** Acranon/eltale-decomp (CC0) has C for every function of this game. Compiled with IDO 5.3 and
  its own flags, its C gives this ROM's code function for function (877 functions), and its stated data matches this
  ROM's (checked at its commit 2f24c69).
- **The ROM files differ.**
  - Its build expects a ROM whose SHA-1 is `50ea6c3d4de4b68b3c9b77524d8177066b9f36e7`, and so does its PC port,
    Acranon/eltale-pc-port, which carries no licence.
  - This source's ROM is `4161b5c100ec82b0241b20ca8f81366e23564ccb`, the No-Intro dump of Eltale Monsters (Japan).
  - Both are 16 MiB. None of the variants tried turns one into the other: the three byte orders, the ROM trimmed or
    re-padded (with zeros, the open-bus pattern or a mirror), and five common header edits. Neither project publishes
    which bytes differ.
- **So the two projects' code is known to match; their ROM images are not.** Both builds take the header, the boot code,
  the assets and the padding from the user's ROM, and each refuses the other's dump unless its checksum is edited. Check
  data taken from the other project's extraction against this ROM.

## The non-matching configuration

`./configure --non-matching` builds the game with C in place of the seven functions the original build keeps as
assembly. Each holds equivalent C beside its `GLOBAL_ASM` line (`#ifdef NON_MATCHING` ... `#else`, the pragma,
`#endif`), and this configuration compiles the C. Its ROM is not the original's: the build writes its boot checksum
(`tools/n64crc.py`) and does not check it against the original's SHA-1. Plain `./configure` builds the original ROM,
byte for byte, as before; the equivalent C counts as assembly in every figure.

| Function | Its C against the original's code |
|---|---|
| `Epilogue_Update` (the epilogue's frame) | the original's instructions |
| `Epilogue_PlayScene` (its scene player) | 426 instructions, as the original's; the loop's slot pointer and index in each other's saved registers, the list index's address kept for the end |
| `Epilogue_DrawBackdrop` (its scrolling backdrop) | 817 instructions where the original has 815: its match needs two constructs that act only on the register allocation, which stay out |
| `Intro_PlayScene` (the intro's scene player) | 628 instructions, as the original's; its saved registers given out differently |
| `Intro_AskNoPak`, `Intro_AskOtherPak` | two instructions fewer each: the frame (0x38 bytes where the original's 0x170 keeps the image pointer in memory) |
| `ControllerPakMenu` | the original's instructions but for one store's place, before a call's arguments in the original, in its delay slot here |

The C holds the original's storage: what the original's functions keep as statics are their statics again (the original
build defines that storage at file scope, for the assembly), and the four units' .data and .rodata are the original's
byte for byte. The layout moves only where code or storage changed size. The epilogue's data keeps its addresses. In the
intro overlay the code after the first question lies 8 bytes lower and everything after the second 0x10 lower, since
each question is two instructions shorter. The questions' .bss lies 0x140 lower: the scene player's 0x12C bytes that no
code addresses are left out of its C, so the scene unit's .bss is 0x130 shorter. The overlay's loader does not clear its
.bss, and each question reads its last stick direction before writing it, on its first frame: the two builds read that
byte at different addresses, whatever RAM holds there (an emulator that zeroes RAM gives both 0).

**How it is checked.** A non-matching ROM differs from the original only in the units that hold these functions: a
comparison of the two builds' ROMs (the project's own tool, not part of this repository) finds every byte of every input
section outside those units unchanged or a word relocated to its moved target. The project's checks compile the
equivalent C, compare its code with the code that was validated and link the game with it. At run time, in ares, the two
builds were run through the same paths and compared checkpoint by checkpoint:
- the Controller Pak manager's seven scenarios;
- the intro from power-on to the title, and again with START pressed at its scene's frame 1,500;
- its two Controller Pak questions (the scan's result replaced by "no pak" and by "another accessory"), each answer
  taken;
- the epilogue from the last boss's defeat to its end;
- the backdrop, which play never reaches, under forced state set alike in both builds (the scene's frame moved on to
  3,950, later the backdrop's own count to 9,880): through its fades, its second picture, its scroll's stop and its call
  that fades the music out.

Every checkpoint compared equal, the backdrop's one band aside (below): the state words, the screenshots by their
pixels, and the display lists byte for byte or, where the intro's data lies lower in the non-matching build, word for
word as the same symbol and offset. The backdrop's strips take their texels from the address that its out-of-range table
entries give (0xF83EFFFF, two of the painting palette's colours). Over five runs, three of the original and two of the
non-matching build, one band of them came out in one of two forms from run to run, each form seen in both builds. Every
display list, every state word and the music's fade step stayed identical. The emulator harness is the project's own,
not part of this repository.

**For a port:** this is the C of the game's last seven functions. A host build that defines `NON_MATCHING` compiles all
of the game's functions from C, the SDK aside; the hand-written boot entry is assembly by design, and some data is still
included from the ROM in assembly blocks ("The code and data not in C", above).

## Limits

- Nothing has run on a host. The recompiled C and the source have been parsed by a compiler; neither has been linked or
  run.
- Two calls whose behaviour a host build can change: `SpellTouch_Near`'s arguments and `DamageEnemy`'s result read
  through an implicit `int`. They are documented, not changed.
- The seven game functions the original build keeps as assembly have equivalent C (the non-matching configuration); the
  boot entry is assembly by design. Some data is defined only in assembly or included from the ROM in assembly blocks.
- On a 64-bit host the typed asset sources need a GBI with host pointers and wider raw words.
- The findings above are listed, not fixed. The latent ones are reached by no shipped data or path.
- libultra's layer ([PLATFORM.md](PLATFORM.md)) and the two microcodes are replaced, not described here.
- Paths no run has seen: the system pages' known limits name them.
- The ROM difference with the other decompilation is not localised.
- Data no reader is found for ([MAPS.md](MAPS.md), "Limits"; [EFFECTS.md](EFFECTS.md), "The art"): the shared blocks'
  collision meshes no geometry names, four pictures no list loads and segment 1's quad, and in the spell bank an effect
  model no table names (its texels Quest 64's ring texture, which this game's rings replaced), a mesh of six quads and
  16 end-command words; all of them Quest 64's bytes. Every search of this game finds no reference, and a read watch saw
  none of the collision meshes read in one room per block (a CPU watch cannot see the RSP draw the pictures, the quads
  or the effect model). A port that loads the blocks and the bank as they are keeps them; one that rebuilds them from
  their records can leave them out, at the risk of a reader on a path no run or search has covered. The decomp types the
  collision meshes and keeps the rest raw: the spell bank's lists and vertices as raw records whose vertex addresses are
  names, so they follow a change of the bank's layout.

## How this was checked

- **The recompiler:** N64Recomp 598ce20 (MIT) over the ELF this source builds, its ROM the original (SHA-1
  `4161b5c1...`). The run takes `tools/n64recomp.toml` only. Its output was compared function by function between runs,
  and parsed by Clang with N64Recomp's `include/recomp.h`. The counts of main's functions are the ELF's (its function
  symbols in `.main`).
- **The compiler:** Clang 19.1.7 on Debian 13.
  - Each unit: `clang -fsyntax-only -std=gnu89 --target=<i686|x86_64>-linux-gnu -ferror-limit=0`.
  - With the build's defines,
    `-D_LANGUAGE_C -D_FINALROM -DF3DEX_GBI -DWIN32 -DNDEBUG -DNO_MATCHING_HACKS -DNO_BSS_ORDER_PADS`, and its include
    paths, `-I . -I include -I include/2.0I -I include/2.0I/PR -I build/include`.
  - With warnings for portability: `-Wall -Wextra`, the pointer and integer conversions, the uninitialized reads, the
    prototypes, and the function-type casts.
  - The game's units are `src/**/*.c`. The shared `src/overlays/scene2d.inc.c` is compiled as part of the units that
    include it. The asset sources are `assets/**/*.inc.c`, after `./configure`.
  - Diagnostics counted once per file, line and message.
  - The layouts: `_Static_assert` over `offsetof` for each target.
- **The census:** the build's splat configuration, each span sorted by its type, the whole ROM counted once (where
  several entries share a start, the one that holds the bytes).
- **The defects:** read in the source at the places named. The system pages say which were also seen in ares.
