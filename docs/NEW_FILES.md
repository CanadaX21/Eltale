# Adding files of your own

[Documentation](README.md) · Data and tools

Changing what the game has is an edit of its source or its data ([ASSETS.md](ASSETS.md); one example across the systems
is in [ADDING_CONTENT.md](ADDING_CONTENT.md)). This page is about what the game does not have: a new C file, and a new
block of the ROM, such as one that holds pictures. It follows one small example, and then says what each step of it
rests on, so that you can do something else with it.

| What you add | Where you put it | What the build does with it |
|---|---|---|
| code, or data that is always in RAM | `src/mods/NAME.c` | compiles it as it does the game's own files and links it behind the last of them, as a part of the main program |
| data or code that is loaded when it is needed: pictures above all | `src/mods/blocks/NAME.c` | makes it a block of the ROM of its own, with a place in RAM |
| a header for either | `src/mods/NAME.h`, beside it | nothing: include it as `"mods/NAME.h"` |

Run `./configure` after you add or remove a file, and `ninja` after any change. There is no list to enter the files in.
The folders say that they are new, and `eltail.jp.yaml` goes on describing the original ROM alone. Remove your files and
undo your changes to the game's, run `./configure`, and the build is the original ROM again.

**On this page:** [An example: a picture on the HUD](#an-example-a-picture-on-the-hud) · [What each step rests
on](#what-each-step-rests-on) · [How much room there is](#how-much-room-there-is) · [A new map](#a-new-map) · [What the
project's tools know of your files](#what-the-projects-tools-know-of-your-files)

## An example: a picture on the HUD

It takes both kinds: a block that holds the picture, and a C file with a function that loads the block and draws it. One
line in the game calls the function. What follows is the whole of it, and it was built from this page as it stands.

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

**6. The build:** `./configure`, then `ninja`. A ROM with files of your own in it cannot be the original, so the last
step does not compare it with the original's SHA-1. It writes the checksum that the console's boot code tests, and says
so:

```
bss_order check: 54 units (39 with .bss, 34 BSS_ORDER_PAD slots), 0 failed; 2 new in src/mods/, with no original order to keep
build/eltail.jp.z64: header checksum E13AE2DC 4FB65CE8 -> ... (written)
```

Start a new game: the picture is at the top of the screen from the first room on, wherever the HUD is drawn. (A chosen
spell's name begins at (105, 50), so the picture covers its first rows while it is shown. With `y` at 16 it would not.)

## What each step rests on

### The C file

The main program (`main`) is one block that the console's boot code loads: its code first, then its data. Behind them is
the memory that starts empty (`.bss`), which the game's first instructions clear. Each part of a new file goes behind
the game's own parts of that kind. Everything after it moves: the rest of `main`, what stands in RAM right behind
`main`, and every later block of the ROM. You have nothing to adjust for that, because every reference in the source is
a name ([MEMORY.md](MEMORY.md); [ASSETS.md](ASSETS.md#changing-a-file-and-keeping-the-change)).

The compiler is the game's, IDO 5.3 at `-O2`. It takes C of 1989: declarations stand at the start of a block. Names are
shared with the whole game, so a second function or variable of one name stops the link. `static` ones are your file's
own.

### The block

`main` is in RAM all the time, and there is little room for it. So pictures, sounds and rooms lie in the ROM, and the
game copies them to RAM when it needs them. The compiler, however, must know the address that each name will have once
it is there. That is what a block is: a piece of the ROM whose names are all made for one place in RAM. It is right only
when it is copied to exactly that place. `NAME_VRAM` is the place; `NAME_ROM_START` and `NAME_ROM_END` are the piece of
the ROM.

Nothing loads a block for you. Until your code copies it, its names lead to whatever that RAM holds.

A block may hold code too, and variables. Its empty memory is stored in the ROM as zeros, so a copy sets its variables
back to their first values.

### The copy

`dma_write` (`src/system/dma.c`) copies from the ROM to RAM and returns when the copy is done. It also drops what the
CPU's caches held of that RAM, for data and for code. Three things to know:

- **It is for the main thread**, where all of the game's own logic and drawing runs. The sound and the scheduler have
  threads of their own.
- **The places have to fit the hardware:** the RAM on 8 bytes, the ROM on 2. The build puts every block on 16.
- **The main thread waits for it.** A few kilobytes do not hold up a frame (the item menu loads its icons so, while it
  is open). Hundreds of kilobytes belong where the game itself loads a place, while the screen is black.

The example copies once and remembers that it has, since nothing else is ever loaded over its place. A block that shares
its place with another has to be copied again after the other has been there.

What your code writes itself is another matter. The graphics processors read RAM, not the CPU's cache. The game writes
the cache back for the frame's own display list and matrices (at the end of `BuildFrame`). For a picture or a vertex
that your code changes, call `osWritebackDCache(address, size)` before the frame is sent. What `dma_write` has copied is
in RAM already.

### The picture

The line `TYPE NAME[] = NAME_PNG;   /* FILE */` is the one that the game's own records use ([ASSETS.md](ASSETS.md),
"PNG-backed arrays"). The end of the file's name says in which format the build writes the texels:

| File | A texel | To draw it |
|---|---|---|
| `.rgba16.png` | a colour in 16 bits, one of them for transparency | palettes off (`G_TT_NONE`) |
| `.ci8.png`, `.ci4.png` | a place in a palette of 256 or of 16 colours, taken from the PNG's own indices | `G_TT_RGBA16`, with the palette loaded first |
| `.tlut.rgba16.png` | such a palette, one colour a pixel | |
| `.i8.png` | a grey in 8 bits | palettes off |

Give a picture the type `u64`. The graphics hardware loads from addresses on 8 bytes, and an array of that type stands
on them whatever comes before it. The hardware holds 4 KB of texels at a time, and only 2 KB of them while palettes are
on: a palette takes the upper half. The example's picture is 2 KB.

**A larger picture spoils the HUD if it is loaded in one piece.** `gHudRenderSetup` has put the HUD's palette into that
upper half, the picture overwrites it, and the gauges and the compass, which are drawn later and load no palette of
their own, come out in wrong colours. Draw a larger one in strips of 2 KB, as the Map page's are
(`src/interface/start_menu.c`), or load the palette again after it, as `gHudRenderSetup` does:
`gDPLoadTLUT_pal256(gDisplayListHead++, gNumberPalette);`.

### The call

New code runs only when the game calls it, and the place of the call decides when it runs and what it finds. Some
places, from the outside in:

| Where | When it runs | What it finds |
|---|---|---|
| `mainproc` (`src/system/main.c`), after `InitGraphics()` | once, at power-on | segment 1 and the spell bank are in RAM; there is no game yet, and no map |
| `FieldLoop` (`src/system/main.c`), after `ResetHUD()` | each time a place is loaded: through a door, by a spell, after a battle lost, from a save | the map and its people are in RAM, and the screen is still black, so a long copy is not seen |
| `FieldLoop`, beside `UpdateNPCs()` | once a frame in the field and in its battles, 30 times a second at most | the controller's state for this frame. The place for logic. Nothing can be drawn here: the frame's display list is not begun |
| `BuildFrame` (`src/system/main.c`), after `DrawNPCs(...)` | once a frame, in the ending's scenes too | the world's camera, depth buffer and the characters' lights: the place for a model ([VIEW.md](VIEW.md#the-frame) has the order) |
| `DrawHUD` (`src/interface/hud_items.c`) | once a frame, until the last boss is beaten | the state for flat pictures (`gHudRenderSetup`), over the finished world |

[GAME_FLOW.md](GAME_FLOW.md) says what makes each of these run.

Drawing code also inherits the state that the draws before it left, and leaves its own to those after it. The example
changes one thing that the HUD counts on, the palettes, and puts it back. [VIEW.md](VIEW.md#what-a-draw-finds) says what
each draw finds and which settings it sets for itself. Logic has the same question in another form: does the function
that uses a value run before your code or after it?

### A header that one of the game's files includes

IDO places a file's `.bss` variables by numbers that it gives out as it meets declarations. An `extern` variable, a
struct or a `typedef` more in a header can therefore move the variables of every file that includes it
([DECLARATIONS.md](DECLARATIONS.md)). The game would still run. But the build checks that the original's files are laid
out as they were, with your files as without them, since that is how it finds a mistake in them, and it would stop and
name the file.

So the example has two headers. The one that `src/interface/hud_items.c` includes holds only a prototype, which takes no
such number; nor does a `#define`. If a file of the game needs more than that from you, run
`python3 tools/bss_order.py fix` after the change: it puts the order back.

## How much room there is

### In RAM

Behind `main` stands segment 1 (a few display lists that stay in RAM), and behind that your blocks, one after the other
by their names, up to the spell bank at 0x800C0000. In the original, 158,272 bytes are free there, and nothing of the
game is ever loaded into them ([MEMORY.md](MEMORY.md#unused-ram) says how that was found, and what the runs did not
cover). As `main` grows, the blocks move up. The link stops when the last of them would reach the spell bank.

That is the room for what is in RAM at the same time. For more, give a block another place, with a comment anywhere in
its file:

| In the file | The block's place |
|---|---|
| nothing | behind the block before it, below the spell bank |
| `/* RAM: with NAME */` | where the block NAME of `src/mods/blocks/` starts. The two take turns. The next block stands behind the longer of them |
| `/* RAM: after NAME */` | behind a block of the original, by its name in `eltail.jp.yaml`: `gameplay_common` for a map outdoors or a dungeon, `interiors_common` for rooms indoors |
| `/* RAM: 0x802BB4D0 */` | there |

For the last two you have to see to the room yourself (the build checks only that a map ends where the game's maps have
to). [MEMORY.md](MEMORY.md) lists every region of RAM with what is loaded there and when, and three more ranges that
nothing uses (127,792, 42,320 and 34,720 bytes). Any range is yours for as long as nothing is loaded into it between
your copy and the last use of it.

### In the ROM

Blocks stand before the fill that ends the ROM, 571,248 bytes of no use, so the file grows by what you add. An emulator
does not mind. Where the size must stay the cartridge's 16 MB, cut the built file there:
`truncate -s 16777216 build/eltail.jp.z64`. That takes away fill alone as long as you have added less than there is of
it. The checksum stays right, since it covers only the ROM's first megabyte.

### In a frame

A frame has room for 2,560 commands in its display list and for 550 matrices. Nothing stops it at either limit: what
goes past one overwrites what lies behind it. The longest list measured in the original has 1,195 commands
([VIEW.md](VIEW.md#the-frame)). The example's picture takes 14, a model drawn from lists of its own only the few that
call them, and a matrix for each part.

## A new map

A map is a block like any other, placed `after gameplay_common`, or `after interiors_common` for rooms indoors. The game
finds everything in it from one row of a table. What follows was worked out from the code, and **no 37th map has been
built**: it is a list of what to see to, not a tested recipe.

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
| the inns: `gRespawnLocationTbl` (`src/actors/player.c`; the loop over it counts 17), and the list of maps in `DrawSaveList` (`src/interface/save_menu.c`) | **after a defeat Brian wakes at the room's entrance 0. The save list has no name for the place, and the code picks one by a variable it has not set: on the second row that is the first save's hours of play, which gives a wrong name below 17 hours and from there on reads an empty entry or past the table. On the console that can stop the game** |
| chests (`gMapObjectTable`), spirits (`gSubmapSpiritTable`), signs (`gSigns`), bosses (`gBossPlacements`) | none |
| the ship's swaying camera: `gCameraBobRooms` (`src/graphics/camera.c`) | none |

**What all maps share.** Each chest has one of 256 bits that a save keeps, and each spirit one of 128. The game uses 88
and 98. A save also keeps the map's number, so the original game cannot load a save made in a map it does not have. What
one room can hold (people, chests, signs, spirits, the models in a frame) is in
[MAPS.md](MAPS.md#rows-in-mains-map-tables) and [MAPS.md](MAPS.md#changing-a-map).

## What the project's tools know of your files

- **The build's last step** checks the original's files as strictly as without yours.
- **`python3 tools/check_decls.py`** asks of a new file what it asks of all: every variable that is not `static` is
  declared once, in a header.
- **The asset catalogue, its index, the ids and the index of the world** are made from the original's blocks. They work
  on a build with files of yours, and do not list what is in them. How they would take a 37th map has not been tried.
- **`tools/asset_patches.py`** keeps your edits to the files that `./configure` writes. Your own files are not among
  those: they are source, for you to keep under version control.
