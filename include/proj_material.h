#ifndef PROJ_MATERIAL_H
#define PROJ_MATERIAL_H

/* ProjModelDef: effects.c's type, in a header of its own so the spell bank's generated records are written through it
 * (tools/splat_ext/anim.py lays records out from the project's headers). graphics/effects.h includes it. */
typedef struct {
    u16 flags;              /* PROJ_TEX_ (below) */
    u16 frameMask;          /* 0x02: with PROJ_TEX_FRAMES_REPEAT */
    u16 frameShift;         /* 0x04: the slot's age >> this picks the frame (SetProjectileTexture) */
    u16 palette;            /* 0x06: index into gProjPalettes */
    u8* texture;            /* 0x08: NULL = untextured */
    s16 s;                  /* 0x0C: texture scroll position, 10.2 */
    s16 t;
    s16 ds;                 /* 0x10: scroll per frame */
    s16 dt;
} ProjModelDef;         /* a projectile's material: gProjModelDefs[], 0x14 each (Quest D_800DA828); SetProjectileTexture */
/* ProjModelDef.flags */
#define PROJ_TEX_16             0x01  /* 16 x 16 texels, not 32 x 32 */
#define PROJ_TEX_GREY           0x02  /* I8, without a colour of its own; else CI8 with the palette `palette` names */
#define PROJ_TEX_FRAMES         0x04  /* several pictures after one another, by the effect's age; no shipped material has it */
#define PROJ_TEX_FRAMES_REPEAT  0x08  /* the same, over and over (frameMask) */
#define PROJ_TEX_MIRROR         0x10
#define PROJ_TEX_REFLECTS       0x20  /* placed by the surface's normals, as a reflection is (G_TEXTURE_GEN) */
#define PROJ_TEX_GREY_OPACITY   0x40  /* a grey picture's value is its opacity too */

#endif
