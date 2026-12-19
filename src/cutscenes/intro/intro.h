#ifndef CUTSCENES_INTRO_INTRO_H
#define CUTSCENES_INTRO_INTRO_H

/* The functions of the splash and intro overlay (src/cutscenes/intro/: intro.c, intro_screens.c) declared once for every file
 * that calls them: those in C (the 2D scene engine's, src/cutscenes/scene2d.inc.c, this overlay's copy as Intro_<name>)
 * and those still assembly that C calls. */

#include "common.h"
#include "cutscenes/scene2d.h"

void Intro_Init(void);
s32 Intro_Update(void);
s32 Intro_PlayScene(void);   /* assembly in the original build; equivalent C for NON_MATCHING */
s32 Intro_FindSprite(s32 slot, u32* list);
void Intro_SpawnSlot(s16 slot, u32 flags, s16 x, s16 y, s16 s, s16 t, s16 w, s16 h, s16 imageWidth, s16 imageHeight,
                     u8* image, u16* palette, s32 cueFrames, s32 spawnNumber);
void Intro_ResetSlots(void);
void Intro_ClearSlot(s32 slot);
s32 Intro_CountFreeSlots(void);
s32 Intro_CountUsedSlots(void);
s16 Intro_FindFreeSlot(void);
s32 Intro_StepGrow(s32 slot, s32 flags, Scene2DRect* rect);
s32 Intro_StepShrink(s32 slot, s32 flags, Scene2DRect* rect);
void Intro_SetSlotEdges(s32 slot);
s32 Intro_StepFadeAlpha(s32 slot, s32 out);
s32 Intro_StepFadeLight(s32 slot, s32 out);
s32 Intro_StepMove(s32 slot, u32 flags);
void Intro_SetSlotMove(s32 slot, s32 toX, s32 toY);
s32 Intro_StepMoveX(s32 slot, u32 flags);
s32 Intro_StepMoveY(s32 slot, u32 flags);
s32 Intro_StepHold(s32 slot);
void Intro_ClearHold(s32 slot);
void Intro_DrawScene(s32 pass);
void Intro_PlayLicenseSplash(void);
void Intro_PlayImagineerSplash(void);
void Intro_PlayInteractiveSplash(void);
void Intro_DrawLicenseText(void);   /* "Licensed by NINTENDO" (CI4, 208 x 18) */
void Intro_DrawImagineerLogo(void);   /* the Imagineer logo (CI4, 176 x 92) */
void Intro_DrawInteractiveLogo(void);   /* "imagineer INTERACTIVE" (CI4, 176 x 40) */
s32 Intro_AskNoPak(void);   /* assembly in the original build; equivalent C for NON_MATCHING */
void Intro_DrawNoController(void);
s32 Intro_ShowPakFull(void);
s32 Intro_AskOtherPak(void);   /* assembly in the original build; equivalent C for NON_MATCHING */

/* The state src/cutscenes/intro/intro.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s32 gIntroClipX;   /* the window the scene is drawn in, in pixels (Intro_Init: 10, 1, 300 x 223): what lies outside is cut off */
extern s32 gIntroClipY;
extern s32 gIntroClipWidth;
extern s32 gIntroClipHeight;
extern s32 gIntroSceneFrame;   /* the frames since the scene started (counted by Intro_PlayScene) */
extern s32 gIntroSpawnCount;   /* the sprites spawned so far, each slot keeping its number */
extern s32 gIntroSceneStarted;   /* set on the scene's first frame */
extern s32 gIntroNextSprite;   /* the list's next sprite to spawn */
extern s32 gIntroAnchor;   /* the last sprite spawned with a delay, the leader of a group */
extern s32 gIntroSpawnTimer;   /* the frames since the last spawn (each sprite waits its delay) */
extern s32 gIntroList;   /* the sprite list playing */
extern s32 gIntroListSpawned;   /* every sprite of the list playing has spawned */
extern Scene2DSlot gIntroSlots[150];   /* the shared code indexes it by 0x50; 150 to the next object (inferred from the gap) */
extern Gfx gIntroDisplayLists[2][3000];   /* the scene's frames' two display lists, used in turn (Intro_Update) */
extern Gfx* gIntroSavedListHead;   /* main's display-list head while the scene's frame builds its own */
#ifndef NON_MATCHING
extern s32 sIntroFrameCount;   /* counted with the scene's frames; no code reads it */
extern u8 D_80276F48_E31128[0x12C];   /* never addressed by the code; its size is the gap (inferred) */
extern s32 sIntroSkipFade;   /* the black's alpha once START has cut the scene short */
extern u8 sIntroSkipped;   /* START was pressed during the scene */
#endif

