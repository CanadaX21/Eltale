#ifndef WORLD_MAP_H
#define WORLD_MAP_H

/* The map: loading one (LoadMap, which also keeps the points that the Return and Exit spells lead to) and drawing it:
 * its models, doors, flames, dust, water, turning palettes and sky. (docs/MAPS.md, docs/VIEW.md)
 * What src/world/map.c gives the others, declared once for every file that uses it. */

#include "common.h"

void LoadMap(void);   /* the map loader */
void UpdateLavaPalette(void);
void DrawMapFrame(mkst* arg0);
void DrawMapTranslucent(mkst* dyn);
void SortMapModels(s32 count, u16* list);
void DrawSky(Mtx* mtx);
void ResetDoorAnims(void);
s32 FindDoorAnim(void* target);
void StartDoorAnimation(s32 state, s32 frame, s32 flag, void* doorModel);
void UpdateDoorAnimations(void);
void DrawMapProps(mkst* dyn, s32 count, s32 type, ModelTransform** props);
void UpdateDustEmitter(ModelTransform* obj);   /* map dust emitter */
void UpdateFallingParticle(Dust* p);
void TickDustEmitter(ModelTransform* obj);   /* the second dust emitter */
void UpdateArcParticle(Dust* p);
void ResetSpinningProps(void);
void AddSpinningProp(f32 x, f32 y, f32 z, f32 angle, ModelTransform* prop);   /* record a spinning prop */
void DrawSpinningProps(mkst* dyn);
void DrawFlames(mkst* dyn, s32 count, s32 kind, ModelTransform** list);
void FadeMapPalette(void);
void RotatePalette(void);

/* The state src/world/map.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern u16 gLightRecordFlags;   /* the light record's flags */
extern u16 gLoadedSkyRecord;   /* the sky record loaded now */
extern sMapData* gMapHeader;   /* the current map's header (gMapTable[map]) */
extern Submap* gSubmapHeader;   /* the current submap */
extern MapModelData* gMapModelData;   /* its model set */
extern ModelTransform* gMapModels;   /* its placed models */
extern ModelGeometry* gMapGeometry;   /* geometry table */
extern NavMeshData* gWallNavmeshActors;   /* wall navmesh, actors */
extern NavMeshData* gWallNavmeshCamera;   /* wall navmesh, camera */
extern s32 gPropsDrawn;   /* props drawn this frame */
extern s32 gPropsNearCount;   /* gPropsNear's count */
extern ModelTransform* gPropsNear[256];   /* the props of the tiles around the camera's eye (SortMapModels; any
                                            untiled prop too, none in the game's data), read by
                                            the pushes the next frame (player.c, npc_enemy.c) */
extern s32 gSpinningPropsLast;
extern s32 gSpinningPropsAdded;   /* entries this frame */
extern u8 gSkyTexture[0x4000];   /* the sky's texture data: LoadMap reads 0x4000 bytes of the sky record into it,
                                           after its 0x800 of palettes (gSkyPalettes); the sky's display lists use it */
extern u16 gFadingPalette[256];   /* the palette being faded (lighting.c) */
extern u16 gSkyPalettes[1024];   /* the sky palettes, 256 colours each */
extern u16 gMapPalette[512];   /* the palette the maps' CI8 textures load (map 29's load gLavaPalette), faded by the time of day (FadeMapPalette's output) */
extern u16 gMapDayPalettes[768];   /* the three palettes FadeMapPalette fades between (LoadMap reads them from day_palettes) */
extern u16 gRotatingPalette[256];   /* a palette; RotatePalette rotates its first 202 colours by one per step */
extern s32 gDrawListCounts;   /* models in each draw list */
extern s32 gLateDrawCount;
extern s32 gPropDrawCount;
extern s32 gTranslucentCount;
extern s32 gFlameCount;
extern s32 gScrollingCount;
extern ModelTransform** gDrawListPtrs;   /* the draw lists' write pointers */
extern ModelTransform** gLateDrawListPtr;
extern ModelTransform** gPropsNearPtr;
extern ModelTransform** gTranslucentPtr;
extern ModelTransform** gFlamePtr;
extern ModelTransform** gScrollingPtr;
extern s32 gSaveWaterRests;
extern ModelTransform gWaterRests[32];   /* reset from gZeroModelTransform on every map load */
extern ModelTransform* gWaterRestPtr;   /* the next of gWaterRests, while the models are sorted */
extern Coordinates2D gDustPuffOffset;   /* the dust puff's offset, rotated by the emitter's angle */
extern s32 D_80081FF8[2];   /* unreferenced */
extern CollisionPollingResult gMapModelPoll;
extern ModelKey gDoorKeySample;   /* the sampled door key, 0x28. The address 0x80082030 inside it is where LoadMap's
                                     reset of gWaterRests, unrolled by four, ends its fourth pointer: an address
                                     computed from gWaterRests, not a use of this variable */
