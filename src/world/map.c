/* The map: loading one (LoadMap, which also keeps the points that the Return and Exit spells lead to) and drawing it:
 * its models, doors, flames, dust, water, turning palettes and sky. (docs/MAPS.md, docs/VIEW.md) */
#include "common.h"
BSS_ORDER_PAD(128)
#include "world/map.h"
#include "audio/audio.h"
#include "world/collision.h"
#include "system/dma.h"
#include "graphics/dust.h"
#include "graphics/effects.h"
#include "system/math.h"
#include "graphics/shadow.h"
#include "audio/sound.h"
#include "world/map_tables.h"
#include "system/spline.h"
#include "graphics/camera.h"
#include "graphics/lighting.h"
#include "system/main.h"
#include "actors/player.h"
#include "segment_symbols.h"
#include "world/map_ids.h"
#include "world/map_data.h"
BSS_ORDER_PAD(40)


/* ---- map.c's .bss (0x8007C280-0x800842F0). Defined in address order, the order world/map.h declares
   them in: IDO 5.3 lays the unit's .bss out by those declarations, and FadeMapPalette's four
   statics fall between the prop arrays by the second BSS_ORDER_PAD (include/bss_order.h). Names inside a block (D_8007C990 / D_8007C998 in the map's loaded
   data) are link names or offsets in the regenerated asm. ---- */
u16 gLightRecordFlags;                  /* the light record's flags */
u16 gLoadedSkyRecord;                   /* the sky record loaded now */
sMapData* gMapHeader;                   /* the current map's header (gMapTable[map]) */
Submap* gSubmapHeader;                  /* the current submap */
MapModelData* gMapModelData;            /* its model set */
ModelTransform* gMapModels;             /* its placed models */
ModelGeometry* gMapGeometry;                       /* geometry table */
NavMeshData* gWallNavmeshActors;                 /* wall navmesh, actors */
NavMeshData* gWallNavmeshCamera;                 /* wall navmesh, camera */
s32 gPropsDrawn;                        /* props drawn this frame */
s32 gPropsNearCount;
ModelTransform* gPropsNear[256];               /* the props of the tiles around the camera's eye (and any prop of
                                                  the untiled list: the game's data has none), which the frame's
                                                  drawing sorts (DrawMapFrame, SortMapModels); the pushes read them
                                                  the next frame (PushBrianOutOfEnemies, PushNPCOutOfBrian,
                                                  PushEnemyOut) */
s32 gSpinningPropsLast;
s32 gSpinningPropsAdded;                /* entries this frame */
u8 gSkyTexture[0x4000];                  /* the sky's texture data: LoadMap reads 0x4000 bytes of the sky record into it,
                                           after its 0x800 of palettes (gSkyPalettes); the sky's display lists use it */
u16 gFadingPalette[256];                /* the palette being faded (lighting.c) */
u16 gSkyPalettes[1024];                 /* the sky palettes, 256 colours each */
u16 gMapPalette[512];              /* the palette the maps' CI8 textures load (map 29's load gLavaPalette), faded by the time of day (FadeMapPalette's output) */
u16 gMapDayPalettes[768];               /* the three palettes FadeMapPalette fades between (LoadMap reads them from day_palettes) */
u16 gRotatingPalette[256];              /* a palette; RotatePalette rotates its first 202 colours by one per step */
s32 gDrawListCounts;                    /* models in each draw list */
s32 gLateDrawCount;
s32 gPropDrawCount;
s32 gTranslucentCount;
s32 gFlameCount;
s32 gScrollingCount;
ModelTransform** gDrawListPtrs;         /* the draw lists' write pointers */
ModelTransform** gLateDrawListPtr;
ModelTransform** gPropsNearPtr;
ModelTransform** gTranslucentPtr;
ModelTransform** gFlamePtr;
ModelTransform** gScrollingPtr;
s32 gSaveWaterRests;
ModelTransform gWaterRests[32];               /* reset from gZeroModelTransform by every LoadMap, a change of submap
                                                    too (the BUG at gSaveWaterRests's set) */
ModelTransform* gWaterRestPtr; /* the next of gWaterRests, while the models are sorted */
Coordinates2D gDustPuffOffset;          /* the dust puff's offset, rotated by the emitter's angle */
s32 D_80081FF8[2];                      /* unreferenced */
CollisionPollingResult gMapModelPoll;
ModelKey gDoorKeySample;                /* the sampled door key, 0x28. The address 0x80082030 inside it is where LoadMap's
                                           reset of gWaterRests, unrolled by four, ends its fourth pointer: an address
                                           computed from gWaterRests, not a use of this variable */
u16 gWaterSwayPhases[4][2];
ModelTransform* gDrawList[256];        /* this frame's drawn models (the first draw list). No bound: map 26's set
                                          0 puts up to 288 here, the rest landing in gLateDrawList, which that set
                                          leaves empty */
ModelTransform* gLateDrawList[256];        /* the second draw list */
ModelTransform* gTranslucentProps[44];    /* this frame's translucent models drawn at their own angle (kinds 0x7F,
                                           0x80 and the kinds of water; gTranslucentCount of them):
                                           the list's first 44 entries; with D_80082910 it is 0x400 bytes, 256 entries
                                           as each sibling list. SortMapModels appends with no bound, and the
                                           original's data puts up to 57 here (map 27) */
u8 D_80082910[0x350];                   /* the translucent list's entries 44 to 255, which SortMapModels writes and
                                           DrawMapTranslucent reads through gTranslucentProps; declared apart for the
                                           .bss order's sake (docs/DECLARATIONS.md) */
ModelTransform* gFlameProps[256];       /* the flames (gFlameCount, DrawFlames) */
ModelTransform* gScrollingProps[256];   /* the scrolling ones (gScrollingCount) */
SpinningProp gSpinningProps1[8];
SpinningProp gSpinningProps0[8];
f32 gPropFloorNormals[256][3];   /* the floor normal under each prop (MODEL_KIND_PROP), one row per prop in model order: LoadMap stores its
   poll's normal and sets the prop's ModelTransform.angle to the row; DrawMapProps draws the shadow along it */
