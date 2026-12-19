# The ROM, block by block

[Documentation](README.md) · Storage and memory

This page says where things are in the original Japanese ROM, which function loads each part and where it goes in RAM. It
is a starting point for reading the code that uses the game's data, or for writing a tool that reads the ROM. It
describes the ROM this repository builds (SHA-1 `4161b5c100ec82b0241b20ca8f81366e23564ccb`, 16 MB).

Offsets are ROM offsets in hex, ends exclusive; RAM addresses are the CPU's. Block and segment names are those of the
splat configuration, `eltail.jp.yaml`, whose comments also give the range of every segment inside a block (and a
name for each map, monster set, boss file and item icon); this page does not repeat them. Each bound but one is stated
by the game's own code or data: a DMA call with constant operands, a row of a pointer table, the boot copy, or the
data's format and content (the cartridge header, fill bytes up to the next block). The exception is 0x70550, where the
splat configuration ends the `main` segment. "Loaded by" names the function that makes the call, so every row can be
checked against the C.

**On this page:** [Blocks](#blocks) · [Pointer tables](#pointer-tables) · [Code outside the C](#code-outside-the-c) ·
[What the code reads](#what-the-code-reads) · [Open questions](#open-questions) · [Limits](#limits)

## Blocks

| ROM | Bytes | Block | Holds | Loaded by | RAM |
|---|---|---|---|---|---|
| 0x0-0x1000 | 4,096 | `header`, `boot` | cartridge header and IPL3 boot code | the console's boot ROM |  |
| 0x1000-0x70550 | 456,016 | `main` | the game's main image: the CPU code (to 0x4C580: the boot entry, the 40 C units, the SDK library), the RSP microcode text, then `.data` and `.rodata` | IPL3, at boot | 0x80000400 (`entrypoint`) |
| 0x70550-0x71920 | 5,072 | `main_tail` | the rest of the image: libultra `.rodata`, then the F3DEX 1.23 and audio microcode data. The splat configuration ends the `main` segment at 0x70550; the boot copy does not stop there | IPL3, at boot | 0x8006F950 |
| 0x71920-0x753F0 | 15,056 | `segment1_gfx` | RSP segment 1 (`gSegment1Data` points at it): shared display lists and textures, the sky records' lists among them | `InitGraphics` (`src/system/main.c`) | 0x80095AF0 (`gSegment1Gfx`) |
| 0x753F0-0x851F0 | 65,024 | `gameplay_common` | gameplay common block, loaded whenever no map is loaded (`gCurrentMap` is -1), as at the start of play or after a respawn | `LoadMap` (`src/world/map.c`) | 0x80100000 |
| 0x851F0-0xC8DE0 | 277,488 | `interiors_common` | interiors common block, loaded for the interior maps 13-25 (map header flag 2); those maps' blobs load after it, at 0x801539F0 | `LoadMap` (`src/world/map.c`) | 0x8010FE00 |
| 0xC8DE0-0xEF280 | 156,832 | `region_blocks` | 6 region blocks, `region_0`-`region_5`; a map's header picks one (`regionBlock`) | `LoadMap` (`src/world/map.c`) | by `gRegionBlocks` row |
| 0xEF280-0x3E1090 | 3,087,888 | `maps_outdoor` | map blobs 0-12, the outdoor maps (`map_00`-`map_12`) | `LoadMap` (`src/world/map.c`) | by `gMapTable` row |
| 0x3E1090-0x3F1BA0 | 68,368 | `field_shared` | shared field block, loaded with maps 3, 5, 7 and 12 (a switch in `LoadMap`); no map table row owns it | `LoadMap` (`src/world/map.c`) | 0x801E0000 |
| 0x3F1BA0-0x869620 | 4,684,416 | `maps_interiors_dungeons` | map blobs 13-35: the interiors 13-25, then the forests and dungeons 26-35 | `LoadMap` (`src/world/map.c`) | by `gMapTable` row |
| 0x869620-0x86F6F0 | 24,784 | `brian_model` | Brian's model | `InitBrian` (`src/actors/player.c`) | 0x80206000 |
| 0x86F6F0-0x871D10 | 9,760 | `npc_held_objects` | loaded with every NPC area into the overlay area: display lists and textures, not code; the NPC blobs' models take textures from it. The name is Quest 64's label for its same-size file | `LoadNPCArea` (`src/actors/npc_enemy.c`) | 0x8020C0D0 |
| 0x871D10-0xA70350 | 2,090,560 | `npc_blobs` | 7 NPC model blobs, `npc_blob_0`-`npc_blob_6`, one per NPC area (`gNpcBlobs`): the characters' models and their names, loaded to `gNpcFileBuffer`, right after the held objects (in the original layout the address the monster sets' `gMonsterFileBuffer` shares; a build that grows the held objects moves it) | `LoadNPCArea` (`src/actors/npc_enemy.c`) | 0x8020E6F0 |
| 0xA70350-0xA77F10 | 31,680 | `shannon_actor` | an actor loaded with every NPC area (`gShannonActorData`); the name is Quest 64's label for its same-size file | `LoadNPCArea` (`src/actors/npc_enemy.c`) | 0x802A0000 (`gShannonActorData`) |
| 0xA77F10-0xCC2280 | 2,401,136 | `monster_sets` | 6 monster sets, `monsters_0`-`monsters_5` (`gMonsterSets`), picked by the submap's area: base data, AI options, names and models | `LoadMonsterSet` (`src/actors/npc_enemy.c`) | 0x8020E6F0 (`gMonsterFileBuffer`) |
| 0xCC2280-0xD2E2F0 | 442,480 | `boss_files` | 8 boss files, one per boss number (`gBossFiles`): each boss's model | `LoadMapBoss` (`src/actors/boss.c`) | 0x802A7BC0 (`gBossVAddr`) |
| 0xD2E2F0-0xD384B0 | 41,408 | `dialogue_bank` | dialogue and sign text: NPC messages from the start of the bank, signs' names and messages from 0xD37700 | `StartNPCText` (`src/actors/npc_enemy.c`), `LoadSignText` (`src/world/signs.c`) | 0x8007B430 (`gTextBuffer`), 0x8007B8E0 (`gSpeakerName`) |
| 0xD384B0-0xD388B0 | 1,024 | `item_icon_palettes` | item icon palettes: colour and grey, 256 RGBA5551 colours each | `Inventory_Init` (`src/interface/hud_items.c`) | 0x803AC460 (`gInventoryPalette`) |
| 0xD388B0-0xD3A8B0 | 8,192 | `item_icons` | item icons, 16x16 CI8, 0x100 bytes per slot; the slot is the item ID. 32 slots fit before the next block (the code states no count); slots 26-31 are all zero | `ItemMenu` (`src/interface/hud_items.c`) | 0x8008C1B8 (a cache of eight icons) |
| 0xD3A8B0-0xD3A930 | 128 | `text_palettes` | text palettes (0x80 bytes) | `loadTextTextureAndPal` (`src/interface/text.c`) | 0x80332D30 (`gTextPalettes`) |
| 0xD3A930-0xD490C0 | 59,280 | `font_sheet` | the font sheet (its palettes are the block before) | `loadTextTextureAndPal` (`src/interface/text.c`) | 0x803245A0 (`gFontSheet`) |
| 0xD490C0-0xD74AC0 | 178,688 | `spell_bank` | spell bank, loaded once at boot | `InitGraphics` (`src/system/main.c`) | 0x800C0000 (`gEffectsBlock`) |
| 0xD74AC0-0xD86170 | 71,344 | `cutscene_bank` | the resident bank: HUD and menu art, the items, the scenes of the bosses; it also holds the boss tables (`gBossFiles`, `gBossPlacements`, `gBossBaseData`, `gBossAnimTables`, `gBossNames`, `gBossTalkRadii`) | `InitGraphics` (`src/system/main.c`) | 0x8039ADB0 |
| 0xD86170-0xD86770 | 1,536 | `day_palettes` | the maps' three day palettes, 256 colours each, loaded with `gameplay_common` | `LoadMap` (`src/world/map.c`) | 0x800814B0 (`gMapDayPalettes`) |
| 0xD86770-0xD86970 | 512 | `rotating_palette` | the rotating palette (0x200 bytes), loaded with `gameplay_common` | `LoadMap` (`src/world/map.c`) | 0x80081AB0 (`gRotatingPalette`) |
| 0xD86970-0xDA4570 | 121,856 | `sky_records` | 8 sky records, `sky_0`-`sky_7` (`gSkyRecords`): 0x800 bytes of palettes, then the sky texture | `LoadMap` (`src/world/map.c`) | 0x800808B0 (`gSkyPalettes`), 0x8007C6B0 (`gSkyTexture`) |
| 0xDA4570-0xDAB5F0 | 28,800 | `pak_menu_module` | Controller Pak manager | `mainproc` (`src/system/main.c`) | 0x80100000 |
| 0xDAB5F0-0xDC62B0 | 109,760 | `title_overlay` | title screen overlay | `LoadOvl_TitleScreen` (`src/system/overlay.c`) | 0x8020C0D0 |
| 0xDC62B0-0xE22690 | 377,824 | `intro_overlay` | splash and intro overlay | `LoadOvl_Splash_and_Intro` (`src/system/overlay.c`) | 0x8020C0D0 |
| 0xE22690-0xE420D0 | 129,600 | `credits_overlay` | epilogue overlay (the segment keeps its historical name) | `LoadOvl_Epilogue` (`src/system/overlay.c`) | 0x8020C0D0 |
| 0xE420D0-0xE43780 | 5,808 | `event_blob_a` | event blob A: the ending's scenes, their text pages, texts, speakers' names and NPC records | `EndingLoop` (`src/system/main.c`) | 0x801C0000 (`gEventBlob`) |
| 0xE43780-0xE5BF60 | 100,320 | `event_blob_b` | event blob B: the staff credits' camera paths, credit images and palettes, image lists and 14 scenes | `StaffCreditsLoop` (`src/system/main.c`) | 0x801C0000 (`gEventBlob`) |
| 0xE5BF60-0xE5ED70 | 11,792 | `instrument_ctl` | instrument bank, `.ctl` (libaudio B1: 1 bank, 47 waves) | `InitMusicPlayer` (`src/audio/audio.c`), given the address by `mainproc` | the audio heap |
| 0xE5ED70-0xE98330 | 234,944 | `instrument_tbl` | instrument samples, `.tbl` | `__amDma` (`src/audio/audio.c`), streamed in 0x500-byte chunks | streamed |
| 0xE98330-0xECB7B0 | 210,048 | `sequence_bank` | sequence bank (S1: 44 songs, compressed MIDI) | `LoadSequence` (`src/audio/audio.c`), one song at a time; `InitMusicPlayer` reads the song table | a music slot's 0x8000-byte buffer (audio heap) |
| 0xECB7B0-0xECD470 | 7,360 | `sfx_ctl` | sound-effect bank, `.ctl` (28 waves) | `InitSoundEffects` (`src/audio/audio.c`), given the address by `mainproc` | the audio heap |
| 0xECD470-0xEF21A0 | 150,832 | `sfx_tbl` | sound-effect samples, `.tbl` | `__amDma` (`src/audio/audio.c`), streamed in 0x500-byte chunks | streamed |
| 0xEF21A0-0xF2FB70 | 252,368 | `brian_animations` | Brian's 30 animations (`gBrianAnimRom`), loaded one at a time by animation ID | `LoadBrianAnimation` (`src/actors/player.c`) | 0x80200000 |
| 0xF2FB70-0xF729B0 | 273,984 | `map_images` | the six region images of the Map page, 244 x 185 CI8 with a palette each (`gMapPageImages` rows 0-5) | `DrawMapPage` (`src/interface/start_menu.c`) | by `gMapPageImages` row |
| 0xF729B0-0xF74890 | 7,904 | `map_cards_jp` | the four word cards of the Map page (`gMapPageImages` rows 6-9) | `DrawMapPage` (`src/interface/start_menu.c`) | by `gMapPageImages` row |
| 0xF74890-0x1000000 | 571,248 | `rom_padding` | 0xFF to the end of the ROM |  |  |

At boot, IPL3 copies 1 MB from 0x1000 to 0x80000400; the game's image is its first 0x70920 bytes (to 0x71920), and
the game's boot entry (at 0x1000) clears `.bss` after it. [METHODOLOGY.md](METHODOLOGY.md), "What the figures cover",
splits the CPU code into the boot entry, the C units and the SDK library.

## Pointer tables

Tables in the main image (and one in the resident bank) that give the ROM range of each file in a block (for the
sky records, its start).

| Table | RAM | ROM | Rows x size | A row holds | Indexes | Read by |
|---|---|---|---|---|---|---|
| `gMapTable` | 0x80056BB0 | 0x577B0 | 36 x 0x44 | `sMapData`: ROM start +0x4, end +0x8, RAM +0xC, then pointers into the blob | map blobs 0-35 | `LoadMap` (`src/world/map.c`) |
| `gNpcBlobs` | 0x80056880 | 0x57480 | 7 x 0x8 | `RomRange`: start, end | NPC blobs 0-6, by NPC area | `LoadNPCArea` (`src/actors/npc_enemy.c`) |
| `gMonsterSets` | 0x800561A0 | 0x56DA0 | 6 x 0x14 | `MonsterSet`: start, end, then RAM pointers into the set (+0x8 models, +0xC base data, +0x10 names) | monster sets 0-5, by area | `LoadMonsterSet` (`src/actors/npc_enemy.c`) |
| `gRegionBlocks` | 0x80057540 | 0x58140 | 6 x 0xC | start, end, RAM | region blocks 0-5 | `LoadMap` (`src/world/map.c`) |
| `gBrianAnimRom` | 0x80055F98 | 0x56B98 | 30 x 0x8 | start, end | Brian's animations, by animation ID | `LoadBrianAnimation` (`src/actors/player.c`) |
| `gBossFiles` | 0x803AB390 | 0xD850A0 | 8 x 0x8 | `bossFile`: start, end (the table is in the resident bank) | boss files, by boss number | `LoadMapBoss` (`src/actors/boss.c`) |
| `gMapPageImages` | 0x800614E4 | 0x620E4 | 10 x 0xC | RAM +0x0, start +0x4, end +0x8 | rows 0-5 the region images, 6-9 the word cards | `DrawMapPage` (`src/interface/start_menu.c`) |
| `gSkyRecords` | 0x80060C48 | 0x61848 | 8 x 0x8 | ROM start, then a segment-1 display list whose texture loads give the record's length | sky records 0-7 | `LoadMap` (`src/world/map.c`) |

## Code outside the C

The figures in the README count only the CPU code at 0x1000-0x4C580. Code elsewhere in the ROM:

- **Blocks the game loads at run time.** The title, intro and epilogue overlays share the overlay area at 0x8020C0D0
  (`LoadOvl_TitleScreen`, `LoadOvl_Splash_and_Intro` and `LoadOvl_Epilogue` in `src/system/overlay.c` load them; the
  epilogue overlay's segment keeps its historical name, `credits_overlay`), and `src/system/main.c` calls into them
  through `func_8020C0D0`, the loaded overlay's entry. The three overlays are C units (`src/interface/title/`,
  `src/cutscenes/intro/`, `src/cutscenes/epilogue/`; the intro's and the epilogue's units each compile `src/cutscenes/scene2d.inc.c`),
  counted apart from the README's main figures; their functions that are not in C are assembly that splat disassembles
  from your ROM during the build, with every reference by name. The Controller Pak manager loads to 0x80100000,
  where `gameplay_common` goes later, and
  `mainproc` calls `ControllerPakMenu` in it: a C unit (`src/interface/pak_menu/`), one of its 16 functions, that
  entry, still assembly. The other blocks hold data: the spell bank and the resident bank are typed records, images and
  texts, with a few raw pieces that nothing refers to, and the event blobs hold the ending's and the staff credits' data.
- **In the main image,** the RSP microcode text after the CPU code (from 0x4C580), binary data.
- **In `boot`,** the cartridge's IPL3.

## What the code reads

- **Maps.** `gMapTable[map]` is the map's 0x44-byte header, `sMapData` in `src/world/world_types.h` (the current map's
  is `gMapHeader`): the blob's ROM range and RAM address, then pointers into it: geometry, model sets
  (`MapModelData`), submaps (`Submap`), lights (`MapLight`, `LightKey`), prop display lists, cameras, the two wall
  navmeshes (`NavMeshData`), the encounter tables, the NPC list (`NpcRecord`) and the region block's index. `LoadMap`
  (`src/world/map.c`) loads `gameplay_common` and the two palette blocks after it whenever no map is loaded,
  `interiors_common` when the header's flags have bit 1 set, the region block when `flags & 7`, the map's blob at the
  header's `ram`, and `field_shared` for maps 3, 5, 7 and 12.
