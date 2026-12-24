# People (NPCs)

[Documentation](README.md) · Gameplay

The characters beside Brian (townspeople, shopkeepers, Shannon, the ending's figures) are models in three kinds of file:
the seven area files (`npc_blob_0` to `npc_blob_6`), Shannon's block (`shannon_actor`) and the objects that people hold
(`npc_held_objects`). This page describes the contents of these files, how the game loads them, how NPCs are placed, and
what happens when Brian talks to one. It also explains how the parts of any character model are assembled, how the build
represents the files, and which parts of them remain untyped. To change the shape of a model, see
[MODELS.md](MODELS.md).

**Where to find the rest.** The records that place the people belong to the maps ([MAPS.md](MAPS.md)); their type is
`NpcRecord` in `src/actors/actor_types.h`. [WORLD_INDEX.md](WORLD_INDEX.md) lists every character by name.

**On this page:** [Where the files live in RAM](#where-the-files-live-in-ram) · [What places an
NPC](#what-places-an-npc) · [What an NPC does when talked to](#what-an-npc-does-when-talked-to) · [A model](#a-model) ·
[How the build represents the files](#how-the-build-represents-the-files) · [Changing an NPC](#changing-an-npc) ·
[Limits](#limits)

## Where the files live in RAM

`LoadNPCArea(area)` (`src/actors/npc_enemy.c`) runs when a submap without random battles is entered (`SetupNPCs`) and
for each ending scene (`LoadEndingScene`). It loads three files, always at the same addresses:

| File | Size | RAM | Loaded by | The next RAM in use |
|---|---|---|---|---|
| `npc_held_objects` | 9,760 B | 0x8020C0D0 (the overlay slot, `func_8020C0D0`) | `LoadNPCArea` | the area file, which follows it |
| `npc_blob_<area>` | 176,288 - 392,272 B | `gNpcFileBuffer` (the held objects' end: 0x8020E6F0 in the original) | `LoadNPCArea`, the area's `gNpcBlobs` row | `gShannonActorData` (0x802A0000) |
| `shannon_actor` | 31,680 B | `gShannonActorData` (0x802A0000) | `LoadNPCArea` | the boss buffer (`gBossVAddr`, 0x802A7BC0 in the original), which follows it |

The area is the submap's `area` field (`Submap.area`), the same index that picks a monster set in a battle area: the NPC
files and the monster sets start at the same RAM in the original (`gNpcFileBuffer`, `gMonsterFileBuffer`) and are never
loaded together, and the title, intro and epilogue overlays load over the held objects' slot. Brian's model
(`brian_model`, at `brian_model_LINK`, 0x80206000 in the original, loaded once by `InitBrian`) lies just below the slot
and stays loaded; one NPC file's lists take a texture from it ([PLAYER.md](PLAYER.md)).

The RAM layout's definition places the three ([MEMORY.md](MEMORY.md)): the area files follow the held objects, the boss
buffer follows Shannon's block, and the link stops a file that would reach the next RAM in use. The largest area file,
`npc_blob_0`, has 203,968 bytes of room below `gShannonActorData`: the held objects can grow by as much, moving every
area file; Shannon's block can grow into the 127,792 bytes above Mammon's file, moving the boss files.

## What places an NPC

An `NpcRecord` (0x2C bytes) places one NPC: its submap, talk type and parameter, its two messages (offsets into the
dialogue bank: `DLG_NPC_<offset>`), its model (`anims`, the model's animation table), its name (a pointer into a name
pool), the animation it plays when talked to (`talkAnim`), its position, angle and scale. Two kinds of list hold them:

- each map's NPC list (`gMap<map>NpcList`, the map header's `npcList`): `SetupNPCs` spawns the records of the current
  submap; the submap's area decides which file is loaded, so a record names a model in that area's file (or in Shannon's
  block, which every area loads). Who is there depends only on the submap (no story flag, time or day), and `SetupNPCs`
  spawns no one in a submap with random battles (`SUBMAP_ENCOUNTERS`);
- the ending's seven scenes (`gEndingScenes` in the ending's data, `event_blob_a`, loaded by `EndingLoop`):
  `LoadEndingScene` loads a map and submap and spawns the scene's list (`gEndingScene0Npcs` ... `gEndingScene6Npcs`, 12
  records). The ending's data is typed whole ([PRESENTATION.md](PRESENTATION.md)), so these records name their models,
  names and strings and follow any change, and the file may change size within its room.

Who stands in which room, under which name, is in [WORLD_INDEX.md](WORLD_INDEX.md).

157 map records and the 12 ending records place 141 distinct models: 140 in the area files and Shannon's one. A record's
model pointer is the split: a model is exactly what its animation table reaches.

## What an NPC does when talked to

`FindTalkTarget` (`src/actors/player.c`) picks the NPC Brian can talk to: in front of him, within 15 units, or 25 for a
record with `NPC_REC_WIDE_TALK`. It finds none while the item menu, a spell's input, the spirit window, a change of
place or a visit to the save pages is on, or while a message the game opened is still holding (`PLAYER_MESSAGE_HOLD`). A
press starts `StartNPCTalk(index)` (`src/actors/npc_enemy.c`). The NPC turns to face Brian (`NPC_STATE_TALK`), unless
its record has `NPC_REC_NO_TURN`. Then the record's `talkType` decides the text, and what else happens:

| `talkType` | Name | The text | What else |
|---|---|---|---|
| 1 | `NPC_TALK_MESSAGE` | `message` | nothing (a value the switch does not name does the same) |
| 2 | `NPC_TALK_ITEM` | `message` while Brian holds none of the item `talkParam` (its low byte), `altMessage` while he holds one | gives the item each time he holds none; `PLAYER_ITEM_GIVEN` plays its sound when the talk ends |
| 5 | `NPC_TALK_BOSS_FLAG` | `message` until the boss `talkParam` is beaten (`IsStoryFlagSet`), `altMessage` after | with `LAST_BOSS` it would also restart the game (`GAME_STATE_RESTART`); no record has that |
| 6 | `NPC_TALK_INN` | `message`, with a Yes / No (`GAME_STATE_INN_CHOICE`) | Yes rests Brian and opens the save pages ([GAME_FLOW.md](GAME_FLOW.md)) |

The 169 records use `NPC_TALK_MESSAGE` (74 records), `_ITEM` (16), `_BOSS_FLAG` (62) and `_INN` (17); those with
`_BOSS_FLAG` name the bosses 0 to 4. The story flags are the bosses beaten, one bit each: `SetStoryFlag` sets the boss's
bit when its battle is won, the boss's number being its row in `gBossPlacements` (`LoadMapBoss` tests it; `LAST_BOSS`
the last).

When every message window has closed, `BrianState_TalkEnd` ends the talk. `ResumeNpcAfterTalk` then sends the NPC back
to its own business:
- a wandering one (`NPC_KIND_WANDERS`) stands again (`NPC_STATE_STAND`) with a random timer;
- one with `NPC_REC_NO_TURN` stands;
- any other turns back to its own facing (`NPC_STATE_TURN_BACK`).

`UpdateNPCs` runs those states, and walks a wandering NPC about (`NPC_STATE_WALK`), every field frame: NPCs go on
walking while a message is open and while Brian passes a door. At most three walk at once (`gWalkingNpcCount`). A talk
that interrupts a walk never counts it down, a bug of the original: after three such talks no NPC of the submap sets off
again until the next field start.

**To change what an NPC does:**
- to make its line change once a boss is beaten, give its record `NPC_TALK_BOSS_FLAG`, the boss's number in `talkParam`,
  and the two messages;
- to make it give an item, give it `NPC_TALK_ITEM` and the item's id;
- to add an NPC to a room, add a record at the end of the map's list ([ADDING_CONTENT.md](ADDING_CONTENT.md)). Its model
  is one of the submap's area file; a model so far named only by another map's records needs a `segment:map_NN` line for
  this map in `symbol_addrs.txt`, or `./configure`'s name check stops. Its name is in that file's pool, its strings are
  in the dialogue bank, and at most `NPC_MAX` (16) records may name one submap.

The generated files write these names, and `talkParam` as what it is for the type: `ITEM_MINT_LEAVES`, or
`BOSS_SOLVARING`. For the types that read `altMessage`, `NPC_TALK_ITEM` and `NPC_TALK_BOSS_FLAG`, it is a string's name;
for the others it stays the number it holds, 0.

**A message is always copied whole: 0x4B0 bytes** (`MESSAGE_TEXT_SIZE`), whatever its text's length.
- `StartNPCText` reads them from the ROM by DMA, from the string's start in the dialogue bank.
- `StartNPCTextFromRAM`, the ending's scenes (`CopyEndingSpeakerName`, `src/cutscenes/ending_text.c`) and the boss
  scenes (`src/actors/boss.c`: `gBossSceneTexts`, and `gLastBossDefeatText` in `OnBossDefeated`) copy them into
  `gTextBuffer` by loop.
- These sources are shorter than the copy, which reads on past them into other data:
  - the opening speech, `gOpeningSpeechText` (0x2F8 bytes in main's data; `SetupNPCs` hands it to
    `StartNPCTextFromRAM`): the copy also reads the 0x1B8 bytes of the maps' tables after it;
  - the last boss's defeat text, `gLastBossDefeatText` (0xD0 bytes before `gBossNames` in the resident bank): the copy
    reads on through the bank's boss tables and 0x378 bytes past the bank's end, into the `gInventoryPalette` buffer;
  - the boss scenes' texts (`gBossSceneTexts`, copied whole by `StartBossScene`): each is shorter than the copy. Rows 0
    to 4 read on into the bank's later texts, and row 5 into `gBossNames`; rows 6 and 7, which start 0x38C and 0x288
    bytes before the bank's end, read 0x124 and 0x228 bytes past it, into the `gInventoryPalette` buffer.

  The ending's texts are shorter than the copy too, but their copies stay inside `event_blob_a` (the closest ends 0x108
  bytes before its end).
