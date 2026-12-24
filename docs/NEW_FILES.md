# Adding files of your own

[Documentation](README.md) · Data and tools

This page explains how to add a C file, or a block of data such as a set of images, that does not exist in the original
game. It builds one small example and then explains each step, so that you can adapt it. To edit the game's existing
source and data instead, see [ASSETS.md](ASSETS.md). For an addition that uses only existing systems, see
[ADDING_CONTENT.md](ADDING_CONTENT.md).

| What you add | Where you put it | What the build does with it |
|---|---|---|
| code, or data that is always in RAM | `src/mods/NAME.c` | compiles it like the game's own files and links it after them, as part of the main program |
| data or code that is loaded only when needed, such as images | `src/mods/blocks/NAME.c` | makes it a separate block of the ROM with its own RAM address |
| a header for either | `src/mods/NAME.h` | nothing. Include it as `"mods/NAME.h"` |

Run `./configure` after you add or remove a file, and `ninja` after any change. The build finds the files by their
folder, so there is no list to update, and `eltail.jp.yaml` continues to describe only the original ROM. To return to
the original ROM, remove your files, revert your edits to the game's files, and run `./configure` again.

**On this page:** [An example: a picture on the HUD](#an-example-a-picture-on-the-hud) · [What each step rests
on](#what-each-step-rests-on) · [How much room there is](#how-much-room-there-is) · [A new map](#a-new-map) · [What the
project's tools know of your files](#what-the-projects-tools-know-of-your-files)

## An example: a picture on the HUD

The example uses both kinds of file: a block that contains the picture, and a C file with a function that loads the
block and draws it. One line in the game's own code calls the function. The listings below are complete, and the example
has been built directly from this page.

**1. The picture:** a 32 x 32 PNG, `src/mods/blocks/hello_picture.rgba16.png`. Any will do. This draws one:

```sh
mkdir -p src/mods/blocks
.venv/bin/python3 - <<'END'
import png
rows = [[0, 0, 0, 0] * 32 for _ in range(32)]                    # 32 x 32, transparent
for y in range(32):
    for x in range(32):
        d = ((x - 15.5) ** 2 + (y - 15.5) ** 2) ** 0.5
        eye, mouth = y in (11, 12, 13) and x in (10, 11, 20, 21), 9 < d < 11.2 and y > 17
        if d < 15.5:
            rows[y][4 * x:4 * x + 4] = (60, 30, 0, 255) if d > 14 or eye or mouth else (255, 200, 40, 255)
png.Writer(32, 32, greyscale=False, alpha=True).write(open('src/mods/blocks/hello_picture.rgba16.png', 'wb'), rows)
END
```

**2. The block:** one array, which the build fills from the PNG. `src/mods/blocks/hello_picture.c`:

```c
#include "common.h"
#include "mods/hello_picture.h"
#include "png/mods/hello_picture.h"        /* written by the build: gHelloPicture_PNG */

u64 gHelloPicture[] = gHelloPicture_PNG;   /* hello_picture.rgba16.png */
```

**3. Its header:** the array, and three of the names that the build makes for every block out of its file's name.
`src/mods/hello_picture.h`:

```c
#ifndef MODS_HELLO_PICTURE_H
#define MODS_HELLO_PICTURE_H

extern u64 gHelloPicture[];             /* 32 x 32 texels, RGBA16 */
extern u8 hello_picture_ROM_START[];    /* where the block lies in the ROM ... */
extern u8 hello_picture_ROM_END[];
extern u8 hello_picture_VRAM[];         /* ... and the place in RAM that its names are made for */

#endif
```

**4. The code.** `src/mods/hello.c`:

```c
#include "common.h"
#include "system/dma.h"                   /* dma_write */
#include "system/main.h"                  /* gDisplayListHead */
#include "mods/hello.h"
#include "mods/hello_picture.h"

/* Draws a picture of our own at the top of the screen. DrawHUD calls it once a frame, with the HUD's drawing state set. */
void DrawHello(void) {
    static s32 loaded = 0;
    s32 x = 144;
    s32 y = 24;

    if (!loaded) {
        dma_write(hello_picture_ROM_START, hello_picture_VRAM, hello_picture_ROM_END - hello_picture_ROM_START);
        loaded = 1;
    }
    gDPPipeSync(gDisplayListHead++);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_NONE);        /* the texels are colours, not places in a palette */
    gDPLoadTextureBlock(gDisplayListHead++, gHelloPicture, G_IM_FMT_RGBA, G_IM_SIZ_16b, 32, 32, 0,
                        G_TX_NOMIRROR | G_TX_CLAMP, G_TX_NOMIRROR | G_TX_CLAMP, G_TX_NOMASK, G_TX_NOMASK,
                        G_TX_NOLOD, G_TX_NOLOD);
    gSPTextureRectangle(gDisplayListHead++, x << 2, y << 2, (x + 32) << 2, (y + 32) << 2, G_TX_RENDERTILE,
                        0, 0, 1 << 10, 1 << 10);
    gDPPipeSync(gDisplayListHead++);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);      /* as the HUD's own pictures after this one need it */
}
```

and its header, `src/mods/hello.h`:

```c
#ifndef MODS_HELLO_H
#define MODS_HELLO_H

void DrawHello(void);

#endif
```

**5. The call:** two new lines in one of the game's own files, the HUD's. `src/interface/hud_items.c`:

```diff
 #include "interface/interface_data.h"
+#include "mods/hello.h"
```

```diff
     gSPDisplayList(gDisplayListHead++, gHudRenderSetup);
+    DrawHello();
```

**6. The build:** `./configure`, then `ninja`. A ROM that contains your files differs from the original, so the last
step does not compare its SHA-1. It writes the checksum that the console's boot code verifies:

```
bss_order check: 54 units (39 with .bss, 34 BSS_ORDER_PAD slots), 0 failed; 2 new in src/mods/, with no original order to keep
build/eltail.jp.z64: header checksum E13AE2DC 4FB65CE8 -> ... (written)
```

Start a new game: the picture is at the top of the screen from the first room on, wherever the HUD is drawn. (A chosen
spell's name begins at (105, 50), so the picture covers its first rows while it is shown. With `y` at 16 it would not.)

## What each step rests on

### The C file

The main program (`main`) is one block that the console's boot code loads: its code first, then its data. After them
comes the uninitialised memory (`.bss`), which the game's first instructions clear. The build places each section of a
new file after the game's own sections of the same kind. Everything after it moves: the rest of `main`, the data that
directly follows `main` in RAM, and every later block of the ROM. No manual adjustment is needed, because the source
refers to code and data by name and the linker updates the addresses ([MEMORY.md](MEMORY.md);
[ASSETS.md](ASSETS.md#changing-a-file-and-keeping-the-change)).

New files are compiled with the game's original compiler, IDO 5.3, at `-O2`. It accepts C89, so declarations must come
at the start of a block. Global names are shared with the whole game, and a duplicate function or variable name stops
the link. Names declared `static` are private to your file.

### The block

`main` stays in RAM permanently, and space for it is limited. Images, sounds and rooms therefore remain in the ROM until
the game copies them to RAM. The linker must still assign each symbol the address that it will have after the copy. A
block is a section of the ROM whose symbols are all linked for one RAM address, so it works only when it is copied to
exactly that address. `NAME_VRAM` is the RAM address. `NAME_ROM_START` and `NAME_ROM_END` are the bounds of the block in
the ROM.

Blocks are not loaded automatically. Until your code copies the block, its symbols refer to whatever data is currently
at those addresses.

A block can also contain code and variables. Its uninitialised variables are stored in the ROM as zeros, so copying the
block again resets all its variables to their initial values.

### The copy

`dma_write` (`src/system/dma.c`) copies from the ROM to RAM and returns when the copy is done. It also invalidates the
CPU's data and instruction caches for that range. Three constraints apply:

- **It is for the main thread**, where all of the game's own logic and drawing runs. The sound and the scheduler have
  threads of their own.
- **Addresses must be aligned:** the RAM address to 8 bytes and the ROM address to 2. The build aligns every block
  to 16.
- **The main thread waits for the copy.** A few kilobytes do not delay a frame. The item menu, for example, loads its
  icons this way while it is open. Load hundreds of kilobytes only where the game itself loads a new place, while the
  screen is black.

The example copies its block once and sets a flag, because nothing else is loaded into that range. A block that shares
its RAM with another must be copied again after the other has been loaded.

Data that your code writes needs separate handling, because the graphics processors read RAM and not the CPU's cache.
The game writes the cache back for the frame's own display list and matrices (at the end of `BuildFrame`). For a picture
or a vertex that your code changes, call `osWritebackDCache(address, size)` before the frame is sent. Data copied by
`dma_write` is already in RAM.

### The picture

The line `TYPE NAME[] = NAME_PNG; /* FILE */` is the one that the game's own records use ([ASSETS.md](ASSETS.md),
"PNG-backed arrays"). The file name's extension determines the format in which the build writes the texels:

| File | A texel | To draw it |
|---|---|---|
| `.rgba16.png` | a 16-bit colour, including one bit for transparency | palettes off (`G_TT_NONE`) |
| `.ci8.png`, `.ci4.png` | an index into a palette of 256 or 16 colours, taken directly from the PNG's indices | `G_TT_RGBA16`, with the palette loaded first |
| `.tlut.rgba16.png` | one colour of such a palette per pixel | loaded as the palette of a `.ci8` or `.ci4` image |
| `.i8.png` | an 8-bit grey value | palettes off |

Give a picture the type `u64`. The graphics hardware loads textures from 8-byte aligned addresses, and an array of `u64`
always has that alignment. Texture memory has 4 KB, of which only 2 KB are available while palettes are enabled, because
the palette occupies the upper half. The example's picture is 2 KB.

**A larger picture corrupts the HUD's colours if it is loaded in one piece.** `gHudRenderSetup` loads the HUD's palette
into the upper half of texture memory, and the picture would overwrite it. The gauges and the compass are drawn later
without loading a palette of their own, so they would appear in the wrong colours. Draw a larger one in strips of 2 KB,
as the Map page's are (`src/interface/start_menu.c`), or load the palette again after it, as `gHudRenderSetup` does:
`gDPLoadTLUT_pal256(gDisplayListHead++, gNumberPalette);`.

### The call

New code runs only when the game calls it. The position of the call determines when your code runs and what state is
available to it. The table lists suitable positions, from the outermost to the innermost:

| Where | When it runs | Available state |
|---|---|---|
| `mainproc` (`src/system/main.c`), after `InitGraphics()` | once, at power-on | segment 1 and the spell bank are in RAM; there is no game yet, and no map |
| `FieldLoop` (`src/system/main.c`), after `ResetHUD()` | each time a place is loaded: through a door, by a spell, after a battle lost, from a save | the map and its people are in RAM, and the screen is still black, so a long copy is not seen |
| `FieldLoop`, beside `UpdateNPCs()` | once a frame in the field and in its battles, 30 times a second at most | the controller's state for this frame. The place for logic. Nothing can be drawn here: the frame's display list is not begun |
| `BuildFrame` (`src/system/main.c`), after `DrawNPCs(...)` | once a frame, in the ending's scenes too | the world's camera, depth buffer and the characters' lights: the place for a model ([VIEW.md](VIEW.md#the-frame) has the order) |
| `DrawHUD` (`src/interface/hud_items.c`) | once a frame, until the last boss is beaten | the state for flat pictures (`gHudRenderSetup`), over the finished world |

[GAME_FLOW.md](GAME_FLOW.md) says what makes each of these run.

Drawing code inherits the graphics state left by earlier drawing, and passes its own state on to later drawing. The
example disables palettes, which the HUD depends on, and then enables them again. [VIEW.md](VIEW.md#what-a-draw-finds)
describes the state that each drawing step receives and the settings that it makes itself. Order matters for game logic
as well: check whether the function that reads a value runs before or after your code.

### A header that one of the game's files includes

IDO places a file's `.bss` variables by numbers that it gives out as it meets declarations. An `extern` variable, a
struct or a `typedef` more in a header can therefore move the variables of every file that includes it
([DECLARATIONS.md](DECLARATIONS.md)). A few of the game's functions need the original order ([What depends on the
order](DECLARATIONS.md#what-depends-on-the-order)). A build with files in `src/mods/` therefore checks that the
variables of the game's own files are where they were, and stops and names the file if they are not.

The example therefore uses two headers. The one that `src/interface/hud_items.c` includes contains only a prototype.
Prototypes and `#define`s take no such number and cannot affect the order. If one of the game's files needs other
declarations from your header, run `python3 tools/bss_order.py fix` after the change to restore the original order.

## How much room there is

### In RAM

In RAM, `main` is followed by segment 1 (a few display lists that stay loaded) and then by your blocks, in alphabetical
order of their names. They must end before the spell bank at 0x800C0000. In the original, 158,272 bytes are free there,
and nothing of the game is ever loaded into them ([MEMORY.md](MEMORY.md#unused-ram) explains how this was established
and what the test runs did not cover). As `main` grows, the blocks move to higher addresses. The link stops if the last
block would reach the spell bank.

By default, all blocks must fit in this space together. If you need more, or if two blocks are never needed at the same
time, assign a block another address with a comment anywhere in its file:

| In the file | Where the block is loaded |
|---|---|
| nothing | after the preceding block, below the spell bank |
| `/* RAM: with NAME */` | at the start of the block NAME of `src/mods/blocks/`, so only one of the two can be loaded at a time. The next block follows the longer of them |
| `/* RAM: after NAME */` | after a block of the original, given by its name in `eltail.jp.yaml`: `gameplay_common` for a map outdoors or a dungeon, `interiors_common` for rooms indoors |
| `/* RAM: 0x802BB4D0 */` | at that address |

With the last two options, you must check yourself that enough space is available. The build checks only that a map ends
within the limit for the game's maps. [MEMORY.md](MEMORY.md) lists every region of RAM with what is loaded there and
when, and three more ranges that nothing uses (127,792, 42,320 and 34,720 bytes). You can use any range for as long as
nothing else is loaded into it between your copy and your last use of the data.

### In the ROM

Blocks are placed before the 571,248 bytes of unused fill at the end of the ROM, so the file grows by the size of your
additions. The emulators used for testing accept the larger file. If the size must remain the cartridge's 16 MB,
truncate the built file: `truncate -s 16777216 build/eltail.jp.z64`. This removes only fill as long as your additions
are smaller than the fill. The checksum remains valid because it covers only the ROM's first megabyte.

### In a frame

A frame has room for 2,560 commands in its display list and for 550 matrices. The game does not check either limit, and
exceeding one overwrites the data that follows. The longest list measured in the original has 1,195 commands
([VIEW.md](VIEW.md#the-frame)). The example's image adds 14 commands. A model whose display lists are stored separately
adds only the few commands that call those lists, plus one matrix for each of its parts.

## A new map

A map is a block like any other, placed `after gameplay_common`, or `after interiors_common` for rooms indoors. The game
finds everything in it from one row of a table. This section is based on reading the code. **No 37th map has been
built**, so treat it as a list of requirements and not as a tested procedure.

**The block.** Its C file holds the records that [MAPS.md](MAPS.md) describes, in the types of
`src/world/world_types.h`: the rooms (`Submap`) with their doors and entrances, the placed models, the geometry with its
display lists, vertices and collision faces, the lights, the cameras, the walls, and the lists of people and of fights
where it has them. The files of an existing small map under `assets/` are the best pattern: map 35 is a single room. The
block has to end below 0x801C0000, where the ending keeps its data. The build checks that.

**What has a row for every map:**

| Where | The new map's row |
|---|---|
| `MAP_COUNT` (`src/world/world_types.h`) | 37 |
| `gMapTable` (`src/world/map_tables.c`) | its header: the flags, the block's ROM start and end and its place in RAM, and where its tables are |
| `gPropAlpha` (`src/world/map_tables.c`) | how opaque the water and the other see-through models are |
| `gBattleCameraMapAdjust` (`src/battle/encounter.c`) | what the battle camera adds to its height and distance; read only in fights |
| `src/world/map_ids.h` | `MAP_...`, 36: a name for the source, which nothing in the game reads |

The three tables have `MAP_COUNT` rows. While that is 36, the compiler refuses a 37th row in them, and a door to map 36
would make the game read whatever lies behind each table. With 37, a row that you leave out is filled with zeros, which
is a map without a block. `python3 tools/check_decls.py` names a table that has fewer rows than its length.

A door of another map leads to it (`MapDoor.dest`: the map, the room and the entrance), and one of its own leads back.

**The kind of place,** in the header's flags, decides more than it seems to:

- A town, rooms indoors and a field also load the region block that the header names. It holds models that the map's
  geometry may use.
- A way from a town into a field sets the point that the Return spell leads to; a way into a dungeon from any other map
  sets the Exit spell's ([GAME_FLOW.md](GAME_FLOW.md)).
- The Wings work only in towns and fields, the Return spell only in fields, the Exit spell only in dungeons, and a
  room's own flags can forbid them (`SUBMAP_NO_RETURN`, `SUBMAP_NO_EXIT`). The time of day goes on only in towns and
  fields.
- `LoadMap` loads the shared models of `field_shared` for four maps that it names. Another map that uses them has to be
  named there.

**Who is in it.** The models of people and monsters are not in the map's block. `Submap.area` is the number of a file
that the room loads besides: where it has random fights (`SUBMAP_ENCOUNTERS`), one of the six monster sets
(`gMonsterSets`), elsewhere one of the seven files of people (`gNpcBlobs`; both `src/actors/npc_enemy_tables.c`). The
room's records can use only who is in that file ([NPCS.md](NPCS.md), [BATTLE.md](BATTLE.md)). For anyone else the map
needs such a file of its own: a block, in RAM where the game's own stand (`after npc_held_objects` for people,
0x8020E6F0 for monsters), and a row in that table.

**Textures that scroll.** Of the five kinds (`MODEL_KIND_SCROLLING` and on), only the first two take their texture from
`gameplay_common`. The others read it at a place inside map 32, 17 or 27 (`sTextures` in `DrawMapTranslucent`,
`src/world/map.c`), so a new map needs an entry of its own there.

**What is searched for the map.** Without an entry the game simply finds none, but for the lines marked so:

| Table | Without an entry |
|---|---|
| the music: `gMapBgmTable` (`src/audio/sound.c`; `MAP_BGM_ROWS` is its length) | no song is asked for, so the one that plays goes on |
| the Map page: `gMapLocationTable` (`src/interface/start_menu.c`) | **the page shows the table's last picture, the World of Mammon** |
| the inns: `gRespawnLocationTbl` (`src/actors/player.c`; the loop over it counts 17), and the list of maps in `DrawSaveList` (`src/interface/save_menu.c`) | **after a defeat, Brian wakes at the room's entrance 0, and the save list shows a wrong name or can stop the game (below)** |
| chests (`gMapObjectTable`), spirits (`gSubmapSpiritTable`), signs (`gSigns`), bosses (`gBossPlacements`) | none |
| the ship's swaying camera: `gCameraBobRooms` (`src/graphics/camera.c`) | none |

**The save list needs an entry for every map in which the game can be saved.** `DrawSaveList` has no default case, so
for an unlisted map it selects the name with a variable that it has not set. On the list's second row, that variable
happens to hold the first save's hours of play. Below 17 hours the list shows a wrong place name. From 17 hours on, the
code reads an empty entry or past the end of the table, which can stop the game on the console.

**What all maps share.** Each chest has one of 256 bits that a save keeps, and each spirit one of 128. The game uses 88
and 98. A save also keeps the map's number, so the original game cannot load a save made in a map it does not have. What
one room can hold (people, chests, signs, spirits, the models in a frame) is in
[MAPS.md](MAPS.md#rows-in-mains-map-tables) and [MAPS.md](MAPS.md#changing-a-map).

## What the project's tools know of your files

- **The build's last step** applies the same checks to the original's files whether or not you have added your own.
- **`python3 tools/check_decls.py`** asks of a new file what it asks of all: every variable that is not `static` is
  declared once, in a header.
- **The asset catalogue, its index, the ids and the index of the world** are made from the original's blocks. They work
  on a build with files of yours, and do not list what is in them. How they would take a 37th map has not been tried.
- **`tools/asset_patches.py`** keeps your edits to the files that `./configure` writes. It does not track the files that
  you add, which are ordinary source to keep under version control.
