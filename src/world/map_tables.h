#ifndef WORLD_MAP_TABLES_H
#define WORLD_MAP_TABLES_H

/* The maps' tables: every map's header, the region blocks, the doors' and paths' animations, the flames, the dust, the
 * skies. (docs/MAPS.md, docs/EFFECTS.md)
 * What src/world/map_tables.c gives the others, declared once for every file that uses it. */

#include "common.h"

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
   files define it with these types; include/included_data.h declares what only map_tables.c reads. */
extern u64 gMapDustPalette[];   /* effects/map_dust_art.records.inc.c */
extern u8 gMapDustTextures[];   /* effects/map_dust_art.records.inc.c: 8 frames of 0x400 */
extern u8 gDustTexture2[];   /* effects/dust2_art.records.inc.c */

#endif