DoorAnimData gDoorAnims[4];
u16 gLavaFrames;
f32 gMusicSourceDistance;               /* the nearest music source's distance */
s32 gMusicSourceSong;                   /* its music */
s32 gMusicSourceLastSong;                         /* the music playing last frame */
u16 gMapFlags;                          /* the map's flags (sMapData.flags): MAP_ */
s32 gCurrentMap;                        /* current map */
s32 gCurrentSubmap;                     /* current submap */
s32 gNextMap;                           /* next map */
s32 gNextSubmap;                        /* next submap */
s32 gPreviousMap;                       /* previous map */
s32 gReturnDest;                        /* Return destination map / submap / entrance */
s32 gReturnRoom;
s32 gReturnEntrance;
s32 gExitDest;                          /* Exit destination map / submap / entrance */
s32 gExitRoom;
s32 gExitEntrance;
u16 gSubmapFlags;                       /* the submap's flags (Submap.flags): SUBMAP_ */

/* (the names of its locals follow vbhayden's Quest 64 scratch) */
void LoadMap(void) {
    s32 count;
    s32 n;
    s32 i;
    u8* start;
    u8* end;
    u16* src;
    u16* dst;
    f32 (*propNormal)[3];
    u8** block;
    MapEntrance* entrance;
    ModelTransform* model;
    s32 kind;

    gMapHeader = &gMapTable[gNextMap];
    if (gCurrentMap != -1) {
        if (gNextMap == MAP_BRANNOCH_AND_MOOR) {   /* from the moor into Brannoch */
            if ((gCurrentSubmap == 2) && (gNextSubmap == 0)) {
                gReturnDest = gNextMap;
                gReturnRoom = gNextSubmap;
                gReturnEntrance = gPendingWarp.entrance;
            }
        } else if (gNextMap == MAP_NORMOON) {   /* BUG: records any arrival's entrance, -1 after the Wings ("keep the place
                                         they set", gBrianSpawnX/Z/Yaw). Every later arrival rewrites that place,
                                         and leaving Normoon through a dungeon into a field records no new Return
                                         point, so Return cast there sets Brian down in Normoon at the last
                                         arrival's coordinates (from Cull Hazard into West Carmagh's room 0: (-685, 1325),
                                         outside the built area, at height 0, on no floor) */
            gReturnDest = gNextMap;
            gReturnRoom = gNextSubmap;
            gReturnEntrance = gPendingWarp.entrance;
        } else if ((gMapFlags & MAP_IS_TOWN) && (gMapHeader->flags & MAP_IS_FIELD)) {
            gReturnDest = gNextMap;
            gReturnRoom = gNextSubmap;
            gReturnEntrance = gPendingWarp.entrance;
        } else if ((gNextMap != gCurrentMap) && (gMapHeader->flags & MAP_IS_DUNGEON)) {
            gExitDest = gNextMap;
            gExitRoom = gNextSubmap;
            gExitEntrance = gPendingWarp.entrance;
            if ((gExitDest == MAP_BLUE_CAVE) && (gExitRoom == 4)) {
                gExitRoom = 2;
                gExitEntrance = 1;
            }
        }
    }
    if (gCurrentMap == -1) {
        dma_write(gameplay_common_ROM_START, gGameplayCommonBuffer, gameplay_common_ROM_END - gameplay_common_ROM_START);
        dma_write(day_palettes_ROM_START, gMapDayPalettes, 0x600);
        dma_write(rotating_palette_ROM_START, gRotatingPalette, 0x200);
    }
    if (gCurrentMap != gNextMap) {
        gPreviousMap = gCurrentMap;
        gCurrentMap = gNextMap;
        gMapFlags = gMapHeader->flags;
        if (gMapFlags & (MAP_IS_TOWN | MAP_IS_INTERIOR | MAP_IS_FIELD)) {
            if (gMapFlags & MAP_IS_INTERIOR) {
                dma_write(interiors_common_ROM_START, gInteriorsCommonBuffer, interiors_common_ROM_END - interiors_common_ROM_START);
            }
            block = &gRegionBlocks[gMapHeader->regionBlock * 3];
            start = block[0];
            end = block[1];
            block += 2;
            dma_write(start, block[0], end - start);
        }
        start = gMapHeader->romStart;
        dma_write(start, gMapHeader->ram, gMapHeader->romEnd - start);
        switch (gCurrentMap) {
            case MAP_DONDORAN_FLATS:
            case MAP_WEST_CARMAGH:
            case MAP_EAST_LIMELIN:
            case MAP_ISLE_OF_SKYE:
                dma_write(field_shared_ROM_START, gFieldSharedBuffer, field_shared_ROM_END - field_shared_ROM_START);
                break;
        }
    }
    count = 0x65;
    src = &gRotatingPalette[100];
    dst = &gRotatingPalette[101];
    do {
        *dst++ = *src--;
    } while (--count != 0);
    gCurrentSubmap = gNextSubmap;
    gSubmapHeader = &gMapHeader->submaps[gCurrentSubmap];
    gMapGeometry = gMapHeader->geometry;
    gMapModelData = &gMapHeader->modelSets[gSubmapHeader->modelSet];
    gSubmapLight = &gMapHeader->lights[gSubmapHeader->light];
    gMapModels = gMapModelData->transforms;
    gWallNavmeshActors = gMapHeader->actorNavmesh;
    gWallNavmeshCamera = gMapHeader->cameraNavmesh;
    gSubmapFlags = gSubmapHeader->flags;
    gLightRecordFlags = gSubmapLight->flags;
    n = gSubmapLight->skyRecord;        /* the same local counts the props' rows of gPropFloorNormals below */
    if (gLoadedSkyRecord != n) {
        gLoadedSkyRecord = gSubmapLight->skyRecord;
        dma_write(gSkyRecords[gLoadedSkyRecord].rom, gSkyPalettes, 0x800);
        dma_write(gSkyRecords[gLoadedSkyRecord].rom + 0x800, gSkyTexture, 0x4000);
    }
    if (gPendingWarp.entrance != -1) {
        entrance = &gSubmapHeader->entrances[gPendingWarp.entrance];
        gBrianSpawnX = entrance->x;
        gBrianSpawnZ = entrance->z;
        gBrianSpawnYaw = entrance->yrot;
        gEntranceDoorModel = entrance->doorModel;
    }
    count = gMapModelData->transform_count;
    model = gMapModels;
    gPropsNearCount = 0;
    propNormal = gPropFloorNormals;
    for (n = 0; count != 0; count--, model++) {
        if (model->flags & MODEL_ON_FLOOR) {
            PollWorldCollision(model->x, model->y, model->z, POLL_MASK_OBJECTS, &gMapModelPoll);
            model->y = gMapModelPoll.y;
        }
        kind = model->flags & MODEL_KIND;
        if (kind == MODEL_KIND_PROP) {
            (*propNormal)[0] = gMapModelPoll.sn_x;
            (*propNormal)[1] = gMapModelPoll.sn_y;
            (*propNormal)[2] = gMapModelPoll.sn_z;
            model->angle = n;   /* the prop's row of gPropFloorNormals, kept in its angle; no
                                   bound on the rows (256; the original's data has 88 at most, map 2) */
            n++;
            propNormal++;
        } else if (kind == MODEL_KIND_DUST_PUFFS) {
            model->index = 0;
        } else if (kind == MODEL_KIND_DUST_TIMER) {
            model->index = getRandomNumber(0x96) + 0x96;
        } else if ((model->flags >= MODEL_KIND_FLAME_0) && (model->flags < MODEL_KIND_FLAME_0 + 4)) {   /* the whole word,
                     not the kind: a flame with a high bit would start at frame 0 (no shipped flame has one) */
            model->index = getRandomNumber(0x10);
        }
    }
    for (i = 0; i < 4; i++) {
        gWaterSwayPhases[i][0] = 0;
        gWaterSwayPhases[i][1] = 0;
    }
    for (i = 0; i < 32; i++) {
        gWaterRests[i] = gZeroModelTransform;
    }
    gSaveWaterRests = 1;   /* BUG: also on a change of submap within the map, which reloads no record (the
                                map's DMA is skipped): the next SortMapModels saves each water surface's record as
                                the sway left it on the last visit, so its rest moves by that offset at every such
                                change (a change of map reloads the records and puts it back) */
    ResetDoorAnims();
    ResetSpinningProps();
    gMusicSourceLastSong = -1;
}