- **NPC areas.** `LoadNPCArea` (`src/actors/npc_enemy.c`) loads `npc_held_objects` to 0x8020C0D0, `shannon_actor` to
  0x802A0000 and the area's blob, `gNpcBlobs[area]`, to 0x8020E6F0. A blob holds the characters' models (each an
  `AnimEntry` array with its `ModelPart`s, keys and display lists). The map headers' NPC records place them, and so do
  the ending scenes' own records (`LoadEndingScene` in `src/cutscenes/ending_text.c`).
- **Monsters.** `gMonsterSets[area]` is a `MonsterSet`: the set's ROM range, its model table (`anims`), its base data
  (`baseStats`, an array of `MonsterBaseData`) and its names (`namePtr`). `LoadMonsterSet` (`src/actors/npc_enemy.c`) loads
  the set for a field submap's area to 0x8020E6F0, the RAM the NPC blobs use. An encounter's enemy type indexes the
  base data; a record's `monsterID` picks its model and name, and `PickEnemyAIOption` chooses among its
  `aiOptionCount` AI options (`EnemyAIOption`). A model's table can hold animations the game never plays: no code sets
  149 of the 440 animations of the monster models, or 2 of the 47 of the bosses' ([BATTLE.md](BATTLE.md), "The
  animations an enemy plays").
