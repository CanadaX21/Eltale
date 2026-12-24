#ifndef CUTSCENES_EPILOGUE_EPILOGUE_DATA_H
#define CUTSCENES_EPILOGUE_EPILOGUE_DATA_H

/* The epilogue overlay's data (credits_overlay, game mode 5), built from typed sources: the 2D scene's tables
 * (assets/cutscenes/epilogue/tables.records.inc.c, src/cutscenes/scene2d.h's types), the painting with its colours and
 * its sepia colours, the narration with its 16 colours (PNG images). 20 of its 23 functions are C; Epilogue_Update,
 * Epilogue_PlayScene and Epilogue_DrawBackdrop stay assembly, with equivalent C in the non-matching configuration. */

#include "common.h"
#include "raw_data.h"
#include "cutscenes/scene2d.h"

/* an entry of the backdrop's picture table (Epilogue_DrawBackdrop): the image, its palette, its width in texels, and a
 * fourth word nothing reads */
typedef struct EpilogueBackdropPicture {
    /* 0x00 */ u8* image;
    /* 0x04 */ u16* palette;
    /* 0x08 */ u32 width;
    /* 0x0C */ s32 unkC;    /* 0 in the table's one row; alignment does not explain it: purpose unknown */
} EpilogueBackdropPicture; /* size = 0x10 */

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
extern EpilogueBackdropPicture gEpilogueBackdropPictures[];   /* the backdrop's picture table: one entry, zeros, which its one call reads past (entries 1 and 2) */
extern u16 gEpiloguePaintingPalette[];   /* the painting's 256 colours (33 sprites) */
extern u8 gEpiloguePainting[];   /* the painting, 304 x 224 CI8 */
extern u16 gEpiloguePaintingSepiaPalette[];   /* the painting's sepia colours (33 sprites: the picture turns sepia) */
extern u8 gEpilogueNarration[];   /* the narration, CI4 stored 272 x 310 (its sprites draw 267 wide) */
extern u16 gEpilogueNarrationPalette[];   /* the narration's 16 colours */

#endif
