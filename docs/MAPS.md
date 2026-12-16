# Eltale's maps: the world data, as the game reads it and as this source builds it

The game's 36 maps (gMapTable's rows, `src/game/sound.c`) are built from typed C: every record a C type from
`include/map_format.h` and `include/quest_types.h`, every reference in and out of a map a name, so a change to a map's
records moves its later data and everything that points at it follows. The original ROM is rebuilt byte for byte.
This page says what the data is, how the game loads and reads it, how the build represents it, and how to change it.
Which place each map and room is, and what is in it, is in [WORLD.md](WORLD.md) and [WORLD_INDEX.md](WORLD_INDEX.md).

## Where a map lives in RAM

LoadMap (`src/game/map.c`) loads, for the map `gCurrentMap` names:

| What | RAM | When |
|---|---|---|
| gameplay_common (shared block, typed) | 0x80100000 | every map uses it; loaded only when `gCurrentMap` is -1 (a new game, a load or a respawn after a defeat, the ending, the staff credits) and kept through the map changes after it (the Controller Pak manager is there at boot, before it) |
| an outdoor map (0-12, 26-35) | 0x8010FE00 | its gMapTable row's load address |
| interiors_common (shared block, typed) | 0x8010FE00 | the interiors, 13-25 (row flags & MAP_INTERIOR) |
| an interior map (13-25) | 0x801539F0 | its row's load address |
| the ending's data (gEventBlob) | 0x801C0000 | kept resident by the ending beside the map a scene loads: every map's RAM ceiling |
| field_shared (shared block, typed) | 0x801E0000 | maps 3, 5, 7, 12 |
| region_0 .. region_5 (shared blocks, typed) | 0x801F8000 | the row's regionBlock, through gRegionBlocks, when flags & (MAP_TOWN \| MAP_INTERIOR \| MAP_FIELD) |