- **Bosses.** The eight placements, `gBossPlacements` (`BossPlacement`: map, submap, boss number, the model's
  animation table, position and facing), are in the resident bank with the bosses' base data, animation tables, names
  and talk radii. `LoadMapBoss` (`src/actors/boss.c`) loads `gBossFiles[bossNumber]`, the boss's model, to 0x802A7BC0.
- **Sky.** A submap's light record (`MapLight.skyRecord`) picks one of `gSkyRecords`. When it changes, `LoadMap`
  reads a fixed 0x800 bytes of palettes to `gSkyPalettes` and 0x4000 bytes of texture to `gSkyTexture`, so a shorter
  record's read runs into the next record, and the last one's runs 0x1000 bytes into `pak_menu_module`.
- **Audio.** Standard libaudio files: two `.ctl` bank files (B1), whose samples are streamed from their `.tbl` blocks
  by `__amDma` in 0x500-byte chunks, and an S1 sequence bank of 44 compressed-MIDI songs. `mainproc` passes their ROM
  addresses to `InitMusicPlayer` and `InitSoundEffects` (`src/audio/audio.c`), which read the two banks and the song
  table into the audio heap; `LoadSequence` reads one song at a time into a music slot's 0x8000-byte buffer.
- **Text.** `StartNPCText` (`src/actors/npc_enemy.c`) reads 0x4B0 bytes of a message from the dialogue bank, at the
  message's offset, into `gTextBuffer`. `LoadSignText` (`src/world/signs.c`) reads 0x20 bytes into `gSpeakerName` and
  0x200 bytes of text into `gTextBuffer`, each at 0xD37700 plus an offset from the sign's data. Five of the signs' texts
  lie so close to the bank's end that this fixed read runs on into the item icons' palettes; each text ends before that,
  so nothing shows it ([MAPS.md](MAPS.md), "Rows in main's map tables").
  `loadTextTextureAndPal` (`src/interface/text.c`) loads the font sheet and its palettes.
