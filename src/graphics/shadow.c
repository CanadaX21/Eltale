/* The shadows under everything that stands. (docs/EFFECTS.md) */
#include "common.h"
BSS_ORDER_PAD(0)
#include "graphics/shadow.h"
#include "system/math.h"
#include "system/main.h"
/* ---- shadow.c's .bss (0x80084B80-0x80085290): the shadows. Defined in their storage order, the order its header declares them in: IDO 5.3 lays the unit's
   .bss out by those declarations (include/bss_order.h). ---- */
ShadowRec gShadows[0x40];                /* AddShadow adds one while gShadowCount < 0x40 */
s32 gShadowCount;

void ResetShadows(void) {
    gShadowCount = 0;
}
void AddShadow(f32 x, f32 y, f32 z, f32 normalX, f32 normalY, f32 normalZ, f32 size) {
    ShadowRec* shadow;

    if (gShadowCount < 0x40U) {        
        shadow = &gShadows[gShadowCount++];
        shadow->x = x;
        shadow->y = y;
        shadow->z = z;
        shadow->normalX = normalX;
        shadow->normalY = normalY;
        shadow->normalZ = normalZ;
        shadow->size = size;
    }
}
void DrawShadows(mkst* dyn) {
    s32 count;
    ShadowRec* shadow;
    MtxF mtx;

    count = gShadowCount;
    shadow = gShadows;
    if (count != 0) {
        gSPDisplayList(gDisplayListHead++, gShadowSetupDL);
        gSPFogPosition(gDisplayListHead++, gFogFar, gFogNear);   /* turned round: the fog factor, the quad's alpha, falls to 0 where the fog is full */
    }
    while (count != 0) {
        MatrixFromDirection(&mtx, shadow->normalX, shadow->normalY, shadow->normalZ);
        mtx.mf[3][0] = shadow->x;
        mtx.mf[3][1] = shadow->y;
        mtx.mf[3][2] = shadow->z;
        ScaleMatrix(&mtx, shadow->size, shadow->size, shadow->size);
        guMtxF2L(mtx.mf, &dyn->drawMtx[gMatrixHead]);
        gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
        gMatrixHead++;
        gSPVertex(gDisplayListHead++, gShadowQuadVtx, 4, 0);
        gSP2Triangles(gDisplayListHead++, 0, 1, 2, 0, 1, 3, 2, 0);
        shadow++;
        count--;
    }
}
