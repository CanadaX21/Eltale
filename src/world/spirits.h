#ifndef WORLD_SPIRITS_H
#define WORLD_SPIRITS_H

/* The spirits that lie about the maps, and their sparkle. (docs/MAPS.md, docs/EFFECTS.md)
 * What src/world/spirits.c gives the others, declared once for every file that uses it. */

#include "common.h"

void ResetSpiritsFound(void);
void SetupMapSpirits(void);
Spirit* CheckSpiritPickup(ActorTransform* brian);
void UpdateSpiritSparkles(void);
void DrawSpiritSparkle(SpiritSparkle* sparkle);
u8 IsSpiritFound(u16 flag);
void SetSpiritFound(u16 flag);

/* The state src/world/spirits.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s32 gSpiritCount;   /* spirits on this submap */
extern Spirit gSubmapSpirits[8];   /* this submap's spirits (SetupMapSpirits) */
extern CollisionPollingResult gSpiritFloorPoll;   /* the floor poll for a spirit's height */
extern u8 gSpiritsFound[0x10];   /* spirits found: one bit per spirit flag (IsSpiritFound / SetSpiritFound) */

/* The data src/world/spirits.c defines. */
extern SubmapSpirits gSubmapSpiritTable[];
extern Vtx gSparkleVertices[4];
extern Gfx gSparkleDisplayList[];
extern u8 gSparkleFrames[4][256];   /* effects/sparkle_art.records.inc.c: the four 16 x 16 I8 frames, rows the code indexes */
extern u8 gSparkleEnvColors[2][4];   /* two RGBA env colours */

#endif
