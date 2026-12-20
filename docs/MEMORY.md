# Memory: what is in RAM, where and when

[Documentation](README.md) · Storage and memory

The game runs in the N64's 4 MB of RAM (0x80000000-0x80400000); it does not use the Expansion Pak. This page gives the
layout as the original game uses it: what each region holds, what loads it, in which modes it is live, which regions
share RAM, and where RAM is unused. It also covers how this source places the regions from one definition, what the
build checks, and how far a modified build can grow each region.

**Where to find the rest.** The systems that fill the regions have their own pages: [MAPS.md](MAPS.md),
[NPCS.md](NPCS.md), [BATTLE.md](BATTLE.md), [INTERFACE.md](INTERFACE.md), [AUDIO.md](AUDIO.md),
[GAME_FLOW.md](GAME_FLOW.md). To load data of your own into an unused range: [NEW_FILES.md](NEW_FILES.md).

**On this page:** [The definition](#the-definition) · [The map](#the-map) · [Loading](#loading) · [Unused
RAM](#unused-ram) · [Growing a region](#growing-a-region) · [The checks](#the-checks) · [For a port](#for-a-port)

## The definition

`tools/memory_layout.tsv` is the layout's one definition. It has a row per region, with:
- its start: an address, `after <segment>` (that segment's RAM end rounded up to 16), or `at <symbol>`;
- its size and its bound;
- its occupants: the segments that share it, one at a time;
- the code's names for its start;
- whether the build places it (`managed`), the modes it is live in, its loader and a note.

`tools/memory_layout.py` reads it:

- at `./configure` (`rewrite eltail.ld`): every occupant of a managed region that follows a segment is linked at
  `ALIGN(<segment>_VRAM_END, 16)`;
- before the link (`ld memory_layout.ld`, a generated fragment last on the link line): each managed region's start
  (`ram_<region>`), the code's names for it, and the asserts: each occupant at its region's start, its loaded bytes and
  its RAM end at or below its bound (`<segment> has outgrown its region, <region>: it would reach <bound>`);
- after the link (`check`): every region, managed or not, against the link map: its occupants at its start, its extent
  within its bound, its names at its start, and no two regions that are live in the same mode overlapping. The ROM and
  the asset catalogue depend on the result (`build/memory_layout.ok`);
- `table` prints the regions as a link map places them.

The yaml's `vram:` stays the address each segment is extracted and named at (the original's); the link address comes
from the definition. In the original layout the two are equal, which the byte gate proves. The C names a region's start
by the definition's name, never by a number: `gNpcFileBuffer`, `gMonsterFileBuffer`, `gShannonActorData`, `gBossVAddr`,
`gInventoryPalette`, each declared in the header of the module that uses it.

A link file's assignment (`undefined_syms.jp.txt`, `undefined_syms_auto.txt`) overrides an object's own symbol of the
same name, without a warning. A name a record defines must not also be fixed there as a number. If it is, the original
build still matches, but a build that moves the record leaves the name, and every use of it, at the old address.

Names that splat lists from the assembly listings of functions now in C are given by name in `undefined_syms.jp.txt`
(`D_803AB48C = gBossTalkRadii - 4;`), so that they follow too: splat still writes their numbers into
`undefined_syms_auto.txt`, which comes first on the link line, and the later assignment by name wins.

`check` fails a name whose last assignment is a number inside a managed region, so a reordered link line, or a number
left for a record that now defines its name, stops the build. It also fails a name given as an offset from the start of
a region that holds linked segments (`gMonsterFileBuffer + 0x6984`): the segments' insides can change, so a name is
given by the record that holds it (`gBossBaseData + 0x188`). A plain buffer's start plus an offset is right
(`D_803AC660 = gInventoryPalette + 0x200`).

## The map

The original link, region by region (`memory_layout.py table`). Live: the modes in which the region holds what the game
uses (`town`: an NPC area is loaded; `encounter`: a monster set; `boss`: a boss file; `boot`: the Controller Pak
manager's phase, which `mainproc` runs before `InitGraphics` and `InitBrian`; `game`: every mode but boot; `always`:
every mode). The Start menu opens over the field, so the check takes a region live in `menu` as live with every region
live in field, town, encounter or boss.

| RAM | Region | Live | Loaded by | What |
|---|---|---|---|---|
| 0x80000400-0x80095AF0 | `main` | always | IPL3, the boot entry | main's code, data and `.bss` |
| 0x80095AF0-0x800995C0 | `segment1` | game | `InitGraphics` | segment 1's shared lists and textures |
| 0x800C0000-0x800EBA00 | `spell_bank` | game | `InitGraphics` | the spell bank (`gEffectsBlock`) |
| 0x80100000-0x80107300 | `pak_manager` | boot | `mainproc` | the Controller Pak manager, run at every boot before the scheduler starts |
| 0x80100000-0x8010FE00 | `gameplay_common` | field, town, encounter, boss, menu, ending, credits | `LoadMap` | the block every map uses; the maps follow it ([MAPS.md](MAPS.md)) |
| 0x801C0000-0x801D87E0 | `event_blob` | menu, ending, credits | `EndingLoop`, `StaffCreditsLoop`, `DrawMapPage` | `gEventBlob`: the ending's data, the staff credits' data, or the Map page's image file on show |
| 0x801E0000-0x801F0B10 | `field_shared` | field, town, encounter, boss, ending, credits | `LoadMap` | the block maps 3, 5, 7 and 12 use |
| 0x801F8000-0x801FFA70 | `region_block` | field, town, encounter, boss, ending, credits | `LoadMap` | the map's region block |
| 0x80200000-0x8024B000 | `pak_framebuffers` | boot | `ControllerPakMenu` | the Controller Pak manager's two frame buffers (`gPakMenuFrameBuffers`) |
| 0x80200000-0x80204900 | `brian_anim` | field, town, encounter, boss, ending, credits | `LoadBrianAnimation` | the animation Brian plays |
| 0x80206000-0x8020C0D0 | `brian_model` | game | `InitBrian` | Brian's model |
| 0x8020C0D0-0x80277090 | `mode_overlay` | title, intro, epilogue | the three overlay loaders | the overlay slot: the title, splash and intro, or epilogue overlay |
| 0x8020C0D0-0x8020E6F0 | `held_objects` | town, boss, ending | `LoadNPCArea` | the NPC areas' held objects, in the overlay slot |
| 0x8020E6F0-0x8026E340 | `npc_file` | town, boss, ending | `LoadNPCArea` | `gNpcFileBuffer`: an NPC area's file, right after the held objects |
| 0x8020E6F0-0x80295AB0 | `monster_file` | encounter | `LoadMonsterSet` | `gMonsterFileBuffer`: the area's monster set |
| 0x802A0000-0x802A7BC0 | `shannon_actor` | town, boss, ending | `LoadNPCArea` | `gShannonActorData`: Shannon's block |
| 0x802A7BC0-0x802BB4D0 | `boss_file` | boss | `LoadMapBoss` | `gBossVAddr`: one boss file, right after Shannon's block |
| 0x802DA800-0x80300000 | `depth_buffer` | always | | the depth buffer, 320 x 240 x 16 bits |
| 0x80300000-0x80301000 | `rsp_dram_stack`, `rsp_yield_buffer` | always | | the RSP task's DRAM stack and yield buffer |
| 0x80301000-0x8031C5A0 | `frames` | always | | the two frames' display lists and matrices (`gFrames`) |
| 0x8031C5A0-0x803245A0 | `gfx_fifo` | always | | the graphics microcode's FIFO buffer |
| 0x803245A0-0x80332DB0 | `font_sheet`, `text_palettes` | always | `loadTextTextureAndPal` | the text font's glyph sheet and palettes |
| 0x80332DB0-0x8039ADB0 | `audio_heap` | always | `alHeapInit` | libaudio's heap (`gAudioHeapMemory`, 0x68000 bytes) |
| 0x8039ADB0-0x803AC460 | `resident_bank` | game | `InitGraphics` | the resident bank (segment `cutscene_bank`): the HUD's art and records, the item records and texts, the bosses' data |
| 0x803AC460-0x803AC860 | `inventory_palette` | field, town, encounter, boss, menu | `Inventory_Init` | `gInventoryPalette`: the item icons' two palettes, right after the bank |
| 0x803B5000-0x80400000 | `framebuffer0`, `framebuffer1` | always | | the two framebuffers, 320 x 240 x 16 bits each |

The ranges are each region's extent: from its start to the end of its largest occupant, or its size for a buffer.

### RAM shared over time

- **0x80100000**: the Controller Pak manager at boot, then `gameplay_common` in play.
- **0x80200000-0x8024B000**: the Controller Pak manager's frame buffers at boot; from `InitBrian` on, Brian's animation
  and model, the overlay slot and the held objects, the NPC files and the monster sets.
- **0x801C0000** (`gEventBlob`): the ending's data, the staff credits' data, or one of the Map page's image files while
  the Start menu shows it.
- **0x8020C0D0, the overlay slot**: the title, the splash and intro, or the epilogue overlay (code, data and `.bss`),
  each linked there; in play, the held objects.
- **0x8020E6F0**: an NPC area's file (towns, boss rooms, the ending's scenes) or a monster set (areas with random
  battles). `LoadNPCArea` is not called while a set is loaded, and no run saw the two together.

