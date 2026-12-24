/* The spirits that lie about the maps, and their sparkle. (docs/MAPS.md, docs/EFFECTS.md) */
#include "common.h"
BSS_ORDER_PAD(0)
#include "world/spirits.h"
#include "world/collision.h"
#include "graphics/dust.h"
#include "system/math.h"
#include "system/main.h"
#include "world/map.h"
#include "world/map_ids.h"
#include "world/map_data.h"
/* A file of its own in the original: each IDO object pads its .rodata to 16, and the zero words before this file's first
   literal mark the boundary. */
/* ---- spirits.c's .bss (0x800859B0-0x80085AB0), in address order, the order world/spirits.h declares
   them in: IDO 5.3 lays the unit's .bss out by those declarations (include/bss_order.h). ---- */
s32 gSpiritCount;                         /* spirits on this submap */
Spirit gSubmapSpirits[8];                   /* this submap's spirits (SetupMapSpirits) */
CollisionPollingResult gSpiritFloorPoll;      /* the floor poll for a spirit's height */
u8 gSpiritsFound[0x10];                    /* spirits found: one bit per spirit flag (IsSpiritFound / SetSpiritFound) */
/* ---- spirits.c's .data (0x8004DFC0-0x8004E6A0), in address order: the spirit table,
   then (below, before UpdateSpiritSparkles) the sparkle's quad, display list and frames, the sparkle template and its
   colours. SetupMapSpirits finds the row of gCurrentMap and gCurrentSubmap; its spots lie in the map as loaded, and
   every row names its map's record of them. ---- */
SubmapSpirits gSubmapSpiritTable[] = {
    { MAP_MELRODE, 0, 1, gMap00Room00Spirits },
    { MAP_MELRODE, 1, 1, gMap00Room01Spirits },
    { MAP_DONDORAN, 0, 1, gMap01Room00Spirits },
    { MAP_HOLY_PLAINS, 0, 2, gMap02Room00Spirits },
    { MAP_DONDORAN_FLATS, 0, 3, gMap03Room00Spirits },
    { MAP_LARAPOOL, 2, 3, gMap04Room02Spirits },
    { MAP_WEST_CARMAGH, 0, 3, gMap05Room00Spirits },
    { MAP_NORMOON, 0, 3, gMap06Room00Spirits },
    { MAP_EAST_LIMELIN, 0, 4, gMap07Room00Spirits },
    { MAP_LIMELIN, 0, 4, gMap08Room00Spirits },
    { MAP_LIMELIN, 1, 1, gMap08Room01Spirits },
    { MAP_DINDOM_DRIES, 0, 6, gMap09Room00Spirits },
    { MAP_SHAMWOOD, 0, 2, gMap10Room00Spirits },
    { MAP_SHAMWOOD, 1, 2, gMap10Room01Spirits },
    { MAP_BRANNOCH_AND_MOOR, 1, 1, gMap11Room01Spirits },
    { MAP_BRANNOCH_AND_MOOR, 2, 4, gMap11Room02Spirits },
    { MAP_ISLE_OF_SKYE, 0, 4, gMap12Room00Spirits },
    { MAP_BLUE_CAVE, 0, 6, gMap26Room00Spirits },
    { MAP_BLUE_CAVE, 2, 1, gMap26Room02Spirits },
    { MAP_CULL_HAZARD, 0, 2, gMap27Room00Spirits },
    { MAP_BARAGOON_TUNNEL, 0, 5, gMap28Room00Spirits },
    { MAP_BOIL_HOLE, 0, 2, gMap29Room00Spirits },
    { MAP_BRANNOCH_CASTLE, 8, 1, gMap30Room08Spirits },
    { MAP_BRANNOCH_CASTLE, 15, 1, gMap30Room15Spirits },
    { MAP_CONNOR_FOREST, 0, 4, gMap31Room00Spirits },
    { MAP_CONNOR_FOREST, 2, 1, gMap31Room02Spirits },
    { MAP_GLENCOE_FOREST, 0, 6, gMap32Room00Spirits },
    { MAP_WINDWARD_FOREST, 0, 3, gMap33Room00Spirits },
    { MAP_WINDWARD_FOREST, 1, 1, gMap33Room01Spirits },
    { MAP_DONDORAN_CASTLE, 15, 1, gMap14Room15Spirits },
    { MAP_DONDORAN_CASTLE, 12, 1, gMap14Room12Spirits },
    { MAP_DONDORAN_HOUSES, 21, 1, gMap16Room21Spirits },
    { MAP_LIMELIN_CASTLE, 0, 2, gMap21Room00Spirits },
    { MAP_LIMELIN_CASTLE, 6, 1, gMap21Room06Spirits },
    { MAP_LIMELIN_HOUSES, 1, 1, gMap22Room01Spirits },
    { MAP_LIMELIN_HOUSES, 23, 2, gMap22Room23Spirits },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 19, 1, gMap23Room19Spirits },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 23, 1, gMap23Room23Spirits },
    { MAP_SHAMWOOD_ROOMS, 0, 4, gMap24Room00Spirits },
    { MAP_SHAMWOOD_ROOMS, 2, 2, gMap24Room02Spirits },
    { MAP_SKYE_AND_SHIP_ROOMS, 1, 1, gMap25Room01Spirits },
    { MAP_SKYE_AND_SHIP_ROOMS, 4, 1, gMap25Room04Spirits },
    { MAP_SKYE_AND_SHIP_ROOMS, 9, 1, gMap25Room09Spirits },
};
void ResetSpiritsFound(void) {

    s32 i;

    for(i=0; i<16; i++){
        gSpiritsFound[i] = 0;
    }
}
/* The spirits of the room just loaded, each on the floor; those already found are marked. */
void SetupMapSpirits(void) {
    u32 i;
    SubmapSpirits* map;
    SpiritSpot* spot;
    Spirit* spirit;

    for (i = 0; i < ARRAY_COUNT(gSubmapSpiritTable); i++) {
        if (gCurrentMap == gSubmapSpiritTable[i].map && gCurrentSubmap == gSubmapSpiritTable[i].submap) {
            break;
        }
    }
    if (i < ARRAY_COUNT(gSubmapSpiritTable)) {
        map = &gSubmapSpiritTable[i];
        spot = map->spots;
        spirit = gSubmapSpirits;
        gSpiritCount = map->count;
        i = gSpiritCount;            /* RULE-EXCEPTION R30: i turns from the search index into the countdown; a separate counter loses the match */
        while (i != 0) {
            spirit->animTimer = -1;
            spirit->pickedUp = IsSpiritFound(spot->flag);
            spirit->x = spot->x;
            spirit->z = -spot->z;
            PollWorldCollision(spirit->x, 0.0f, spirit->z, POLL_MASK_OBJECTS, &gSpiritFloorPoll);
            spirit->y = gSpiritFloorPoll.y;
            spirit->randomOffset = 0.0f;
            i--;
            spirit->flag = spot->flag;
            spot++;
            spirit++;
        }
    } else {
        gSpiritCount = 0;
    }
}