void UpdateLavaPalette(void) {
    s32 i;
    u16* colour;
    u16 last;

    gSpinningPropsAdded = 0;
    if (gCurrentMap == MAP_BOIL_HOLE) {
        i = 18;
        colour = gLavaPalette + i;
        last = *colour;
        while (i != 0) {
            colour[0] = colour[-1];
            colour--;
            i--;
        }
        *colour = last;
        gLavaFrames++;
    }
}

/* The map's part of a frame: sorts the models placed around the camera into lists, draws them, the turning props and
 * the props, and moves the water, the palettes and the sound of a music source on. */
void DrawMapFrame(mkst* arg0) {
    Camera* cam = &gCamera;
    s8* offs;
    s32 n;
    s32 tx;
    s32 tz;
    s32 x;
    s32 z;
    u16* list;
    u16 count;
    ModelTransform* t;
    s32 song;
    f32 px;
    f32 py;
    f32 pz;
    f32 angle;
    ModelPart* anim;
    s32 tile;
    s32 door;
    DoorAnimData* rec;
    f32 camX;
    f32 camZ;

    gLateDrawCount = 0;
    gDrawListCounts = 0;
    gPropDrawCount = 0;
    gTranslucentCount = 0;
    gFlameCount = 0;
    gScrollingCount = 0;
    gPropsNearCount = 0;
    gDrawListPtrs = gDrawList;
    gLateDrawListPtr = gLateDrawList;
    gPropsNearPtr = gPropsNear;
    gTranslucentPtr = gTranslucentProps;
    gFlamePtr = gFlameProps;
    gScrollingPtr = gScrollingProps;
    gWaterRestPtr = gWaterRests;
    gMusicSourceDistance = 600.0f;
    gMusicSourceSong = -1;
    camX = cam->cam_x;
    camZ = cam->cam_z;
    switch (gMapModelData->tileRange) {
    case TILES_157:
        offs = gTileOffsets1;
        n = 157;
        tx = (camX - gMapModelData->min_x) / gMapModelData->tile_w;
        tz = (camZ - gMapModelData->min_z) / gMapModelData->tile_d;
        break;
    case TILES_89:
        offs = gTileOffsets2;
        n = 89;
        tx = (camX - gMapModelData->min_x) / gMapModelData->tile_w;
        tz = (camZ - gMapModelData->min_z) / gMapModelData->tile_d;
        break;
    case TILES_9:
        offs = gTileOffsets3;
        n = 9;
        tx = (camX - gMapModelData->min_x) / gMapModelData->tile_w;
        tz = (camZ - gMapModelData->min_z) / gMapModelData->tile_d;
        break;
    case TILES_21:
        offs = gTileOffsets4;
        n = 21;
        tx = (camX - gMapModelData->min_x) / gMapModelData->tile_w;
        tz = (camZ - gMapModelData->min_z) / gMapModelData->tile_d;
        break;
    default:
        tx = 0;
        offs = gTileOffsets0;
        tz = 0;
        n = 1;
        break;
    }
    for (; n != 0; n--) {
        x = *offs++ + tx;
        z = *offs++ + tz;
        if (x >= 0 && z >= 0 && x < gMapModelData->tile_columns && z < gMapModelData->tile_rows) {
            tile = gMapModelData->tile_columns * z + x;
            list = &gMapModelData->wall_defs[gMapModelData->tile_offsets[tile]];
            count = *list++;
            SortMapModels(count, list);
        }
    }
    if (gMapModelData->model_count != 0) {
        list = gMapModelData->non_tiled;
        count = gMapModelData->model_count;
        SortMapModels(count, list);
    }
    gSPDisplayList(gDisplayListHead++, gMapSetupDL);
    gSPFogPosition(gDisplayListHead++, gFogNear, gFogFar);
    gPropsDrawn = 0;
    gDrawListPtrs = gDrawList;
    for (n = gDrawListCounts; n != 0; n--) {
        t = *gDrawListPtrs++;
        px = t->x;
        py = t->y;
        pz = t->z;
        angle = t->angle;
        if (t->flags & MODEL_PATH) {
            door = (t->flags & MODEL_ARG) >> MODEL_ARG_SHIFT;   /* the path */
            anim = &gMapModelPaths[door];
            count = t->flags;
            count &= MODEL_KIND;   /* the path's current frame */
            SampleSpline(anim, &gDoorKeySample, count++);
            px += gDoorKeySample.x * t->model_scale;
            py += gDoorKeySample.y * t->model_scale;
            pz += gDoorKeySample.z * t->model_scale;
            if (count >= anim->frames) {
                count = 0;
            }
            t->flags = (t->flags & 0xFF00) | count;   /* the flags kept, the frame stepped */
        } else if (t->flags & MODEL_DOOR) {
            door = FindDoorAnim(t);
            if (door != 0) {
                rec = &gDoorAnims[door - 1];
                gDustPuffOffset.x = rec->xSlideOffset;
                gDustPuffOffset.y = 0.0f;
                rotateCoordinatesByAngle(t->angle * 0.017453292519943295, &gDustPuffOffset);
                px -= gDustPuffOffset.x;
                pz -= gDustPuffOffset.y;
                angle += rec->yRotation;
            }
        }
        guPosition(&arg0->drawMtx[gMatrixHead], 0.0f, angle, 0.0f, t->model_scale, px, py, pz);
        gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
        gMatrixHead++;
        gSPDisplayList(gDisplayListHead++, gMapGeometry[t->index].dl);
        gPropsDrawn++;
    }
    gDrawListPtrs = gLateDrawList;
    for (n = gLateDrawCount; n != 0; n--) {
        t = *gDrawListPtrs++;
        guPosition(&arg0->drawMtx[gMatrixHead], 0.0f, t->angle, 0.0f, t->model_scale, t->x, t->y, t->z);
        gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
        gMatrixHead++;
        gSPDisplayList(gDisplayListHead++, gMapGeometry[t->index].dl);
        gPropsDrawn++;
    }
    DrawSpinningProps(arg0);
    if (gPropDrawCount != 0) {
        gDPPipeSync(gDisplayListHead++);
        gDPSetRenderMode(gDisplayListHead++, G_RM_FOG_SHADE_A, G_RM_AA_ZB_TEX_EDGE2);
        gPropsNearPtr = gPropsNear;
        DrawMapProps(arg0, gPropDrawCount, 0, gPropsNearPtr);
        DrawMapProps(arg0, gPropDrawCount, 1, gPropsNearPtr);
        DrawMapProps(arg0, gPropDrawCount, 2, gPropsNearPtr);
        DrawMapProps(arg0, gPropDrawCount, 3, gPropsNearPtr);
    }
    gDPSetTextureFilter(gDisplayListHead++, G_TF_BILERP);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_NONE);
    for (n = 0; n < 4; n++) {
        gWaterSwayPhases[n][0] += gWaterSwaySpeeds[n][0];
        gWaterSwayPhases[n][1] += gWaterSwaySpeeds[n][1];
    }
    gSaveWaterRests = 0;
    FadeMapPalette();
    RotatePalette();
    song = gMusicSourceSong;
    if (song == -1) {
        if (song != gMusicSourceLastSong) {
            StopLoopingSoundSlot4();
        }
    } else {
        if (gMusicSourceDistance > 200.0) {
            n = (600.0 - gMusicSourceDistance) * 0.6375;
        } else {
            n = 255;
        }
        if (n >= 2) {
            PlaySoundNow(gMusicSourceSounds[song], n);
        } else {
            StopLoopingSoundSlot4();
            gMusicSourceSong = gMusicSourceLastSong = -1;
        }
    }
    song = gMusicSourceSong;
    gMusicSourceLastSong = song;
}

