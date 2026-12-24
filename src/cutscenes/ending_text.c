/* The ending's seven scenes and their timed pages of text. (docs/PRESENTATION.md) */
#include "common.h"
BSS_ORDER_PAD(0)
#include "cutscenes/ending_text.h"
#include "audio/audio.h"
#include "graphics/camera.h"
#include "actors/npc_enemy.h"
#include "world/map.h"
#include "system/math.h"
#include "interface/message.h"
#include "actors/player.h"
#include "audio/sound.h"
#include "world/collision.h"
#include "system/main.h"

/* ---- ending_text.c's .bss (0x8007A8C0-0x8007A8F0): the ending's timed text pages. Defined in their storage order, the order its header declares them in: IDO 5.3 lays the unit's
   .bss out by those declarations (include/bss_order.h). The D_ name marked unreferenced is space no code
   addresses (an unknown variable). ---- */
u8 D_8007A8C0[0x20];                     /* unreferenced */
s32 gTextPageTimer;                      /* frames until the next page */
s32 gTextPagesLeft;                      /* pages left */
TimedTextPage* gNextTextPage;            /* the next page */

/* Sets one scene of the ending up: its map and room, its people, the camera, Brian's place, the music. */
void LoadEndingScene(s32 index) {
    EndingScene* entry = &gEndingScenes[index];
    MtxF mtx;

    gNextTextPage = entry->textPages;
    gTextPagesLeft = entry->textPageCount;
    gTextPageTimer = 60;
    gCurrentMap = -1;
    gNextMap = entry->map;
    gNextSubmap = entry->submap;
    ResetMessageWindows(0);
    gMessageWindowsOpen = 0;
    gPendingWarp.entrance = -1;
    LoadMap();
    gBrianSpawnX = entry->brianX;
    gBrianSpawnZ = entry->brianZ;
    gBrianSpawnYaw = entry->brianYaw;
    gArrivalFlags = WARP_ARRIVAL;
    gPlayerState.animCue = 0;
    gBrianStats.currHP = gBrianStats.maxHP;
    SpawnBrian();
    if (!(entry->flags & SCENE_SHOWS_BRIAN)) {
        gGameState |= GAME_STATE_HIDE_BRIAN;
    }
    gNpcCount = 0;
    LoadNPCArea(gSubmapHeader->area);
    SpawnNPCs(entry->npcs, entry->npcCount);
    gEnemyCount = 0;
    InitRoomCamera();
    gCamera.mode = CAMERA_SCRIPTED;
    gCamera.cam_x = entry->cameraX;
    gCamera.cam_y = entry->cameraY;
    gCamera.cam_z = entry->cameraZ;
    BuildRotationMatrix(&mtx, -entry->cameraPitch * 0.017453292519943295, -entry->cameraYaw * 0.017453292519943295, 0.0f);
    TransformVecByCols(&mtx, 0.0f, 0.0f, -100.0f, &gCamera.focus_x, &gCamera.focus_y, &gCamera.focus_z);
    gCamera.focus_x += gCamera.cam_x;
    gCamera.focus_y += gCamera.cam_y;
    gCamera.focus_z = gCamera.cam_z - gCamera.focus_z;
    gFieldOfView = entry->fieldOfView;
    RequestMusic(entry->music);
}
/* One frame of an ending scene's text. The first page opens 60 frames into the scene (LoadEndingScene), each later one
 * 15 frames after the last window has closed. When no page is left it starts the change to the next scene and returns
 * 1, once; otherwise it returns 0. */
s32 StepEndingText(void) {
    s32 ret = 0;

    if (gTextPageTimer == 0) {
        if (gTextPagesLeft != 0) {
            CopyEndingSpeakerName(gNextTextPage->text, gNextTextPage->name);
            OpenMessageWindow(gNextTextPage->window);
            gTextPageTimer = 0xF;
            gNextTextPage++;
            gTextPagesLeft--;
        } else {
            gGameState |= GAME_STATE_MAP_CHANGE;
            gModeCountdown = 0x31;
            gTransitionStyle = TRANSITION_BLACK_SLOW;
            gFadeOutAt = 0x2F;
            gTextPageTimer = 0x32;
            ret = 1;
        }
    } else if (gMessageWindowsOpen == 0) {
        gTextPageTimer--;
    }
    return ret;
}
void FadeSceneMusic(u32 index) {
    s16* music;

    if (index >= ENDING_SCENE_COUNT) {
        StartMusicFadeOut(0x40);
    } else {
        music = &gEndingScenes[index].music;
        /* the previous entry's music: one entry back (the entry[-1].music form loads the two in the other order) */
        if (music[-(s32)(sizeof(EndingScene) / sizeof(s16))] != *music) {
            StartMusicFadeOut(0x40);
        }
    }
}
/* Puts a page of the ending's text, and its speaker's name, where the message window reads them. Both copies have a
 * fixed length, whatever the strings'. */
void CopyEndingSpeakerName(u8* text, u8* name) {
    s32 i;
    u8* dst;

    dst = gTextBuffer;
    for (i = MESSAGE_TEXT_SIZE; i != 0; i--) {
        *dst++ = *text++;
    }
    dst = gSpeakerName;
    for (i = SPEAKER_NAME_SIZE; i != 0; i--) {
        *dst++ = *name++;
    }
}
