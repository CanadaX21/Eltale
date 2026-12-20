#ifndef GRAPHICS_SHADOW_H
#define GRAPHICS_SHADOW_H

/* The shadows under everything that stands. (docs/EFFECTS.md)
 * What src/graphics/shadow.c gives the others, declared once for every file that uses it. */

#include "common.h"

void ResetShadows(void);
void AddShadow(f32 x, f32 y, f32 z, f32 normalX, f32 normalY, f32 normalZ, f32 size);   /* the shadow */
void DrawShadows(mkst* dyn);

/* The state src/graphics/shadow.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern ShadowRec gShadows[0x40];   /* AddShadow adds one while gShadowCount < 0x40 */
extern s32 gShadowCount;

/* Extracted display lists that this module draws (assets/graphics/setup/). The code names them by their RSP segment, not
 * by a RAM address: the RSP adds the base that BuildFrame gives each segment. */
extern Vtx gShadowQuadVtx[];   /* segment 1: the quad every shadow is drawn with (src/graphics/shadow.c) */
extern Gfx gShadowSetupDL[];   /* segment 1: the shadows' render setup, which loads their texture */

#endif