/* ---- the start of map.c's .data (0x8004DD70-0x8004DDAF): defined here because DrawMapTranslucent's statics
   (0x8004DDB0-0x8004DDD3) follow them, and IDO writes .data (statics included) in definition order. The rest of
   the .data is defined further down. ---- */
u16 gPropsDrawnFrames = 0;                  /* frames the props were drawn (DrawMapTranslucent; nothing reads it); IDO pads it to a word */
u16 gWaterSwaySpeeds[4][2] = { { 0, 0 }, { 0x160, 0x160 }, { 0x160, 0x160 }, { 0x160, 0x100 } };
s16 D_8004DD84[2] = { 0x50, 0x50 };         /* no code reads it; the loop over the table above ends at its address */
s32 gMusicSourceSounds[4] = { SFX_MAP_SOURCE_0, SFX_MAP_SOURCE_1, SFX_MAP_SOURCE_2, SFX_MAP_SOURCE_3 };
ModelTransform gZeroModelTransform = { { 0 } };    /* the empty entry gWaterRests[] is reset from */
void DrawMapTranslucent(mkst* dyn) {
    static u16 sScroll = 0;          /* the scrolling props' texture offset, in rows */
    static u8* sTextures[5] = {      /* the scrolling props' textures by kind - 0x40 (RGBA16, 32 wide): two in
                                        gameplay_common, then in maps 32, 17 and 27 as loaded (only one map has each) */
        (u8*)gGameplayCommonTex_093B0, (u8*)gGameplayCommonTex_0A3B0, (u8*)gMap32Tex_18, (u8*)gMap17Tex_06, (u8*)gMap27Tex_17,
    };
    static u16 sHeights[6] = { 0x40, 0x40, 0x20, 0x40, 0x20, 0 };   /* their heights */
    ModelTransform* t;
    s32 n;
    s16 type;
    s32 kind;
    f32 angle;

    gTranslucentPtr = gTranslucentProps;
    n = gTranslucentCount;
    if (n != 0) {
        gDPPipeSync(gDisplayListHead++);
        gDPSetRenderMode(gDisplayListHead++, G_RM_PASS, G_RM_AA_ZB_XLU_SURF2);
        gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, gPropAlpha[gCurrentMap]);
        gDPSetTextureFilter(gDisplayListHead++, G_TF_BILERP);
    }
    for (; n != 0; n--) {
        t = *gTranslucentPtr++;
        type = t->index;
        guPosition(&dyn->drawMtx[gMatrixHead], 0.0f, t->angle, 0.0f, t->model_scale, t->x, t->y, t->z);
        gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
        gMatrixHead++;
        gSPDisplayList(gDisplayListHead++, gMapGeometry[type].dl);
        gPropsDrawn++;
    }
    if (gScrollingCount != 0) {
        gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, gPropAlpha[gCurrentMap]);
        gDPSetRenderMode(gDisplayListHead++, G_RM_FOG_SHADE_A, G_RM_AA_ZB_XLU_SURF2);
        gDPSetCombineLERP(gDisplayListHead++, TEXEL0, 0, SHADE, 0, TEXEL0, 0, ENVIRONMENT, 0, COMBINED, 0, SHADE, 0, 0, 0, 0,
                          COMBINED);
    }
    gScrollingPtr = gScrollingProps;
    for (n = gScrollingCount; n != 0; n--) {
        t = *gScrollingPtr++;
        angle = t->angle;
        type = t->index;
        kind = (t->flags & MODEL_KIND) - MODEL_KIND_SCROLLING;
        guPosition(&dyn->drawMtx[gMatrixHead], 0.0f, angle, 0.0f, t->model_scale, t->x, t->y, t->z);
        gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
        gMatrixHead++;
        gDPLoadTextureTile(gDisplayListHead++, sTextures[kind], G_IM_FMT_RGBA, G_IM_SIZ_16b, 32, sHeights[kind], 0, 0, 31,
                           sHeights[kind] - 1, 0, G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMIRROR | G_TX_WRAP, 5,
                           (sHeights[kind] == 32) ? 5 : 6, G_TX_NOLOD, G_TX_NOLOD);
        gDPSetTileSize(gDisplayListHead++, G_TX_RENDERTILE, 0, (sScroll % 256) << 2, 32 << 2,
                       (sHeights[kind] + sScroll % 256) << 2);
        gSPDisplayList(gDisplayListHead++, gMapGeometry[type].dl);
        gPropsDrawn++;
    }
    if (gFlameCount != 0) {
        gDPPipeSync(gDisplayListHead++);
        gDPSetRenderMode(gDisplayListHead++, G_RM_PASS, G_RM_AA_ZB_XLU_SURF2);
        gDPSetTextureFilter(gDisplayListHead++, G_TF_BILERP);
        gFlamePtr = gFlameProps;
        DrawFlames(dyn, gFlameCount, MODEL_KIND_FLAME_0, gFlamePtr);
        DrawFlames(dyn, gFlameCount, MODEL_KIND_FLAME_1, gFlamePtr);
    }
    gPropsDrawnFrames++;
    gDPPipeSync(gDisplayListHead++);
    gDPSetTextureFilter(gDisplayListHead++, G_TF_BILERP);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_NONE);
    sScroll += 2;
}

