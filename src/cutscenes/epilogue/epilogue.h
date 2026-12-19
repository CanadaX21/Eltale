#ifndef CUTSCENES_EPILOGUE_EPILOGUE_H
#define CUTSCENES_EPILOGUE_EPILOGUE_H

/* The functions of the epilogue overlay (the segment credits_overlay; src/cutscenes/epilogue/epilogue.c) declared once for
 * every file that calls them: those in C (the 2D scene engine's, src/cutscenes/scene2d.inc.c, this overlay's copy as
 * Epilogue_<name>) and those still assembly that C calls; and the state it defines. */

#include "common.h"
#include "raw_data.h"
#include "cutscenes/scene2d.h"

void Epilogue_Init(void);
s32 Epilogue_Update(void);   /* assembly in the original build; BuildFrame calls it once a frame (0 once the epilogue has ended) */
s32 Epilogue_PlayScene(void);   /* assembly in the original build; Epilogue_Update calls it: 1 while the scene plays, 0 once its last list has played */
s32 Epilogue_DrawBackdrop(s32 picture, s32 scrollFrames);   /* assembly in the original build; the backdrop behind the scene's end */
s32 Epilogue_FindSprite(s32 slot, u32* list);
void Epilogue_SpawnSlot(s16 slot, u32 flags, s16 x, s16 y, s16 s, s16 t, s16 w, s16 h, s16 imageWidth, s16 imageHeight,
                        u8* image, u16* palette, s32 cueFrames, s32 spawnNumber);
void Epilogue_ResetSlots(void);
void Epilogue_ClearSlot(s32 slot);
s32 Epilogue_CountFreeSlots(void);
s32 Epilogue_CountUsedSlots(void);
s16 Epilogue_FindFreeSlot(void);
s32 Epilogue_StepGrow(s32 slot, s32 flags, Scene2DRect* rect);
s32 Epilogue_StepShrink(s32 slot, s32 flags, Scene2DRect* rect);
void Epilogue_SetSlotEdges(s32 slot);
s32 Epilogue_StepFadeAlpha(s32 slot, s32 out);
s32 Epilogue_StepFadeLight(s32 slot, s32 out);
s32 Epilogue_StepMove(s32 slot, u32 flags);
void Epilogue_SetSlotMove(s32 slot, s32 toX, s32 toY);
s32 Epilogue_StepMoveX(s32 slot, u32 flags);
s32 Epilogue_StepMoveY(s32 slot, u32 flags);
s32 Epilogue_StepHold(s32 slot);
void Epilogue_ClearHold(s32 slot);
void Epilogue_DrawScene(s32 pass);

/* The state src/cutscenes/epilogue/epilogue.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s32 gEpilogueClipX;   /* the window the scene is drawn in, in pixels (Epilogue_Init: 10, 1, 300 x 223): what lies outside is cut off */
extern s32 gEpilogueClipY;
extern s32 gEpilogueClipWidth;
extern s32 gEpilogueClipHeight;
extern u32 gEpilogueList;   /* the sprite list playing */
extern s32 gEpilogueListSpawned;   /* every sprite of the list playing has spawned */
#ifndef NON_MATCHING
extern s32 gEpilogueListIndex;   /* which of the two display lists this frame builds (Epilogue_Update's static) */
extern RawWord sBackdropScroll[];   /* the backdrop's statics, this and the next six: its scroll (an f32) */
extern RawWord sBackdropFrame[];   /* its frame count */
extern RawWord sBackdropFirstAlpha[];   /* the first picture's fade level (an f32) */
extern RawWord sBackdropSecondAlpha[];   /* the second picture's (an f32) */
extern RawWord sBackdropFirstFade[];   /* the first picture's fade mode (a u8 in its word) */
extern RawWord sBackdropSecondFade[];   /* the second picture's (a u8 in its word) */
extern RawWord sBackdropDone[];   /* its state (a u8 in its word) */
#endif
extern u32 gEpilogueSceneFrame;   /* the frames since the scene started (Epilogue_DrawBackdrop runs from frame 3960) */
extern s32 gEpilogueSpawnCount;   /* the sprites spawned so far, each slot keeping its number */
extern s32 gEpilogueSceneStarted;   /* set on the scene's first frame (Epilogue_Init clears it) */
extern u32 gEpilogueNextSprite;   /* the list's next sprite to spawn */
extern u32 gEpilogueAnchor;   /* the last sprite spawned with a delay, the leader of a group (0 until then) */
extern s32 gEpilogueSpawnTimer;   /* the frames since the last spawn (each sprite waits its delay) */
extern Scene2DSlot gEpilogueSlots[150];   /* the shared code indexes it by 0x50 (its +0x34 and slot 1 addressed too); 150 to the next object, as the intro's */
extern Gfx gEpilogueDisplayLists[2][2500];   /* the frames' two display lists, used in turn (Epilogue_Update) */
extern Gfx* gEpilogueSavedListHead;   /* main's display-list head while the frame builds its own */
#ifndef NON_MATCHING
extern s32 gEpilogueFrameCount;   /* counted with the scene's frames (cleared on its first), read by no other code */
#endif

#endif