Live together, and held apart by the check: the held objects, an NPC file, Shannon's block and, in a boss room, the boss
file. In Guilty's room all four are loaded at once.

## Loading

- **Boot.** IPL3 copies the megabyte after the ROM's header (from 0x1000: main's code and data) to 0x80000400. That copy
  also puts `main_tail` (ROM 0x70550-0x71920, the SDK's `.rodata`) right after main's data, at 0x8006F950, where the
  code reads it. The linker places its symbols at 0x80095AF0 (`main_tail_VRAM`, after main's `.bss`), so a RAM image
  built from the ELF's section addresses puts it in the wrong place (`eltail.jp.yaml` models the run-time copy as
  `main_bss`).

  The boot entry (`asm/entry.s`) clears main's `.bss` from `gBootStack` (0x80070D20) to its end (0x80095AF0), which
  leaves that copy as it is, and starts the threads ([ARCHITECTURE.md](ARCHITECTURE.md)).

  The first DMAs after power-on, in order: the sequence bank's header and both bank files into the audio heap
  (0x8037B600-0x80380250); the Controller Pak manager to 0x80100000; the text palettes; the font sheet (0x803245A0);
  segment 1; the spell bank (0x800C0000); the resident bank (0x8039ADB0). Then the outer loop's set-up loads Brian's
  model (`InitBrian`), the item icons' palettes (`Inventory_Init`) and the text palettes and the font sheet again
  (`loadTextTextureAndPal`), and the first mode loads the intro overlay.

  Samples stream into the heap's DMA buffers while sounds play: 31 buffers of 0x500 bytes, 0x8035DD40-0x80367840,
  allocated one after another by `__amDmaNew` (read in ares; the 32nd has no memory, [AUDIO.md](AUDIO.md)).

  With no input, the original reaches the title about 132 s after power-on in emulated time (counted in video retraces,
  60 a second), after about 2,060 DMAs. Sixty-one of them bring in game code and data, in 16 reads: the text palettes
  and the font sheet are read twice, the sequence bank three times (its header in two, then the opening song), and a
  read of more than 0x4000 bytes is moved in pieces of that size (`dma_write`). The rest are audio-sample transfers into
  those buffers (measured in ares; the title's retrace and the sample count differed by one between two runs with
  different Vulkan drivers).
- **In play.** `LoadMap` loads `gameplay_common` when `gCurrentMap` is -1, and on a map change the map, `field_shared`
  where the map uses it and the region block ([MAPS.md](MAPS.md)). Entering a submap without random battles,
  `LoadNPCArea` loads the held objects, the area's file and Shannon's block ([NPCS.md](NPCS.md)); a battle area's
  monster set comes from `LoadMonsterSet` ([BATTLE.md](BATTLE.md)); a boss room's file goes to `gBossVAddr`
  (`LoadMapBoss`, from `FieldLoop`). `Inventory_Init` copies `item_icon_palettes` to `gInventoryPalette`. The event
  blobs come from the ending's, the staff credits' and the Map page's loaders.
- **One allocator.** libaudio's heap (`gAudioHeap` over `gAudioHeapMemory`) is the game's only allocator, and only the
  audio code uses it. 321,440 of its 425,984 bytes are allocated at start-up, and in the run that tracked it (power-on,
  a new game, Melrode, Guilty's room) no more were allocated afterwards. Everything else is placed by the link or loaded
  by DMA to a fixed address.

## Unused RAM

This was measured on the original game in two ways. **Statically:** no code site builds an address in these ranges. The
data words that hold such a value are pixels and record fields by coincidence: two pixels of two CI8 images in the first
range, three pixels in two of sky 0's CI8 textures in the second, one field of monster set 0's records in the heap's
top. **At run time, in ares:** every DMA was logged, and a canary pattern was written into each of the first three
ranges from the first frame; the heap's top was read from the heap's own cursor. The last row rests on the layout alone:
no run watched it.

| RAM | Bytes | Where |
|---|---|---|
| 0x803AC860-0x803B5000 | 34,720 | above the inventory palette, below framebuffer 0 |
| 0x802BB4D0-0x802DA800 | 127,792 | above the largest boss file (Mammon's), below the depth buffer |
| 0x80295AB0-0x802A0000 | 42,320 | above the largest monster set (set 1), below Shannon's block |
| 0x80381550-0x8039ADB0 | 104,544 | the audio heap's top, never allocated in the run that tracked it (part of the heap: other data cannot use it unless the heap shrinks) |
| 0x800995C0-0x800C0000 | 158,272 | above segment 1, below the spell bank: the room main's code and data grow into, with segment 1 moving up behind them (the link stops a build whose segment 1 reaches the spell bank). Nothing in the table above is loaded there. A modified build's own blocks stand there too, behind segment 1 ([NEW_FILES.md](NEW_FILES.md#in-ram)) |

The runs, all in ares:
1. power-on with no input, through the intro to the title and more than 10 s past it;
2. with the controller and recorded RAM writes (a new game, items given, warps): a new game, the Start menu's pages, the
   item menu, Melrode, the field and a random battle, Guilty's room, speech and fight, the ending's scenes, the epilogue
   and five minutes of the staff credits;
3. the Controller Pak manager's menu, a save at an inn and its load, random battles with up to 15 spells cast in one and
   boosted spells in another, every submap of the 36 maps entered once, all eight boss rooms entered with their boss's
   file loaded, and the start of a fight with Nepty (her speech, one of her spells and two casts of Brian's).

In none of them did a DMA reach a range, and every canary held (in the third group they were written into all four
ranges). The heap's cursor did not move in the run of the first two that tracked it (four checkpoints: power-on, a new
game, Melrode, Guilty's room), nor in those of the third. In the first two groups the frames were swapped to the two
framebuffers only, and the display lists set colour images only on the framebuffers and the depth buffer (which each
frame clears as a colour image).

Not covered: the rest of Nepty's fight, the other six bosses' speeches and fights, the manager's deletions and repairs,
and play beyond the entrance in most maps. The ranges are shown unused in the runs, not in the whole game. Together with
the static scan, the runs are the evidence that the space a region grows into is free.

## Growing a region

A managed region can change size. What follows it moves, and the link stops a region that would pass its bound. The
three regions that filled their RAM in the original:

- **The resident bank** (segment `cutscene_bank`, 0x8039ADB0, 71,344 bytes, loaded once at boot). Every byte comes from
  typed sources: the HUD's art and records (one unit, `assets/interface/hud/hud_data.records.inc.c`), the item records
  and texts (`assets/interface/items/items.textrecords.inc.c`), the boss tables (`src/actors/boss_tables.c`,
  `src/actors/boss_anims.c`), the bosses' data and texts (`assets/actors/bosses/boss_data.records.inc.c`,
  `assets/text/boss_texts.textrecords.inc.c`). The only exceptions are the runs nothing refers to, which stay raw. A
  record, text or image of another size moves everything after it in the bank. The inventory palette follows the bank's
  end (`after cutscene_bank`). Bound: framebuffer 0; room: 34,720 bytes. Shown in builds from clean clones:
  - An item description given a longer second line moves the bank's later records and the palette by 16 bytes. In ares
    the item menu shows the longer text, and Guilty's room, speech and fight run as in the original.
  - 16 bytes added before the HUD's records move every HUD record, list and image after them. The HUD and the item menu
    draw exactly as the original's (identical screenshots).

  Every reference follows.
- **The held objects** (`npc_held_objects`, 0x8020C0D0, 9,760 bytes). A change of size moves the NPC area files
  (`after npc_held_objects`). The monster sets stay at 0x8020E6F0, since the two are never loaded together. Bound:
  Shannon's block (0x802A0000) for the NPC files; room: 203,968 bytes above the largest file, `npc_blob_0`. A build with
  the held objects 16 KB longer links the area files 16 KB higher and places the NPCs as the original does. The held
  objects share the overlay slot with the three mode overlays, which are not live with them.
- **Shannon's block** (`shannon_actor`, 0x802A0000, 31,680 bytes). A change of size moves the boss buffer and the eight
  boss files (`after shannon_actor`). Bound: the depth buffer; room: 127,792 bytes above Mammon's file. A build with the
  block 8,192 bytes longer links the boss files at 0x802A9BC0 and plays Guilty's room as the original does. At 0x20000
  bytes longer the link stops ("boss_mammon has outgrown its region"); at exactly 127,792 bytes it links.

The monster sets start at a fixed address and are bounded by Shannon's block: 42,320 bytes above set 1. Not placed by
the definition: main, segment 1 and the spell bank (their own chain), the maps' chain ([MAPS.md](MAPS.md)), Brian's
model, the overlay slot's start (the overlays are linked there), and the fixed buffers from the depth buffer up. The
whole layout stays below 4 MB.

## The checks

The original build is the byte-identical ROM: its gate, plus the definition's asserts and its post-link check. A
modified build has the asserts and the check. They prove that every region lies at its start and within its bound, that
no two live regions overlap, and that no name in a managed region is fixed by a number or by an offset from a region's
start. They do not prove that every reference to a moved record followed it. That holds when every pointer in the data
is the name of what it leads to (the typed sources write them so) and no name is fixed by a number (above). The modified
builds behind this page were checked by comparing their link map (`build/eltail.jp.map`) and ROM with the original's:
every symbol moved exactly as the section or region that holds it, and every changed word was a moved symbol's address.

## For a port

The layout is the N64's: KSEG0 addresses, 32-bit pointers in data and display lists, textures and palettes on 8-byte
boundaries (the RDP loads 8 bytes at a time), fixed framebuffers and a fixed depth buffer that the video interface and
the RDP read, and one heap sized for libaudio. A native port replaces the fixed buffers and the DMA loads with its own
allocation; the definition says what each region holds, when, and how large it can be ([PORTING.md](PORTING.md)).

An image's type in the source does not always say that it stands on such a boundary. Most images are units of their own:
they are declared in the type they are drawn in (`u16` for most, or `u8`), and the linker script places them. An image
stored in a records file or a C unit ([ASSETS.md](ASSETS.md), "PNG-backed arrays") is a `u64` array where the
declaration has to hold the boundary; otherwise it is `u8`, `u16` or `u32`, and what comes before it decides where it
starts. In the original, two groups start 4 bytes past a boundary: the flames' art ([EFFECTS.md](EFFECTS.md)), and three
items of the Controller Pak manager, which the CPU draws.