- The message system stops at a text's end mark, so the original never draws the extra bytes. A port that gives each
  text exactly its size must allow the read, or copy only up to the end mark.

This was verified in this source; [CREDITS.md](../CREDITS.md) says where the lead came from.

## A model

A model is the monster sets' and the bosses' format (`AnimEntry`, `ModelPart`, `ModelKeyFrame` in
`src/actors/actor_types.h`, drawn by `DrawModel`, `src/actors/model.c`):

- an animation table: one `AnimEntry` per animation (its part count, its frame count, its part table, the model's
  display-list table);
- a part table per animation: one `ModelPart` per part (its keyframes, key count, frame count, pivot, parent, display
  list index, flags, an optional per-frame display-list index table);
- keyframe arrays: `ModelKeyFrame` (position; three angles in degrees, the rotations about y, x and z in that order,
  `yrot`, `xrot`, `zrot`, which `SampleSpline` samples into a `ModelKey` channel for channel; three scales; tension,
  continuity, bias, a linear flag, the frame);
- the display-list table (`Gfx*`), its display lists, their vertex runs and textures.

How these make a standing, moving figure is under "How the parts become a figure", below.

**The animations the code plays.** Every call that sets an NPC's animation is in main's C (`SpawnNPCs`, `UpdateNPCs`,
`StartNPCTalk`, `ResumeNpcAfterTalk`); no overlay, event file or library routine calls `SetAnimation` or writes an NPC.
They play:
- animation 0, standing: every NPC;
- animation 1, where the NPC walks (`NPC_KIND_WANDERS`) or turns to face Brian when talked to (without
  `NPC_REC_NO_TURN`);
