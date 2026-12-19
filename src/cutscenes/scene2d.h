#ifndef CUTSCENES_SCENE2D_H
#define CUTSCENES_SCENE2D_H

#include "common.h"

/*
 * The 2D scene format of the splash-and-intro overlay (game mode 4) and the epilogue overlay (game mode 5): both hold the
 * same three tables, read by the same code: 18 functions the two overlays hold word for word, apart from addresses, one
 * source (src/cutscenes/scene2d.inc.c) each overlay compiles as its own. The intro's: 108 cues in 36 lists, 459 sprites,
 * the header; the epilogue's: 24 cues in 8 lists, 97 sprites, the header. The structures and their counts are verified
 * by how the tables chain in the ROM; a field's meaning is read from the code where its comment says so.
 */

/* a sprite's image format (its flags; a slot keeps them): one byte a pixel, or half a byte */
#define SCENE2D_CI8 0x08000000
#define SCENE2D_CI4 0x04000000

/* a slot's flag while a sprite is shown in it (the scene player sets it with the cue's flags when it spawns one;
 * CountUsedSlots and CountFreeSlots count by it) */
#define SCENE2D_SLOT_USED 0x80000000

/* a cue's direction flags for StepGrow and StepShrink: the width (else the height) */
#define SCENE2D_CUE_GROW_X 0x100
#define SCENE2D_CUE_SHRINK_X 0x400

/* a cue's steps, as the drawing runs them each frame (each flag cleared when its step returns nonzero): */
#define SCENE2D_CUE_FADE_IN    0x00000010  /* StepFadeAlpha: the alpha rises to 0xFF */
#define SCENE2D_CUE_FADE_OUT   0x00000020  /* StepFadeAlpha: the alpha falls to 0 */
#define SCENE2D_CUE_LIGHT_IN   0x00000040  /* StepFadeLight: the brightness rises to 0xFF */
#define SCENE2D_CUE_LIGHT_OUT  0x00000080  /* StepFadeLight: the brightness falls to 0 */
#define SCENE2D_CUE_MOVE       0x00000800  /* StepMove */
#define SCENE2D_CUE_HOLD       0x00001000  /* StepHold */
#define SCENE2D_CUE_MOVE_X     0x00004000  /* StepMoveX */
#define SCENE2D_CUE_MOVE_Y     0x00008000  /* StepMoveY */
#define SCENE2D_CUE_BACKGROUND 0x00800000  /* drawn in the background pass */
#define SCENE2D_CUE_HOLD_HIDDEN      0x10000000  /* StepHold with the slot hidden: while it runs the drawing skips the slot */
#define SCENE2D_CUE_GROW       0x20000000  /* StepGrow (cleared with SCENE2D_CUE_GROW_X) */
#define SCENE2D_CUE_SHRINK     0x40000000  /* StepShrink (cleared with SCENE2D_CUE_SHRINK_X) */

/* a slot's flags the drawing reads to mirror its image (the texture rectangle's step negative) */
#define SCENE2D_FLIP_S 0x00020000  /* left to right */
#define SCENE2D_FLIP_T 0x00040000  /* top to bottom: Epilogue_DrawScene reads it only when SCENE2D_FLIP_S is not
                                     * set; Intro_DrawScene tests the two apart and, with both set, draws a second
                                     * rectangle mirrored top to bottom, its s step left negative from the first
                                     * but starting at the image's left edge (no shipped data sets it) */

/* the slots each overlay keeps (its .bss): ResetSlots clears this many */
#define SCENE2D_SLOT_COUNT 150

/* one cue (12 bytes): the scene player gives a sprite's slot its cue list's current cue, and the next once every step
 * of this one has run: the cue's flags go into the slot's (its steps, above), its frames are how long each step runs,
 * and x and y are a move's target (SetSlotMove). A group member (a sprite with a delay of 0) moves to the target plus
 * its offset from its group's leader (its anchor), so the group keeps its spacing. A hold's frames are counted on the
 * slot (holdFrame): spawning the slot and starting a cue with SCENE2D_CUE_HOLD clear the count, and StepHold never
 * does (a fade or a move keeps a count of its own), so a SCENE2D_CUE_HOLD_HIDDEN cue that follows a hold, with any cues
 * between, counts on from where that hold stopped and ends on its first step if that count has reached its frames
 * (the epilogue's last cue: a 300-frame hidden hold after a 390-frame hold and a 180-frame fade-out, it lasts one
 * frame; the intro's hidden holds each start their list and run in full). */