/* The data src/cutscenes/intro/intro.c defines. */
extern s32 gIntroTimer;   /* the frames an intro step waits (the splash screens count it down, Intro_Update sets it) */
/* The data src/cutscenes/intro/intro_screens.c defines. */
extern s32 gIntroFadeAlpha;   /* a splash screen's alpha, 0 to 255 */
extern s32 gIntroFadePhase;   /* a splash screen's fade (0 in, 1 held, 2 out) */
#ifndef NON_MATCHING
extern u8 sNoPakPage;   /* Intro_AskNoPak: 0 the question, 1 the request to connect a Controller Pak */
extern s8 sNoPakRow;   /* a row the stick moves up and down; nothing draws it */
extern s8 sNoPakChoice;   /* the answer, where the cursor stands */
extern u8 sOtherPakPage;   /* Intro_AskOtherPak: the same three */
extern s8 sOtherPakRow;
extern s8 sOtherPakChoice;
#endif
/* The data src/cutscenes/intro/intro_data.c defines. */
extern Gfx gIntroSetupDL[];   /* the set-up list every screen and the scene's frame call first */
extern Gfx gIntroDecalModeDL[];   /* a combiner list: the texture as it is */
extern Gfx gIntroEnvModeDL[];   /* a combiner list: the texture times the environment colour and alpha */
extern s32 D_802122F8_DCC4D8[2];
extern Scene2DCue gIntroCues[108];   /* the scene's cues, which its lists name by number */
extern Scene2DCueList gIntroCueLists[36];   /* the scene's 36 cue lists */
extern Scene2DSprite gIntroSprites[459];   /* the scene's sprites, list by list */
extern Scene2DHeader gIntroScene;
extern s32 D_802170F8_DD12D8[2];

/* The state src/cutscenes/intro/intro_screens.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
#ifndef NON_MATCHING
extern s8 sNoPakLastDir;   /* Intro_AskNoPak: the stick's directions last frame */
extern s8 sNoPakRowStep;   /* this and the next: the two steps last made; no code reads them */
extern s8 sNoPakChoiceStep;
extern s8 sOtherPakLastDir;   /* Intro_AskOtherPak: the same three */
extern s8 sOtherPakRowStep;
extern s8 sOtherPakChoiceStep;
#endif

/* The intro's images and palettes, typed pieces after src/cutscenes/intro/intro_data.c's data (eltail.jp.yaml): those the
 * C names, the black strip the scene player's assembly draws, and the image nothing references. The question
 * screens' images and the cursor are declared for the non-matching build's C, which draws them; in the original
 * build only the assembly does. */
