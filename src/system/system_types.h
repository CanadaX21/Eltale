#ifndef SYSTEM_SYSTEM_TYPES_H
#define SYSTEM_SYSTEM_TYPES_H

/* The types of the program itself: its modes, a frame as it is built, the notes on a Controller Pak. (docs/GAME_FLOW.md,
 * docs/VIEW.md, docs/SAVE.md) */

#include "game_types.h"
#include "sched/nnsched_types.h"

/* ==== The game's modes (docs/GAME_FLOW.md) ==== */
/* gGameMode: which loop mainproc runs. Quest64-Decomp names modes 1 to 5 MODE_GAMEPLAY, MODE_PAUSED, MODE_TITLE,
   MODE_SPLASH and MODE_CREDITS and defines no 0, 6 or 7; this decomp keeps MODE_GAMEPLAY, MODE_TITLE and
   MODE_SPLASH, names 2 MODE_MENU and 5 MODE_EPILOGUE for what each mode does and shows, and names 0, 6 and 7
   itself */
#define MODE_NONE          0  /* none yet: mainproc starts the field loop again (FieldLoop's countdown to a new
                                 place, EndSequenceScene) */
#define MODE_GAMEPLAY      1
#define MODE_MENU          2  /* the Start menu, and its save pages for the inn's save and the title's load and
                                 delete (EnterSaveMode); MenuLoop */
#define MODE_TITLE         3
#define MODE_SPLASH        4
#define MODE_EPILOGUE      5  /* the epilogue: a narration scrolls over a painting of the castle in the clouds, with no
                                 credits (EpilogueLoop; the overlay's segment keeps the historical name
                                 credits_overlay); it starts the credits' song; then MODE_STAFF_CREDITS (BuildFrame) */
#define MODE_ENDING        6  /* the ending's seven scenes (EndingLoop, gEndingScenes); then MODE_EPILOGUE */
#define MODE_STAFF_CREDITS 7  /* the staff credits: fourteen scenes of the world with their credit images, then End
                                 (StaffCreditsLoop, gSceneSequence); then a new game (EndSequenceScene) */

/* ==== A frame as it is built (docs/VIEW.md) ==== */
#define MATRIX_POOL_SIZE     550  /* the frame's matrices after list[3]: (0x8A40 - 0xC0) / sizeof(Mtx) */
#define EFFECT_MATRIX_LIMIT  486  /* the staff's hit effects, the glows and the dust take no matrix at or past
                                     this count; a projectile's model is tested once, then takes one matrix per
                                     part; every other draw (the map, the props, the models, the shadows, the
                                     ground rings, the HUD, the fade, the camera's shake) takes its matrices
                                     unchecked */

typedef struct {
    Mtx list[3];        /* the frame's matrices from the start, the draw functions' mtxList: [0] the projection and
                           [2] the view (UpdateCamera), [1] the HUD's orthographic projection (InitRoomCamera) */
    Mtx drawMtx[MATRIX_POOL_SIZE];  /* list[3] on: one matrix per draw, gMatrixHead counts them (segment 2 + 3 + n);
                           nothing stops a count past the pool, after which lie the look-at, 0x10 unused bytes
                           and the display list */
} mkst;                 /* 0x8A40 */

typedef struct {
    mkst mtx;                      /* 0x0000: the frame's matrices */
    LookAt lookat;                 /* 0x8A40: the camera's look-at (UpdateCamera) */
    char unk8A60[0x10];            /* nothing reads or writes it */
    Gfx glist[0xA00];              /* 0x8A70: the display list (BuildFrame), 2,560 commands; BuildFrame keeps
                                      each frame's length in gDisplayListLength and the longest in
                                      gLongestDisplayList, and checks neither */
} FrameDynamic;                    /* 0xDA70: a frame's dynamic block, segment 2 */

typedef struct {                   /* one frame's graphics task */
    OSScTask task;
    FrameDynamic dyn;
    NNScMsg msg;                   /* 0xDAC8: what the scheduler sends back when the task is done (type 2) */
    char unkDACA[2];
    void* framebuffer;             /* 0xDACC */
} GfxFrame;

/* ==== The Controller Pak's notes (docs/SAVE.md) ==== */
/* the Controller Pak notes per controller (gPakNotes; controller.c scans them, save_menu.c lists the saves) */
typedef struct {
    s16 flags;                      /* 0x00: PAK_NOTES_ (below), and in the low four bits the number of this game's saves */
    s8 ext[16];                     /* 0x02: an extension letter per note (0x1A = 'A' in the pak font) */
    s8 status;                      /* 0x12: 0 ok, -1 no response, -2 not a standard pad, -3 no controller */
    u8 freePages;                   /* 0x13: free pak pages (ScanControllerPak), 0xFF before a scan */
} PakNoteExts;                      /* 0x14 per controller (gPakNotes) */

/* PakNoteExts.flags */
#define PAK_NOTES_COUNT      0x000F  /* the saves of this game on it (ScanControllerPak) */
#define PAK_NOTES_FULL       0x2000  /* no room for another: sixteen saves, sixteen notes, or too few free pages */
#define PAK_NOTES_HAS_SAVES  0x4000  /* at least one save of this game */
#define PAK_NOTES_INSERTED   0x8000  /* a pak is in the controller (InitControllers) */

#endif
