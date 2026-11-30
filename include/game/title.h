#ifndef GAME_TITLE_H
#define GAME_TITLE_H

/* The functions of the title screen overlay (src/title_overlay/: title_screen.c, title_menu.c, title_fade.c), declared once for every file that calls them. */

#include "common.h"

/* title_screen.c */
/* A fade of the title screen (TitleScreen_UpdateFade, TitleScreen_DrawFade). */
typedef struct TitleFade {
    s16 active;     /* -1 while a fade runs */
    u16 framesLeft;
    f32 step;       /* alpha change per frame: 255 / the fade's length */
    f32 alpha;
} TitleFade;

void TitleScreen_Init(void);
s32 TitleScreen_Update(void);
s32 TitleScreen_Step(void);
void TitleScreen_UpdateMenu(void);
void TitleScreen_FinishSelection(void);

/* title_menu.c */
void TitleScreen_DrawMenu(s32 menuState);

/* title_fade.c */
void TitleScreen_UpdateFade(void);
void TitleScreen_DrawFade(TitleFade* fade);

/* The state src/title_overlay/title_screen.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s32 gTitleState;
extern s32 gTitleTimer;
extern s32 D_80226D98_DC62B8;
extern s32 gTitlePulseAlpha;
extern s32 gTitlePulseStep;
extern s32 gTitleMenuState;

/* The data src/title_overlay/title_screen.c defines. */
extern s32 gTitleTransition;

/* The state src/title_overlay/title_menu.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s8 gTitleOptionCursor;   /* the two-row choice's cursor (0 or 1), moved by the stick; TitleScreen_UpdateMenu reads it */
extern s32 gTitleBlinkAlpha;   /* the text's pulsing alpha (TitleScreen_UpdateMenu sets it each frame): the chosen row blinks */

/* The data src/title_overlay/title_menu.c defines. */
extern s32 D_8020F200_DAE720;   /* TitleScreen_DrawMenu's first-call flag */
extern Gfx gTitleSetupDL[];
extern Gfx gTitleOpaqueModeDL[];
extern Gfx gTitleTranslucentModeDL[];
extern Gfx gTitleMenuWord0DL[];
extern Gfx gTitleMenuWord1DL[];
extern Gfx gTitleMenuWord2DL[];
extern Gfx gTitlePushStartDL[];
extern Gfx gTitleEnvAlphaModeDL[];
extern Gfx gTitleFadeDL[];   /* title_menu.c */
extern s32 D_8020F488_DAE9A8[3][6];

/* The state src/title_overlay/title_fade.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s32 gTitleFadeColor;

/* The data src/title_overlay/title_fade.c defines. */
extern s32 gTitleFadeKind;   /* the fade's kind: 0 none, 1 to black, 2 from black, 3 to white, 4 from white */
extern s32 gTitleFadeFrames;   /* the fade's length in frames */

/* The overlay's images and palettes the C draws (typed in eltail.jp.yaml's title_overlay: PNG files). */
extern u16 gTitlePushStartPalette[];   /* the push-start image's palette (256 RGBA16 entries) */
extern u8 gTitlePushStart[];   /* the push-start image (CI8, 100 wide) */
extern u8 gTitleMenuWords[];   /* the menu words' image (CI4, 176 wide, three words side by side) */
extern u16 gTitleMenuWordsPalette[];   /* the menu words' palette (16 colours) */
extern u8 gTitleBackground[];   /* the background (CI8, 320 x 224) */
extern u16 gTitleBackgroundPalette[];   /* its palette (256 colours) */
extern u8 gTitleLogo[];   /* the logo (CI8, 194 x 76) */
extern u16 gTitleLogoPalette[];   /* its palette (256 colours) */
extern u8 gTitleCopyright[];   /* the copyright line (CI4, stored 160 x 16, 147 x 16 drawn) */
extern u16 gTitleCopyrightPalette[];   /* its palette (16 colours) */
extern u8 gTitleCursor[];   /* the menu's cursor (CI4, 16 x 11) */
extern u16 gTitleCursorPalette[];   /* its palette (16 colours) */
extern u8 gTitleWindowTile0[];   /* the message window's top and left edges (CI8, 4 x 4) */
extern u8 gTitleWindowTile1[];   /* its bottom and right edges (CI8, 4 x 4) */
extern u16 gTitleWindowTilePalette[];   /* the two tiles' palette (256 colours) */
extern u8 gTitlePromptIcons[];   /* the choice's pointer and marks (CI8, a 128 x 14 sheet) */
extern u16 gTitlePromptIconsPalette[];   /* its palette (256 colours) */

#endif
