#ifndef SYSTEM_MAIN_H
#define SYSTEM_MAIN_H

/* The game's frame: mainproc and the loop of each game mode, BuildFrame (every frame's display list), a new game's
 * start, the fades between places. (docs/GAME_FLOW.md, docs/VIEW.md)
 * What src/system/main.c gives the others, declared once for every file that uses it. */

#include "common.h"

void mainproc(s32 arg);
void InitNewGame(void);
void InitGraphics(void);
void InitFrameTask(GfxFrame* frame);
void BuildFrame(GfxFrame* frame);   /* build the frame's display list */
void FieldLoop(void);
void EndingLoop(void);   /* game mode 6: the ending's seven scenes */
void StaffCreditsLoop(void);   /* game mode 7: the staff credits */
void MenuLoop(void);
void TitleLoop(void);
void IntroLoop(void);
void EpilogueLoop(void);   /* game mode 5: the epilogue (its overlay's segment: credits_overlay) */
void WaitForScheduler(s16 type);   /* wait for the scheduler */
void FadeScreenIn(void);
void FadeScreenOut(void);

/* gFieldMode: how the field was entered */
#define FIELD_MODE_NORMAL     0  /* any field start (FieldLoop sets it once the place is loaded) */
#define FIELD_MODE_NEW_GAME   1  /* a new game's first field start (InitNewGame): SetupNPCs starts the opening speech
                                    (gOpeningSpeechText) */
#define FIELD_MODE_LOADED     2  /* the first field start after a load from the save menu (MenuLoop, with Brian at his
                                    save point); no code tests for it */
#define FIELD_MODE_LAST_BOSS  4  /* the last boss is beaten (OnBossDefeated): the countdown leads to the ending
                                    (FieldLoop), the HUD is not drawn (BuildFrame), the map's music does not return */

/* gTransitionStyle: how FadeScreenOut and FadeScreenIn cross a change of place */
#define TRANSITION_BLACK       0  /* through black, 16 frames: a door or warp (FieldLoop) */
#define TRANSITION_WHITE       1  /* through white, 16 frames: the Wings (UseWings) */
#define TRANSITION_BLACK_SLOW  2  /* through black, 32 frames: the inn, a defeat, between the ending's scenes
                                     (StepEndingText), the staff credits' scenes */
#define TRANSITION_WHITE_SLOW  3  /* through white, 32 frames: the last boss beaten, into the ending (EndingLoop) */
#define TRANSITION_GREY_SLOW   4  /* through the grey ramp (gFadeRamp), 256 frames: no code selects it */

/* gTitleChoice: the title's choice, in its high nibble (BuildFrame reads it when TitleScreen_Update returns 0) */
#define TITLE_CHOICE_MASK      0xF0
#define TITLE_CHOICE_NEW_GAME  0x10  /* a new game: the field */
#define TITLE_CHOICE_CONTINUE  0x20  /* the save pages, to load a game (EnterSaveMode(SAVE_MODE_LOAD)) */
#define TITLE_CHOICE_DELETE    0x30  /* the save pages, to delete one (EnterSaveMode(SAVE_MODE_DELETE)) */

/* The state src/system/main.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern u16 gGameMode;   /* game mode (read with lhu by TitleLoop) */
extern u16 gFieldMode;
extern s32 gModeCountdown;   /* the mode's countdown */
extern u16 gTransitionStyle;
extern u16 gFadeOutAt;
extern s32 gCurrentFrame;   /* which frame is current */
extern s32 gMatrixHead;   /* matrices used this frame */
extern Gfx* gDisplayListHead;   /* the display list being written */
extern s32 gSkyFillR;   /* the sky fill colour: red, then gSkyFillG / gSkyFillB */
extern s32 gSkyFillG;
extern u32 gSkyFillB;
extern s32 D_8007A194;   /* unreferenced (three words: IDO would 8-align an array this size) */
extern s32 D_8007A198;   /* unreferenced */
extern s32 D_8007A19C;   /* unreferenced */
extern s16 gFogNear;   /* fog near (lighting.c) */
extern s16 gFogFar;   /* fog far */
extern s32 D_8007A1A4;   /* unreferenced */
extern OSMesgQueue gDmaQueue;
extern OSMesg gDmaMesgBuf[1];
extern s32 gSpareLightAnim;   /* a light animator allocated with the other two, never used */
extern s32 gMapLightAnim;   /* the map and sky light animator (an index into gLightAnims) */
extern u8 gTitleChoice;   /* the title's choice, in its high nibble (TITLE_CHOICE_) */
extern u8 D_8007A1CD;   /* cleared with gTitleChoice (InitNewGame); no code reads it */
extern s32 gFrameCount;   /* frames sent since the loop started */
extern s32 gLongestDisplayList;   /* the longest display list so far */
extern u8* gSegment1Data;
extern NNSched gScheduler;   /* the scheduler (0x680) */
extern OSMesgQueue* gGfxTaskQueue;   /* the scheduler's graphics task queue */
extern s32 D_8007A864;   /* unreferenced */
extern NNScClient gMainSchedClient;   /* the main thread's scheduler client */
extern OSMesgQueue gSchedDoneQueue;   /* the scheduler's task-done queue */
extern OSMesg gSchedDoneMesgBuf[8];

/* The initialised data src/system/main.c defines (.data), in its storage order. */
extern s32 gGameState;   /* game state flags: GAME_STATE_ (below) */

/* gGameState's bits, all of them here: the mode loops (src/system/main.c) and the field run on them
   (docs/GAME_FLOW.md); tools/save_format.py reads GAME_STATE_CLEARED here. */