- the record's `talkAnim`, once the turn is done, and so also only without that bit. With it `StartNPCTalk` starts no
  turn, and `UpdateNPCs` never reaches the talk animation: 3 records, each with `talkAnim` 0.

The ending only draws its NPCs: animation 0. So an animation table is typed over the entries the code plays (the largest
played index + 1, an inferred length: no field states it), and the entries after it are raw data: 177 of the 466 entries
that the models' tables contain, as far as their structure shows. Five more entries lie within the typed part and are
never selected either: animation 2 of Sandra, Amanda, Davy, Rocks and Annabell. In total, the game's code never selects
182 of the 466.

**Shared records.** Models in one file share records freely: variants of one figure share keyframe arrays, part tables,
display lists and textures. A shared record is written once, named after the first model that reaches it, and its note
lists the others.

**Textures.** 640 RGBA16 and 69 I4 images; no texture uses a palette. An I4 texture is loaded as I8 at half its width
and drawn on a 4-bit tile. Most I4 textures are grey: the list's `gsDPSetPrimColor` command colours them (texture x
shade x the primitive colour), so one grey texture draws in many colours, and an NPC's colours are edited in its display
lists, not in the image.

**The held objects.** Shared textures (faces and small details most area files' models use) and a few meshes (two models
of area 1 draw `gNpcHeldDL_01`, a mesh of their own held in this file). Some lists load one image in several shapes: a
16x1 strip at +0x80 is read as I4 by most areas, as I8 by area 5 and as RGBA16 by area 0, the larger reads running on
into the next image; an image's bytes run to the next image a list loads, and those reads are noted on it. What a played
animation's load reads is typed even past its own image. Loads read across images in four places:
- the strip (`gNpcHeldTex_01`, read as I8 and RGBA16, into `Tex_02`);
- `gNpcHeldDL_01`'s 16x24 load of `gNpcHeldTex_10`, 7 rows into `gNpcHeldTex_11` (which only a list no table names loads
  whole);
