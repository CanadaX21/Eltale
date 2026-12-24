# Modifying models

[Documentation](README.md) · Data and tools

This guide explains how the game stores and draws a model, how to change its colours, and how to change its shape. The
main example edits the Were Hare, a monster of the Holy Plains: its ears become longer, and one of them gains a new
corner. The same method applies to people, bosses, Brian, the models of spells and the geometry of the maps. The last
sections cover the calculations that new vertices need, and the data that the game stores separately from the mesh, such
as a monster's collision radius and attack range.

The repository has no model importer. Vertices and drawing commands are C source, which you edit directly or generate
with a script of your own. [Eltale Asset Explorer](https://github.com/CanadaX21/Eltale-Asset-Explorer) displays the
original game's models and exports them as glTF and OBJ files. Those files are useful for study and as a modelling
reference, but the build cannot read them back.

**On this page:** [Choosing what to change](#choosing-what-to-change) · [Changing a colour](#changing-a-colour) · [How a
model is stored](#how-a-model-is-stored) · [Reading a mesh](#reading-a-mesh) · [An example: the Were Hare's
ears](#an-example-the-were-hares-ears) · [Working out the values of a vertex](#working-out-the-values-of-a-vertex) ·
[Larger changes](#larger-changes) · [Collision, attack range and other separate
data](#collision-attack-range-and-other-separate-data) · [Limits](#limits)

## Choosing what to change

| To change | Edit | Explained in |
|---|---|---|
| The image on a surface | the texture, `tex_<n>.<format>.png` | [Changing a file, and keeping the change](ASSETS.md#changing-a-file-and-keeping-the-change) |
| The colour of a greyscale texture | `gsDPSetPrimColor` in the display list, `dl_<n>.gfx.inc.c` | [Changing a colour](#changing-a-colour) |
| The shape | the vertices, `vtx_<n>.vtx.inc.c`, and the triangles in the display list | [An example: the Were Hare's ears](#an-example-the-were-hares-ears) |
| The size of a whole monster, with its collision radius and attack ranges | `modelScale` in the monster's record | [Collision, attack range and other separate data](#collision-attack-range-and-other-separate-data) |

The files are in the model's folder under `assets/`. Some models share files. Before you edit one, run
`.venv/bin/python3 tools/asset_index.py uses FILE`, which lists everything that uses it.

## Changing a colour

The end of a texture's filename gives its format. A `.rgba16.png` texture is stored in colour, so you change the colours
in the image itself. A `.i4.png`, `.i8.png` or `.ia4.png` texture contains brightness but no colour. Its colour usually
comes from `gsDPSetPrimColor`, a command in the display list that draws the surface. The graphics processor multiplies
the texture by this colour and by the lighting. The texture therefore determines the pattern, and the command determines
the colour.

The Were Hare's body is drawn this way. In `assets/actors/monsters/were_hare/dl_02.gfx.inc.c`, the following edit
changes the body from blue-grey to brown. The numbers after the two zeros are red, green, blue and alpha:

```diff
-    gsDPSetPrimColor(0, 0, 0x73, 0x90, 0x9D, 0xFF),
+    gsDPSetPrimColor(0, 0, 0xB0, 0x60, 0x40, 0xFF),
```

Save the file and build the ROM as described in [Changing a file, and keeping the
change](ASSETS.md#changing-a-file-and-keeping-the-change).

A colour applies to everything drawn after it until the next `gsDPSetPrimColor`, so check which triangles follow a
command before you edit it. In this list, an earlier command sets a darker grey for two triangles that use another
texture, `tex_074.i4.png`. The head uses the same texture as the body, `tex_075.i4.png`, but it is drawn by a separate
display list, `dl_05.gfx.inc.c`, where two commands set its colour (`0x66, 0x80, 0x8C`). After the edit above, the body
is brown and the head is still grey. If the colours should match, change those commands as well.

The example above was built and compared with the original in the ares emulator, in the same battle and at the same
frame. Only the body had the new colour.

If you paint a `.i4.png` texture in colour, the build prints a warning and converts each pixel to its brightness. The
pattern then changes, but the colour does not.

Some map textures are `.ci8.png` or `.ci4.png` files. In these, each pixel selects a colour from a separate palette, and
the colours that you see in the PNG are only a copy for viewing. Nearly all of the 8-bit ones share one palette, which
the game fades between the three palettes in `assets/world/palettes/day_palettes/` as the time of day changes. If you
edit these three palettes, the colours change in every map that uses them ([VIEW.md](VIEW.md#the-sky)). Each 4-bit
texture has a palette of its own, for example `gMap06Pal_00`, an array of 16-bit RGBA values in one of the map's
`records_<offset>.maprecords.inc.c` files. To find its name, look for the first `gsDPLoadTLUT_pal256` command after the
one that loads the texture.

## How a model is stored

An animated model is a set of rigid parts. Three kinds of file describe it, all in the model's folder under `assets/`:

| File | Contents |
|---|---|
| `animations.anim.inc.c` | For each animation, an array of `ModelPart` records, one per part, with the keyframes that move them. A part names its parent, the pivot it turns about, and its display list by number. The file also has the model's list table (`gMonSet0Mon00DLists`), which turns that number into a display list |
| `dl_<n>.gfx.inc.c` | A display list: the commands that load a texture, set the drawing state, load vertices and draw triangles |
| `vtx_<n>.vtx.inc.c` | The vertices that the display list loads |

A few models have their animation records in more than one file, or in a `shared/` folder
([ASSETS.md](ASSETS.md#what-configure-writes)).

**From the record to the screen.** `DrawModel` (`src/actors/model.c`) goes through the parts of the current animation.
For each one, `DrawModelPart` samples the keyframes, builds a matrix from the position, rotation and scale, subtracts
the part's pivot, and multiplies the result by its parent's matrix. It then draws the part's display list with that
matrix. Two kinds of part differ: one with `PART_FACES_CAMERA` is turned toward the camera, and one with `dlistFrames`
takes its display list from a sequence. `totalAnimFrames` selects the entry. It counts the frames for which the
animation has been drawn: it rises by one each time, whatever the playback rate, and keeps counting when the animation
loops. The sequence, which repeats at its own length, therefore runs independently of the keyframes. The count returns
to 0 when an animation is restarted or a different one follows. [NPCS.md](NPCS.md#how-the-parts-become-a-figure) gives
the full calculation.

Two consequences matter when you edit a mesh:

- **All parts share one coordinate space.** Vertices are stored where the part sits on the assembled figure, not
  relative to the joint. An ear's vertices are therefore at ear height, about 90 units above the ground.
- **Every vertex moves with exactly one part.** There is no blending between parts. A gap between two parts is hidden
  only by letting them overlap, so a vertex moved away from a joint can open a hole there when the model animates.

## Reading a mesh

This is the Were Hare's first ear, `assets/actors/monsters/were_hare/vtx_03.vtx.inc.c`:

```c
Vtx gMonSet0Mon00Vtx_03[8] = {
    {{{    39,    78,    84 }, 0, {    19,   405 }, { 106,  30, 195, 255 }}},
    {{{    27,    94,   104 }, 0, {   368,   102 }, {  73, 103, 245, 255 }}},
    ...
```

Each row has the position (x, y, z), an unused number, the texture coordinates (s, t), and four bytes. In a list that
turns lighting on (`G_LIGHTING`), as almost every model's does, the first three of those bytes are the vertex's normal.
In a list without lighting they are a colour. The fourth byte is alpha. In a list that turns fog on (`G_FOG`), as the
lists of all characters and monsters do, the graphics processor replaces that alpha with the amount of fog, so editing
it has no effect.

The display list, `dl_03.gfx.inc.c`, loads the vertices in two groups because the ear uses two textures:

```c
    gsSPVertex(&gMonSet0Mon00Vtx_03[0], 5, 0),      /* rows 0 to 4 into places 0 to 4 */
    gsSP1Quadrangle(2, 3, 1, 4, 0),
    gsSP2Triangles(0, 3, 4, 0, 4, 1, 0, 0),
    gsSP1Triangle(4, 3, 2, 0),
    gsDPLoadTextureTile(gMonSet0Tex_076, ...),
    gsSPVertex(&gMonSet0Mon00Vtx_03[5], 3, 0),      /* rows 5 to 7 into places 0 to 2 */
    gsSP1Triangle(2, 1, 0, 0),
```

`gsSPVertex` copies rows into the graphics processor's vertex buffer, which has 32 places. The triangle commands refer
to those places, not to the rows of the file. After the second load, place 2 is row 7.

A corner that two textured surfaces share is stored once for each, since its texture coordinates and normal differ. The
tip of this ear, (27, 94, 104), stands in rows 1 and 7. **When you move a corner, move every row that has its
position.** Otherwise the surfaces separate along that edge.

## An example: the Were Hare's ears

Begin with a build of the original game ([BUILDING.md](BUILDING.md)). First check who uses the files. The monsters of a
set share some of their meshes, and the index lists every user:

```
$ .venv/bin/python3 tools/asset_index.py uses assets/actors/monsters/were_hare/vtx_03.vtx.inc.c
asset-10984  assets/actors/monsters/were_hare/vtx_03.vtx.inc.c (vertices)
  belongs to Were Hare (ウェアラビット) (monster)
  is used by assets/actors/monsters/were_hare/dl_03.gfx.inc.c
  its block, monsters_0, is loaded by src/actors/npc_enemy_tables.c, gMonsterSets
```

Only the Were Hare uses this one. Its ears are parts 3 and 4 of its animations, drawn by `dl_03` and `dl_04`.

### Moving vertices: longer ears

In `vtx_03.vtx.inc.c`, change the position (27, 94, 104) to (30, 104, 140) in rows 1 and 7:

```diff
-    {{{    27,    94,   104 }, 0, {   368,   102 }, {  73, 103, 245, 255 }}},
+    {{{    30,   104,   140 }, 0, {   368,   102 }, {  73, 103, 245, 255 }}},
```

```diff
-    {{{    27,    94,   104 }, 0, {    -1,   984 }, { 167, 182,  49, 255 }}},
+    {{{    30,   104,   140 }, 0, {    -1,   984 }, { 167, 182,  49, 255 }}},
```

In `vtx_04.vtx.inc.c`, change (-26, 94, 104) to (-29, 104, 140) in rows 0 and 5:

```diff
-    {{{   -26,    94,   104 }, 0, {   -44,   175 }, { 183, 103, 245, 255 }}},
+    {{{   -29,   104,   140 }, 0, {   -44,   175 }, { 183, 103, 245, 255 }}},
```

```diff
-    {{{   -26,    94,   104 }, 0, {     1,   375 }, {  89, 182,  49, 255 }}},
+    {{{   -29,   104,   140 }, 0, {     1,   375 }, {  89, 182,  49, 255 }}},
```

The texture coordinates are unchanged, so the texture stretches with the ear. The normals are unchanged too. The ear's
surfaces turn by less than ten degrees, too little for the difference in shading to matter here.

This part of the change replaces values without adding any, so no data in the ROM moves and the boot checksum stays
valid.

### Adding a vertex: a corner on one ear

A triangle can reuse vertices that the mesh already has, and then needs only a command to draw it, provided that its
three corners are in the vertex buffer at that point and that their texture coordinates and normals suit the new
surface. This example adds a corner where the ear has none, so it needs a new vertex as well. In `vtx_03.vtx.inc.c`,
change the array's length from `[8]` to `[9]` and insert a row after the fifth, at the end of the first group:

```diff
     {{{    29,    89,    72 }, 0, {   192,   706 }, { 106,  37, 199, 255 }}},
+    {{{    52,    86,   128 }, 0, {   100,   200 }, {  64, 103, 218, 255 }}},
     {{{    39,    78,    84 }, 0, {   163,   -80 }, {  28, 137, 222, 255 }}},
```

The display list has to follow in three places. In `dl_03.gfx.inc.c`:

```diff
-    gsSPVertex(&gMonSet0Mon00Vtx_03[0], 5, 0),
+    gsSPVertex(&gMonSet0Mon00Vtx_03[0], 6, 0),
```

```diff
     gsSP1Triangle(4, 3, 2, 0),
+    gsSP2Triangles(0, 5, 1, 0, 0, 1, 5, 0),
```

```diff
-    gsSPVertex(&gMonSet0Mon00Vtx_03[5], 3, 0),
+    gsSPVertex(&gMonSet0Mon00Vtx_03[6], 3, 0),
```

The first edit loads the sixth row. The second draws the new triangle. The third corrects the start of the second group,
whose rows have moved down by one. Without it, the second group would begin with the new vertex and draw the wrong
surface, and the build would not report it.

The new command draws the triangle twice, with its corners in opposite orders. The list sets `G_CULL_BACK`, which hides
a triangle seen from behind, and this one stands out from the ear as a thin flap that is visible from both sides.

### Building it

```
$ python3 tools/asset_patches.py save --all
$ ninja
$ python3 tools/n64crc.py build/eltail.jp.z64
build/eltail.jp.z64: header checksum E13AE2DC 4FB65CE8 -> E13AF3DC 3A204D72 (written)
```

`ninja` ends with an error that contains the line `build/eltail.jp.z64: FAILED`, because the ROM is no longer the
original. If that line is missing, the build itself has failed and the ROM does not contain the change ([Building a
modified game](BUILDING.md#building-a-modified-game)). **Do not skip the last command after adding a vertex.** The
monster set is now 32 bytes longer, so the data after it has moved, and the main program's references to that data have
changed. The boot checksum covers those references. With the old checksum, the game does not start.
[ASSETS.md](ASSETS.md#changing-a-file-and-keeping-the-change) explains each step and how to undo a change.

### The result

To see the change, start a new game and fight a Were Hare in the Holy Plains. Both ears are visibly longer. The added
corner is a small detail: at the distance of the battle camera, it covers only a few pixels.

This example was built from the steps above and compared with the original in the ares emulator, in the same battle and
at the same frames. The positions, rotations and scales of the animated parts were identical, and so were the events of
the battle. The build with only the moved vertices was run as well. It differed from the complete example only in a few
pixels at the monsters, where the new triangle is drawn.

## Working out the values of a vertex

**Position.** Whole numbers from -32768 to 32767, in the model's own units. A monster's `modelScale` (0.07 for the Were
Hare) converts them to the units of the world.

**Texture coordinates.** Nearly every textured list has `gsSPTexture(0x8000, 0x8000, ...)`, with which 64 units of s or
t are one texel. On the ear's 8 x 32 texture, s = 256 is halfway across the width of 8 texels. Values beyond the
texture's size repeat, mirror or stop at the edge, as the wrap modes in the texture's load command specify. To preserve
the scale of a texture on a surface that you extend, change s and t in proportion to the distance.

**Normal.** The direction that the surface faces, as three signed bytes with a length of 127. Negative values are
written as 256 plus the number, so -38 is 218. For a triangle with corners A, B and C, counter-clockwise when seen from
the front, it is the cross product of (B - A) and (C - A), scaled to a length of 127:

```
A = (39, 78, 84)   B = (30, 104, 140)   C = (52, 86, 128)
B - A = (-9, 26, 56)          C - A = (13, 8, 44)
cross product                 (696, 1124, -410), length 1384
scaled to 127                 (64, 103, -38), written { 64, 103, 218 }
```

The flap has two sides but one set of vertices, so both sides are lit with this normal. The opposite direction would be
just as valid geometrically. This one is closer to the normals of the two corners it joins, and avoids an abrupt change
of shade between them. For a smooth surface, average the normals of the faces that meet at a corner and scale the result
to 127 again. [VIEW.md](VIEW.md#two-sets-of-lights-the-places-and-the-characters) describes how the lights use the
normal.

**Order of the corners.** With `G_CULL_BACK`, a triangle is visible from the side on which its corners run
counter-clockwise. If a new triangle is missing in the game, or is visible only from inside the model, exchange two of
its corners.

## Larger changes

- **More than 32 vertices in a group.** Split the mesh into several loads, each followed by its triangles, as the
  original's lists do. A vertex that both groups need has to be loaded in each.
- **A changed texture.** A picture of the same size needs no other change. [A picture of another
  size](ASSETS.md#a-picture-of-another-size) covers the load command and the texture coordinates that depend on the
  size.
- **A mesh of your own from a modelling program.** Export the triangles, split them by part and by texture, convert the
  units, and write the rows and commands in the form above. Place the model in the same pose and coordinate space as the
  original, because the existing pivots and keyframes assume it.
- **A new part.** The animations of a model have separate `ModelPart` arrays, though some share one. All of the arrays
  would need the additional part, with keyframes, a parent and an entry in the list table. Each part also takes one of
  the frame's 550 matrices for every copy of the model on screen, and the model code does not check that limit
  ([VIEW.md](VIEW.md#the-frame)). This has not been tried.

**Space in memory.** A vertex takes 16 bytes and most commands take 8. A monster set is loaded whole and has to end
before Shannon's model at 0x802A0000. That leaves 194,192 bytes after set 0, the Were Hare's, and 42,320 bytes after set
1, the largest. If a set becomes too long, the link stops and reports that it "has outgrown its region".
[MEMORY.md](MEMORY.md) gives the limits of the other regions.

## Collision, attack range and other separate data

The game does not measure a mesh. If you enlarge the Were Hare's mesh, the monster looks larger, but Brian still
collides with it at the same distance, spells still hit it at the same distance, and it attacks from the same range.
Those distances come from the monster's record and its list of moves, both in
`assets/actors/monsters/shared/set_0/monster_data.records.inc.c`:

| Property | Calculation | The Were Hare |
|---|---|---|
| Collision radius, which also determines how close a spell or the staff must come to hit the monster | `radius` × `modelScale` | 80 × 0.07 = 5.6 units |
| Height, used to aim spells at the monster and to test whether the staff can reach it | `height` × `modelScale` | 140 × 0.07 = 9.8 units |
| Distance at which the monster chooses a move, from its centre to the edge of Brian's collision radius | the move's `max_range` × `modelScale` | 750 × 0.07 = 52.5 units (Wind Cutter) |
| Reach of a melee attack | the move's `hit_range` × `modelScale` | no melee attack |

`modelScale` is also the scale at which the game draws the model. To make a monster larger as a whole, increase
`modelScale`: the model, its collision radius and its attack ranges grow together. To change only its appearance, edit
the mesh.

A spell's speed and lifetime do not depend on the caster's scale, so its range does not grow in proportion to the
monster. If you raise the Were Hare's `modelScale` from 0.07 to 0.105, it casts Wind Cutter from as far as 82 units away
instead of 56. Between 59 and 82 units, however, the spell passes over Brian's head.

The scale does move the point at which a spell starts. Wind Cutter starts at the middle of its caster, and its range
hardly changes. The Hell Hound's Fire Ball starts in front of its caster: with the monster half as large again, it
reaches 76 units instead of 71. The starting point also moves up. If you enlarge the Wyvern by the same factor, its Fire
Ball starts so high that it ends before it has come down to Brian, and never touches him.

These distances are measured between the centres of the monster and Brian, so they include his collision radius of 3.5
units. They are calculated with `tools/combat.py`, not observed in the running game. [A larger or a smaller
enemy](MONSTERS.md#a-larger-or-a-smaller-enemy) explains how to adjust the move.

Other models also have separate data to update:

- **Animated models:** each part turns about a pivot in the animation records, which every animation defines separately.
- **Maps:** the drawn mesh, the floor and the walls of a room are separate data. The floor is a collision mesh
  (`ModelGeometry`). The walls that stop Brian are line segments (`NavMeshData`), and the camera has a second set. If
  you enlarge a room, change all of them ([Changing a map](MAPS.md#changing-a-map)). Also update the two bounding boxes:
  the game does not find a floor outside the box of its collision mesh, and does not draw a display list whose box is
  off the screen. The box of a drawn mesh is the last eight rows of its vertex array. If you insert a row before them,
  also change the index in the `gsSPVertex` command that loads them.
- **Brian:** his position and shadow depend on his animations and the positions of his parts ([Brian's
  model](PLAYER.md#changing-brian)).

## Limits

- **Tested:** the examples for colour and shape, in the ares emulator. Changes to models of the other families use the
  same formats and build steps, but were not tried for this guide. No modified build has been tested on original
  hardware.
- **Not checked by the build:** triangle commands that name a place no vertex was loaded into, a mesh that opens at a
  joint, and normals of the wrong length. All of these compile, and appear only as drawing errors.