#define GAME_STATE_ITEM_MENU      0x001  /* the item menu is open (R; ItemMenu closes it) */
#define GAME_STATE_MESSAGE        0x002  /* a message window holds play (OpenMessageWindow) */
#define GAME_STATE_SPELL_INPUT    0x004  /* a spell's directions are being entered (BrianSpellInput) */
#define GAME_STATE_SPIRIT_WINDOW  0x008  /* the spirit window: a spirit to give (SpiritGainWindow ends it) */
#define GAME_STATE_INN_CHOICE    0x010  /* an inn's Yes / No is up (StartNPCTalk, NPC_TALK_INN): BrianState_TalkEnd clears
                                           it and, on Yes, starts the rest and the save */
#define GAME_STATE_FADE_IN       0x020  /* fade the screen in once the mode loop has loaded its next place (FadeScreenIn,
                                           by gTransitionStyle) */
#define GAME_STATE_LOAD_NEXT     0x040  /* the mode loop loads its next place at its top: FieldLoop the map and submap
                                           gNextMap / gNextSubmap, EndingLoop its next scene, StaffCreditsLoop its scene */
#define GAME_STATE_MAP_CHANGE     0x080  /* a countdown runs (gModeCountdown). At its end FieldLoop leaves for the next
                                            place (a door, a warp, a defeat, the last boss, the restart) or, after the inn's
                                            rest, for the save pages; the ending's and the staff credits' loops load their next scene */
#define GAME_STATE_MAP_MUSIC     0x100  /* the next field start picks the map's music (FindMapBGM) */
#define GAME_STATE_STOP_MUSIC    0x200  /* the mode loop stops the music and waits for it as it ends (set by
                                           EndSequenceScene after the last scene) */
#define GAME_STATE_SAVE_MENU     0x400  /* a visit to the save menu: set by the inn's Yes (with GAME_STATE_MAP_CHANGE: the
                                           rest restores HP and MP, advances the time of day, sets the respawn place,
                                           then the save mode opens) and by the title's Continue and Delete; MenuLoop
                                           plays the save music while it is set */
#define GAME_STATE_RESPAWN        0x800  /* the next field start puts Brian at his save point (a defeat) */
#define GAME_STATE_UNSET_1000   0x1000  /* no code sets it: while set, Start opens no menu (FieldLoop) and Brian does not
                                           move (BrianFieldMovement) */
#define GAME_STATE_UNSET_2000   0x2000  /* no code sets it: while set, Brian does not move (BrianFieldMovement) */
#define GAME_STATE_UNSET_4000   0x4000  /* no code sets it: while set, the HUD is not drawn (BuildFrame) and Brian finds no
                                           one to talk to (FindTalkTarget) */
#define GAME_STATE_RESTART      0x8000  /* mainproc leaves its mode loop and sets a new game up again (InitNewGame, then
                                           the splash screen): EndSequenceScene after the last scene; a NPC_TALK_BOSS_FLAG
                                           NPC whose flag is LAST_BOSS would too (no record has that) */
#define GAME_STATE_HIDE_BRIAN  0x10000  /* Brian is not drawn (BuildFrame): the ending's scenes without him and the
                                           staff credits' scenes set it, SpawnBrian clears it */
#define GAME_STATE_CLEARED     0x20000  /* a finished game was seen since power-on: saved
                                           (SaveSlot.cleared); the end of the staff credits, and a load or the save
                                           list's scan of a save that has it, set it; InitNewGame keeps it, and only
                                           the save writer reads it */
extern s32 gDisplayListLength;   /* this frame's display list length (BuildFrame) */
extern u64 gLastFrameTime;   /* osGetTime() when the last frame went out */
extern u64 gFrameTime;   /* osGetTime() this frame */
extern u64 gFrameDeltaMicros;   /* the microseconds in between */

/* Extracted display lists that this module draws (assets/graphics/setup/). The code names them by their RSP segment, not
 * by a RAM address: the RSP adds the base that BuildFrame gives each segment. */
extern Gfx gFrameSetupDL[];   /* segment 1: the frame's setup, the first list of every frame (BuildFrame) */

/* Segment 2 is the frame's own FrameDynamic: these are its matrices (FrameDynamic.mtx), by their segment address */
extern Mtx gSegment2Matrices[];   /* segment 2: FrameDynamic.mtx, the frame's matrices: [0] the projection, [3 + n] drawMtx[n] */

/* Storage at an address that the linker gives, not a C file (undefined_syms.jp.txt, tools/memory_layout.tsv) */
extern u8 gPakManagerBuffer[];   /* where mainproc loads the Controller Pak manager at boot, before any map (0x80100000) */
extern u8 gEventBlob[];   /* the ending's data, the staff credits' data, or the file of the Map page on show (0x801C0000) */
extern u16 gDepthBuffer[];   /* the depth buffer */
extern u64 gRspDramStack[];   /* the RSP's DRAM stack */
extern u64 gRspYieldBuffer[];   /* its yield buffer */
extern GfxFrame gFrames[2];   /* the two frames' graphics tasks */
extern u8 gGfxFifoBuffer[];   /* the graphics microcode's output buffer, 0x8000 bytes (0x8031C5A0) */
extern u16 gFramebuffer0[320 * 240];   /* framebuffer 0 */
extern u16 gFramebuffer1[320 * 240];   /* framebuffer 1 */
extern u8 gSegment1Gfx[];   /* link name: ALIGN (main_BSS_END, 0x10 */
extern u8 gEffectsBlock[];   /* link name: spell_bank_VRAM */

/* The graphics microcode, kept as its binary pieces */
extern u64 gspF3DEXTextStart[];   /* the graphics microcode (its data says F3DEX 1.23): text at the address where the boot code ends */
extern u64 gspF3DEXDataStart[];   /* link name: main_VRAM + (main_tail_ROM_START - main_ROM_START)) + 0x910 */

#endif
