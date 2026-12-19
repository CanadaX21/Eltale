#ifndef GRAPHICS_DUST_H
#define GRAPHICS_DUST_H

/* The particles: the pool that every puff of dust, smoke and sparkle comes from, and how they are drawn.
 * (docs/EFFECTS.md)
 * What src/graphics/dust.c gives the others, declared once for every file that uses it. */

#include "common.h"

void ResetDust(void);
Dust* SpawnDust(Dust* tmpl);   /* spawn a dust puff from a template (dust.c); returns the new puff */
void DrawDust(mkst* dyn);
void LoadDustTexture(u8 fmt, u8* texture, s32 width, s32 height, u8 cms, u8 cmt);

/* The state src/graphics/dust.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s32 gDustCount;
extern Dust gDust[0x100];   /* ResetDust and SpawnDust walk 0x100 */

/* The data src/graphics/dust.c defines (.data). */
extern Gfx gDustDefaultGfx[];   /* DrawDust's list for a particle with no update function of its own */
extern u8 gTexMaskSides[7];   /* texture side lengths 2, 4 .. 128: a side of up to gTexMaskSides[i] texels gets mask i + 1 */

#endif