#ifdef NON_MATCHING
extern u8 gIntroNoPakQuestion[];   /* no Controller Pak, play on without saving (Intro_AskNoPak), 208 x 112 CI4 */
extern u16 gIntroNoPakQuestionPalette[];   /* its 16 colours */
extern u8 gIntroOtherPakQuestion[];   /* another accessory than a Controller Pak, play on without saving (Intro_AskOtherPak), 208 x 112 CI4 */
extern u16 gIntroOtherPakQuestionPalette[];   /* its 16 colours */
extern u8 gIntroInsertPakRequest[];   /* turn the power off, connect a Controller Pak and turn it on, 208 x 42 CI4 */
extern u16 gIntroInsertPakRequestPalette[];   /* its 16 colours */
extern u8 gIntroCursor[];   /* the question screens' cursor, 16 x 11 CI4 */
extern u16 gIntroCursorPalette[];   /* its 16 colours */
#endif
extern u16 gIntroWhiteStripPalette[];   /* 256 colours */
extern u8 gIntroWhiteStrip[];   /* a white strip, 320 x 6 CI8, 40 sprites tile it into the white-out before the closing emblem */
extern u16 gIntroBlackStripPalette[];   /* the black strip's 256 colours, all of which its load reads */
extern u8 gIntroBlackStrip[];   /* a black strip, 320 x 6 CI8 (every pixel colour 1, black), the scene player draws it 40 times down the screen once START is pressed, over the fade to black */
extern u16 gIntroStaffEmblemGreyPalette[];   /* the staff emblem's grey 256 colours, the intro opens on them */
extern u16 gIntroLogoPalette[];   /* 256 colours */
extern u8 gIntroLogo[];   /* the logo, 194 x 76 CI8 */
extern u16 gIntroStaffEmblemPalette[];   /* the staff emblem's own 256 colours */
extern u8 gIntroStaffEmblem[];   /* a staff over a round emblem, 304 x 224 CI8 */
extern u16 gIntroMapFlagPalette[];   /* 256 colours */
extern u8 gIntroMapFlag[];   /* a flag on a ring, 30 x 30 CI8, set on the island map at each kingdom */
extern u16 gIntroIslandMapPalette[];   /* 256 colours */
extern u8 gIntroIslandMap[];   /* the island, 176 x 129 CI8 */
extern u16 gIntroNorthKingdomPalette[];   /* 256 colours */
extern u8 gIntroNorthKingdom[];   /* the north kingdom's castle town, 176 x 129 CI8 */
extern u16 gIntroHeroPalette[];   /* 256 colours */
extern u8 gIntroHero[];   /* the hero holding a staff, 109 x 179 CI8 */
extern u16 gIntroCentralKingdomPalette[];   /* 256 colours */
extern u8 gIntroCentralKingdom[];   /* the central kingdom's palace above its town, 176 x 129 CI8 */
extern u16 gIntroSouthKingdomPalette[];   /* 256 colours */
extern u8 gIntroSouthKingdom[];   /* the south kingdom's city on its cliffs, 176 x 129 CI8 */
extern u16 gIntroBookPalette[];   /* 256 colours */
extern u8 gIntroBook[];   /* the stolen book, 92 x 103 CI8 */
extern u8 gIntroOrbGlow[];   /* a glowing orb, 64 x 63 CI4 (its sprites give 64 x 64 and draw within 63 x 63, and 63 rows are stored) */
extern u16 gIntroOrbGlowPalette[];   /* 16 colours, all its load reads of its table */
extern u8 gIntroHolyMagicCenturyText[];   /* the words "~ The Holy Magic Century ~", 192 x 15 CI4; no code, table or display list names it */
extern u16 gIntroHolyMagicCenturyTextPalette[];   /* its 16 colours by their place and by the image's indices 0 to 13 (14 and 15 zero); nothing loads them */
extern u8 gIntroFrameHorizontal[];   /* a frame's top and bottom, 160 x 24 CI4 */
extern u16 gIntroFrameHorizontalPalette[];   /* 16 colours, all its load reads of its table */
extern u8 gIntroFrameVertical[];   /* a frame's side with its corners, 48 x 190 CI4 */
extern u16 gIntroFrameVerticalPalette[];   /* 16 colours, all its load reads of its table */
extern u8 gIntroIslandText[];   /* the narration of the island, 208 x 114 CI4 */
extern u16 gIntroIslandTextPalette[];   /* 16 colours, all its load reads of its table */
extern u8 gIntroNorthKingdomText[];   /* the narration of the north kingdom, 160 x 99 CI4 */
extern u16 gIntroNorthKingdomTextPalette[];   /* 16 colours, all its load reads of its table */
extern u8 gIntroCentralKingdomText[];   /* the narration of the central kingdom, 176 x 78 CI4 */
extern u16 gIntroCentralKingdomTextPalette[];   /* 16 colours, all its load reads of its table */
extern u8 gIntroSouthKingdomText[];   /* the narration of the south kingdom, 176 x 65 CI4 */
extern u16 gIntroSouthKingdomTextPalette[];   /* 16 colours, all its load reads of its table */
extern u8 gIntroPeaceText[];   /* the narration of the three kingdoms' peace, 160 x 39 CI4 */
extern u16 gIntroPeaceTextPalette[];   /* 16 colours, all its load reads of its table */
extern u8 gIntroTheftText[];   /* the narration of the book's theft, 160 x 39 CI4 */
extern u16 gIntroTheftTextPalette[];   /* 16 colours, all its load reads of its table */
extern u8 gIntroCrisisText[];   /* the narration's last line, 128 x 43 CI4 */
extern u16 gIntroCrisisTextPalette[];   /* 16 colours, all its load reads of its table */
extern u8 gIntroPakFullMessage[];   /* the Controller Pak has too little room (Intro_ShowPakFull), 208 x 112 CI4 */
extern u16 gIntroPakFullMessagePalette[];   /* 16 colours, all its load reads of its table */
extern u8 gIntroNoControllerMessage[];   /* turn the power off and connect a controller (Intro_DrawNoController), 208 x 42 CI4 */
extern u16 gIntroNoControllerMessagePalette[];   /* 16 colours, all its load reads of its table */
extern u8 gIntroLicenseText[];   /* the licence line, "Licensed by NINTENDO", 208 x 18 CI4 (Intro_DrawLicenseText) */
extern u16 gIntroLicenseTextPalette[];   /* 16 colours, all its load reads of its table */
extern u8 gIntroImagineerLogo[];   /* the Imagineer logo, 176 x 92 CI4 (Intro_DrawImagineerLogo) */
extern u16 gIntroImagineerLogoPalette[];   /* 16 colours, all its load reads of its table */
extern u8 gIntroInteractiveLogo[];   /* the Imagineer Interactive logo, 176 x 40 CI4 (Intro_DrawInteractiveLogo) */
extern u16 gIntroInteractiveLogoPalette[];   /* 16 colours, all its load reads of its table */

#endif