- **Brian.** `InitBrian` loads the model; `LoadBrianAnimation` (both in `src/actors/player.c`) loads one animation at a
  time from `gBrianAnimRom` to 0x80200000.
- **Menus.** `ItemMenu` (`src/interface/hud_items.c`) reads an item's icon slot by item ID into a cache of eight icons, with the
  palettes `Inventory_Init` loads. `DrawMapPage` (`src/interface/start_menu.c`) draws the Map page from `gMapPageImages`.

## Open questions

- **Bytes nothing reaches.** Some ranges in the data blocks are reached by no record that the code's tables lead to: about
  44 KB over the 36 map blobs, 17 KB in the NPC files (the blobs, the held objects and Shannon's file), 1.4 KB in the
  monster sets and 1.2 KB in the spell bank. Many are explained by what they hold or where they lie, such as single
  end-of-display-list commands between stored items ([ASSETS.md](ASSETS.md), "How the original stored its graphics") and
  palettes that no list loads ([MAPS.md](MAPS.md), "Textures"). For the rest, all that is known is that nothing found
  refers to them. The typed sources keep every such range as raw data, each with a note.
- **The last sky record's read.** `LoadMap` copies the first 0x1000 bytes of `pak_menu_module` into the end of
  `gSkyTexture` with that sky. Nothing found in the code or in the ROM's display lists reads them. In a run in ares of the
  one room that uses the sky (map 34, submap 10, where the last boss waits), nothing read or wrote them for 240 frames.
  The boss's speech and fight were not part of that run.

## Limits

- **Locations, not contents.** This page says where the data is. `./configure` writes it from your ROM as files you can
  read and edit: PNG images, WAV samples, songs, C records and text ([ASSETS.md](ASSETS.md)).
- **RAM at run time.** The RAM addresses here are those the code states. The audio files go to buffers allocated from the
  audio heap at run time, so the table gives no address for them; [MEMORY.md](MEMORY.md) describes the heap.