- area 0's list at 0x802633B0 (map 15's NPC 5), a 16x40 load of `gNpcArea0Tex_067` into `Tex_068`;
- area 5's list at 0x8023A600 (map 23's NPC 6), a 16x32 load of `gNpcArea5Tex_044` through `Tex_045` and `Tex_046`,
  whose image takes the 6 rows only that load reads (16x22).

Those images are one picture to that load: resizing one of them changes what it draws.

**Names.** Each file ends with its name pool: the speaker names its records point at, in the dialogue font's encoding
(`text/encoding.json`), each ending in 0xFF; `StartNPCText` (and `StartNPCTextFromRAM`) copies 0x20 bytes of one into
`gSpeakerName`, so a name may be at most 0x20 bytes. The strings lie on 4-byte steps with zero fill, the pool padded to
16 (the original's layout; the code needs neither). The copy takes 0x20 bytes whatever the name's length: for a pool's
last names it reads 0x8 to 0x18 bytes past the file's end, into whatever RAM follows (Shannon's: 0x10 bytes of the boss
file buffer, `gBossVAddr`). The game shows a name only up to its 0xFF, so this is harmless here; a port that gives each
file exactly its size must allow the read, or copy by length.

### How the parts become a figure

This holds for every model the game animates: Brian, the people, the monsters, the bosses, the map objects and the
spells' models.

**Rigid pieces.** Every vertex belongs to one part and follows that part alone. Nothing is blended at a joint: the
pieces simply overlap there.

**One space for the whole figure.** The vertices of all the parts lie in one model space, the figure standing as it was
modelled, y up. A part's `pivot` is the point of that space it turns about: for an upper arm, the shoulder. The position
in a key says where that point is now, in the parent's model space. So a part whose key has its own pivot for a
position, no rotation and a scale of 1 is drawn where it was modelled. In the first frame of Brian's standing animation
that holds for the position of 14 of his 23 parts: most movement is rotation.

**`parent`** is the number of the parent part plus 1, and 0 for a root. A part may come before its parent in the table,
and a model may have more than one root.

**A vertex's way into the world** (`DrawModel`, `DrawModelPart` and `ApplyPivotOffset`, `src/actors/model.c`;
`BuildSRTMatrix` and `BuildActorMatrix`, `src/system/math.c`), as matrices on column vectors, so the rightmost acts
first:

```
part  = Move(position) * TurnY * TurnX * TurnZ * Scale * Move(-pivot)        from the part's key, sampled at the frame
actor = Move(pos)      * TurnY * TurnX * TurnZ * Scale                       from the actor's transform
world = actor * part(root) * ... * part(parent) * part(itself) * vertex
```

- The turns are right-handed. The keys' angles are in degrees and the actor's in radians. With `yrot` 0 an actor faces
  +z; a growing angle turns it toward +x.
- A parent's scale reaches its children, along the parent's axes.
- Each part's keys are sampled at `animFrame` modulo the part's own length ([PLAYER.md](PLAYER.md), "Sampling").
- **A spell's model has no actor.** Its first matrix comes from its slot (`DrawProjectileModel`,
  `src/graphics/effects.c`): `Move(place) * TurnY(the slot's angle) * Scale(its size / 100)`, the size with a number for
  each axis. With the slot's `EFFECT_ALONG_VELOCITY` the turn lays the model's y axis along the direction it flies in.
  The parts below it are as above.
- For an enemy or a boss the root's x and z are set to 0 first, and so for Brian in two states: their root motion has
  moved the actor's place already ([PLAYER.md](PLAYER.md#how-the-game-loads-selects-and-plays-an-animation)).
