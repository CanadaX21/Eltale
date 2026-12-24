# Maps

[Documentation](README.md) · Gameplay

The game's 36 maps are the rows of `gMapTable` (`src/world/map_tables.c`). This page describes the data of a map, how
the game loads and reads it, how the build represents it, and how to change it. Every record has a C type from
`src/world/world_types.h` or a header that it includes, and every reference into or out of a map uses a symbol. If a
change to one record moves the data after it, the linker updates all references to that data.

**Where to find the rest.** [WORLD.md](WORLD.md) and [WORLD_INDEX.md](WORLD_INDEX.md) identify the location that each
map and room represents, and list its contents. [MOVEMENT.md](MOVEMENT.md) explains collision with floors, walls and
doors. The source names the maps in `src/world/map_ids.h` (`MAP_LIMELIN_CASTLE` is map 21); rooms go by their number.

**On this page:** [Where a map lives in RAM](#where-a-map-lives-in-ram) · [The map file](#the-map-file) · [How the build
represents a map](#how-the-build-represents-a-map) · [Changing a map](#changing-a-map) · [Rows in main's map
tables](#rows-in-mains-map-tables) · [Limits](#limits)

## Where a map lives in RAM

LoadMap (`src/world/map.c`) loads, for the map `gCurrentMap` names:

| What | RAM | When |
|---|---|---|
| gameplay_common (shared block, typed) | 0x80100000 | every map uses it; loaded only when `gCurrentMap` is -1 (a new game, a load or a respawn after a defeat, the ending, the staff credits) and kept through the map changes after it (the Controller Pak manager is there at boot, before it) |
| an outdoor map (0-12, 26-35) | 0x8010FE00 | its gMapTable row's load address |
| interiors_common (shared block, typed) | 0x8010FE00 | the interiors, 13-25 (row flags & MAP_IS_INTERIOR) |
| an interior map (13-25) | 0x801539F0 | its row's load address |
| the ending's data (gEventBlob) | 0x801C0000 | kept resident by the ending beside the map a scene loads: every map's RAM ceiling |
| field_shared (shared block, typed) | 0x801E0000 | maps 3, 5, 7 and 12 (the Dondoran Flats, West Carmagh, East Limelin, the Isle of Skye) |
| region_0 .. region_5 (shared blocks, typed) | 0x801F8000 | the row's regionBlock, through gRegionBlocks, when flags & (MAP_IS_TOWN \| MAP_IS_INTERIOR \| MAP_IS_FIELD) |

The maps share RAM, one at a time. The shared blocks are built from typed sources too: their textures, vertex runs,
display lists, collision records and (gameplay_common's) the map objects' model and animation table. A map names the
block records it uses, and each record is the block's own symbol, so a record that changes size moves the records after
it and every reference follows. A name's suffix is the record's offset in the original block (`gRegion2Tex_02210`): an
identifier, which stays when the block changes.

The linker asserts each block's RAM (where LoadMap loads it) and a ceiling (what is loaded above it), and each map's end
against gEventBlob (its ceiling). The outdoor maps and interiors_common are linked where gameplay_common ends, the
interior maps where interiors_common ends (splat's `follows_vram`; configure.py rounds the address up to 16, as the ROM
is), so those two blocks can grow and their maps move with them.

`tools/shared_assets.py` lists every record of the blocks and what uses it (maps, main's C, skies). NPC records name
their models and names in the NPC files, which are built from typed sources too (`gNpcArea6Chr058D0Anims`,
`gNpcArea6Name_5C148`, `gShannonAnims`; [NPCS.md](NPCS.md)): each follows its record.

## The map file

A map's row of `gMapTable` (an `sMapData`, 0x44 bytes) holds its ROM range, its load address and the pointers below. The
records are of the C types named here, with their sizes.

| Field | Records | How many |
|---|---|---|
| `submaps` | `Submap` (0x18): model set, light, doors, entrances, area, flags | the header's last byte, `unk40[3]`, which no code reads |
| `Submap.doors`, `.entrances` | `MapDoor` (0x24); `MapEntrance` (0x14) | `doorCount`; `entranceCount`, which no code reads |
| `modelSets` | `MapModelData` (0x2C) | the highest `modelSet` of the rooms + 1 |
| `MapModelData.transforms` | `ModelTransform` (0x18): x, y, z, angle, scale, index, flags | `transform_count` |
| `.tile_offsets`, `.wall_defs` | `u16`: where in `wall_defs` each tile's list begins; the lists, each a count and that many numbers of placed models | `tile_columns` x `tile_rows`; to the end of the last list that the offsets name |
| `.non_tiled` | `u16`: the placed models that belong to no tile | `model_count` |
| `geometry` | `ModelGeometry` (0x20): the box, the display list, the collision mesh | the highest `index` of the placed models drawn from it + 1 (the kinds below 0x10, 0x40 to 0x44, 0x7F, 0x80 and 0x82) |
| `ModelGeometry.faces`, `.vertices` | `GeometryFace` (0x14); `GeometryVertex` (8) | `face_count`; the highest number in the faces + 1 |
| `lights`, `MapLight.keys` | `MapLight` (0x20); `LightKey` (0x3C) | the highest `light` of the rooms + 1; `count` |
| `propGfx` | `MapPropGfx` (8): a setup and a model display list for each type of prop | the highest type that a prop of the map has + 1. Five maps hold more, which nothing uses ("Props", below) |
| `cameras`, `MapCameras.setups` | `MapCameras` (8); `CameraSetup` (0x38; [VIEW.md](VIEW.md)) | one a room; `count` |
| `cameraNavmesh`, `actorNavmesh` | `NavMeshData` (0x10): the walls, for the camera and for the actors | one a room |
| `NavMeshData.groups`, `.indices`, `.vertices` | `VertexGroup` (8), each a line of walls; `s32`; `VertexData` (8) | `group_count`; the highest `index` + `count` of the groups, + 1 for the last wall's far end; the highest number in the indices + 1 |
| `encounters`, `encounterSets` | `EncounterZoneList` (8); `EncounterSet` (0x10) | one a room, up to the last room with `SUBMAP_ENCOUNTERS`. Both are NULL in map 19, though its rooms 0 and 1 have the flag |
| `EncounterZoneList.zones`, `EncounterSet.circles` | `EncounterZone` (0x18); `EncounterCircle` (4), the fight spots | `count`; `circle_count` |
| `EncounterSet.pack_list`, `EncounterPack.spawn_data` | `EncounterPack` (8); `EnemySpawnData` (0xC) | the highest pack that a zone names + 1. Four maps hold more ("Encounters and spirits", below); `num_enemy_types` |
| `EncounterSet.position_lists` | `Vec3f` (0xC), through the first pointer only | as far as a pack can read: its `position_index` and the most enemies it brings. In maps 28 and 29 that is past the first list and into the next ([BATTLE.md](BATTLE.md)) |
| `npcList` | `sMapList` (8) and its `NpcRecord`s (0x2C) | `count` |

**These numbers are what a program needs to read a map out of the ROM,** or a port to build records of its own, because
the records hold addresses and no lengths. Where no field gives a number, the table gives the rule that the data keeps.
Every count and rule was held against the length of the array in the build, for all 36 maps. (An ELF symbol's size is no
substitute. For an array defined without a length, IDO counts each gap in a record as one byte, so `gMap13MapObjects`,
18 records of 8 bytes, gets 126.)

Main has other tables that lead into a map: `gMapObjectTable` (`SpawnMapObjects`, `src/world/map_objects.c`: for each of
19 maps a `MapObjList` a room, with its own count), `gSubmapSpiritTable` (`SetupMapSpirits`, `src/world/spirits.c`: a
row for each of 43 rooms, with its count), `DrawMapTranslucent`'s `sTextures` and `sHeights` (`src/world/map.c`), and
`gLavaPalette`, map 29's palette that `UpdateLavaPalette` turns (a name of map 29's record). Nothing else outside the
maps holds an address of their records: a sweep of every code site that builds an address in the maps' RAM and every
aligned word outside them found these tables and that palette, and otherwise text bytes, the shared blocks' own pointers
and data with no structure.

### Models, tiles and what is drawn

- **Placed models** (`ModelTransform`): each has a place, an angle, a scale, an index and a word of flags (`MODEL_` and
  the kinds `MODEL_KIND_` in `src/world/world_types.h`). Over the rooms' model sets there are 7,092, with 29 distinct
  words. The kind is `flags & MODEL_KIND`, the low byte, or 0 for a model on a path (`MODEL_PATH`), and `SortMapModels`
  puts each model of the tiles drawn into the list of its kind. In the order they are drawn ([VIEW.md](VIEW.md), "The
  frame"):

  | Kind | What | How it stands | `index` |
  |---|---|---|---|
  | `MODEL_KIND_DRAWN`, `_DRAWN_8` (0, 8) | the ground, the buildings, the things in them: the first list, or with `MODEL_LATE` the late list after it | its place, angle and scale; a path or a door moves it (below) | a geometry entry |
  | `_SPINNING` (0x82) | spinning models | turned by its angle, then spun ([EFFECTS.md](EFFECTS.md#the-spinning-props)) | a geometry entry |
  | `_PROP` (0x10) | the props: trees and the like (657) | flat, facing the camera | the prop type (`gMapHeader->propGfx[index]`) |
  | `_TRANSLUCENT`, `_TRANSLUCENT_80` (0x7F, 0x80) | see-through models | its place, angle and scale | a geometry entry |
  | `_WATER`, `_2`, `_3` (1 to 3) | water surfaces that sway (13) | sways about its place (below) | a geometry entry |
  | `_SCROLLING`, `_1` to `_4` (0x40 to 0x44) | scrolling textures | its place, angle and scale; the picture runs (below) | a geometry entry |
  | `_FLAME_0`, `_FLAME_1` (0x11, 0x12) | flames ([EFFECTS.md](EFFECTS.md#the-flames)) | facing the camera | the count of its frames, seeded at random when the map loads |
  | `_SMOKE` (0x81) | a source of smoke ([EFFECTS.md](EFFECTS.md#the-emitters-and-timers-that-feed-it)): nothing but the smoke is drawn | | not read |
  | `_DUST_PUFFS`, `_DUST_TIMER` (0x83, 0x84) | dust emitters; no map places one | | their counts |
  | 4 to 7, 9 to 0x0F | no list draws them; they collide (`PollModelInstance` polls the kinds below 0x10) | | |

  The see-through models and the water surfaces share one list, in the order the tiles give them.
- **The late list** is drawn after all of the first because most of its models hold a mark on another model's surface:
  92 of the 97 hold a decal, which needs the surface under it drawn before (counted).
- **The see-through pass** draws the see-through models, the water surfaces and the scrolling textures: 212 models in
  the rooms' sets. Their display lists set the render mode themselves. 208 are translucent and write no depth; their
  opacity is the map's `gPropAlpha`, despite its name not the props'. The other four are opaque, write the depth and
  take their alpha from their texture: map 2's set 0 model 35, map 11's set 1 model 6 and set 2 model 5, and map 32's
  set 0 model 95 (counted).
- **What moves them:**
  - **A path** (`MODEL_ON_PATH(n)`): `gMapModelPaths[n]` holds keys like a figure's part ([PLAYER.md](PLAYER.md),
    "Sampling"). The position sampled, times the model's scale, is added to the model's place; its angle stays. The
    path's current frame is kept in the flags' low byte and goes on by one each frame the model is drawn, round again at
    the path's end. In the first list only, where every path model is.
  - **A door** (`MODEL_DOOR` on a model without a path; `FindDoorAnim`): while its door's animation runs, the model is
    slid along its own x axis and turned, by the animation's sampled position and angle (`gDoorAnims`,
    `UpdateDoorAnimations`). In the first list only, again. 415 models carry the mark: 375 are animated (named by a
    `DOOR_THROUGH`, `DOOR_SWINGS` or `DOOR_SLIDES` door, or the arrival model of an entrance a `DOOR_THROUGH` door leads
    to) and 40 never; two `DOOR_THROUGH` doors (map 30, room 11) name a model without it, so their animation runs
    unseen.
  - **Water** (`MODEL_KIND_WATER`, `_2` and `_3`): about its rest place, x by A sin(p + 225 degrees), z by B sin(p + 45
    degrees) and y by C sin(q). p and q start at 0 when the map loads, the same for all models of a kind, and go once
    round in 186 frames (`_WATER_3`'s q in 256).

    | Kind | A (x) | B (z) | C (y) |
    |---|---|---|---|
    | `_WATER` | 6.6 | 32.8 | 1.1 |
    | `_WATER_2` | 32.8 | 6.6 | 1.1 |
    | `_WATER_3` | 10.9 | 10.9 | 0.7 |

    The rest places pair with the models in the order they are visited, fixed in the data: all 13 are untiled. Every
    LoadMap resets the rests, a change of submap too, which reloads no record. So each room change within a map moves a
    water surface's rest by its sway at the last visit: a defect of the original, marked BUG. In ares it was seen in map
    12 as equal steps of about (+21.8, +0.3, -21.8) per round trip of equal stays. A change of map puts the rests back.
  - **A scrolling texture** (`DrawMapTranslucent`: `sTextures[kind - 0x40]`, an RGBA16 tile 32 wide and `sHeights`
    rows): the texture's place on the surface moves by two texels a frame toward greater t, the same for all (`sScroll`,
    taken off the t coordinate): the picture moves from where its first row lies toward where its last lies. On 11 of
    the 15 lists that is downwards, on the other four along the ground (worked out from their vertices). The colour
    formula `DrawMapTranslucent` sets for them, which would multiply by the light twice, never shows: each of the 15
    lists sets the usual one itself. `sTextures` has five entries: a model kind 0x45 would pass SortMapModels' test and
    read past them, but no map places one.
- **The other bits.** Bits 8 to 11 (`MODEL_ARG`) are read three ways: with `MODEL_PATH` as the path's number, with
  `MODEL_SOUND` as the sound's, and otherwise only bit 8, the door mark. `MODEL_SOUND_SOURCE(n)` makes a looping sound
  source (`gMusicSourceSounds[n]`: the shipped models use `SFX_MAP_SOURCE_1` and `_3`): DrawMapFrame plays the nearest
  within 600 units of Brian (`PlaySoundNow`, full within 200, fading out to 600) and stops slot 4 when none is left.
  `MODEL_ON_FLOOR` sets the model onto the floor at each room load (all 657 props have it). 113 models carry 0x400,
  which no code reads: the houses, towers, halls and ships with a doorway cut in them, every placed model of their 43
  shapes (drawn and looked at).
- **Angles** are in degrees, but for two kinds: a prop's is replaced when the map loads by its row of
  `gPropFloorNormals` (256 rows with no bound, 88 at most in the data, map 2), and a dust emitter's
  (`MODEL_KIND_DUST_PUFFS`) is used as radians.
- **A low byte read as a kind.** LoadMap and PollModelInstance read a path model's current frame as a kind, to no effect
  in the shipped data: no path model has collision faces, and one taken for a prop at a room load keeps its angle 0 or
  is in a one-room map. LoadMap starts a flame's count by testing the whole word against 0x11-0x14, not the kind: a
  flame with a high bit would start at 0 (no shipped flame has one).
- **The frame's lists have no bound** (SortMapModels appends to each, a tile visited twice twice over): `gDrawList` and
  `gLateDrawList` 256 entries each; the translucent list (the see-through kinds and the water) 256, declared as
  `gTranslucentProps[44]` and the 0x350 bytes of `D_80082910` after it, two declarations for the .bss order's sake
  ([DECLARATIONS.md](DECLARATIONS.md)) that the code fills as one list; `gFlameProps`, `gPropsNear` and
  `gScrollingProps` 256; `gWaterRests` 32; LoadMap's `gPropFloorNormals` 256 rows.

  The original's data, every camera tile of every set: up to 288 in the first draw list (map 26's set 0) and 57 in the
  translucent list (map 27's set 0); 88 props in one set (map 2). Measured in ares on the original ROM with Brian
  standing on those rooms' floor: 286 in map 26's first list (its late list is empty, so the 30 pointers past 256 land
  in `gLateDrawList` and are read back in order) and 56 in map 27's translucent list. A set that draws more than 256 in
  the first list together with any late model would overwrite one list with the other; a port's lists must hold the
  original's counts.
- **Tiles** (DrawMapFrame, PollWorldCollision): a set of tile_columns x tile_rows tiles of tile_w x tile_d from (min_x,
  min_z); tile = columns x z index + x index; its list is `wall_defs[tile_offsets[tile]]`. An untiled set (`TILES_NONE`)
  is drawn from `wall_defs[tile_offsets[0]]` but polled for collision from `wall_defs` itself: the same list while
  tile_offsets[0] is 0, as in every original set (a change to it would split what is drawn from what collides).
  DrawMapFrame draws the camera's tile and a neighbourhood from gTileOffsets1-4 (`src/world/map_tables.c`) by the set's
  `tileRange`: `TILES_157` (a disc reaching seven tiles each way; maps 26, 27, 29, 30, 35), `TILES_89` (a disc reaching
  five; maps 28, 31, 32, 33), `TILES_9` (three by three; no map), `TILES_21` (five by five without the corners; map 9);
  with any other number tile 0 alone. The first lists (2, -6) twice and never (3, -6); the last (-1, -2) twice and never
  (1, -2): game data, kept. **The tile offsets are u16 indices, not pointers**: a list made longer moves the later
  lists, and the later tiles' offsets must follow.
- **Props** (DrawMapProps): while props are near, loads the table's entries for types 0-3 every frame and draws a type
  only for its props. The table is typed over the largest type a prop uses + 1, and further entries that pass the
  structural test (maps 13, 16, 22, 23 and 25: types no prop has). In maps 16 and 25 the further entry has display lists
  of its own, marked "drawn by no prop"; in the other three the further entries repeat the first.
- **Collision** ([MOVEMENT.md](MOVEMENT.md) has the service, the faces' flags and the movers): PollWorldCollision polls
  the models of the sample's tile, then the set's non-tiled list, and stops at the first model whose faces give a floor
  (terrain height); PollModelInstance polls a model only if `flags & 0xFF` is below 0x10 (props, flames, translucent
  models and the other special kinds give no floor; a path-following model's low byte is its frame). A geometry entry's
  collision vertices are in the model's own space: the transform's position, angle and scale apply (map 9's model 39
  draws geometry 13 at scale 2, so its vertices raised by 40 raise the floor by 80: run and measured).

  The collision is not the drawn mesh: a change to one does not change the other. Walls are the submap's actor navmesh
  (PushOutOfWalls).

  A placed model has no wall of its own, except a prop (`MODEL_KIND_PROP`): Brian, the NPCs and the enemies are pushed
  out of a circle around each prop of gPropsNear, of their own radius plus 2 x the prop's scale (PushBrianOutOfEnemies,
  PushNPCOutOfBrian, PushEnemyOut). gPropsNear holds the props of the tiles around the camera's eye, which the last
  frame's drawing sorted (SortMapModels), not those around the mover: all of a room's when it has one tile, and a prop
  of a model set's untiled list wherever the camera is (the game's three untiled lists, maps 31 to 33, hold none). A
  prop placed in a room is solid (seen in a test: map 25's type-1 prop stops Brian).

### Encounters and spirits

- RollRandomEncounter: every 50 units of Brian's steps (a step into a wall counts: [BATTLE.md](BATTLE.md)) the chance
  grows by 50; a fight starts when rand(2000) < chance, if Brian is 50-90 units from a fight spot (at most 6 considered)
  and inside a zone. CreateEncounter: the zone's `encounters` is a count and that many pack indices; it draws one; each
  of the pack's spawn entries places base_count + rand(count_variance + 1) enemies on the set's position list from
  position_index. What each room's zones can bring is listed in [MONSTERS.md](MONSTERS.md).
- A pack table has no count: its length is the highest pack any zone names + 1. Submaps can share one (map 11: submaps 1
  and 2, whose zones reach different highest packs: typed to the farther). Packs after that, which pass the structural
  test (maps 2, 27, 28, 29), are typed with the table and marked; packs inside it that no zone names (map 2's 6, map
  27's 1 and 2, map 29's 2) are typed with the table, unmarked. Neither kind is ever drawn in the original.
- SetupMapSpirits: gSubmapSpiritTable's row for the map and submap; each SpiritSpot is x, -z and a flag; y is polled.

### Textures

RGBA16, CI4 and CI8 images, as the lists load them (a tile's own size, or a block load's render tile). A CI texture's
palette is a record the lists load (G_LOADTLUT), gameplay_common's, or main's gMapPalette (the maps' palette, faded by
the time of day; its ROM source 0xD86170 gives the viewing palette). Before 24 of the 26 CI8 textures is a 256-colour
palette no list loads: by its place and content, probably the one the texture was converted with; it changes nothing on
screen; three images no list loads are stored with the props' and geometry textures ([ASSETS.md](ASSETS.md), "How the
original stored its graphics"). A texture loaded in several shapes is one image record in the shape most of its loads
use; a run of rows several loads window (map 21: two images back to back, a third load across both) is one record in the
rows' common width; each other load start is a name at its offset.

## How the build represents a map

Each map is a code segment of typed subsegments (`eltail.jp.yaml`): `maprecords` units (C records written by
`tools/splat_ext/anim.py` through the project's C types), `gfx` display lists, `vtx` vertex runs, `rgba16` / `ci4tex` /
`ci8tex` images, and labelled `bin` pieces. Names are structural, by map and index (`gMap29Set00Lists`,
`gMap09Geo13Vertices`, `gMap25Prop1SetupDL`), declared in `src/world/map_data.h` and scoped to their map in
`symbol_addrs.txt`. A table whose length no field states is typed over the range the code is shown to read, its note
starting "inferred length". Bytes nothing reaches are raw: `RawWord` tails after a table, or `bin` pieces, each noted
with what it holds. A raw word that points inside a record is written as the record's name and an offset.

The definitions come from the ROM walk ([METHODOLOGY.md](METHODOLOGY.md#how-the-data-was-found)), and were checked
against it: every typed map's subsegments, names, types, inferred marks and textures, main's references and the shared
blocks' asserts. `./configure` refuses a name a file takes from another map (`tools/check_asset_names.py`): the maps
share RAM.

## Changing a map

`python3 tools/world.py plan 30.15` draws a room as a plan, with its walls, its floor and everything that stands in it
([WORLD.md](WORLD.md), "A room's plan").

Edit a generated file in the map's folder, `assets/world/maps/NN_<name>/`, keep the change with
`python3 tools/asset_patches.py save FILE` (it is put back after every extraction), then build and fix the boot checksum
as [ASSETS.md](ASSETS.md#changing-a-file-and-keeping-the-change) describes: `ninja` writes the changed ROM, whose
comparison with the original then fails, as it must for a changed ROM, and `python3 tools/n64crc.py build/eltail.jp.z64`
fixes the header's checksum. A set's placed models stand in another file than the count of them
(`MapModelData.transform_count`): the length to change is the array's in `src/world/map_data.h`, which the count
follows, and the compiler stops on a row too many. A tile list made longer needs the later tiles' offsets raised by the
indices it gained.

What to check after a change: main's tables and gLavaPalette hold the new addresses (the link map,
`build/eltail.jp.map`); no byte of the ROM differs without a reason (moved, relocated or changed on purpose; `cmp -l`
against your ROM lists the bytes); every reference into main still points at its target. The asset catalogue of the
changed build lists every image and block that moved or changed ([CATALOGUE.md](CATALOGUE.md)).

Changes of these kinds were built, and compared with the original record by record: a model added in a mode-1 tile
(map 29) and in a mode-4 tile (map 9), with the lists and offsets that follow; a pack that no zone named made the one a
zone draws; a floor raised by 40 under a spirit spot; and a prop of a type that no prop had placed (map 25).

<a id="what-a-change-to-a-room-moves-and-what-has-to-move-with-it"></a>

### What a change to a room affects

A room is described several times over: what is drawn, what is stood on, what stops a walker, what lies where, and what
the doors say. The game keeps some of these together by itself. The rest agree only because the data was made to agree,
so a change to one has to be made in the others by hand.

| You change | What follows by itself | What you have to change too |
|---|---|---|
| **a floor**: the collision vertices of a geometry entry | the height of everything the game sets down on it: Brian, people, enemies, chests, spirits, and the 970 placed models with `MODEL_ON_FLOOR` (all trees and the like among them) find their height from the floor when the room loads or as they move | three things in the same records: **the box** (`ModelGeometry.x_min` to `z_max`), because `PollModelFaces` finds no floor outside it and looks at no face first; **each changed face's normal**, from which the height is worked out; and the drawn model, which is another mesh. In all 855 entries of the game that have faces, the box is exactly the faces' extent. **One entry can stand in many places:** 267 of the 843 that are placed stand more than once, 132 of them in several rooms, and a change to the entry is a change to all. Then what stands at a height of its own: the other models, the fixed cameras, the scenes' cameras. A wider floor needs the walls that held its old edge moved, and, in the 16 rooms divided into tiles, its model named in each tile it now reaches. **A raised floor stops no one:** heights are never compared, only walls hold a walker, and of two floors over one another the first in the list is the only one found ([MOVEMENT.md](MOVEMENT.md)) |
| **a placed model**: its place, angle or scale | its own floor, which is in its space; in every room that uses the same model set. 31 of the sets serve two to five rooms | its **tile**: the tile lists say where a model is looked for, so one moved to another tile is drawn and stood on only where its old tile is searched, until the lists name it there (models of the untiled list are looked for everywhere); the walls around it; a chest, a sign or a person that belongs to it |
| **the order of a set's models**: one added or removed before others | nothing | every number that counts in the set: the tile lists and their offsets, the doors' `model`, the entrances' `doorModel`. A new model at the end moves none. The lists the drawing sorts the models into have room for 256 and no bound ("Models, tiles and what is drawn", above) |
| **a wall** (`NavMeshData`) | what Brian and the people are stopped by, and an enemy on the ground while it acts; flying enemies, spells, and Brian in the middle of a door are stopped by none | the camera has walls of its own. Brian's radius is 3.5 units, people's and the camera's 4, an enemy's its own: a passage has to leave twice that, and 0.2 more, since a wall pushes a little farther than it has to |
| **a door's trigger** (`MapDoor`). [How the game finds a door](MOVEMENT.md#doors) | where Brian leaves, and for a `DOOR_PASSAGE` the way he walks on, along `angle` | the gap in the walls; for the other kinds the door's model, named by `model`, whose flags have `MODEL_DOOR` if it is to move. `DOOR_THROUGH` slides him to that model in 8 frames from wherever he stood, so the trigger has to lie close in front of it. Where two triggers overlap, only the first in the list that holds him and lets him pass its item test is asked, even if he faces the other's way (`CheckDoorTriggers`) |
| **which way a `DOOR_THROUGH` door is passed** | his animation and the door's: he pulls the leaf toward him or pushes it away | **`DOOR_PULL`**: set when the trigger's angle is the model's own, clear when it is the opposite, since a leaf always turns to the same side of its model. All 355 doors of this kind keep the rule. **The model on the other side has to be turned to suit:** he comes out along that model's own angle where the door he left by has the bit, and the other way where it has not (`SpawnBrian`). Where a door leads back through the same model, as for 322 of them, it has the other value |
| **where a door leads** (`dest`) | the music, the sky, the people and the monsters of the other room; the points the Return and Exit spells lead to, which go by the kinds of the two maps ([GAME_FLOW.md](GAME_FLOW.md)) | the entrance there. He arrives by the flags of the door he left through, and a `DOOR_THROUGH` arrival is placed by the entrance's `doorModel`, not by its x and z. The entrance must not stand in a trigger that takes him at once: one he faces, or one with `DOOR_ANY_FACING`. The door back. And the story: which places can be reached in what order ([WORLD.md](WORLD.md)) |
| **what a door asks for** (`keyItem`, with `DOOR_NEEDS_ITEM` or `DOOR_REFUSES_ITEM`) | nothing is shown: a door whose test fails does nothing | the door on the other side, which has a test of its own or none; and whether the item can be had before it is needed. 19 doors ask for one of the items 20 to 25 ([WORLD.md](WORLD.md), "What opens the way"). Two triggers on one spot, one with each flag, lead to two places for the same item (room 26.4) |
| **the order of a room's entrances, or of a map's rooms** | nothing | every door that leads there, by number; people, signs, spirits, chests, the boss placements, the songs', the Wings' and the respawn table's rows, the Map page and the scenes, which all name rooms by number. A few are written in the code: 13.17, where a new game starts, the maps that `LoadMap` treats apart (6, 11 and 26), the rooms whose picture sways (`gCameraBobRooms`). Saves hold room and entrance numbers too. Add at the end |
| **a chest** (`MapObjRec`) | its shadow; the place Brian stands at to open it, 12 units before it along its facing | **the place he opens it from**, which is given apart: `useX`, `useZ` and `useYaw`, 5.5 to 7.2 units before the chest and facing it, in all 88. And **the room's walls**: a chest is not solid. What stops Brian is a wall of the room drawn 2 to 2.5 units from the chest's centre, often a notch in the room's own wall line, and it stays where it was |
| **a sign** | from where and facing what it can be read | the post, which is a placed model. **A sign's `yaw` has the opposite sign** to every other angle: it faces minus its yaw |
| **a spirit** | its height | its z is stored with the sign reversed. Its flag must be its own: 0 to 127, of which the game uses 0 to 97. One more than the 98 can never be used: Brian starts with 4, his levels give 98, and he holds 4 x 50 |
| **an inn** | where a rest is possible: an `NPC_TALK_INN` person, whose words hold the question (`TEXT_CHOICE`) | a row in `gRespawnLocationTbl` for where Brian wakes, and the number 17 in `RespawnAtSavePoint`, which counts its rows; without a row he stands at the room's entrance 0. And the place's name in the save list, which `DrawSaveList` picks by a `switch` over the map's number: a new inn in a map it lists shows one of that map's inns, and one in a map it does not list, or in map 23, shows a wrong name or stops the game |
| **a room's fights** | | [What each field of the encounter records affects](#what-each-field-of-the-encounter-records-affects), below |
| **`area`** | the file of people the room can place, and the monster set | the two go by the same number, and a room has either people or fights: one marked for encounters sets up no people. **Area 6 has people and no monster set:** `gMonsterSets` has six rows, 0 to 5, and `LoadMonsterSet` does not check, so none of its 44 rooms can be given fights without another `area` |

**A new room** goes at the end of its map. Beside its `Submap` row it needs one in every list the map keeps by room: the
cameras, both sets of walls, and, if the map has chests, its lists in `gMapObjectTable`. The fights' two lists end with
the last room that has fights, and need more only when the new one has them (below). Nothing checks these lists'
lengths: a room past the end of one reads what lies behind it. That the grown map still fits its place in RAM, the link
checks.

**Where a door's trigger goes.** The leaf of a `DOOR_THROUGH` door is drawn from its hinge, at x 0 of its own axes, to x
-12 (-10 at 25 doors), and about as far below its origin as above it. So it stands half its own height over the floor: 9
units for most, 10 to 12 for the taller ones. The trigger's middle lies before the middle of the leaf: at x -6 in the
leaf's axes, and off its face at z -7 with `DOOR_PULL` (135 of the 177; the others from -3 to -10), at z 6 to 10 without
it. For a leaf at (x, z), turned by `angle`, with d for that last number:

```
trigger x = x - 6 cos(angle) + d sin(angle)
trigger z = z + 6 sin(angle) + d cos(angle)
```

All 355 doors of the kind are laid out so, but for the two of room 30.11, which no working door leads to (measured).

**What is drawn is a separate mesh** ([MODELS.md](MODELS.md) explains how to edit one). A floor or a wall that moves has
to be moved there too, or Brian walks through what he sees and is stopped by what he does not. 1,348 of the 1,976
geometry entries have a display list of their own and its vertices, in two files of the map's folder that carry the
entry's number: entry 36 of map 30 has `assets/world/maps/30_brannoch_castle/geo36dl.gfx.inc.c` and
`geo36vtx.vtx.inc.c`. 591 draw a list of a block that maps share, most door leaves among them, so a change to it shows
wherever it is used. 37 draw nothing. Two things go with a vertex:
- **the picture on it.** The second pair of numbers is the place in the texture. To keep the picture's size, move it in
  proportion: divide the difference between two corners of the same face by the distance between them, and multiply by
  how far the vertex moves;
- **the box by which the list is left out.** Each of the maps' 1,348 drawn lists begins by loading eight vertices, the
  last of its vertex list, and `gsSPCullDisplayList`: if all eight lie off the same side of the picture, the rest is
  skipped. They are the corners of exactly the space that the mesh fills (checked for all). If the mesh grows and they
  stay, the whole model disappears while only its new part is in view.

**Units.** A placed model's `angle` is in degrees, but for a dust emitter's (`MODEL_KIND_DUST_PUFFS`), in radians. A
door's, an entrance's, a person's and a chest's are in radians.

**A model is drawn and stood on at `model_scale` times its numbers,** and so is the box: at scale 2, vertices raised by
40 raise the floor by 80.

<a id="what-each-field-of-a-rooms-fights-moves"></a>

### What each field of the encounter records affects

A room's fights are three lists that have to agree: the **zones** Brian can be in, the **spots** a fight can stand on,
and the **packs** the zones name.

| Record | Field | What it decides | What follows from it, and what to mind |
|---|---|---|---|
| `Submap.flags` | `SUBMAP_ENCOUNTERS` | whether there are fights | no people are set up in such a room, its `area` loads the monster set, and Brian's agility grows with every 800 units he walks instead of 1,500 |
| `EncounterZone` | `x`, `z`, `width`, `depth` | the ground these packs belong to | the first zone in the list that holds Brian is taken, so where two overlap their order decides (eight pairs in the game do). Ground outside every zone has no fights, but his steps there still raise the chance, so the first one after it comes sooner |
| | `encounters` | how many packs, then the packs, by their places in the room's list | every place is equally likely, so a pack named twice comes twice as often (one zone of the game does this). Seven at the most |
| `EncounterCircle` | `x`, `z` | where a fight can stand: the middle of its ring | a fight begins only where Brian is 50 to 90 units from one; with none at that distance the roll is lost and the chance stays as high as it was. Of those he is in reach of, the first six in the list count. The ring is 100 units wide to each side whatever the room, and Brian escapes by walking out of it: where walls close it in, he cannot |
| `EncounterPack` | `position_index` | the first of the positions its enemies take, one each, in the order they are listed | the list has to reach as far as the most enemies the pack can bring; one that is too short is read past its end |
| `EnemySpawnData` | `enemy_type` | the monster: its row in the base records of the room's set | the same number is another monster in a room of another `area` |
| | `base_count`, `count_variance` | how many: the first, and up to the second more | six in all at the most, and nothing checks it. A larger pack does not act more often, since one enemy acts after each of Brian's turns. It lasts longer, gives more experience, and still leaves one item at the most |
| the positions | `x`, `y` | a place beside the spot (`x`) and from the spot toward Brian (`y`) | they know nothing of the enemies' sizes, the walls or the floor. Each is pushed out of a wall once as it is set down, to the side its middle is on, which can be the wrong one. Those that overlap are pushed apart as the fight begins, and one set down where there is no floor stands at Brian's height |

**Fights in a room that had none.** The room's flag alone does nothing. `InitEncounters` takes row number `room` of the
map's two lists, `EncounterZoneList` and `EncounterSet`, so both need a row at that place, with empty ones (`NULL`, 0)
for the rooms between. 20 maps have no lists at all: there both pointers of the map's row in `gMapTable`
(`src/world/map_tables.c`) have to be set too. And the room's `area` has to be 0 to 5, whose monster sets there are.

The other limits are in [BATTLE.md](BATTLE.md), "Limits a change must respect", and what each zone can bring is in
[MONSTERS.md](MONSTERS.md), "Where they are met", which `python3 tools/combat.py json` writes for a changed build.

## Rows in main's map tables

A row can be added to the tables in main's data that list the maps' signs, spirits and objects with no other edit: each
loop over one counts its rows. The maps' own tables share a count, a named constant: the compiler refuses a table with
more rows than it, and `tools/check_decls.py` one with fewer. What each row may hold is bounded by the arrays the game
copies it into:
- **The maps** are `MAP_COUNT` (36, `src/world/world_types.h`): `gMapTable` (the headers) and `gPropAlpha` (the
  see-through models' alpha, both `src/world/map_tables.c`) and `gBattleCameraMapAdjust` (`src/battle/encounter.c`) have
  a row per map. A save stores the map as a word and the respawn map as a half-word; `gMapBgmTable`'s rows store it in
  16 bits ([AUDIO.md](AUDIO.md)). What a 37th map would need, in these tables and elsewhere:
  [NEW_FILES.md](NEW_FILES.md#a-new-map).
- **Signs** (`gSigns`, `src/world/signs.c`): `LoadRoomSigns` copies every row for the current map and room into
  `gRoomSigns`, which holds 16 with no bound check in the code: at most 16 signs in a room. A sign's name and text are
  offsets into the dialogue bank's sign part (`LoadSignText` copies 0x20 and 0x200 bytes). The build refuses what the
  game would read wrongly (`tools/check_signs.py`, after the link): a 17th sign in a room, a name or text whose end is
  past the bytes copied, an offset that is no string's start. `tools/text_build.py` already refused a string marked
  `name` over 0x20 bytes or any over 0x200; the check covers how `gSigns` uses each string. A patch to a built ROM is
  not checked. A copy that runs past the part's end reads the item icons' palettes after it, harmlessly while the string
  ends inside its window: five of the original's texts do.
- **Spirits** (`gSubmapSpiritTable`, `src/world/spirits.c`): `SetupMapSpirits` takes the first row for the current map
  and submap and copies its spots into `gSubmapSpirits`, which holds 8 with no bound check: at most 8 spirits in a
  submap. A spot's flag is a bit of `gSpiritsFound` (16 bytes, flags 0-127), which a save keeps.
- **Map objects** (`gMapObjectTable`, `src/world/map_objects.c`): `SpawnMapObjects` takes the first row for the current
  map, then that map's list for the submap; `gMapObjects` holds 16 with no bound check: at most 16 objects in a submap.
  An object's opened flag is a bit of `gObjectsOpened` (32 bytes, flags 0-255), which a save keeps.

  Brian finds the object in front of him for A (`FindMapObjectInFront`) near its use point and facing its `useYaw`
  within 45 degrees, as meant. But the test wraps the yaw difference by pi, not 2 pi. So unless `useYaw` is 0 a band of
  facings 135 to 180 degrees away also passes (20 to 45 degrees wide: 72 of the 88 records). And the records near +-pi
  refuse the part of their window across +-pi (25 to 45 degrees for 18, a rounding sliver for 7 more). That holds while
  Brian's yaw is within +-pi: a pickup and a passage through a door model set it from an angle they do not wrap, which
  can leave it outside until he turns, and then even `useYaw` 0 can be tested wrongly. A defect of the original, marked
  `BUG` (computed over the records in single precision, not run).

**A row added, demonstrated**: a build from this source with a 39th `gSigns` row, a third sign on map 2 submap 0 with
the first one's strings, and no other edit (with the changed rule table and boss row in [BATTLE.md](BATTLE.md)).
- **What moved**: the table grew by its row, 32 bytes (signs.c's data from 0x4D0 to 0x4F0 bytes), and the code that
  reads it grew too: `LoadRoomSigns` handles the rows its unrolled loop does not cover ahead of the loop, two with 38
  rows and three with 39, so it is 68 bytes longer (signs.c's code from 0x420 to 0x460 bytes, its padding taking 4). The
  code and data between signs.c's code and its data moved 0x40, and everything after its data 0x60, main's .bss
  included. The ROM grew 96 bytes, to 16,777,312.
- **The checks the tools make all passed:**
  - 2,793 main symbols follow their input sections. (The changed units' own symbols, and those outside any input
    section, 183, are not judged by an offset: the ROM diff covers the changed units.)
  - The 551 words in the binary pieces equal to a main symbol follow.
  - The 44 ROM offsets built in code with lui + addiu that point after main follow. (72 other constants in that range,
    lui + ori or a load or store base, are not counted.)
  - The boss files' table follows.
  - The ROM diff explains every changed byte.

Words in binary data that might hold a ROM offset cannot be classified by value, as for every changed build. Configured
again from the ROM, the tree built the same ROM: the changes are source.
- **In the game**: map 2 submap 0 loaded three signs, rows 9, 10 and 38, the new one at its position with its strings
  (the original build: two, rows 9 and 10) [traced; the warp to the room forced].

## Limits

- **The collision meshes no geometry names:** the first piece of gameplay_common, of interiors_common and of every
  region block is a chain of the game's collision meshes, a run of `GeometryVertex` then the `GeometryFace` records over
  it, repeated (172 meshes); each face's stored normal lies along its own triangle's. Their faces' flags: the region
  pieces' 0x600 (FACE_FOR_ALL | FACE_FOR_CAMERA, a value no face the maps' geometry names has), gameplay_common's 0x200
  (FACE_FOR_ALL), interiors_common's 0x200 and 0x1 (FACE_FOR_MOVEMENT). Some meshes come in mirrored pairs, most of them
  in regions 0, 1 and 3; regions 0, 2, 3 and 5 begin with the same 8-vertex, 2-face mesh. Of field_shared's four raw
  records, two are such meshes (+0x558; +0x15F0, that same first mesh, flags 0x200) and two are vertex runs after the
  vertices their faces use, which no face indexes (+0x248, +0x1220).

  Each piece is a unit of collision records (`maprecords`), named `<block>OrphanColVtx_<offset>` and
  `<block>OrphanFaces_<offset>`; the two runs are `gFieldSharedColVtx_00248` and `_01220`.

  Every search run finds them unreferenced: no symbol; no aligned word, here or in Quest 64's ROM (which holds the same
  bytes at the same offsets); no address that this game's code builds; no ROM address. Every load of these blocks takes
  the whole block. And the collision code reads faces only through a model's geometry record (`ModelGeometry`), none of
  which names them. That they are the collision of objects placed in maps is an inference from their shapes.

  A read watch was set over each piece in a map that loads it (maps 13, 3, 5, 7, 9 and 12, submap 0, entrance 0). It was
  armed from the map loader's entry through the load (every block's but gameplay_common's, which loads only when
  `gCurrentMap` is -1), the arrival (the objects', Brian's and the NPCs' spawning) and 1,759-2,808 frames of play, with
  Brian standing on a floor the polls find and the collision poll seen running after it. It saw no read, so they are
  unread in that run. Other rooms, entrances, movement, events and battles are not covered, so they are not shown
  unused: a build that changes them keeps the original's behaviour only as far as nothing reads them.
- The shared blocks' bytes that no reader reaches and that stay raw pieces:
  - four pictures in 16-bit texels that no list loads: gameplay_common +0x1BB0, 0x1800 B, at 64 texels wide grass over
    water; +0x7BB0, a 32x32 water surface; interiors_common +0x103C0, after its end-command word a 32x32 metal frame or
    bars; +0x1B748, a 64x32 carved wooden frieze. Their shapes are read from their content, not from a load, so they are
    not typed;
  - interiors_common's 8 zero bytes at +0x21748;
  - in segment 1 a quad at +0x2F8: four vertices and the list after them that loads them, which no list or code reaches.

A CPU watch cannot see the RSP and RDP read them, and an address a CPU-built list could compute from a neighbouring
named record is not searched for.

The meshes no table names are raw records: each a vertex run and the list after it that loads it, found by their
structure, 19 of them (gameplay_common 1, interiors_common 11, region_0 1, region_1 1, region_4 4, field_shared 1),
declared `RawVtx` and `RawGfx` and named `<block>Orphan<the list's offset>Vtx` and `DL`. Their texture and vertex
addresses are written as names, so they follow a change before them; nothing reads them, so check one before drawing it.
The three textures only they load are images shaped by those loads (gameplay_common +0x13B0, 32x32; region_0 +0x36B0 and
region_4 +0x3480, 32x64; RGBA16), and nothing the original game plays draws them (`tools/asset_undrawn.tsv`).

Room to grow: a region block up to Brian's animation buffer (0x80200000; 1,424-19,296 B today), field_shared up to the
region block (29,936 B), gameplay_common and interiors_common through the maps above them (about 100 KB, bounded by map
21 under gEventBlob).
- The NPC files are built from typed sources ([NPCS.md](NPCS.md)); the maps' NPC records name their records.
- Inferred lengths stay inferred (each marked); a runtime check covers only what it ran.
