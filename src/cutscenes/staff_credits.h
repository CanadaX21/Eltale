#ifndef CUTSCENES_STAFF_CREDITS_H
#define CUTSCENES_STAFF_CREDITS_H

/* The staff credits: fourteen scenes of the world, the camera's paths through them, the pictures of the names.
 * (docs/PRESENTATION.md)
 * What src/cutscenes/staff_credits.c gives the others, declared once for every file that uses it. */

#include "common.h"

typedef struct {
    ModelKeyFrame* keys;            /* the path's keys (SampleSpline) */
    u16 keyCount;                   /* keys' length */
    u16 frames;                     /* its frames: StepCameraPath samples it to there and holds the last */
} CameraPath;                      /* 0x8: a scene's camera path (SceneEntry.path): the head of a ModelPart, all
                                       SampleSpline and StepCameraPath read; the data holds no more */

void ResetSceneSequence(void);   /* the staff credits' scene player (staff_credits.c) */
void StartSequenceScene(void);
void StepSequenceScene(void);
void EndSequenceScene(void);
void StepCameraPath(CameraPath* path, s32 frame);
void DrawCreditImages(void);

typedef struct {
    u16 start;                      /* the scene frame it appears on (gCreditFrame) */
    u16 duration;
    s16 x;
    s16 y;
    s16 width;
    s16 height;
    u16* palette;                   /* 0xC: 16 colours (colour 0 is cleared to transparent) */
    u8* image;                      /* 0x10: CI4 */
} CreditImage;                     /* 0x14: one credits image */
typedef struct {
    u16 timer;                       /* frames left on screen, 0 = free */
    char unk2[2];
    CreditImage* image;
} CreditImageSlots;                     /* 32 image slots */

/* The state src/cutscenes/staff_credits.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s32 gNextScene;   /* the next scene */
extern s32 gCameraPathFrame;   /* the path frame */
extern s32 gCameraPathFrames;
extern CameraPath* gCameraPath;   /* the camera path being played */
extern s32 gCreditFrame;
extern CreditImage* gNextCreditImage;   /* the next image to show */
extern CreditImageSlots gCreditImageSlots[32];

typedef struct {
    s32 map;
    s32 submap;
    s32 flags;                      /* SCENE_SHOWS_BRIAN: put him down at brianX, brianZ, brianYaw (StartSequenceScene); no scene has it */
    f32 brianX;
    f32 brianZ;
    f32 brianYaw;
    CameraPath* path;            /* 0x18: the camera path */
    CreditImage* images;           /* 0x1C: its credits images */
} SceneEntry;                     /* 0x20: one scene of the sequence */

/* The data src/cutscenes/staff_credits.c defines (.data). */
extern Gfx gCreditImageGfx[];   /* the render state for the credit images */

/* The staff credits' scenes: StepSequenceScene and EndSequenceScene step through CREDIT_SCENE_COUNT of them. The
 * table is in their data (event_blob_b, typed: assets/cutscenes/staff_credits/lists.records.inc.c; its other records
 * are declared in staff_credits_data.h), which checks its rows against the count when it builds. */
#define CREDIT_SCENE_COUNT 14
extern SceneEntry gSceneSequence[];

#endif