/* The first spirit that Brian can take: not taken yet, less than 20 units away (400 is its square), and in front of
 * him within 5 units to either side of his facing. Height is not tested. NULL when there is none. */
Spirit* CheckSpiritPickup(ActorTransform* brian) {
    
    Spirit* spirit;
    f32 dx;
    f32 dz;
    f32 dist;
    Spirit* found;
    s32 n;
    Coordinates2D coordinates;
    

    n = gSpiritCount;
    found = NULL;
    spirit = gSubmapSpirits;
    while (n != 0) {
        if ((spirit->pickedUp == 0)){
            dx = spirit->x - brian->pos.x;
            dz = spirit->z - brian->pos.z;
            dist = (dx * dx) + (dz * dz);
            if (dist < 400.0f) {
                coordinates.x = dx;
                coordinates.y = dz;
                rotateCoordinatesByAngle(brian->yrot, &coordinates);
                if((coordinates.y  >= 0.0f) 
                    && ((coordinates.x > -5.0)) && (coordinates.x < 5.0)
                ) {
                    found = spirit;
                    break;
                } 
            }
        }
        n--;
        spirit++;

    }
    return found;
}
/* ---- the sparkle (UpdateSpiritSparkles' template draws it): a unit quad, the list that draws it, and four 16x16 I8
   frames (the template's texture format 2 at 16 by 16; LoadDustTexture loads one as I 8-bit). A spirit's sparkle shows
   frame animTimer >> 1 for animTimer 1, 3, 5 and 7, so all four frames are read: sparkle_art.records.inc.c,
   their picture the four frames one under another. ---- */
