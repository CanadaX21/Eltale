#ifndef EPILOGUE_DATA_H
#define EPILOGUE_DATA_H

/* The epilogue overlay's data (credits_overlay, game mode 5), built from typed sources: the 2D scene's tables
 * (assets/epilogue_tables.records.inc.c, include/scene2d.h's types), the painting with its colours and its sepia
 * colours, the narration with its 16 colours (PNG images). Its 23 functions are still assembly; the names that
 * keep their addresses are the assembly's, their use read when the code is. */

#include "common.h"
#include "raw_data.h"
#include "scene2d.h"

extern s32 gEpilogueList;   /* the sprite list playing */
extern s32 gEpilogueListSpawned;   /* every sprite of the list playing has spawned */
extern s32 gEpilogueListIndex;   /* which of the two display lists this frame builds (Epilogue_Update) */
extern RawWord D_8020F69C_E25C5C[];   /* a variable the assembly addresses, its use to be read with the code */
extern RawWord D_8020F6A0_E25C60[];   /* a variable the assembly addresses, its use to be read with the code */
extern RawWord D_8020F6A4_E25C64[];   /* a variable the assembly addresses, its use to be read with the code */
extern RawWord D_8020F6A8_E25C68[];   /* a variable the assembly addresses, its use to be read with the code */
extern RawWord D_8020F6AC_E25C6C[];   /* a variable the assembly addresses, its use to be read with the code */
extern RawWord D_8020F6B0_E25C70[];   /* a variable the assembly addresses, its use to be read with the code */
extern RawWord D_8020F6B4_E25C74[];   /* a variable the assembly addresses, its use to be read with the code */
extern RawGfx gEpilogueSetupDL[];   /* the set-up list (raw display-list words) */
extern RawGfx gEpilogueCombineDL0[];   /* a combiner list (raw display-list words) */
extern RawGfx gEpilogueCombineDL1[];   /* a combiner list (raw display-list words) */
extern RawGfx gEpilogueCombineDL2[];   /* a combiner list (raw display-list words) */
extern Scene2DCue gEpilogueCues0[];   /* cue list 0's cues */
extern Scene2DCue gEpilogueCues1[];   /* cue list 1's cues */
extern Scene2DCue gEpilogueCues2[];   /* cue list 2's cues */
extern Scene2DCue gEpilogueCues3[];   /* cue list 3's cues */
extern Scene2DCue gEpilogueCues4[];   /* cue list 4's cues */
extern Scene2DCue gEpilogueCues5[];   /* cue list 5's cues */
extern Scene2DCue gEpilogueCues6[];   /* cue list 6's cues */
extern Scene2DCue gEpilogueCues7[];   /* cue list 7's cues */
extern Scene2DCueList gEpilogueCueLists[];   /* the 8 cue lists */
extern Scene2DSprite gEpilogueSprites[];   /* the 97 sprites */
extern RawGfx gEpilogueSpritesEnd[];   /* an end-command word after the sprites (between stored items; no reader: docs/ASSETS.md) */
extern Scene2DHeader gEpilogueScene;   /* the 2D scene's header */
extern RawWord D_80210800_E26DC0[];   /* 16 bytes the assembly addresses, zeros, their use to be read with the code */
extern u16 gEpiloguePaintingPalette[];   /* the painting's 256 colours (33 sprites) */
extern u8 gEpiloguePainting[];   /* the painting, 304 x 224 CI8 */
extern u16 gEpiloguePaintingSepiaPalette[];   /* the painting's sepia colours (33 sprites: the picture turns sepia) */
extern u8 gEpilogueNarration[];   /* the narration, CI4 stored 272 x 310 (its sprites draw 267 wide) */
extern u16 gEpilogueNarrationPalette[];   /* the narration's 16 colours */

#endif
