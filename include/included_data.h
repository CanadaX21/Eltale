#ifndef INCLUDED_DATA_H
#define INCLUDED_DATA_H

/* The records main's C units include in the middle of their own .data (records units with `include_in` in main,
 * tools/splat_ext/anim.py): their declarations, which the records writer reads to write those files. Only those
 * files include this header (a unit's other code reads an array through its unit's own header), so no other unit's
 * IDO block numbers move with it (include/bss_order.h). */

#include "common.h"
#include "raw_data.h"   /* RawWord, RawByte: raw data, no type claimed */

/* The included records other units read are declared once, in their unit's header: gOpeningSpeechText
   in actors/npc_enemy_tables.h, gMapDustPalette, gMapDustTextures and gDustTexture2 in world/map_tables.h, gSparkleFrames in
   world/spirits.h; tools/splat_ext/anim.py reads those headers too. */

/* after npc_enemy_tables.c's opening speech (opening_speech.textrecords.inc.c), the compiler's pad to 4, then: */
extern RawByte gOpeningSpeechPad[];

/* map_tables.c's flames' art (effects/flame_art.records.inc.c): per kind (0x11, 0x12) eight times a palette, 0x200
   bytes no code reads and a 16 x 32 CI8 frame; u32 keeps each on 4 bytes, as the original has them. */
extern u32 gFlame0Palette0[];
extern RawWord gFlame0Gap0[];
extern u32 gFlame0Frame0[];
extern u32 gFlame0Palette1[];
extern RawWord gFlame0Gap1[];
extern u32 gFlame0Frame1[];
extern u32 gFlame0Palette2[];
extern RawWord gFlame0Gap2[];
extern u32 gFlame0Frame2[];
extern u32 gFlame0Palette3[];
extern RawWord gFlame0Gap3[];
extern u32 gFlame0Frame3[];
extern u32 gFlame0Palette4[];
extern RawWord gFlame0Gap4[];
extern u32 gFlame0Frame4[];
extern u32 gFlame0Palette5[];
extern RawWord gFlame0Gap5[];
extern u32 gFlame0Frame5[];
extern u32 gFlame0Palette6[];
extern RawWord gFlame0Gap6[];
extern u32 gFlame0Frame6[];
extern u32 gFlame0Palette7[];
extern RawWord gFlame0Gap7[];
extern u32 gFlame0Frame7[];
extern u32 gFlame1Palette0[];
extern RawWord gFlame1Gap0[];
extern u32 gFlame1Frame0[];
extern u32 gFlame1Palette1[];
extern RawWord gFlame1Gap1[];
extern u32 gFlame1Frame1[];
extern u32 gFlame1Palette2[];
extern RawWord gFlame1Gap2[];
extern u32 gFlame1Frame2[];
extern u32 gFlame1Palette3[];
extern RawWord gFlame1Gap3[];
extern u32 gFlame1Frame3[];
extern u32 gFlame1Palette4[];
extern RawWord gFlame1Gap4[];
extern u32 gFlame1Frame4[];
extern u32 gFlame1Palette5[];
extern RawWord gFlame1Gap5[];
extern u32 gFlame1Frame5[];
extern u32 gFlame1Palette6[];
extern RawWord gFlame1Gap6[];
extern u32 gFlame1Frame6[];
extern u32 gFlame1Palette7[];
extern RawWord gFlame1Gap7[];
extern u32 gFlame1Frame7[];

/* between map_tables.c's map dust palette (u64: on 8 bytes, as the original has it) and its 8 frames (one
   picture: the code steps them by 0x400), effects/map_dust_art.records.inc.c: */
extern RawWord gMapDustGap[];

#endif