The maps share RAM, one at a time. The shared blocks are built from typed sources too: their textures, vertex runs,
display lists, collision records and (gameplay_common's) the map objects' model and animation table. A map names the
block records it uses, and each record is the block's own symbol, so a record that changes size moves the records
after it and every reference follows. A name's suffix is the record's offset in the original block
(`gRegion2Tex_02210`): an identifier, which stays when the block changes. The linker asserts each block's RAM (where
LoadMap loads it) and a ceiling (what is loaded above it), and each map's end against gEventBlob (its ceiling). The
outdoor maps and interiors_common are linked where gameplay_common ends, the interior maps where interiors_common
ends (splat's `follows_vram`; configure.py rounds the address up to 16, as the ROM is), so those two blocks can grow and their maps move with them. `tools/shared_assets.py`
lists every record of the blocks and what uses it (maps, main's C, skies). NPC records name their models and names in the NPC files, which
are built from typed sources too (`gNpcArea6Chr058D0Anims`, `gNpcArea6Name_5C148`, `gShannonAnims`; `docs/NPCS.md`):
each follows its record.

## The map file (sMapData, the gMapTable row)

The row holds the ROM range, the load address and the pointers below (as names); the C types are the game's.

| Header field | Records | Count, and its evidence |
|---|---|---|
| submaps | Submap[] (0x18): model set, light, doors, entrances, area, flags | the header's last word, which no code reads |
| Submap.doors / entrances | MapDoor[] (0x24) / MapEntrance[] (0x14) | doorCount / a u16 no code reads |
| modelSets | MapModelData[] (0x2C) | the largest a submap names + 1 (inferred) |
| MapModelData.transforms | ModelTransform[] (0x18): x, y, z, angle, scale, index, flags | transform_count |
| MapModelData.tile_offsets, wall_defs | u16 indices into the lists; the lists: a count and that many transform indices | the tiles; the lists the offsets name |
| geometry | ModelGeometry[] (0x20): display list, collision faces (GeometryFace, 0x14), collision vertices (GeometryVertex, 8) | the largest a drawn model names + 1 (inferred) |
| lights | MapLight[] (0x20) and LightKey[] (0x3C) | the largest a submap names + 1 |
| propGfx | MapPropGfx[] (8: setup and model display lists, by prop type) | see Props |
| cameras | MapCameras[] per submap, CameraSetup[] (0x38; [VIEW.md](VIEW.md)) | one per submap; count |
| cameraNavmesh, actorNavmesh | NavMeshData per submap: wall vertices, indices, groups | one per submap |
| encounters, encounterSets | EncounterZoneList[], EncounterSet[] per submap | up to the last submap whose flags have SUBMAP_ENCOUNTERS |
| npcList | sMapList: count and NpcRecord[] (0x2C) | count |

Main's other tables into a map: gMapObjectTable (SpawnMapObjects, `src/game/map_objects.c`), gSubmapSpiritTable (SetupMapSpirits,
`src/game/spirits.c`), DrawMapTranslucent' sTextures and sHeights (`src/game/map.c`), and gLavaPalette, map 29's palette that
UpdateLavaPalette rotates (a name of map 29's record). Nothing else outside the maps holds an address of their records:
a sweep of every code site that builds an address in the maps' RAM and every aligned word outside them found these
tables and that palette, and otherwise text bytes, the shared blocks' own pointers and data with no structure.

### Models, tiles and what is drawn

- **Placed models** (`ModelTransform`): each has a place, an angle, a scale, an index and a word of flags (`MODEL_` and the
  kinds `MODEL_KIND_` in `include/quest_types.h`). Over the rooms' model sets there are 7,092, with 29 distinct words. The
  kind is `flags & 0xFF`, or 0 for a model on a path (`flags & 0x2000`), and `SortMapModels` puts each model of the tiles
  drawn into the list of its kind. In the order they are drawn ([VIEW.md](VIEW.md), "The frame"):

  | Kind | What | How it stands | `index` |
  |---|---|---|---|
  | 0, 8 | the ground, the buildings, the things in them: the first list, or with `flags & 0x4000` the late list after it | its place, angle and scale; a path or a door moves it (below) | a geometry entry |
  | 0x82 | spinning models | turned by its angle, then spun ([EFFECTS.md](EFFECTS.md#the-spinning-props)) | a geometry entry |
  | 0x10 | the props: trees and the like (657) | flat, facing the camera | the prop type (`gMapHeader->propGfx[index]`) |
  | 0x7F, 0x80 | see-through models | its place, angle and scale | a geometry entry |
  | 1 to 3 | floating models (13) | sways about its place (below) | a geometry entry |
  | 0x40 to 0x44 | scrolling textures | its place, angle and scale; the picture runs (below) | a geometry entry |
  | 0x11, 0x12 | flames ([EFFECTS.md](EFFECTS.md#the-flames)) | facing the camera | the count of its frames, seeded at random when the map loads |
  | 0x81 | environment objects: nothing but their smoke is drawn | | not read |
  | 0x83, 0x84 | dust emitters; no map places one | | their counts |
  | 4 to 7, 9 to 0x0F | no list draws them; they collide (`PollModelInstance` polls the kinds below 0x10) | | |

  The see-through and the floating models share one list, in the order the tiles give them.
- **The late list** is drawn after all of the first because most of its models hold a mark on another model's surface: 92 of
  the 97 hold a decal, which needs the surface under it drawn before (counted).
- **The see-through pass** draws the kinds 0x7F, 0x80, 1 to 3 and 0x40 to 0x44: 212 models in the rooms' sets. Their display
  lists set the render mode themselves. 208 are translucent and write no depth; their opacity is the map's `gPropAlpha`,
  despite its name not the props'. The other four are opaque, write the depth and take their alpha from their texture: map 2's
  set 0 model 35, map 11's set 1 model 6 and set 2 model 5, and map 32's set 0 model 95 (counted).
- **What moves them:**
  - **A path** (`flags & 0x2000`): `gMapModelPaths[(flags & 0xF00) >> 8]` holds keys like a figure's part
    ([PLAYER.md](PLAYER.md), "Sampling"). The position sampled, times the model's scale, is added to the model's place;
    its angle stays. The path's current frame is kept in the flags' low byte and goes on by one each frame the model is
    drawn, round again at the path's end. In the first list only, where every path model is.
  - **A door** (`flags & 0x100` on a model without a path; `FindDoorAnim`): while its door's animation runs, the model
    is slid along its own x axis and turned, by the animation's sampled position and angle (`gDoorAnims`,
    `UpdateDoorAnimations`). In the first list only, again. 415 models carry the mark: 375 are animated (named by a kind
    2-4 door, or the arrival model of an entrance a kind-2 door leads to) and 40 never; two kind-2 doors (map 30, room
    11) name a model without it, so their animation runs unseen.
  - **Floating** (kinds 1 to 3): about its rest place, x by A sin(p + 225 degrees), z by B sin(p + 45 degrees) and y by
    C sin(q). p and q start at 0 when the map loads, the same for all models of a kind, and go once round in 186 frames
    (kind 3's q in 256).

    | Kind | A (x) | B (z) | C (y) |
    |---|---|---|---|
    | 1 | 6.6 | 32.8 | 1.1 |
    | 2 | 32.8 | 6.6 | 1.1 |
    | 3 | 10.9 | 10.9 | 0.7 |

    The rest places pair with the models in the order they are visited, fixed in the data: all 13 are untiled. Every LoadMap
    resets the rests, a change of submap too, which reloads no record, so each room change within a map moves a floating
    model's rest by its sway at the last visit, a defect of the original marked BUG: seen in ares in map 12 as equal steps of
    about (+21.8, +0.3, -21.8) per round trip of equal stays; a change of map puts the rests back.
  - **A scrolling texture** (`DrawMapTranslucent`: `sTextures[kind - 0x40]`, an RGBA16 tile 32 wide and `sHeights`
    rows): the texture's place on the surface moves by two texels a frame toward greater t, the same for all (`sScroll`,
    taken off the t coordinate): the picture moves from where its first row lies toward where its last lies. On 11 of
    the 15 lists that is downwards, on the other four along the ground (worked out from their vertices). The colour
    formula `DrawMapTranslucent` sets for them, which would multiply by the light twice, never shows: each of the 15
    lists sets the usual one itself. `sTextures` has five entries: a kind 0x45 would pass SortMapModels' test and read
    past them, but no map places one.
- **The other bits.** Bits 8 to 11 are read three ways: with 0x2000 the path, with 0x1000 the sound, and otherwise only bit 8,
  the door mark. `flags & 0x1000` makes a looping sound source (`gMusicSourceSounds[(flags & 0xF00) >> 8]`: the shipped
  models use `SFX_MAP_SOURCE_1` and `_3`): DrawMapFrame plays the nearest within 600 units of Brian (`PlaySoundNow`, full
  within 200, fading out to 600) and stops slot 4 when none is left. `flags & 0x8000` sets the model onto the floor at each
  room load (all 657 props have it). 113 plain models carry 0x400, which no code reads.
- **Angles** are in degrees, but for two kinds: a prop's is replaced when the map loads by its row of `gPropFloorNormals`
  (256 rows with no bound, 88 at most in the data, map 2), and a dust emitter's (0x83) is used as radians.
- **A low byte read as a kind.** LoadMap and PollModelInstance read a path model's current frame as a kind, to no effect in the
  shipped data: no path model has collision faces, and one taken for a prop at a room load keeps its angle 0 or is in a
  one-room map. LoadMap starts a flame's count by testing the whole word against 0x11-0x14, not the kind: a flame with a
  high bit would start at 0 (no shipped flame has one).
- **The frame's lists have no bound** (SortMapModels appends to each, a tile visited twice twice over):
  `gDrawList` and `gLateDrawList` 256 entries each; the translucent list (0x7F, 0x80 and the floating kinds)
  256, declared as `gTranslucentProps[44]` and the 0x350 bytes of `D_80082910` after it, two declarations for the
  .bss order's sake ([DECLARATIONS.md](DECLARATIONS.md)) that the code fills as one list; `gFlameProps`,
  `gPropsNear` and `gScrollingProps` 256; `gFloatingRests` 32; LoadMap's `gPropFloorNormals` 256 rows. The
  original's data, every camera tile of every set: up to 288 in the first draw list (map 26's set 0) and 57 in
  the translucent list (map 27's set 0); 88 props in one set (map 2). Measured in ares on the original ROM with
  Brian standing on those rooms' floor: 286 in map 26's first list (its late list is empty, so the 30 pointers
  past 256 land in `gLateDrawList` and are read back in order) and 56 in map 27's translucent list. A set that
  draws more than 256 in the first list together with any late model would overwrite one list with the other; a
  port's lists must hold the original's counts.
- **Tiles** (DrawMapFrame, PollWorldCollision): a set of tile_columns x tile_rows tiles of tile_w x tile_d from
  (min_x, min_z); tile = columns x z index + x index; its list is `wall_defs[tile_offsets[tile]]`. An untiled set (tile
  mode 0) is drawn from `wall_defs[tile_offsets[0]]` but polled for collision from `wall_defs` itself: the same list
  while tile_offsets[0] is 0, as in every original set (a change to it would split what is drawn from what collides).
  DrawMapFrame draws
  the camera's tile and a neighbourhood from gTileOffsets1-4 (`src/game/sound.c`) by the set's mode: 1 (157 entries, a disc
  reaching seven tiles each way; maps 26, 27, 29, 30, 35), 2 (89, a disc reaching five; maps 28, 31, 32, 33), 3 (9, three by
  three; no map), 4 (21, five by five without the corners; map 9); any other mode tile 0 alone. Mode 1
  lists (2, -6) twice and never (3, -6); mode 4 (-1, -2) twice and never (1, -2): game data, kept. **The tile offsets
  are u16 indices, not pointers**: a list made longer moves the later lists, and the later tiles' offsets must follow.
- **Props** (DrawMapProps): while props are near, loads the table's entries for types 0-3 every frame and draws a type
  only for its props.
  The table is typed over the largest type a prop uses + 1, and further entries that pass the structural test
  (maps 13, 16, 23, 25: types no prop has; marked "drawn by no prop" with the lists only they reach).
- **Collision** ([MOVEMENT.md](MOVEMENT.md) has the service, the faces' flags and the movers): PollWorldCollision polls the models of the sample's tile, then the set's non-tiled list, and stops at
  the first model whose faces give a floor (terrain height); PollModelInstance polls a model only if `flags & 0xFF` is
  below 0x10 (props, flames, translucent models and the other special kinds give no floor; a path-following model's low byte
  is its frame). A geometry entry's collision vertices are in the model's
  own space: the transform's position, angle and scale apply (map 9's model 39 draws geometry 13 at scale 2, so its
  vertices raised by 40 raise the floor by 80: run and measured). The collision is not the drawn mesh: a change to one
  does not change the other. Walls are the submap's actor navmesh (PushOutOfWalls). A placed model has no wall of its
  own, except a prop (kind 0x10): Brian, the NPCs and the enemies are pushed out of a circle around each prop of
  gPropsNear, of their own radius plus 2 x the prop's scale (PushBrianOutOfEnemies, PushNPCOutOfBrian, PushEnemyOut).
  gPropsNear holds the props of the tiles around the camera's eye, which the last frame's drawing sorted
  (SortMapModels), not those around the mover: all of a room's when it has one tile, and a prop of a model set's
  untiled list wherever the camera is (the game's three untiled lists, maps 31 to 33, hold none). A prop placed in
  a room is solid (seen in a test: map 25's type-1 prop stops Brian).

### Encounters and spirits

- RollRandomEncounter: every 50 units of Brian's steps (a step into a wall counts: [BATTLE.md](BATTLE.md)) the chance
  grows by 50; a fight starts when rand(2000) < chance, if
  Brian is 50-90 units from a fight spot (at most 6 considered) and inside a zone. CreateEncounter: the zone's
  `encounters` is a count and that many pack indices; it draws one; each of the pack's spawn entries places
  base_count + rand(count_variance + 1) enemies on the set's position list from position_index. What each room's zones can bring is
  listed in [MONSTERS.md](MONSTERS.md).
- A pack table has no count: its length is the highest pack any zone names + 1. Submaps can share one (map 11:
  submaps 1 and 2, whose zones reach different highest packs: typed to the farther). Packs after that, which pass the
  structural test (maps 2, 27, 28, 29), are typed with the table and marked; packs inside it that no zone names (map
  2's 6, map 27's 1 and 2, map 29's 2) are typed with the table, unmarked. Neither kind is ever drawn in the original.
- SetupMapSpirits: gSubmapSpiritTable's row for the map and submap; each SpiritSpot is x, -z and a flag; y is polled.

### Textures

RGBA16, CI4 and CI8 images, as the lists load them (a tile's own size, or a block load's render tile). A CI texture's
palette is a record the lists load (G_LOADTLUT), gameplay_common's, or main's gMapPalette (the maps' palette, faded by
the time of day; its ROM source 0xD86170 gives the viewing palette). Before 24 of the 26 CI8 textures is a 256-colour palette no list loads: by its place and content, probably the one the texture was converted with; it changes nothing on screen; three images no list loads are stored with the props' and geometry textures ([ASSETS.md](ASSETS.md), "How the original stored its graphics"). A texture loaded in several shapes is one image record
in the shape most of its loads use; a run of rows several loads window (map 21: two images back to back, a third load
across both) is one record in the rows' common width; each other load start is a name at its offset.

## How the build represents a map

Each map is a code segment of typed subsegments (`eltail.jp.yaml`): `maprecords` units (C records written by
`tools/splat_ext/anim.py` through the project's C types), `gfx` display lists, `vtx` vertex runs, `rgba16` / `ci4tex` /
`ci8tex` images, and labelled `bin` pieces. Names are structural, by map and index (`gMap29Set00Lists`,
`gMap09Geo13Vertices`, `gMap25Prop1SetupDL`), declared in `include/maps.h` and scoped to their map in
`symbol_addrs.txt`. A table whose length no field states is typed over the range the code is shown to read, its note
starting "inferred length". Bytes nothing reaches are raw: `RawWord` tails after a table, or `bin` pieces, each noted
with what it holds. A raw word that points inside a record is written as the record's name and an offset.

The definitions were generated from the project's ROM map (a research tool that is not part of this repository),
a walk of the ROM's data from the code's own roots, which
also checks them (every typed map's subsegments, names, types, inferred marks, textures, main's references and the
shared blocks' asserts against the walk). `./configure` refuses a name a file takes from another map
(`tools/check_asset_names.py`): the maps share RAM.

## Changing a map

Edit a generated file under `assets/map_NN/`, keep the change with `python3 tools/asset_patches.py save FILE` (it is put
back after every extraction), then build and fix the boot checksum as
[ASSETS.md](ASSETS.md#changing-a-file-and-keeping-the-change) describes: `ninja` writes the changed ROM, whose
comparison with the original then fails, as it must for a changed ROM, and
`python3 tools/n64crc.py build/eltail.jp.z64` fixes the header's checksum. A
count printed as a number (an array in another unit, such as a set's transform_count) is changed by hand. A tile list
made longer needs the later tiles' offsets raised by the indices it gained. What to check after a change: main's tables and gLavaPalette
hold the new addresses (the link map, `build/eltail.jp.map`); no byte of the ROM differs without a reason (moved,
relocated or changed on purpose; `cmp -l` against your ROM lists the bytes); every reference into main still points
at its target. The project also walks the changed map with its ROM map's reader (outside this repository) and
compares it with the original but for the intended records. The worked example the maintainers ran: a model added in a mode-1 tile
(map 29) and a mode-4 tile (map 9) with the lists and offsets that follow, a pack no zone named made the one a zone
draws, a floor raised by 40 under a spirit spot, and a prop of a type no prop had placed (map 25).

## Rows in main's map tables

A row can be added to the tables in main's data that list the maps' signs, spirits and objects with no other edit: each
loop over one counts its rows. The maps' own tables share a count, a named constant: the compiler refuses a table with
more rows than it, and `tools/check_decls.py` one with fewer. What each row may hold is bounded by the arrays the game
copies it into:
- **The maps** are `MAP_COUNT` (36, `include/quest_types.h`): `gMapTable` (the headers) and `gPropAlpha` (the see-through models'
  alpha, both `src/game/sound.c`) and `gBattleCameraMapAdjust` (`src/game/encounter.c`) have a row per map. A save stores the map as a
  word and the respawn map as a half-word; `gMapBgmTable`'s rows store it in 16 bits ([AUDIO.md](AUDIO.md)).
- **Signs** (`gSigns`, `src/game/signs.c`): `LoadRoomSigns` copies every row for the current map and room into
  `gRoomSigns`, which holds 16 with no bound check in the code: at most 16 signs in a room. A sign's name and text are
  offsets into the dialogue bank's sign part (`LoadSignText` copies 0x20 and 0x200 bytes). The build refuses what
  the game would read wrongly (`tools/check_signs.py`, after the link): a 17th sign in a room, a name or text whose
  end is past the bytes copied, an offset that is no string's start. `tools/text_build.py` already refused a
  string marked `name` over 0x20 bytes or any over 0x200; the check covers how `gSigns` uses each string. A patch
  to a built ROM is not checked. A copy that runs past the part's end reads the item icons' palettes after it,
  harmlessly while the string ends inside its window: five of the original's texts do.
- **Spirits** (`gSubmapSpiritTable`, `src/game/spirits.c`): `SetupMapSpirits` takes the first row for the current map and
  submap and copies its spots into `gSubmapSpirits`, which holds 8 with no bound check: at most 8 spirits in a
  submap. A spot's flag is a bit of `gSpiritsFound` (16 bytes, flags 0-127), which a save keeps.
- **Map objects** (`gMapObjectTable`, `src/game/map_objects.c`): `SpawnMapObjects` takes the first row for the current map, then
  that map's list for the submap; `gMapObjects` holds 16 with no bound check: at most 16 objects in a submap. An
  object's opened flag is a bit of `gObjectsOpened` (32 bytes, flags 0-255), which a save keeps. Brian finds the
  object in front of him for A (`FindMapObjectInFront`) near its use point and facing its `useYaw` within 45
  degrees, as meant: the test wraps the yaw difference by pi, not 2 pi, so unless `useYaw` is 0 a band of facings
  135 to 180 degrees away also passes (20 to 45 degrees wide: 72 of the 88 records), and the records near +-pi
  refuse the part of their window across +-pi (25 to 45 degrees for 18, a rounding sliver for 7 more). That holds
  while Brian's yaw is within +-pi: a pickup and a passage through a door model set it from an angle they do not
  wrap, which can leave it outside until he turns, and then even `useYaw` 0 can be tested wrongly. A defect of
  the original, marked `BUG` (computed over the records in single precision, not run).

**A row added, demonstrated**: a build from this source with a 39th `gSigns` row, a third sign on map 2 submap 0 with
the first one's strings, and no other edit (with the changed rule table and boss row in [BATTLE.md](BATTLE.md)).
- **What moved**: the table grew by its row, 32 bytes (signs.c's data from 0x4D0 to 0x4F0 bytes), and the code that reads
  it grew too: `LoadRoomSigns` handles the rows its unrolled loop does not cover ahead of the loop, two with 38 rows and
  three with 39, so it is 68 bytes longer (signs.c's code from 0x420 to 0x460 bytes, its padding taking 4). The code and
  data between signs.c's code and its data moved 0x40, and everything after its data 0x60, main's .bss included. The ROM
  grew 96 bytes, to 16,777,312.
- **The checks the tools make all passed**: 2,793 main symbols follow their input sections (the changed units' own
  symbols, and those outside any input section, 183, are not judged by an offset: the ROM diff covers the changed
  units); the 551 words in the binary pieces equal to a main symbol follow; the 44 ROM offsets
  built in code with lui + addiu that point after main follow (72 other constants in that range, lui + ori or a load or
  store base, are not counted); the boss files' table follows; the ROM diff explains every changed byte. Words in binary
  data that might hold a ROM offset cannot be classified by value, as for every changed build. Configured again from the
  ROM, the tree built the same ROM: the changes are source.
- **In the game**: map 2 submap 0 loaded three signs, rows 9, 10 and 38, the new one at its position with its strings
  (the original build: two, rows 9 and 10) [traced; the warp to the room forced].

## Not typed, and known limits

- **The collision meshes no geometry names:** the first piece of gameplay_common, of
  interiors_common and of every region block is a chain of the game's collision meshes, a run of `GeometryVertex`
  then the `GeometryFace` records over it, repeated (172 meshes); each face's stored normal lies along its own
  triangle's. Their faces' flags: the region pieces' 0x600 (FACE_FOR_ALL | FACE_FOR_CAMERA, a value no face the
  maps' geometry names has), gameplay_common's 0x200 (FACE_FOR_ALL), interiors_common's 0x200 and 0x1
  (FACE_FOR_MOVEMENT). Some meshes come in mirrored pairs, most of them in regions 0, 1 and 3; regions 0, 2, 3 and 5
  begin with the same 8-vertex, 2-face mesh. Of field_shared's four raw records, two are such meshes (+0x558; +0x15F0,
  that same first mesh, flags 0x200) and two are vertex runs after the vertices their faces use, which no face
  indexes (+0x248, +0x1220). Each piece is a unit of collision records (`maprecords`), named
  `<block>OrphanColVtx_<offset>` and `<block>OrphanFaces_<offset>`; the two runs are `gFieldSharedColVtx_00248` and
  `_01220`. They are unreferenced by every search run: no symbol; no aligned word, here or in Quest 64's ROM (which
  holds the same bytes at the same offsets); no address this game's code builds; no ROM address; every load of these
  blocks takes the whole block; and the collision code reads faces only through a model's geometry record
  (`ModelGeometry`), none of which names them. That they are the collision of objects placed in maps is an inference
  from their shapes. A read watch over each piece in a map that loads it (maps 13, 3, 5, 7, 9 and 12, submap 0,
  entrance 0), armed from the map loader's entry through the load (every block's but gameplay_common's, which loads
  only when `gCurrentMap` is -1), the arrival (the objects', Brian's and the NPCs' spawning) and 1,759-2,808 frames of play,
  Brian standing on a floor the polls find and the collision poll seen running after it, saw no read, so they are
  unread in that run; other rooms, entrances, movement, events and battles are not covered, so they are not shown
  unused: a build that changes them keeps the original's behaviour only as far as nothing reads them.
- The shared blocks' bytes no reader reaches that stay raw pieces: four pictures in 16-bit texels no list loads
  (gameplay_common +0x1BB0, 0x1800 B, at 64 texels wide grass over water; +0x7BB0, a 32x32 water surface;
  interiors_common +0x103C0, after its end-command word a 32x32 metal frame or bars; +0x1B748, a 64x32 carved wooden
  frieze; their shapes are read from their content, not from a load, so they are not typed), interiors_common's 8
  zero bytes at +0x21748, and in segment 1 a quad at +0x2F8 (four vertices and the list after them that loads them,
  which no list or code reaches). A CPU watch cannot see the RSP and RDP read them, and an address a CPU-built list
  could compute from a neighbouring named record is not searched for. The meshes no table names are raw records: each a vertex run
  and the list after it that loads it, found by their structure (the ROM map's orphan-mesh reader), 19 of them
  (gameplay_common 1, interiors_common 11, region_0 1, region_1 1, region_4 4, field_shared 1), declared `RawVtx`
  and `RawGfx` and named `<block>Orphan<the list's offset>Vtx` and `DL`. Their texture and vertex addresses are
  written as names, so they follow a change before them; nothing reads them, so check one before drawing it. The
  three textures only they load are images shaped by those loads (gameplay_common +0x13B0, 32x32; region_0
  +0x36B0 and region_4 +0x3480, 32x64; RGBA16), and nothing the original game plays draws them
  (`tools/asset_undrawn.tsv`). Room to grow: a region block up to Brian's animation buffer (0x80200000; 1,424-19,296 B today),
  field_shared up to the region block (29,936 B), gameplay_common and interiors_common through the maps above them
  (about 100 KB, bounded by map 21 under gEventBlob).
- The NPC files are built from typed sources (`docs/NPCS.md`); the maps' NPC records name their records.
- Inferred lengths stay inferred (each marked); a runtime check covers only what it ran.