/* Puts count models of a tile's list (or the untiled list) into this frame's lists by their kind (MODEL_KIND_):
 * the first or the late draw list, the translucent list (the kinds of water too, after placing them on their
 * sway), the flames, the props near, the scrolling textures; the smoke sources, the spinning props and
 * the dust kinds act at once; and it keeps the nearest sound source. No list has a bound, and a tile a
 * neighbourhood visits twice is appended twice. The original's data puts up to 288 models in the first list (map
 * 26's set 0, whose late list stays empty: the pointers past 256 land in gLateDrawList and are read back in
 * order) and up to 57 in the translucent list (map 27's set 0). */
void SortMapModels(s32 count, u16* list) {
    ModelTransform* t;
    f32 dx;
    f32 dy;
    f32 dz;
    f32 dist;
    u16 kind;
    u16 flags;

    for (; count != 0; count--) {
        t = &gMapModels[*list++];
        if (t->flags & MODEL_SOUND) {
            dx = t->x - gPlayerState.brian.transform.pos.x;
            dy = t->y - gPlayerState.brian.transform.pos.y;
            dz = t->z - gPlayerState.brian.transform.pos.z;
            dist = sqrtf(dx * dx + dy * dy + dz * dz);
            if (dist < gMusicSourceDistance) {
                gMusicSourceDistance = dist;
                gMusicSourceSong = (t->flags & MODEL_ARG) >> MODEL_ARG_SHIFT;
            }
        }
        flags = t->flags;
        if (flags & MODEL_PATH) {
            kind = MODEL_KIND_DRAWN;
        } else {
            kind = flags & MODEL_KIND;
        }
        if (!kind || kind == MODEL_KIND_DRAWN_8) {
            if (flags & MODEL_LATE) {
                *gLateDrawListPtr = t;
                gLateDrawListPtr++;
                gLateDrawCount++;
            } else {
                *gDrawListPtrs = t;
                gDrawListPtrs++;
                gDrawListCounts++;
            }
        } else if (kind < MODEL_KIND_WATER + 3) {
            if (gSaveWaterRests != 0) {
                *gWaterRestPtr = *t;
            }
            t->x = (f32)sins(gWaterSwayPhases[kind][0] + 0xA000) / gWaterSwayDivX[kind] + gWaterRestPtr->x;
            t->z = (f32)sins(gWaterSwayPhases[kind][0] + 0x2000) / gWaterSwayDivZ[kind] + gWaterRestPtr->z;
            t->y = (f32)sins(gWaterSwayPhases[kind][1]) / gWaterSwayDivY[kind] + gWaterRestPtr->y;
            *gTranslucentPtr = t;
            gTranslucentPtr++;
            gTranslucentCount++;
            gWaterRestPtr++;
        } else if (kind == MODEL_KIND_FLAME_0 || kind == MODEL_KIND_FLAME_1) {
            *gFlamePtr = t;
            gFlamePtr++;
            gFlameCount++;
        } else if (kind == MODEL_KIND_PROP) {
            *gPropsNearPtr = t;
            gPropsNearPtr++;
            gPropDrawCount++;
            gPropsNearCount++;
        } else if (kind == MODEL_KIND_TRANSLUCENT || kind == MODEL_KIND_TRANSLUCENT_80) {
            *gTranslucentPtr = t;
            gTranslucentPtr++;
            gTranslucentCount++;
        } else if (kind == MODEL_KIND_SMOKE) {
            UpdateSmokeSource(t->x, t->y, t->z, t);
        } else if (kind == MODEL_KIND_DUST_PUFFS) {
            UpdateDustEmitter(t);
        } else if (kind == MODEL_KIND_DUST_TIMER) {
            TickDustEmitter(t);
        } else if (kind == MODEL_KIND_SPINNING) {
            AddSpinningProp(t->x, t->y, t->z, t->angle, t);
        } else if (kind >= MODEL_KIND_SCROLLING && kind < MODEL_KIND_SCROLLING + 6) {   /* BUG: lets 0x45 in, for
                                                       which DrawMapTranslucent's sTextures has no entry (no model
                                                       of the game has the kind) */
            *gScrollingPtr = t;
            gScrollingPtr++;
            gScrollingCount++;
        }
    }
}