Vtx gSparkleVertices[4] = {
    { { { 1, 1, 1 }, 0, { 0x3C0, 0x0 }, { 0, 0, 0, 0 } } },
    { { { -1, 1, 1 }, 0, { 0x0, 0x0 }, { 0, 0, 0, 0 } } },
    { { { 1, -1, 1 }, 0, { 0x3C0, 0x3C0 }, { 0, 0, 0, 0 } } },
    { { { -1, -1, 1 }, 0, { 0x0, 0x3C0 }, { 0, 0, 0, 0 } } },
};
Gfx gSparkleDisplayList[] = {
    gsDPPipeSync(),
    gsDPSetCycleType(G_CYC_2CYCLE),
    gsDPSetRenderMode(G_RM_PASS, G_RM_ZB_XLU_SURF2),
    gsSPClearGeometryMode(G_ZBUFFER | G_SHADE | G_CULL_BOTH | G_FOG | G_LIGHTING | G_TEXTURE_GEN | G_TEXTURE_GEN_LINEAR | G_SHADING_SMOOTH),
    gsSPSetGeometryMode(G_ZBUFFER | G_SHADE),
    gsDPSetCombineLERP(1, TEXEL0, ENVIRONMENT, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0, 0, 0, 0, COMBINED, 0, 0, 0, COMBINED),
    gsSPTexture(0x8000, 0x8000, 0, G_TX_RENDERTILE, G_ON),
    gsSPVertex(gSparkleVertices, 4, 0),
    gsSP2Triangles(0, 1, 2, 0, 1, 3, 2, 0),
    gsSPEndDisplayList(),
};
#include "assets/world/effects/sparkle_art.records.inc.c"
/* then UpdateSpiritSparkles's template (a function-local static) and the env colours after it */
void UpdateSpiritSparkles(void) {
    static Dust sFx = {                 /* the sparkle template (DrawSpiritSparkle draws it) */
        0x1E, 0, 0, DrawSpiritSparkle, DUST_TEX_I8, 0x10, 0x10, 0, 0, { 0 }, gSparkleFrames[0], gSparkleDisplayList,   /* frames, flags, pad, update, texFmt, texWidth, texHeight, texCms, texCmt, unkD, dustTexture, dustDL */
        0.0f, 0.0f, 0.0f, 0.0f, 0.5f, 0.5f, 0.0f, 0.3f, 0.0f, 0, { 0 },   /* x, y, z, roll, scaleX, scaleY, vx, vy, vz, colour, unk3D */
    };
    Dust* fx = &sFx;
    s32 i;
    Spirit* spirit;
    Coordinates2D offset;

    i = gSpiritCount;
    spirit = gSubmapSpirits;
    while (i != 0) {
        if (spirit->pickedUp == 0) {
            spirit->animTimer++;
            if (spirit->animTimer >= 0 && (spirit->animTimer & 1)) {
                offset.x = 0.0f;
                offset.y = 1.0f;
                rotateCoordinatesByAngle(spirit->randomOffset, &offset);
                fx->x = spirit->x + offset.x;
                fx->y = spirit->y;
                fx->z = spirit->z + offset.y;
                fx->dustTexture = gSparkleFrames[spirit->animTimer >> 1];
                SpawnDust(fx);
                if (spirit->animTimer >= 6) {
                    spirit->animTimer = getRandomNumber(30) - 60;
                    spirit->randomOffset += 0.39269908169872414;
                }
            }
        }
        i--;
        spirit++;
    }
}
u8 gSparkleEnvColors[2][4] = { { 0x8C, 0x00, 0xFF, 0xDC }, { 0x8C, 0x00, 0xFF, 0x78 } };   /* two RGBA env colours */

void DrawSpiritSparkle(SpiritSparkle* sparkle) {
    f32 wobble;
    u8* colour;

    wobble = sinf((f32)sparkle->phase * 0.09817477042468103) * 0.1;
    sparkle->phase += 4;
    colour = gSparkleEnvColors[sparkle->frames & 1];
    sparkle->x += sparkle->velX + wobble;
    sparkle->y += sparkle->velY;
    sparkle->z += sparkle->velZ + wobble;
    gDPSetEnvColor(gDisplayListHead++, colour[0], colour[1], colour[2], colour[3]);
}
u8 IsSpiritFound(u16 flag) {
    return gSpiritsFound[flag >> 3] & gBitMasks[flag & 7];
}
void SetSpiritFound(u16 flag) {
    gSpiritsFound[flag >> 3] |= gBitMasks[flag & 7];
}
