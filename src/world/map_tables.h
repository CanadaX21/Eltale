#ifndef WORLD_MAP_TABLES_H
#define WORLD_MAP_TABLES_H

/* The maps' tables: every map's header, the region blocks, the doors' and paths' animations, the flames, the dust, the
 * skies. (docs/MAPS.md, docs/EFFECTS.md)
 * What src/world/map_tables.c gives the others, declared once for every file that uses it. */

#include "common.h"
#include "raw_data.h"

extern sMapData gMapTable[MAP_COUNT];   /* every map's header */
extern u8* gRegionBlocks[18];   /* extra ROM blocks, 3 words each: start, end, RAM (sMapData.regionBlock; Quest D_800558A0) */
extern s8 gTileOffsets0[2];   /* tile neighbourhoods: (dx, dz) pairs, one table per tile mode */
extern s8 gTileOffsets1[314];
extern s8 gTileOffsets2[178];
extern s8 gTileOffsets3[18];
extern s8 gTileOffsets4[42];
extern ModelPart gDoorAnimPush;   /* DOOR_THROUGH, pushed, and DOOR_SWINGS: the leaf opens away from Brian */
extern ModelPart D_80057D24;   /* unreferenced: a part of the same kind */
extern ModelPart gDoorAnimPull;   /* the same with DOOR_PULL: it opens toward him */
extern ModelPart gDoorAnimSlide;   /* DOOR_SLIDES */
extern ModelPart gMapModelPaths[4];   /* the animated models' animations */
extern MapPropGfx gFlameModelLists[2];   /* the flame kinds' setup and model, [kind - 0x11] */
extern u32** gFlameFrameTables[2];   /* their 8 texture frames, [kind - 0x11] (DrawFlames) */
extern Gfx gMapDustGfx[16];   /* their display list */
extern Gfx gDustGfx2[10];   /* its display list */
extern SkyRecord gSkyRecords[8];
extern u8 gPropAlpha[MAP_COUNT];   /* per map: the opacity of the see-through models and the water and the scrolling textures, not of the props */

/* The file includes this art in its data (assets/effects/). The records writer reads this header too, so the generated
   files define it with these types; what only map_tables.c reads comes after them. */
extern u64 gMapDustPalette[];   /* effects/map_dust_art.records.inc.c */
extern u8 gMapDustTextures[];   /* effects/map_dust_art.records.inc.c: 8 frames of 0x400 */
extern u8 gDustTexture2[];   /* effects/dust2_art.records.inc.c */

/* map_tables.c's flames' art (effects/flame_art.records.inc.c): per kind (0x11, 0x12) eight times a palette, 0x200
   bytes no code reads and a 16 x 32 CI8 frame; u32 keeps each on 4 bytes, as the original has them. */
extern u32 gFlame0Palette0[];
extern RawWord gFlame0Gap0[];
extern u32 gFlame0Frame0[];
extern u32 gFlame0Palette1[];
extern RawWord gFlame0Gap1[];
extern u32 gFlame0Frame1[];
extern u32 gFlame0Palette2[];
extern RawWord gFlame0Gap2[];
extern u32 gFlame0Frame2[];
extern u32 gFlame0Palette3[];
extern RawWord gFlame0Gap3[];
extern u32 gFlame0Frame3[];
extern u32 gFlame0Palette4[];
extern RawWord gFlame0Gap4[];
extern u32 gFlame0Frame4[];
extern u32 gFlame0Palette5[];
extern RawWord gFlame0Gap5[];
extern u32 gFlame0Frame5[];
extern u32 gFlame0Palette6[];
extern RawWord gFlame0Gap6[];
extern u32 gFlame0Frame6[];
extern u32 gFlame0Palette7[];
extern RawWord gFlame0Gap7[];
extern u32 gFlame0Frame7[];
extern u32 gFlame1Palette0[];
extern RawWord gFlame1Gap0[];
extern u32 gFlame1Frame0[];
extern u32 gFlame1Palette1[];
extern RawWord gFlame1Gap1[];
extern u32 gFlame1Frame1[];
extern u32 gFlame1Palette2[];
extern RawWord gFlame1Gap2[];
extern u32 gFlame1Frame2[];
extern u32 gFlame1Palette3[];
extern RawWord gFlame1Gap3[];
extern u32 gFlame1Frame3[];
extern u32 gFlame1Palette4[];
extern RawWord gFlame1Gap4[];
extern u32 gFlame1Frame4[];
extern u32 gFlame1Palette5[];
extern RawWord gFlame1Gap5[];
extern u32 gFlame1Frame5[];
extern u32 gFlame1Palette6[];
extern RawWord gFlame1Gap6[];
extern u32 gFlame1Frame6[];
extern u32 gFlame1Palette7[];
extern RawWord gFlame1Gap7[];
extern u32 gFlame1Frame7[];

/* between map_tables.c's map dust palette (u64: on 8 bytes, as the original has it) and its 8 frames (one
   picture: the code steps them by 0x400), effects/map_dust_art.records.inc.c: */
extern RawWord gMapDustGap[];

#endif
