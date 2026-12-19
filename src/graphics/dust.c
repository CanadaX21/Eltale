/* The particles: the pool that every puff of dust, smoke and sparkle comes from, and how they are drawn.
 * (docs/EFFECTS.md) */
#include "common.h"
BSS_ORDER_PAD(0)
#include "graphics/dust.h"
#include "system/math.h"
#include "graphics/camera.h"
#include "system/main.h"


/* ---- dust.c's .bss (0x80087E30-0x8008BE40): the dust particles. Defined in their storage order, the order its header declares them in: IDO 5.3 lays the unit's
   .bss out by those declarations (include/bss_order.h), and it 8-aligns every variable of 8 bytes or more. ---- */
s32 gDustCount;
Dust gDust[0x100];                       /* ResetDust and SpawnDust walk 0x100 */

/* ---- dust.c's .data (0x8004F060-0x8004F0A7, ROM 0x4FC60). ---- */
Gfx gDustDefaultGfx[] = {   /* DrawDust sets it for a particle with no update function of its own */
    gsDPPipeSync(),
    gsDPSetCycleType(G_CYC_2CYCLE),
    gsDPSetRenderMode(G_RM_PASS, G_RM_ZB_XLU_SURF2),
    gsSPClearGeometryMode(G_ZBUFFER | G_SHADE | G_CULL_BOTH | G_FOG | G_LIGHTING | G_TEXTURE_GEN | G_TEXTURE_GEN_LINEAR | G_SHADING_SMOOTH),
    gsSPSetGeometryMode(G_ZBUFFER | G_SHADE | G_SHADING_SMOOTH),
    gsDPSetCombineMode(G_CC_DECALRGBA, G_CC_PASS2),
    gsSPTexture(0x8000, 0x8000, 0, G_TX_RENDERTILE, G_ON),
    gsSPEndDisplayList(),
};
u8 gTexMaskSides[7] = { 2, 4, 8, 16, 32, 64, 128 };   /* LoadDustTexture: a side up to gTexMaskSides[i] texels wraps at mask i + 1 */


void ResetDust(void) {
    Dust* dust;
    s32 n;

    dust = gDust;
    n = 0x100;
    while (n > 0) {
        dust->frames = 0;
        n--;
        dust++;
    } 
    gDustCount = 0;
}

Dust* SpawnDust(Dust* tmpl) {
    Dust* ret = gDust;
    u32 i = 0x100;

    while (i > 0 && ret->frames != 0){
        i--;
        ret++;
    }
    if (i != 0) {
        *ret = *tmpl;
        gDustCount++;
    } else {
        ret = NULL;
    }
    return ret;
}

/* Every particle, once a frame: counts its life down, runs its own step, and draws it, turned to the camera or along
 * its flight (DUST_ALONG_VELOCITY). */