void DrawSky(Mtx* mtx) {
    BuildActorMtx(&mtx[3] + gMatrixHead, 0.0f, 0.0f, 0.0f, 1.0f, gCamera.cam_x, gCamera.cam_y - 10.0f,
                  gCamera.cam_z);
    gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
    gMatrixHead++;
    gDPSetEnvColor(gDisplayListHead++, gSkyColour, gSkyColourG, gSkyColourB, 255);
    gSPDisplayList(gDisplayListHead++, gSkyRecords[gSubmapLight->skyRecord].dl);
}
void ResetDoorAnims(void)
{
    DoorAnimData *door = gDoorAnims;
    s32 n = 4;

  while (n--)
  {
      door->timer = 0;
      door++;
  }
}
s32 FindDoorAnim(void* target) {
    s32 i = 4;
    DoorAnimData* door = gDoorAnims;
    
    while (i != 0) {
        if ((door->timer != 0) && (target == door->model)) {
            i = 5 - i;
            break;
        }
        door++;
        i--;
    }
    return i;
}
void StartDoorAnimation(s32 state, s32 frame, s32 flag, void* doorModel) {
    s32 i;
    DoorAnimData* door;
    ModelPart* anim;

    i = 3;
    door = gDoorAnims;
    while (i != 0 && door->timer != 0) {
        i--;
        door++;
    }
    door->state = state;
    door->frame = frame;
    door->doorFlags = flag;
    door->model = doorModel;
    door->yRotation = 0.0f;
    door->xSlideOffset = 0.0f;
    if (state != 0) {
        switch (DOOR_KIND_OF(flag)) {
            case DOOR_KIND_OF(DOOR_THROUGH):
            case DOOR_KIND_OF(DOOR_SWINGS):
                if (door->doorFlags & DOOR_PULL) {
                    anim = &gDoorAnimPull;
                } else {
                    anim = &gDoorAnimPush;
                }
                break;
            case DOOR_KIND_OF(DOOR_SLIDES):
                anim = &gDoorAnimSlide;
                break;
        }
        door->timer = anim->frames - frame + 1;
    } else {
        door->timer = 7;
    }
}
void UpdateDoorAnimations(void) {
    s32 i;
    DoorAnimData* door;
    ModelPart* anim;

    i = 4;
    door = gDoorAnims;
    while (i != 0) {
        if (door->timer != 0) {
            switch (door->state) {
                case 0:
                    door->timer--;
                    if (door->timer == 0) {
                        door->timer = 0x50;
                        door->state++;
                    }
                    break;
                case 1:
                    door->timer--;
                    switch (DOOR_KIND_OF(door->doorFlags)) {
                        case DOOR_KIND_OF(DOOR_THROUGH):
                        case DOOR_KIND_OF(DOOR_SWINGS):
                            if (door->doorFlags & DOOR_PULL) {
                                anim = &gDoorAnimPull;
                            } else {
                                anim = &gDoorAnimPush;
                            }
                            break;
                        case DOOR_KIND_OF(DOOR_SLIDES):
                            anim = &gDoorAnimSlide;
                            break;
                    }
                    SampleSpline(anim, &gDoorKeySample, door->frame++);
                    door->xSlideOffset = gDoorKeySample.x;
                    door->yRotation = gDoorKeySample.yrot;
                    break;
            }
        }
        i--;
        door++;
    }
}
/* Draws the props of one type that stand within 1,500 units and in the camera's view, each with its shadow. */
void DrawMapProps(mkst* dyn, s32 count, s32 type, ModelTransform** props) {
    ModelTransform* prop;
    s32 drawn;
    MapPropGfx* gfx;
    f32* floorNormal;
    MtxF mtx;
    f32 dx;
    f32 dz;
    Gfx* setup;
    Gfx* model;
    f32 angle;

    gfx = gMapHeader->propGfx;
    drawn = 0;
    setup = gfx[type].setup;   /* BUG: read for each type 0-3 in every frame that draws props, before a prop of the
                                  type is known: past a shorter table, the next record's bytes, unused */
    model = gfx[type].model;
    while (count != 0) {
        prop = *props++;
        if (prop->index == type) {
            dx = prop->x - gCamera.cam_x;
            dz = prop->z - gCamera.cam_z;
            if (sqrtf(dx * dx + dz * dz) < 1500.0f) {
                angle = Atan2(dx, dz) - gCamera.yaw + 3.141592653589793;
                if (angle < -3.141592653589793) {
                    angle += 6.283185307179586;
                } else if (angle > 3.141592653589793) {
                    angle -= 6.283185307179586;
                }
                if (angle < 0.0f) {
                    angle = -angle;
                }
                angle = angle * 57.29577951308232;
                if (angle < gFieldOfView) {
                    if (drawn == 0) {
                        gSPDisplayList(gDisplayListHead++, setup);
                        drawn++;
                        gDPSetTextureFilter(gDisplayListHead++, G_TF_BILERP);
                    }
                    BuildActorMatrix(&mtx, 0.0f, gCamera.yaw, 0.0f, prop->model_scale, prop->x, prop->y, prop->z);
                    guMtxF2L(mtx.mf, &dyn->drawMtx[gMatrixHead]);
                    gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
                    gMatrixHead++;
                    gSPDisplayList(gDisplayListHead++, model);
                    floorNormal = gPropFloorNormals[(s32)prop->angle];
                    AddShadow(prop->x, prop->y, prop->z, floorNormal[0], floorNormal[1], floorNormal[2], 8.0f);
                    gPropsDrawn++;
                }
            }
        }
        count--;
    }
}