typedef struct Scene2DCue {
    /* 0x00 */ u32 flags;
    /* 0x04 */ s16 x;
    /* 0x06 */ s16 y;
    /* 0x08 */ s32 frames;
} Scene2DCue; /* size = 0xC */

/* a run of cues */
typedef struct Scene2DCueList {
    /* 0x00 */ Scene2DCue* cues;
    /* 0x04 */ u32 count;
} Scene2DCueList; /* size = 0x8 */

/*
 * One sprite: a rectangle of an image drawn on the screen. Verified: image and palette point at the image's start and
 * its 256-entry palette, and the image's bytes span imageWidth x imageHeight (one byte a pixel where flags has
 * SCENE2D_CI8, half a byte where it has SCENE2D_CI4). Read from the code: the scene player spawns a list's sprites in
 * order into free slots (SpawnSlot), each once its delay has passed, with its cue list's first cue, and records the
 * slot here; the drawing builds a texture rectangle from the slot's x, y, w, h, s and t (Scene2DRect).
 */
typedef struct Scene2DSprite {
    /* 0x00 */ u16 cueList;              /* its cue list (the scene player's index) */
    /* 0x02 */ s16 delay;                /* the frames the scene player waits after spawning the sprite before it; 0:
                                          * the same frame, as a member of that one's group */
    /* 0x04 */ s32 flags;
    /* 0x08 */ s16 x;
    /* 0x0A */ s16 y;
    /* 0x0C */ s16 w;
    /* 0x0E */ s16 h;
    /* 0x10 */ s16 s;
    /* 0x12 */ s16 t;
    /* 0x14 */ s16 imageWidth;
    /* 0x16 */ s16 imageHeight;
    /* 0x18 */ u8* image;
    /* 0x1C */ u16* palette;
    /* 0x20 */ s16 cue;                  /* its current cue in that list (0 when it spawns) */
    /* 0x22 */ s16 slot;                 /* the slot it is shown in, -1 while not (FindSprite) */
    /* 0x24 */ u16 anchor;               /* a group member's leader (its index in the list), set at the spawn from
                                          * the scene player's anchor: the last sprite spawned with a delay, or 0
                                          * before any (the entry clears it; a list's end does not) */
    /* 0x26 */ s16 unk26;
} Scene2DSprite; /* size = 0x28 */

/* a list of sprites */
typedef struct Scene2DSpriteList {
    /* 0x00 */ Scene2DSprite* sprites;
    /* 0x04 */ u32 count;
} Scene2DSpriteList; /* size = 0x8 */

/*
 * The header: the sprite lists, their count and the number of cue lists. The code steps through listCount lists, 8 bytes
 * apart from the header's start (FindSprite, the scene player), so a second list would lie where listCount is: both
 * overlays hold one. cueListCount is read by no code.
 */
typedef struct Scene2DHeader {
    /* 0x00 */ Scene2DSpriteList lists[1];
    /* 0x08 */ u32 listCount;
    /* 0x0C */ s32 cueListCount;
} Scene2DHeader; /* size = 0x10 */

/*
 * The rectangle the drawing builds from a slot each frame and passes to the cue steps (StepGrow, StepShrink), in the
 * values of a texture rectangle: its place and size, its texture offset, the tile its image load reads, the texture
 * steps (0x400, 1.0 in s5.10; negative to mirror), the offset in s10.5, and the colour the fade combiner takes.
 */