extern u16 gWaterSwayPhases[4][2];
extern ModelTransform* gDrawList[256];   /* this frame's drawn models (the first draw list). No bound: map 26's
                                            set 0 puts up to 288 here, the rest landing in gLateDrawList, which
                                            that set leaves empty */
extern ModelTransform* gLateDrawList[256];   /* the second draw list */
/* gTranslucentProps to gSpinningProps1 stay consecutive: FadeMapPalette's statics (src/world/map.c) sit among them in
 * the .bss and tie with their block numbers (docs/DECLARATIONS.md, "Units with .bss statics"). */
extern ModelTransform* gTranslucentProps[44];   /* this frame's translucent models drawn at their own angle (kinds
                                                0x7F, 0x80 and the kinds of water; gTranslucentCount of them): the
                                                list's first 44 entries; with D_80082910 it is 0x400
                                                bytes, 256 entries as each sibling list. SortMapModels appends with
                                                no bound, and the original's data puts up to 57 here (map 27) */
extern u8 D_80082910[0x350];   /* the translucent list's entries 44 to 255, which SortMapModels writes and
                                  DrawMapTranslucent reads through gTranslucentProps; declared apart for the
                                  .bss order's sake (docs/DECLARATIONS.md) */
extern ModelTransform* gFlameProps[256];   /* the flames (gFlameCount, DrawFlames) */
extern ModelTransform* gScrollingProps[256];   /* the scrolling ones (gScrollingCount) */
extern SpinningProp gSpinningProps1[8];
extern SpinningProp gSpinningProps0[8];
extern f32 gPropFloorNormals[256][3];   /* the floor normal under each prop (MODEL_KIND_PROP), one row per prop in model order: LoadMap stores its
   poll's normal and sets the prop's ModelTransform.angle to the row; DrawMapProps draws the shadow along it */
extern DoorAnimData gDoorAnims[4];
extern u16 gLavaFrames;
extern f32 gMusicSourceDistance;   /* the nearest music source's distance */
extern s32 gMusicSourceSong;   /* its music */
extern s32 gMusicSourceLastSong;   /* the music playing last frame */
extern u16 gMapFlags;   /* the map's flags (sMapData.flags): MAP_ */
extern s32 gCurrentMap;   /* current map */
extern s32 gCurrentSubmap;   /* current submap */
extern s32 gNextMap;   /* next map */
extern s32 gNextSubmap;   /* next submap */
extern s32 gPreviousMap;   /* previous map */
extern s32 gReturnDest;   /* Return destination map / submap / entrance */
extern s32 gReturnRoom;
extern s32 gReturnEntrance;
extern s32 gExitDest;   /* Exit destination map / submap / entrance */
extern s32 gExitRoom;
extern s32 gExitEntrance;
extern u16 gSubmapFlags;   /* the submap's flags (Submap.flags): SUBMAP_ */

/* The data src/world/map.c defines. */
extern u16 gPropsDrawnFrames;   /* frames the props were drawn (DrawMapTranslucent; nothing reads it); IDO pads it to a word */
extern u16 gWaterSwaySpeeds[4][2];   /* the water surfaces' sway: what the two phases of each kind gain a frame (gWaterSwayPhases) */
extern s16 D_8004DD84[2];
extern s32 gMusicSourceSounds[4];   /* the music of each sound source */
extern ModelTransform gZeroModelTransform;   /* the empty entry gWaterRests[] is reset from */
extern f32 gWaterSwayDivX[4];   /* the water's sway: each kind's size along x (a sine divided by it), then y and z */
extern f32 gWaterSwayDivY[4];
extern f32 gWaterSwayDivZ[4];
extern Dust gMapDustTemplate;   /* the map dust template (map.c's .data, defined after MapPaletteKey) */
extern Dust gDustEmitterTemplate;   /* the second dust template */
extern u16 gFlameTexWidths[2];   /* the flame kinds' texture widths (DrawFlames) */
extern u8 gFlameAlphas[4];

/* Extracted display lists that this module draws (assets/graphics/setup/). The code names them by their RSP segment, not
 * by a RAM address: the RSP adds the base that BuildFrame gives each segment. */
extern Gfx gMapSetupDL[];   /* segment 1: the map's render setup (DrawMapFrame) */

/* Storage at an address that the linker gives, not a C file (undefined_syms.jp.txt, tools/memory_layout.tsv) */
extern u8 gGameplayCommonBuffer[];   /* where LoadMap loads gameplay_common, the block every map uses: the same address */
extern u8 gInteriorsCommonBuffer[];   /* where LoadMap loads interiors_common, right after it (0x8010FE00 in the original) */
extern u8 gFieldSharedBuffer[];   /* where LoadMap loads field_shared, the block maps 3, 5, 7 and 12 use (0x801E0000) */
extern u16 gLavaPalette[];   /* a palette map 0x1D loads, rotated here */

#endif