/* A map's dust emitter of the kind MODEL_KIND_DUST_PUFFS. No map of the original places one. */
void UpdateDustEmitter(ModelTransform* obj) {
    Dust* dust = &gMapDustTemplate;

    obj->index++;
    if (obj->index >= 0) {
        dust->x = obj->x;
        dust->y = obj->y;
        dust->z = obj->z;
        dust->scaleY = obj->model_scale * 10.0;
        dust->scaleX = dust->scaleY;
        gDustPuffOffset.x = 2.0 * obj->model_scale;
        gDustPuffOffset.y = 0.0f;
        rotateCoordinatesByAngle(obj->angle, &gDustPuffOffset);
        dust->vx = gDustPuffOffset.x;
        dust->vz = gDustPuffOffset.y;
        dust->dustTexture = gMapDustTextures + (obj->index << 10);
        SpawnDust(dust);
        if (obj->index >= 7) {
            obj->index = getRandomNumber(60) - 120;
        }
    }
}
void UpdateFallingParticle(Dust* p) {

    p->x += p->vx;
    p->y += p->vy;
    p->z += p->vz;
    p->vy -= 0.9;

    gDPSetEnvColor(gDisplayListHead++, 255, 255, 255, (gLavaFrames & 1) ? 220 : 120);
}
void TickDustEmitter(ModelTransform* obj) {
    Dust* dust = &gDustEmitterTemplate;

    if (--obj->index == 0) {
        dust->x = obj->x;
        dust->y = obj->y;
        dust->z = obj->z;
        dust->scaleY = obj->model_scale;
        dust->scaleX = dust->scaleY;
        SpawnDust(dust);
        obj->index = getRandomNumber(0x96) + 0x96;
    }
}
void UpdateArcParticle(Dust* p)
{
    p->y += p->vy / 2;
    p->vy -= 0.2;
    gDPSetEnvColor(gDisplayListHead++, 0xFF, 0xFF, 0xFF, p->frames * 5);
}
void ResetSpinningProps(void) {
    SpinningProp* recB;
    SpinningProp* recA;
    s32 n;

    gSpinningPropsLast = 0;
    n = 8;
    recA = gSpinningProps1;
    recB = gSpinningProps0;

    for (; n != 0; recA++, recB++, n--) {
        recB->active = 0;
        recA->active = 0;
    }
}
void AddSpinningProp(f32 x, f32 y, f32 z, f32 angle, ModelTransform* prop) {
    s32 n;
    SpinningProp* rec;
    SpinningProp* prev;

    if (gCurrentFrame != 0) {
        rec = gSpinningProps1;
    } else {
        rec = gSpinningProps0;
    }

    if (gCurrentFrame != 0) {
        prev = gSpinningProps0;
    } else {
        prev = gSpinningProps1;
    }
    if (gSpinningPropsAdded < 8) {
        n = gSpinningPropsLast;
        rec += gSpinningPropsAdded;

        while (n != 0 && prop != prev->prop) {
            n--;
            prev++;
        }
        if (n != 0) {
            rec->active = prev->active;
            rec->spin = prev->spin;
        } else {
            rec->active = 1;
            rec->spin = (f32)getRandomNumber(8) * 3.141592653589793 / 4;
        }
        rec->x = x;
        rec->y = y;
        rec->z = z;
        rec->angle = angle;
        rec->prop = prop;
        gSpinningPropsAdded++;
    }
}
typedef struct {
    s32 time;                       /* from this time of day (gTimeOfDay) */
    u16 steps;                      /* fade length in frames */
    u16 palette;                    /* index into gMapDayPalettes; 0xFF ends the table */
} MapPaletteKey;                    /* gMapPaletteKeys */

/* ---- map.c's .data (0x8004DD70-0x8004DED0, ROM 0x4E970). In address order: IDO writes
   .data in definition order. ---- */
