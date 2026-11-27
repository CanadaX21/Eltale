#include "common.h"
#include "game/epilogue.h"
#include "epilogue_data.h"

/*
 * The epilogue (game mode 5): the overlay's one source file. Its segment keeps its historical name,
 * credits_overlay, though the staff credits are game mode 7 (main's StaffCreditsLoop). LoadOvl_Epilogue
 * copies the overlay to 0x8020C0D0, the slot the title and the intro overlays also use; EpilogueLoop then
 * calls the slot's entry (Epilogue_Init), and BuildFrame calls Epilogue_Update once a frame while the game
 * mode is MODE_EPILOGUE (0: on to the staff credits). Its code: the entry, the frame, the scene player, the
 * 18 functions the intro overlay holds word for word (its own copy, addresses apart), the drawing and one
 * more. Its data are their own units: the 2D scene's tables (epilogue_tables, include/epilogue_data.h), the
 * painting, its palettes, the narration and its palette (PNG); its .rodata, the floating-point constants,
 * follows them. The .bss is not cleared by the loader.
 */

/* ---- .bss (not cleared by the loader) ---- */
s32 D_8022BB10;
s32 D_8022BB14;
s32 D_8022BB18;
s32 D_8022BB1C;
u32 gEpilogueSceneFrame;  /* the frames since the scene started (func_8020E9C8_E24F88 runs from frame 3960) */
s32 gEpilogueSpawnCount;  /* the sprites spawned so far, each slot keeping its number */
s32 gEpilogueSceneStarted;  /* set on the scene's first frame (Epilogue_Init clears it) */
s32 gEpilogueNextSprite;  /* the list's next sprite to spawn */
s32 gEpilogueAnchor;  /* the last sprite spawned with a delay, the leader of a group (0 until then) */
s32 gEpilogueSpawnTimer;  /* the frames since the last spawn (each sprite waits its delay) */
Scene2DSlot gEpilogueSlots[150];  /* the shared code indexes it by 0x50 (its +0x34 and slot 1 addressed too); 150 to the next object, as the intro's */
Gfx gEpilogueDisplayLists[2][2500];  /* the frames' two display lists, used in turn (Epilogue_Update) */
Gfx* gEpilogueSavedListHead;  /* main's display-list head while the frame builds its own */
s32 gEpilogueFrameCount;  /* counted with the scene's frames (cleared on its first), read by no other code */

/* the slot's entry (EpilogueLoop calls it after the load): the slots cleared, the scene's state set */
void Epilogue_Init(void) {
    Epilogue_ResetSlots();
    D_8022BB10 = 10;
    D_8022BB14 = 1;
    D_8022BB18 = 300;
    D_8022BB1C = 223;
    gEpilogueNextSprite = 0;
    gEpilogueAnchor = 0;
    gEpilogueSceneFrame = 0;
    gEpilogueSpawnCount = 0;
    gEpilogueSpawnTimer = 0;
    gEpilogueList = 0;
    gEpilogueListSpawned = 0;
    gEpilogueSceneStarted = 0;
}
/* One frame of the epilogue (BuildFrame calls it in MODE_EPILOGUE): the next of its two display lists
 * (gEpilogueDisplayLists[gEpilogueListIndex]) built, main's list head kept in gEpilogueSavedListHead meanwhile: the
 * set-up list, the scene (Epilogue_PlayScene), an end command; main's list then calls it. It returns the scene player's
 * result: 0 once the scene has ended (BuildFrame: on to the staff credits). Still assembly. */
#pragma GLOBAL_ASM("asm/nonmatchings/epilogue_overlay/epilogue/Epilogue_Update.s")
/* One frame of the scene: the list's next sprites spawned into free slots once gEpilogueSpawnTimer reaches their
 * delay (a delay of 0: in the same frame, a member of the group gEpilogueAnchor leads, whose moves keep its offset from
 * the leader); the scene drawn in two passes (the background, then the rest; from the scene's frame 3960 on,
 * func_8020E9C8_E24F88(1, 1218) between them); then each shown sprite moved on to its next cue once all its steps have
 * run, its slot cleared after its last cue. The next list once every sprite of this one has spawned and every slot is
 * free. 1 while the scene plays, 0 once its last list has played. Still assembly. */
#pragma GLOBAL_ASM("asm/nonmatchings/epilogue_overlay/epilogue/Epilogue_PlayScene.s")
/* the 2D scene engine's shared functions (src/scene2d/scene2d.inc.c), this overlay's own copy: Epilogue_<name>;
 * the source comes in parts around the run's functions still assembly here */
#define SCENE2D(name) Epilogue_##name
#define SCENE2D_HEADER gEpilogueScene
#define SCENE2D_SLOTS gEpilogueSlots
#define SCENE2D_PART 1
#include "../scene2d/scene2d.inc.c"
#undef SCENE2D_PART
#pragma GLOBAL_ASM("asm/nonmatchings/epilogue_overlay/epilogue/Epilogue_StepGrow.s")
#pragma GLOBAL_ASM("asm/nonmatchings/epilogue_overlay/epilogue/Epilogue_StepShrink.s")
#define SCENE2D_PART 2
#include "../scene2d/scene2d.inc.c"
#undef SCENE2D_PART
#pragma GLOBAL_ASM("asm/nonmatchings/epilogue_overlay/epilogue/Epilogue_StepMove.s")
#define SCENE2D_PART 3
#include "../scene2d/scene2d.inc.c"
#undef SCENE2D_PART
#pragma GLOBAL_ASM("asm/nonmatchings/epilogue_overlay/epilogue/Epilogue_StepMoveX.s")
#pragma GLOBAL_ASM("asm/nonmatchings/epilogue_overlay/epilogue/Epilogue_StepMoveY.s")
#define SCENE2D_PART 4
#include "../scene2d/scene2d.inc.c"
#undef SCENE2D_PART
/* The scene's slots drawn in one pass (1: those whose flags have SCENE2D_CUE_BACKGROUND; 0: the others; any other
 * value: all), in the order they spawned (spawnNumber: a later spawn on top). For each slot its cue's steps run
 * first (the Step functions; a step's flag is cleared when it returns nonzero), and while SCENE2D_CUE_HOLD2 holds
 * it the slot is not drawn. Its rectangle (Scene2DRect) is clipped to the box Epilogue_Init sets (x 10 to 310,
 * y 1 to 224: the four words 10, 1, 300, 223), skipped when it lies wholly outside the box or overhangs it on all
 * four sides, and drawn from its image, at its fade's level while a fade runs, else at full alpha and brightness.
 * Still assembly. */
#pragma GLOBAL_ASM("asm/nonmatchings/epilogue_overlay/epilogue/Epilogue_DrawScene.s")
/* The epilogue's closing fades, read in outline only: run each frame from the scene's frame 3960 with (1, 1218);
 * (0, n) resets them. Two fades (their levels floats, D_8020F6A4 and D_8020F6A8) timed by D_8020F6A0 (compared with
 * 9,900; at 10,530 the music's fade-out, StartMusicFadeOut(480)); 1 once both are done (D_8020F6B4 2). Still
 * assembly. */
#pragma GLOBAL_ASM("asm/nonmatchings/epilogue_overlay/epilogue/func_8020E9C8_E24F88.s")