void DrawDust(mkst* dyn) {
    s32 n;
    u8* tex;
    Dust* d;
    MtxF mtx;
    MtxF rot;

    tex = NULL;
    d = gDust;
    for (n = gDustCount; n != 0; d++) {
        if (d->frames == 0) {
            continue;
        }
        d->frames--;
        if (tex != d->dustTexture) {
            tex = d->dustTexture;
            LoadDustTexture(d->texFmt, tex, d->texWidth, d->texHeight, d->texCms, d->texCmt);
        }
        if (d->update != NULL) {
            ((void (*)(Dust*))d->update)(d);
        } else {
            gSPDisplayList(gDisplayListHead++, gDustDefaultGfx);
        }
        if (d->flags & DUST_ALONG_VELOCITY) {
            MatrixFromDirection(&mtx, d->vx, d->vy, d->vz);
            mtx.mf[3][0] = d->x;
            mtx.mf[3][1] = d->y;
            mtx.mf[3][2] = d->z;
            ScaleMatrix(&mtx, d->scaleX, d->scaleX, d->scaleX);
        } else {
            BuildLookAtMatrix(&mtx, d->x, d->y, d->z, gCamera.cam_x, gCamera.cam_y, gCamera.cam_z);
            if (d->roll != 0.0f) {
                BuildRotationMatrix(&rot, 0.0f, 0.0f, d->roll);
                guMtxCatF(rot.mf, mtx.mf, mtx.mf);
            }
            ScaleMatrix(&mtx, d->scaleX, d->scaleY, 1.0f);
        }
        if (gMatrixHead < EFFECT_MATRIX_LIMIT) {
            guMtxF2L(mtx.mf, &dyn->drawMtx[gMatrixHead]);
            gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
            gMatrixHead++;
            gSPDisplayList(gDisplayListHead++, d->dustDL);
        }
        n--;
        if (d->frames == 0) {
            gDustCount--;
        }
    }
}
void LoadDustTexture(u8 fmt, u8* texture, s32 width, s32 height, u8 cms, u8 cmt) {
    u8 masks;
    u8 maskt;

    for (masks = 0; masks < sizeof(gTexMaskSides); masks++) {
        if (gTexMaskSides[masks] >= width) {
            break;
        }
    }
    masks++;
    for (maskt = 0; maskt < sizeof(gTexMaskSides); maskt++) {
        if (gTexMaskSides[maskt] >= height) {
            break;
        }
    }
    maskt++;
    switch (fmt) {
        case DUST_TEX_RGBA16:
            gDPLoadTextureBlock(gDisplayListHead++, texture, G_IM_FMT_RGBA, G_IM_SIZ_16b, width, height, 0, cms, cmt,
                                masks, maskt, G_TX_NOLOD, G_TX_NOLOD);
            gDPSetTextureLUT(gDisplayListHead++, G_TT_NONE);
            break;
        case DUST_TEX_RGBA32:
            gDPLoadTextureBlock(gDisplayListHead++, texture, G_IM_FMT_RGBA, G_IM_SIZ_32b, width, height, 0, cms, cmt,
                                masks, maskt, G_TX_NOLOD, G_TX_NOLOD);
            gDPSetTextureLUT(gDisplayListHead++, G_TT_NONE);
            break;
        case DUST_TEX_I8:
            gDPLoadTextureBlock(gDisplayListHead++, texture, G_IM_FMT_I, G_IM_SIZ_8b, width, height, 0, cms, cmt,
                                masks, maskt, G_TX_NOLOD, G_TX_NOLOD);
            gDPSetTextureLUT(gDisplayListHead++, G_TT_NONE);
            break;
        case DUST_TEX_IA8:
            gDPLoadTextureBlock(gDisplayListHead++, texture, G_IM_FMT_IA, G_IM_SIZ_8b, width, height, 0, cms, cmt,
                                masks, maskt, G_TX_NOLOD, G_TX_NOLOD);
            gDPSetTextureLUT(gDisplayListHead++, G_TT_NONE);
            break;
        case DUST_TEX_I4:
            gDPLoadTextureBlock_4b(gDisplayListHead++, texture, G_IM_FMT_I, width, height, 0, cms, cmt, masks, maskt,
                                   G_TX_NOLOD, G_TX_NOLOD);
            gDPSetTextureLUT(gDisplayListHead++, G_TT_NONE);
            break;
        case DUST_TEX_IA4:
            gDPLoadTextureBlock_4b(gDisplayListHead++, texture, G_IM_FMT_IA, width, height, 0, cms, cmt, masks, maskt,
                                   G_TX_NOLOD, G_TX_NOLOD);
            gDPSetTextureLUT(gDisplayListHead++, G_TT_NONE);
            break;
        case DUST_TEX_CI4:
            gDPLoadTextureBlock_4b(gDisplayListHead++, texture, G_IM_FMT_CI, width, height, 0, cms, cmt, masks, maskt,
                                   G_TX_NOLOD, G_TX_NOLOD);
            gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
            break;
        case DUST_TEX_CI8:
            gDPLoadTextureBlock(gDisplayListHead++, texture, G_IM_FMT_CI, G_IM_SIZ_8b, width, height, 0, cms, cmt,
                                masks, maskt, G_TX_NOLOD, G_TX_NOLOD);
            gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
            break;
    }
}
