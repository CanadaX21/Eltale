#ifndef INTERFACE_TITLE_TITLE_H
#define INTERFACE_TITLE_TITLE_H

/* The functions of the title screen overlay (src/interface/title/: title_screen.c, title_menu.c, title_fade.c), declared once for every file that calls them. */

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

/* gTitleState: the title screen's step (TitleScreen_Step, whose head tells what each does) */
#define TITLE_STATE_NONE        0    /* before the first call, and once the screen has ended */
#define TITLE_STATE_ENTER       3
#define TITLE_STATE_PUSH_START  4
#define TITLE_STATE_MENU        5
#define TITLE_STATE_CHOSEN      6
#define TITLE_STATE_PROMPTS     7    /* never entered */
#define TITLE_STATE_LEAVE       8
/* gTitleMenuState: what the screen shows and which buttons it answers (TitleScreen_UpdateMenu, TitleScreen_DrawMenu). 6 to 14 are the
 * Controller Pak's messages, which the game never shows */
#define TITLE_MENU_PUSH_START       0
#define TITLE_MENU_STARTED          1    /* Start was pressed: the menu comes after 60 frames */
#define TITLE_MENU_CHOOSING         2    /* the cursor moves over the three words */
#define TITLE_MENU_CHOSEN           3    /* one was chosen: 60 frames with its cursor blinking */
#define TITLE_MENU_BACK             4    /* B, or nothing pressed for 7,200 frames: back to the push-start screen */
#define TITLE_MENU_CHOICE_SHOWN     5    /* the choice stands while the screen ends */
#define TITLE_MENU_PAK_FULL         6
#define TITLE_MENU_PAK_DAMAGED      7    /* with Yes and No */
#define TITLE_MENU_NO_PAK           8    /* with Yes and No */
#define TITLE_MENU_INSERT_PAK       9
#define TITLE_MENU_PAK_REPAIR       10
#define TITLE_MENU_NO_PAK_YES       11   /* the four answers, each shown until the timer runs out */
#define TITLE_MENU_NO_PAK_NO        12
#define TITLE_MENU_PAK_DAMAGED_YES  13
#define TITLE_MENU_PAK_DAMAGED_NO   14
#define TITLE_MENU_DONE             15   /* TitleScreen_Update reports the choice */
/* gTitleFadeKind: the fade that runs. The odd ones grow darker or lighter over the picture, the even ones clear it */
#define TITLE_FADE_NONE        0
#define TITLE_FADE_TO_BLACK    1
#define TITLE_FADE_FROM_BLACK  2
#define TITLE_FADE_TO_WHITE    3
#define TITLE_FADE_FROM_WHITE  4

/* The state src/interface/title/title_screen.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s32 gTitleState;   /* TITLE_STATE_ */
extern s32 gTitleTimer;
extern s32 D_80226D98_DC62B8;   /* cleared as the title starts and as its menu opens; no code reads it */
extern s32 gTitlePulseAlpha;
extern s32 gTitlePulseStep;
extern s32 gTitleMenuState;   /* TITLE_MENU_ */

/* The data src/interface/title/title_screen.c defines. */
extern s32 gTitleTransition;

/* The state src/interface/title/title_menu.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s8 gTitleOptionCursor;   /* the two-row choice's cursor (0 or 1), moved by the stick; TitleScreen_UpdateMenu reads it */
extern s32 gTitleBlinkAlpha;   /* the text's pulsing alpha (TitleScreen_UpdateMenu sets it each frame): the chosen row blinks */

/* The data src/interface/title/title_menu.c defines. */
extern s32 gTitleMenuStarted;   /* 0 until TitleScreen_DrawMenu first runs, which then sets its state up */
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

/* The state src/interface/title/title_fade.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s32 gTitleFadeColor;

/* The data src/interface/title/title_fade.c defines. */
extern s32 gTitleFadeKind;   /* TITLE_FADE_ */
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