/* 0x8004DD70-0x8004DDAF are defined above DrawMapTranslucent, 0x8004DDB0-0x8004DDD3 are its statics */
f32 gWaterSwayDivX[4] = { 0.0f, 5000.0f, 1000.0f, 3000.0f };
f32 gWaterSwayDivY[4] = { 0.0f, 30000.0f, 30000.0f, 48000.0f };
f32 gWaterSwayDivZ[4] = { 0.0f, 1000.0f, 5000.0f, 3000.0f };
Dust gMapDustTemplate = {                  /* the map dust template (UpdateDustEmitter fills and spawns it) */
    0x23, 0, 0, UpdateFallingParticle, DUST_TEX_CI8, 0x20, 0x20, 0, 0, { 0 }, gMapDustTextures, gMapDustGfx,   /* frames, flags, pad, update, texFmt, texWidth, texHeight, texCms, texCmt, unkD, dustTexture, dustDL */
    0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 0.0f, 15.0f, 0.0f, 0, { 0 },   /* x, y, z, roll, scaleX, scaleY, vx, vy, vz, colour, unk3D */
};
Dust gDustEmitterTemplate = {                  /* the second dust template (TickDustEmitter) */
    0xF, 0, 0, UpdateArcParticle, DUST_TEX_RGBA16, 8, 0x10, 0, 0, { 0 }, gDustTexture2, gDustGfx2,   /* frames, flags, pad, update, texFmt, texWidth, texHeight, texCms, texCmt, unkD, dustTexture, dustDL */
    0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, { 0 },   /* x, y, z, roll, scaleX, scaleY, vx, vy, vz, colour, unk3D */
};
u16 gFlameTexWidths[2] = { 0x10, 0x10 };     /* the flame kinds' texture widths (DrawFlames) */
u8 gFlameAlphas[4] = { 0x82, 0xDC, 0x78, 0xF0 };
/* 0x8004DE8C-0x8004DEC7 are FadeMapPalette's statics */
/* 0x8004DEC8 is RotatePalette's function-local static (its delay counter), the last item of this .data */
void DrawSpinningProps(mkst* dyn) {
    SpinningProp* rec;
    ModelTransform* prop;
    s32 n;

    gSpinningPropsLast = gSpinningPropsAdded;
    if (gCurrentFrame != 0) {
        rec = gSpinningProps1;
    } else {
        rec = gSpinningProps0;
    }
    n = gSpinningPropsLast;
    while (n--) {
        if (rec->active != 0) {
            prop = rec->prop;
            rec->spin -= 0.015707963267948967;
            BuildActorMtx(&dyn->drawMtx[gMatrixHead], 0.0f, rec->angle * 0.017453292519943295, rec->spin, prop->model_scale,
                          prop->x, prop->y, prop->z);
            gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
            gMatrixHead++;
            gSPDisplayList(gDisplayListHead++, gMapGeometry[prop->index].dl);
            gPropsDrawn++;
        }
        rec++;
    }
}
/* Draws the map's flames of one kind, each turned to the camera and a little further in its flicker. */
void DrawFlames(mkst* dyn, s32 count, s32 kind, ModelTransform** list) {
    ModelTransform* t;
    s32 idx;
    s32 started;
    u32** frames;
    Gfx* model;

    idx = kind - MODEL_KIND_FLAME_0;
    started = 0;
    model = gFlameModelLists[kind - MODEL_KIND_FLAME_0].model;
    frames = gFlameFrameTables[kind - MODEL_KIND_FLAME_0];
    for (; count != 0; count--) {
        t = *list++;
        if ((t->flags & MODEL_KIND) == kind) {
            if (started == 0) {
                gSPDisplayList(gDisplayListHead++, gFlameModelLists[idx].setup);
                started++;
            }
            gDPLoadTextureBlock(gDisplayListHead++, frames[(t->index >> 1) & 7], G_IM_FMT_CI, G_IM_SIZ_8b,
                                gFlameTexWidths[kind - MODEL_KIND_FLAME_0], 32, 0, G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMIRROR | G_TX_WRAP,
                                G_TX_NOMASK, G_TX_NOMASK, G_TX_NOLOD, G_TX_NOLOD);
            BuildActorMtx(&dyn->drawMtx[gMatrixHead], 0.0f, gCamera.yaw, 0.0f, t->model_scale, t->x, t->y, t->z);
            gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
            gMatrixHead++;
            gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, gFlameAlphas[t->index & 3]);
            gSPDisplayList(gDisplayListHead++, model);
            t->index++;
            gPropsDrawn++;
        }
    }
}
/* The colours of the day: fades the palette of the maps' textures from one of three to the next as the time goes by. */
void FadeMapPalette(void) {
    static s32 gMapPaletteWanted = 0;   /* the palette the time of day asks for */
    static s32 gMapPaletteFadeLeft = 1;        /* fade steps left */
    /* gMapPaletteFadeTotal to gMapPaletteFadeOut keep their order and spacing: in the .bss they sit among world/map.h's
       gLateDrawList .. gSpinningProps0 and tie with their block numbers (docs/DECLARATIONS.md) */
    static s32 gMapPaletteFadeTotal;           /* the fade's length in steps */
    static s32 gMapPaletteCurrent = 1;  /* the palette asked for last; a fade runs from it when the wanted one changes */
    static MapPaletteKey gMapPaletteKeys[6] = {
        { 0, 0x1C, 2 }, { 0x15F9, 0x80, 0 }, { 0x4F1A, 0x1C, 1 }, { 0x6513, 0x1C, 2 }, { 0x6977, 0x1C, 2 }, { 0x6979, 0xFF, 0xFF },
    };
    static u16* gMapPaletteFadeFrom;           /* the palette faded from */
    static u16* gMapPaletteFadeTo;             /* the palette faded to */
    static u16* gMapPaletteFadeOut;            /* where the faded palette goes */
    MapPaletteKey* key;
    u16* out;
    u16* from;
    u16* to;
    s32 i;
    s32 done;
    s32 c1;
    s32 n;
    u16 r1;
    u16 g1;
    u16 b1;
    u16 r2;
    u16 g2;
    u16 b2;

    for (key = gMapPaletteKeys; key->palette != 0xFF; key++) {
        if (gTimeOfDay >= key[0].time && gTimeOfDay < key[1].time) {
            gMapPaletteWanted = key->palette;
            break;
        }
    }
    if (gMapPaletteWanted != gMapPaletteCurrent) {
        gMapPaletteFadeFrom = &gMapDayPalettes[gMapPaletteCurrent * 256];
        gMapPaletteFadeLeft = gMapPaletteFadeTotal = key->steps;
        gMapPaletteFadeTo = &gMapDayPalettes[gMapPaletteWanted * 256];
        gMapPaletteFadeOut = gMapPalette;
    }
    /* BUG: the statics start as a fade with 1 step left, a total of 0 and no palettes, so a first call that wants
       palette 1 (a time from 0x4F1A to 0x6512) starts no fade and runs this step anyway: it reads the palette to
       fade from through a NULL pointer (a TLB miss, which stops the thread) before it would divide by the zero
       total. Latent: every identified path to the first call wants palette 0 (ResetTimeOfDay's 7875 before every
       title; the time of day is not saved; the ending's and the staff credits' times want palette 0 too), and no
       shipped path is known to reach the palette-1 case */
    if (gMapPaletteFadeLeft != 0) {
        out = gMapPaletteFadeOut;
        from = gMapPaletteFadeFrom;
        to = gMapPaletteFadeTo;
        done = gMapPaletteFadeTotal - gMapPaletteFadeLeft;
        i = n = 0xFF;
        while (n != 0) {
            c1 = *from;
            r1 = (*from & 0xF800) >> 11;
            g1 = (c1 & 0x7C0) >> 6;
            b1 = (c1 & 0x3E) >> 1;
            r2 = (*to & 0xF800) >> 11;
            g2 = (*to & 0x7C0) >> 6;
            b2 = (*to & 0x3E) >> 1;
            from++;
            to++;
            *out++ = (((r1 * gMapPaletteFadeLeft + r2 * done) / gMapPaletteFadeTotal) << 11) | (((g1 * gMapPaletteFadeLeft + g2 * done) / gMapPaletteFadeTotal) << 6) |
                     (((b1 * gMapPaletteFadeLeft + b2 * done) / gMapPaletteFadeTotal) << 1);
            n = i--;
        }
        gMapPaletteFadeLeft--;
    }
    gMapPaletteCurrent = gMapPaletteWanted;
}

void RotatePalette(void) {
    static s32 sTimer = 0;
    s32 i;
    u16 last;
    u16* p;

    if (sTimer >= 0) {
        sTimer = 0;
        last = gRotatingPalette[201];
        i = 201;
        p = &gRotatingPalette[200];
        while (i != 0) {
            p[1] = p[0];
            p--;
            i--;
        }
        gRotatingPalette[0] = last;
    } else {
        sTimer++;
    }
}