- The CPU works the product out, one matrix a part, and loads each in place of the last. A port can do the same, or keep
  the parts as a tree.

**The order of drawing:** a root, then at once every part that names it as its parent, and so on down, before the next
root. With the depth buffer that matters only for see-through parts.

**What a part draws:** the display list at its `dlist` in the model's table (-1, or an empty entry: nothing). A part
with `dlistFrames` takes the number of its list from there instead, at `totalAnimFrames` modulo that table's length:
Brian's blink ([PLAYER.md](PLAYER.md)).

**Two flags** (`ModelPart.flags`):
- **`PART_FACES_CAMERA`,** a billboard. The part's place is worked out as above. Then its turn is thrown away and it
  faces the camera's eye, with its own and its parents' scales kept. Only models of the spell bank have such parts (67
  of their 292, counted).
- **`PART_RECORDS_PLACE`:** a point of the part is recorded (`gPartPositions`): where its matrix puts the model's
  origin, which for Brian is the floor between his feet as he was modelled. His shadow and the level-up glows stand
  there.

**Checked.** The matrices were worked out from this text and [PLAYER.md](PLAYER.md)'s alone, and compared with the ones
the original game had left in the RAM of 60 captured frames: Brian, people and four kinds of monster, standing, walking,
casting and attacking, 168 figures in all. In 160 every number agrees to within 0.0005 (the matrices hold 16 bits of
fraction). In the other eight the animation had just changed or begun again, or the actor had turned, between the frame
drawn and the state read.