typedef struct Scene2DRect {
    /* 0x00 */ s32 x;
    /* 0x04 */ s32 y;
    /* 0x08 */ s32 s;
    /* 0x0C */ s32 t;
    /* 0x10 */ s32 w;
    /* 0x14 */ s32 h;
    /* 0x18 */ s32 tileW;                /* the texture tile the load reads: s to s + tileW - 1 (the slot's w) */
    /* 0x1C */ s32 tileH;                /* and t to t + tileH - 1 (the slot's h) */
    /* 0x20 */ s32 dsdx;
    /* 0x24 */ s32 dtdy;
    /* 0x28 */ s32 sFixed;               /* s << 5 */
    /* 0x2C */ s32 tFixed;               /* t << 5 */
    /* 0x30 */ s32 alpha;                /* the environment colour's alpha: a fade's level while an alpha fade runs, else 0xFF */
    /* 0x34 */ s32 brightness;           /* its grey: a fade's level while a brightness fade runs, else 0xFF */
} Scene2DRect; /* size = 0x38 */

/* the drawing's order: each slot with its spawn number, sorted so a later spawn is drawn on top */
typedef struct Scene2DOrder {
    /* 0x00 */ u32 spawnNumber;
    /* 0x04 */ u16 slot;
} Scene2DOrder; /* size = 0x8 */

/*
 * A sprite while it is shown: SCENE2D_SLOT_COUNT slots of 0x50 bytes. SpawnSlot fills one from the sprite (its place,
 * size, offset and image) and its cue; ResetSlots and ClearSlot clear them; the cue steps keep their counts and
 * fractions in it.
 */
typedef struct Scene2DSlot {
    /* 0x00 */ s32 flags;                /* the cue's flags, SCENE2D_SLOT_USED, the sprite's format (SCENE2D_CI8, _CI4) */
    /* 0x04 */ s16 x;                    /* the sprite's x, y, w, h, s and t */
    /* 0x06 */ s16 y;
    /* 0x08 */ s16 w;
    /* 0x0A */ s16 h;
    /* 0x0C */ s16 s;
    /* 0x0E */ s16 t;
    /* 0x10 */ s16 imageWidth;           /* rounded up to 16 for a CI4 image */
    /* 0x12 */ s16 imageHeight;
    /* 0x14 */ u16* palette;
    /* 0x18 */ u8* image;
    /* 0x1C */ f32 moveX;                /* a move's fraction of a pixel carried (StepMove, _X, _Y) */
    /* 0x20 */ f32 moveY;
    /* 0x24 */ s16 moveFrame;            /* the frames a move has run */
    /* 0x26 */ s16 fromX;                /* a move's start and target (SetSlotMove) */
    /* 0x28 */ s16 fromY;
    /* 0x2A */ s16 toX;
    /* 0x2C */ s16 toY;
    /* 0x2E */ s16 right;                /* x + w and y + h (SetSlotEdges), the edges StepGrow and StepShrink keep */
    /* 0x30 */ s16 bottom;
    /* 0x32 */ u16 fadeFrame;            /* the frames a fade has run (StepFadeAlpha, StepFadeLight) */
    /* 0x34 */ s16 holdFrame;            /* the frames a hold has run (StepHold) */
    /* 0x36 */ s16 unk36;                /* written by none of the 18 */
    /* 0x38 */ s32 cueFrames;            /* the cue's frames: each step runs over them */
    /* 0x3C */ s32 spawnNumber;          /* the scene's spawn count when it spawned: the drawing draws the slots in
                                          * this order (a later spawn on top) */
    /* 0x40 */ f32 growW;                /* the width and height StepGrow has grown (StepShrink: shrunk) so far */
    /* 0x44 */ f32 growH;                /* (1.0 after ResetSlots, 0.0 after SpawnSlot) */
    /* 0x48 */ f32 fadeProgress;         /* a fade's level so far, 0 to 255 */
    /* 0x4C */ u16 sizeFrame;            /* the frames StepGrow or StepShrink has run */
    /* 0x4E */ s16 fadeLevel;            /* a fade's alpha or brightness (0xFF: full), which the drawing applies
                                          * while the fade runs; otherwise it draws the slot at full alpha and
                                          * brightness, whatever this holds */
} Scene2DSlot; /* size = 0x50 */

#endif
