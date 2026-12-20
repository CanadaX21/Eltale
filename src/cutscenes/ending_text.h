#ifndef CUTSCENES_ENDING_TEXT_H
#define CUTSCENES_ENDING_TEXT_H

/* The ending's seven scenes and their timed pages of text. (docs/PRESENTATION.md)
 * What src/cutscenes/ending_text.c gives the others, declared once for every file that uses it. */

#include "common.h"

void LoadEndingScene(s32 index);
s32 StepEndingText(void);
void FadeSceneMusic(u32 index);
void CopyEndingSpeakerName(u8* text, u8* name);

typedef struct {
    u8* text;                       /* MESSAGE_TEXT_SIZE bytes for gTextBuffer */
    u8* name;                       /* 0x20 bytes for gSpeakerName */
    u8 window;                      /* MESSAGE_WINDOW_LOWER or _UPPER (OpenMessageWindow) */
} TimedTextPage;                     /* 0xC: one text record: on screen one message window, its text shown a
                                      * screenful at a time (docs/PRESENTATION.md) */

/* The state src/cutscenes/ending_text.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern u8 D_8007A8C0[0x20];   /* unreferenced */
extern s32 gTextPageTimer;   /* frames until the next page */
extern s32 gTextPagesLeft;   /* pages left */
extern TimedTextPage* gNextTextPage;   /* the next page */

typedef struct {
    s32 map;               /* map (gNextMap) */
    s32 submap;               /* submap (gNextSubmap) */
    f32 cameraX;               /* camera position x, y, z */
    f32 cameraY;
    f32 cameraZ;
    f32 cameraPitch;              /* the camera's pitch and yaw, degrees (negated into the view rotation) */
    f32 cameraYaw;
    f32 fieldOfView;               /* gFieldOfView */
    f32 brianX;              /* Brian's spawn: x, z and yaw (gBrianSpawnX, gBrianSpawnZ, gBrianSpawnYaw) */
    f32 brianZ;
    f32 brianYaw;
    NpcRecord* npcs;       /* the scene's NPC records (SpawnNPCs): each must name the scene's submap */
    s32 npcCount;
    TimedTextPage* textPages;    /* the text pages */
    s32 textPageCount;              /* how many */
    u16 flags;              /* SCENE_SHOWS_BRIAN */
    s16 music;              /* music; FadeSceneMusic fades it out when it changes between neighbours */
} EndingScene;             /* 0x40; 7 of them at gEndingScenes (LoadEndingScene loads one) */

/* The ending's scenes: EndingLoop and FadeSceneMusic step through ENDING_SCENE_COUNT of them. The table is in the
 * ending's data (event_blob_a, typed: assets/cutscenes/ending/ending.textrecords.inc.c; its other records are
 * declared in ending_data.h), declared here without a size: that file checks its rows against the count when it
 * builds, so a scene added or removed changes the count with it. */
#define ENDING_SCENE_COUNT 7
extern EndingScene gEndingScenes[];

#endif