**How it is lit** depends on when it is drawn, not on the model:
[VIEW.md](VIEW.md#two-sets-of-lights-the-places-and-the-characters).

## How the build represents the files

Each file is a code segment at its load address, of, in ROM order:

- `anim` units: the animation records (typed C through the project's types, `tools/splat_ext/anim.py`);
- images (`rgba16`, `i4`: PNG files), each display list a `gfx` unit (gbi macros) and each vertex run a `vtx` unit; a
  texture only the lists of animations the code never plays, or the meshes no table names, load is an image too, shaped
  by those loads (they agree on one shape, which is its bytes; its note says so);
- `records` units: raw display lists and vertex runs (below);
- `bin` pieces: bytes no played animation reads (no played list loads them and no record the code uses names them):
  bytes no list reads at all, lone end-of-display-list commands, zero pads before a texture-aligned unit;
- the name pool, one `npcnames` part (`tools/splat_ext/npcnames.py`): source text, `names.npcnames.txt` in the file's
  shared folder (`assets/actors/people/shared/area_<n>/`; Shannon's beside her model), through the dialogue's encoding
  (`text/encoding.json`, its `npc_names` bank; `tools/text_build.py` encodes it at build time and defines each name as a
  label).

Names: a model's records are named from its area and its animation table's offset in the original file
(`gNpcArea0Chr06984Anims`, `...Anim0Part00Keys`, `...DLists`, `...DL_03`, `...Vtx_03`), which is the identity the map
records use; Shannon's block holds one model (`gShannonAnims` ...); a name string keeps its offset in the original file
(`gNpcArea0Name_5FB20`, as the dialogue's `DLG_NPC_<offset>`); textures are numbered per file (`gNpcArea0Tex_000`), the
held objects' records in ROM order (`gNpcHeldTex_00`, `gNpcHeldDL_01`). `src/actors/npc_data.h` declares every record
with its type. Where a model is placed by a map record, its note says which (`map 0 NPC 0 labelled Edgar`): the labels
are English labels by record, not the ROM's names, which are the name pools' Japanese text.

**Typed or raw.** A record is typed where the game's C code is shown to reach it. A table the code indexes is typed over
the range its indices reach, and its note starts "inferred length". Everything else is raw data, with a note saying why:
it is declared `RawWord`, `RawByte`, `RawGfx` (a display-list command: its second word a name where the opcode makes it
an address) or `RawVtx` (a vertex, in hex). A raw word that is a record's address, or an address inside one, is written
as that name (and the offset), so raw data follows a change of layout too. A vertex holds no address: the extraction
stops on a `RawVtx` row that holds one, as display-list commands among vertex rows would. Raw here:

| What | Count | Bytes (about) |
|---|---|---|
| animation entries past the largest the code plays, with what only they reach | 177 entries | most of the raw bytes |
| models no record or code reaches (found by the animation table's structural test): area 0 +0xD90 (3 animations), area 4 +0x3600 and +0x5634 (3 each), area 5 +0x1423C and +0x142BC (6 each) | 5 | 85,616 only they reach |
| animations no table names (a part table and its keyframes): area 0 +0x3EA8 (17 parts, 75 frames), area 1 +0x1116C and +0x18984 (7 parts, 95 frames each) | 3 | 13,836 |
| meshes in the held objects no table names, each a vertex run and the list after it that loads it: 25 vertices and a 31-command list (+0x1FA0), 35 vertices and a 55-command list (+0x2230) | 2 | 1,648 |
| bytes no list, record or pointer reaches (the held objects +0x988; area 5 +0x16A90, +0x1A230, +0x1A4B0; area 6 +0x23560) | 5 | 2,824 |
| lone end-of-display-list commands after a texture | 41 | 328 |
| names no record points at: area 4 ドルレイ, ハンプ; area 5 赤バラ騎士, 白バラ騎士 (Red Rose Knight, White Rose Knight) | 4 | |

Of the 2,132,000 bytes, 1,905,551 are typed and 219,524 raw; the rest are the compiler's pads. A texture is typed where
its loads settle its format: the 40 that only lists no played animation draws load (38 through animations the code never
plays, 2 through the held objects' meshes no table names) are images shaped by those loads, and nothing the original
game plays draws them (`tools/asset_undrawn.tsv` lists them).

## Changing an NPC

A person's model is a folder under `assets/actors/people/`, by place and name.
`.venv/bin/python3 tools/asset_index.py find NAME` gives it, with the record that puts the person into a room and the
labels of what they say. Edit the files after `./configure`, then keep the change with
`python3 tools/asset_patches.py save <file>` (it goes to `asset_patches/`; `./configure` writes the files from the ROM
again and puts kept changes back):

- what they say: the text under its label (`@DLG_NPC_0C98`) in `assets/text/npc.dialogue.txt` ([TEXT.md](TEXT.md));
- where they stand, and which text is theirs: their record in the map's file
  ([below](#what-each-field-of-a-persons-record-affects));
- an animation: the keyframe arrays and part tables (`*.anim.inc.c`); a count the code reads as an array's length is
  written `ARRAY_COUNT(...)`, so adding or removing keys keeps it right;
- colours: the `gsDPSetPrimColor` commands in the display lists (`*.gfx.inc.c`);
- textures: the PNG files (same size; where one load reads several images as one picture, as above, keep them as they
  are or change that load too);
- names: `names.npcnames.txt` (text; the build stops on a name longer than 0x20 bytes, `SPEAKER_NAME_SIZE`); a new name
  goes at the end of the pool and is declared in `src/actors/npc_data.h`.

A change that alters a record's size moves every later record of the file, and every reference follows: the maps' and
the ending's records name the models and names, the area files name the held objects' records, and gNpcBlobs names the
files' ROM bounds. The link stops a file that outgrows its room (the held objects and Shannon's block can grow within
the room [MEMORY.md](MEMORY.md) gives, the files after them moving; their starts stay fixed).

These changes were tested: a key added to a model's standing animation (area 0) and to the first model of area 6 (every
record of the file moves, among them those the ending names); a key removed from Shannon's (her table and name move
inside the block); a command removed from a held list (the held mesh moves under area 1's references); a name made
longer; and a colour changed. Without the changes the original ROM still builds byte for byte.

A grown file moves everything after it in the ROM, and the ROM grows by the net change (the fill at its end is not
trimmed: the test's ROM is 0x30 bytes over 16 MiB).

<a id="what-each-field-of-a-persons-record-moves"></a>

### What each field of a person's record affects

| Field | What it decides | What follows from it, and what to mind |
|---|---|---|
| `submap` | the room | the room's `area` decides which file of people is loaded, and the model and the name must be in it, or be Shannon's. No one is set up in a room marked for encounters. Sixteen in a room at most (`NPC_MAX`) |
| `x`, `z` | where they stand | their height comes from the floor. The walls are not asked when they are set down. People block Brian's way, and are drawn, met and spoken to only within 300 units of him (`DrawNPCs`). To be spoken to they must stand less than 15 units above or below him, so not on a higher floor |
| `yrot` | which way they face, in radians | they turn back to it after a talk, unless they wander |
| `scale` | their size (0.07 for nearly all) | how near Brian can come, since their radius is 50 times it; not their shadow (always 5 units), not the distance at which they can be spoken to, not how fast they walk |
| `kind` | `NPC_KIND_WANDERS`, or they stay | 16 wander. One who does steps 0.4 units a frame for one or two rounds of the walking animation, which is 6 to 32 units. Whether they have strayed 50 units is asked only as a walk begins, and then they turn back. Three walk at once at the most. So about 80 units around their place should be free: walls stop them, and they walk on against them |
| `flags` | `NPC_REC_WIDE_TALK`: spoken to from 25 units, not 15; `NPC_REC_NO_TURN`: they do not turn to Brian | someone behind a counter needs the first |
| `talkType`, `talkParam` | what a talk does | the number means an item, a boss's row, or nothing, by the type ("What an NPC does when talked to"). An item given by a talk is given again whenever Brian holds none |
| `message`, `altMessage` | the words | each is an offset of 16 bits into the bank's first part, so the part stays under 64 KiB |
| `anims`, `talkAnim` | the model, and the animation they speak in | a model needs animation 0 (standing) and 1 (walking, which also plays while anyone turns), and whatever `talkAnim` names: the game's use 0 and 3. The lengths of 0 and 1 are the waits and the walks of one who wanders |
| `name` | the name over the window | 32 bytes are copied, whatever its length |

Who is there depends on nothing but the room. To have someone appear, leave or speak otherwise as the story goes on, the
record offers one test, a boss beaten, and it changes the words alone. Anything more is code, in `SpawnNPCs` or
`StartNPCTalk`.

## Limits

- **What no record reaches is never shown or played** [static: every reader enumerated]. This covers the five models,
  the three animations, the two held meshes, the four names and the lone end commands in the table above, and the
  entries of the reached models the code never plays (182: the 177 above, and 5 typed ones, entry 2 below a played
  `talkAnim` 3).
  - The NPC code reaches the files only through a record's `anims` and `name`. It plays on a model only animation 0,
    animation 1 and the record's `talkAnim`; no record's index runs past its model's table. It copies a name 0x20 bytes
    at a time and draws it to its 0xFF. The 157 map records and the ending's 12 name none of this content, and no code
    stores into a record.
  - No data word in a file that can be loaded with it holds an address inside it, and no code builds one: the loads take
    each file whole.
  - The code sets only RSP segments 0, 1 and 2, none of them to an NPC file. The code kept as assembly names no NPC
    state.
  - Area 4's two unused names come before the first name a record uses, so no copy reads them. Area 5's are read but
    never drawn: the 0x20-byte copies of the names before them (リオン's and バート's, two of map 30's NPCs) take the first
    whole and the second in part.

  Area 5's two models share all six animations and differ in their display-list tables. They sit beside the names 赤バラ騎士
  and 白バラ騎士, so they are most likely the two knights'; which is which is not stated, nor which of area 4's two names
  goes with which model. A modified build can place any of these characters with a new record naming the model and the
  name, a change of data alone.

  Never reached does not mean removable. Taking any of it out moves what follows it in the file: in a build from this
  source every reference follows ("Changing an NPC"); a patch of the original ROM must move every later address itself.
  Area 5's two unused names are the last strings of its file, and the copies of リオン's and バート's names read into them.
  Removing or shortening them can leave those copies reading past the file's end, as a pool's last names do (the names
  paragraph in "A model"). That is harmless on the console; a port that gives each file exactly its size must allow the
  read, or copy by length.
- **Brian's model** is built from typed sources ([PLAYER.md](PLAYER.md)): the one texture an NPC list takes from it
  (`gBrianModelTex_01F60`, Auden's and Gylmyne's) is the model's own record, so it follows the model.
- **The held objects and Shannon's block** can grow within the room above (the area files and the boss buffer follow);
  where they start stays fixed: the overlay slot, and `gShannonActorData`, the area files' bound.
- **Record fields.** `NpcRecord.unkC` and `unk1A` (zero in every record), and `kind` values other than 2, have no use
  the code shows.
- **Labels** in comments are English labels by record; the identifiers stay structural.
