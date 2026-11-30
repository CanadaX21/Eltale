#include "common.h"
#include "game/intro.h"
#include "scene2d.h"
#include "game/audio.h"
#include "game/controller.h"
#include "game/main.h"
#include "game/sound.h"
#include "game/sound_ids.h"
#include "interface_data.h"

/*
 * The splash and intro (game mode 4): the first of the overlay's two source files. LoadOvl_Splash_and_Intro copies the
 * overlay to 0x8020C0D0, the slot the title and the epilogue overlays also use; IntroLoop then calls the slot's entry
 * (Intro_Init), and BuildFrame calls Intro_Update once a frame while the game mode is MODE_SPLASH (0: on to the title;
 * 1: on to the title with main's D_8006CC80 set; anything else: stay). This file holds the entry, the state machine
 * (Intro_Update, with the Controller Pak check), the scene player and its drawing, and between them the 18 functions the
 * epilogue overlay holds word for word (its own copy, addresses apart: the two overlays share their source). The second
 * file, intro_screens.c, holds the screens the state machine calls (the splash screens and the start-up checks') and the
 * helpers that draw the splash screens' images.
 *
 * Its .data: its variables (the timer the splash screens count down, and the state Intro_Update reads). The display
 * lists, the scene tables and the images are the overlay's third file, intro_data.c, data only.
 * The .bss is not cleared by the loader.
 */


/* ---- .data ---- */
s32 gIntroTimer = 0;  /* the frames an intro step waits (the splash screens count it down, Intro_Update sets it) */

/* ---- .bss (not cleared by the loader) ---- */
s32 D_802684B0_E22690;
s32 D_802684B4_E22694;
s32 D_802684B8_E22698;
s32 D_802684BC_E2269C;
s32 D_802684C0_E226A0;       /* this and the next five: their addresses are taken */
s32 D_802684C4_E226A4;
s32 D_802684C8_E226A8;
s32 D_802684CC_E226AC;
s32 D_802684D0_E226B0;
s32 D_802684D4_E226B4;
s32 D_802684D8_E226B8;
s32 D_802684DC_E226BC;
Scene2DSlot gIntroSlots[150];  /* the shared code indexes it by 0x50; 150 to the next object (inferred from the gap) */
Gfx gIntroDisplayLists[2][3000];  /* the scene's frames' two display lists, used in turn (Intro_Update) */
Gfx* gIntroSavedListHead;  /* main's display-list head while the scene's frame builds its own */
s32 D_80276F44_E31124;
u8 D_80276F48_E31128[0x12C];  /* never addressed by the code; its size is the gap (inferred) */
s32 D_80277074_E31254;
u8 D_80277078_E31258;

/* the slot's entry (IntroLoop calls it after the load): the slots cleared, the scene's state set (Epilogue_Init's
 * work on the intro's state), and the splash screens' timer and fade alpha cleared */
void Intro_Init(void) {
    Intro_ResetSlots();
    D_802684B0_E22690 = 10;
    D_802684B4_E22694 = 1;
    D_802684B8_E22698 = 300;
    D_802684BC_E2269C = 223;
    D_802684CC_E226AC = 0;
    D_802684D0_E226B0 = 0;
    D_802684C0_E226A0 = 0;
    D_802684C4_E226A4 = 0;
    D_802684D4_E226B4 = 0;
    D_802684D8_E226B8 = 0;
    D_802684DC_E226BC = 0;
    gIntroTimer = 0;
    gIntroFadeAlpha = 0;
    D_802684C8_E226A8 = 0;
}
/* One frame of the splash and intro (BuildFrame calls it in MODE_SPLASH). With no controller (gControllerChannel -1),
 * Intro_DrawNoController. Then, once (main's D_8006CC7C), the Controller Pak check (sPakCheck): the scan
 * (ScanControllerPak, PakErrorCode); after its errors -1 and -2 osMotorInit and osGbpakInit tell another accessory (3)
 * from none (2), the error -3 is another accessory too, and a Controller Pak whose gPakNotes entry has 0x2000 gets the
 * not-enough-room notice (1); that screen then runs each frame (Intro_ShowPakFull, Intro_AskNoPak, Intro_AskOtherPak)
 * until it returns nonzero. After a frame's wait (main's D_8006CC78), its steps (sStep, by a jump table): 0 to 2
 * the splash screens, each until its fade ends (gIntroTimer 0), START on 1 or 2 ending the intro (a sound,
 * sSplashSkipped, the result 1); 3 a 45-frame pause, then SONG_OPENING; 4 the scene, built into
 * gIntroDisplayLists[sListIndex] (main's list head kept in gIntroSavedListHead) by Intro_PlayScene, whose result
 * it returns. 2 while the intro runs, 1 when START ends it, 0 at the scene's end. Its state is its own statics;
 * osSyncPrintf prints nothing in the shipped game. */
s32 osGbpakInit(OSMesgQueue *mq, OSPfs *pfs, int channel);
s32 Intro_Update(void) {
    s32 result;
    s32 err;
    static s32 sListIndex = 0;    /* 0x80212234: which of the two display lists the scene's frame builds */
    static u8 sPakCheck = 0;      /* 0x80212238: the Controller Pak check: 0 the scan, then 1 no room, 2 no pak, 3 another accessory */
    static u8 sSplashSkipped = 0; /* 0x8021223C: set when START ends a splash screen (the frame then returns 1) */
    static s32 sStep = 1;         /* 0x80212240: the intro's step (0 to 2 the splash screens, 3 a pause, 4 the scene) */

    if (gControllerChannel == -1) {
        Intro_DrawNoController();
        return 2;
    }
    if (D_8006CC7C == 0) {
        switch (sPakCheck) {
            case 0:
                err = PakErrorCode(ScanControllerPak(gControllerChannel));
                osSyncPrintf("pack_status = %d\n", err);
                if (err != -1 && err != -2 && err != -3) {
                    if (gPakNotes[gControllerChannel].flags & 0x2000) {
                        sPakCheck = 1;
                        return 2;
                    }
                    D_8006CC7C = 1;
                    return 2;
                }
                if (err != -3) {
                    if (osMotorInit(&gSiMesgQueue, &gPfs[gControllerChannel], gControllerChannel) == 0) {
                        sPakCheck = 3;
                        return 2;
                    }
                    if (osGbpakInit(&gSiMesgQueue, &gPfs[gControllerChannel], gControllerChannel) == 0) {
                        sPakCheck = 3;
                        return 2;
                    }
                    sPakCheck = 2;
                    return 2;
                }
                sPakCheck = 3;
                return 2;
            case 1:
                if (Intro_ShowPakFull() != 0) {
                    D_8006CC7C = 1;
                    return 2;
                }
                break;
            case 2:
                if (Intro_AskNoPak() != 0) {
                    D_8006CC7C = 1;
                    return 2;
                }
                break;
            case 3:
                if (Intro_AskOtherPak() != 0) {
                    D_8006CC7C = 1;
                }
                break;
        }
        return 2;
    }
    result = 2;
    if (D_8006CC78 == 0) {
        D_8006CC78++;
    } else {
        switch (sStep) {
            case 0:
                Intro_PlayLicenseSplash();
                if (gIntroTimer == 0) {
                    gIntroTimer = 150;
                    gIntroFadeAlpha = 0;
                    gIntroFadePhase = 0;
                    sStep++;
                }
                break;
            case 1:
                Intro_PlayImagineerSplash();
                if (gButtonsPressed & START_BUTTON) {
                    PushSoundQueue(SFX_DECIDE, 0xFF, 0x40);
                    gIntroTimer = 0;
                    sSplashSkipped = 1;
                }
                if (gIntroTimer == 0) {
                    gIntroFadeAlpha = 0;
                    if (sSplashSkipped != 0) {
                        gIntroTimer = 10;
                        result = 1;
                    } else {
                        gIntroTimer = 150;
                        sStep++;
                    }
                    sSplashSkipped = 0;
                }
                break;
            case 2:
                Intro_PlayInteractiveSplash();
                if (gButtonsPressed & START_BUTTON) {
                    PushSoundQueue(SFX_DECIDE, 0xFF, 0x40);
                    gIntroTimer = 0;
                    sSplashSkipped = 1;
                }
                if (gIntroTimer == 0) {
                    gIntroFadeAlpha = 0;
                    if (sSplashSkipped != 0) {
                        gIntroTimer = 10;
                        result = 1;
                    } else {
                        gIntroTimer = 45;
                        sStep++;
                    }
                    sSplashSkipped = 0;
                }
                break;
            case 3:
                if (--gIntroTimer == 0) {
                    sStep++;
                    RequestMusic(0x1B);
                }
                break;
            case 4:
                D_8006CC74 = 0xFF;
                sListIndex = (sListIndex + 1) & 1;
                gIntroSavedListHead = gDisplayListHead;
                gDisplayListHead = gIntroDisplayLists[sListIndex];
                gSPDisplayList(gDisplayListHead++, gIntroSetupDL);
                result = Intro_PlayScene();
                gSPEndDisplayList(gDisplayListHead);
                gDisplayListHead = gIntroSavedListHead;
                gSPDisplayList(gDisplayListHead++, gIntroDisplayLists[sListIndex]);
                break;
        }
    }
    return result;
}
/* One frame of the intro's scene: Epilogue_PlayScene's work on the intro's state (D_802684C0 to D_802684DC: the
 * sprites spawned, the scene drawn in its two passes, the cues stepped, the lists in turn), and: the music's fade
 * (StartMusicFadeOut(90)) at the scene's frame 7,680; START (D_80277078) fades the scene to black: a black 320 x 6
 * image drawn 40 times down the whole screen each frame, at the alpha D_80277074 (10 more a frame); at 255 it
 * returns 1. 2 while the scene plays, 0 when its last list has played. Still assembly. */
#pragma GLOBAL_ASM("asm/nonmatchings/intro_overlay/intro/Intro_PlayScene.s")
/* the 2D scene engine's shared functions (src/scene2d/scene2d.inc.c), this overlay's own copy: Intro_<name> */
#define SCENE2D(name) Intro_##name
#define SCENE2D_HEADER gIntroScene
#define SCENE2D_SLOTS gIntroSlots
#include "../scene2d/scene2d.inc.c"
/* The scene's slots drawn in one pass (1: those whose flags have SCENE2D_CUE_BACKGROUND; 0: the others; any other
 * value: all), in the order they spawned (spawnNumber: a later spawn on top). For each slot its cue's steps run
 * first (the Step functions; a step's flag is cleared when it returns nonzero), and while SCENE2D_CUE_HOLD2 holds
 * it the slot is not drawn. Its rectangle (Scene2DRect) is clipped to the box Intro_Init sets (x 10 to 310,
 * y 1 to 224: the four words 10, 1, 300, 223), skipped when it lies wholly outside the box or overhangs it on all
 * four sides, and drawn from its image, at its fade's level while a fade runs, else at full alpha and brightness. */
void Intro_DrawScene(s32 pass) {
    s32 i;
    Scene2DRect r;
    s32 k;
    Scene2DSlot* p;
    s32 slot;
    s32 flags;
    s32 fade;
    s32 changed;
    s32 j;
#ifdef MATCHING_HACK_IDO
    s32 pad[2];   /* unused: frame space no value of the code holds (5 to 8 bytes here match) */
#endif
    Scene2DOrder order[SCENE2D_SLOT_COUNT];
    Scene2DOrder swap;

    for (i = 0, p = gIntroSlots; i < SCENE2D_SLOT_COUNT; i++, p++) {
        order[i].slot = i;
        order[i].spawnNumber = p->spawnNumber;
    }
    for (i = 0; i < SCENE2D_SLOT_COUNT - 1; i++) {
        for (j = 0; j < SCENE2D_SLOT_COUNT - 1 - i; j++) {
            if (order[j + 1].spawnNumber < order[j].spawnNumber) {
                swap = order[j];
                order[j] = order[j + 1];
                order[j + 1] = swap;
            }
        }
    }
    gDPPipeSync(gDisplayListHead++);
    gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
    gDPSetTextureFilter(gDisplayListHead++, G_TF_POINT);
    for (k = 0; k < SCENE2D_SLOT_COUNT; k++) {
        slot = order[k].slot;
        p = &gIntroSlots[slot];
        changed = 0;
        fade = 0;
        if (p->flags & SCENE2D_SLOT_USED) {
            if (pass == 1) {
                if (!(p->flags & SCENE2D_CUE_BACKGROUND)) {
                    continue;
                }
            } else if (pass == 0 && (p->flags & SCENE2D_CUE_BACKGROUND)) {
                continue;
            }
            flags = p->flags;
            if ((flags & SCENE2D_CUE_MOVE) && Intro_StepMove(slot, flags)) {
                flags &= ~SCENE2D_CUE_MOVE;
            }
            if ((flags & SCENE2D_CUE_MOVE_X) && Intro_StepMoveX(slot, flags)) {
                flags &= ~SCENE2D_CUE_MOVE_X;
            }
            if ((flags & SCENE2D_CUE_MOVE_Y) && Intro_StepMoveY(slot, flags)) {
                flags &= ~SCENE2D_CUE_MOVE_Y;
            }
            r.x = p->x;
            r.y = p->y;
            r.s = p->s;
            r.t = p->t;
            r.w = p->w;
            r.h = p->h;
            r.tileW = p->w;
            r.tileH = p->h;
            r.dsdx = 0x400;
            r.dtdy = 0x400;
            r.sFixed = r.s << 5;
            r.tFixed = r.t << 5;
            if ((flags & SCENE2D_CUE_GROW) && Intro_StepGrow(slot, flags, &r)) {
                flags &= ~(SCENE2D_CUE_GROW | SCENE2D_CUE_GROW_X);
            }
            if ((flags & SCENE2D_CUE_SHRINK) && Intro_StepShrink(slot, flags, &r)) {
                flags &= ~(SCENE2D_CUE_SHRINK | SCENE2D_CUE_SHRINK_X);
            }
            if (flags & SCENE2D_CUE_FADE_IN) {
                fade |= SCENE2D_CUE_FADE_IN;
                if (Intro_StepFadeAlpha(slot, 0)) {
                    flags &= ~SCENE2D_CUE_FADE_IN;
                    changed = 1;
                }
            }
            if (flags & SCENE2D_CUE_FADE_OUT) {
                fade |= SCENE2D_CUE_FADE_OUT;
                if (Intro_StepFadeAlpha(slot, 1)) {
                    flags &= ~SCENE2D_CUE_FADE_OUT;
                    changed = 1;
                }
            }
            if (flags & SCENE2D_CUE_LIGHT_IN) {
                fade |= SCENE2D_CUE_LIGHT_IN;
                if (Intro_StepFadeLight(slot, 0)) {
                    flags &= ~SCENE2D_CUE_LIGHT_IN;
                    changed = 1;
                }
            }
            if (flags & SCENE2D_CUE_LIGHT_OUT) {
                fade |= SCENE2D_CUE_LIGHT_OUT;
                if (Intro_StepFadeLight(slot, 1)) {
                    flags &= ~SCENE2D_CUE_LIGHT_OUT;
                    changed = 1;
                }
            }
            if ((flags & SCENE2D_CUE_HOLD) && Intro_StepHold(slot)) {
                flags &= ~SCENE2D_CUE_HOLD;
            }
            if (flags & SCENE2D_CUE_HOLD2) {
                if (Intro_StepHold(slot)) {
                    flags &= ~SCENE2D_CUE_HOLD2;
                }
                p->flags = flags;
                continue;
            }
            if (r.x < D_802684B0_E22690 && r.y < D_802684B4_E22694 && D_802684B0_E22690 + D_802684B8_E22698 < r.x + r.w &&
                D_802684B4_E22694 + D_802684BC_E2269C < r.y + r.h) {
                p->flags = flags;
                continue;
            }
            if (r.x + r.w < D_802684B0_E22690 || r.y + r.h < D_802684B4_E22694) {
                p->flags = flags;
                continue;
            }
            if (D_802684B0_E22690 + D_802684B8_E22698 < r.x || D_802684B4_E22694 + D_802684BC_E2269C < r.y) {
                p->flags = flags;
                continue;
            }
            if (D_802684B0_E22690 + D_802684B8_E22698 < r.x + r.w) {
                r.w = D_802684B0_E22690 + D_802684B8_E22698 - r.x;
            }
            if (D_802684B4_E22694 + D_802684BC_E2269C < r.y + r.h) {
                r.h = D_802684B4_E22694 + D_802684BC_E2269C - r.y;
            }
            if (r.x < D_802684B0_E22690) {
                r.w = r.w + r.x - D_802684B0_E22690;
                r.s = p->s;
                r.sFixed = ((D_802684B0_E22690 - r.x) << 5) + r.sFixed;
                r.x = D_802684B0_E22690;
            }
            /* NOTE: the slot's y here, where the left clip tests the rectangle's x: the original's code (the rectangle's y
             * compiles one instruction shorter); guess: a growth may have moved the rectangle's top */
            if (p->y < D_802684B4_E22694) {
                r.h = r.h + r.y - D_802684B4_E22694;
                r.t = p->t;
                r.tFixed = ((D_802684B4_E22694 - r.y) << 5) + r.tFixed;
                r.y = D_802684B4_E22694;
            }
            if (fade == 0) {
                r.brightness = 0xFF;
                r.alpha = 0xFF;
            } else if (fade & (SCENE2D_CUE_FADE_IN | SCENE2D_CUE_FADE_OUT)) {
                r.brightness = 0xFF;
                r.alpha = p->fadeLevel;
            } else if (fade & (SCENE2D_CUE_LIGHT_IN | SCENE2D_CUE_LIGHT_OUT)) {
                r.brightness = p->fadeLevel;
                r.alpha = 0xFF;
            }
            gDPPipeSync(gDisplayListHead++);
            if ((flags & (SCENE2D_CUE_FADE_IN | SCENE2D_CUE_FADE_OUT | SCENE2D_CUE_LIGHT_IN | SCENE2D_CUE_LIGHT_OUT)) || changed) {
                gSPDisplayList(gDisplayListHead++, D_802122E0_DCC4C0);
                gDPSetEnvColor(gDisplayListHead++, r.brightness, r.brightness, r.brightness, r.alpha);
            } else {
                gSPDisplayList(gDisplayListHead++, D_802122C8_DCC4A8);
            }
            gDPPipeSync(gDisplayListHead++);
            if (p->flags & (SCENE2D_CI8 | SCENE2D_CI4)) {
                gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
                if (p->flags & SCENE2D_CI8) {
                    gDPLoadTLUT_pal256(gDisplayListHead++, p->palette);
                    gDPLoadTextureTile(gDisplayListHead++, p->image, G_IM_FMT_CI, G_IM_SIZ_8b, p->imageWidth, 0, r.s, r.t,
                                       r.s + r.tileW - 1, r.t + r.tileH - 1, 0, 0, 0, 0, 0, 0, 0);
                } else if (p->flags & SCENE2D_CI4) {
                    gDPLoadTLUT_pal16(gDisplayListHead++, 0, p->palette);
                    gDPLoadTextureTile_4b(gDisplayListHead++, p->image, G_IM_FMT_CI, p->imageWidth, 0, r.s, r.t,
                                          r.s + r.tileW - 1, r.t + r.tileH - 1, 0, 0, 0, 0, 0, 0, 0);
                }
            } else {
                gDPSetTextureLUT(gDisplayListHead++, G_TT_NONE);
                gDPLoadTextureTile(gDisplayListHead++, p->image, G_IM_FMT_RGBA, G_IM_SIZ_16b, p->imageWidth, 0, r.s, r.t,
                                   r.s + r.tileW - 1, r.t + r.tileH - 1, 0, 0, 0, 0, 0, 0, 0);
            }
            if (p->flags & (SCENE2D_FLIP_S | SCENE2D_FLIP_T)) {
                if (p->flags & SCENE2D_FLIP_S) {
                    r.dsdx = -0x400;
                    gSPTextureRectangle(gDisplayListHead++, r.x << 2, r.y << 2, (r.x + r.w) << 2,
                                        (r.y + r.h) << 2, G_TX_RENDERTILE, (r.s + r.tileW - 1) << 5, r.tFixed,
                                        r.dsdx & 0xFFFF, r.dtdy);
                }
                if (p->flags & SCENE2D_FLIP_T) {
                    r.dtdy = -0x400;
                    gSPTextureRectangle(gDisplayListHead++, r.x << 2, r.y << 2, (r.x + r.w) << 2,
                                        (r.y + r.h) << 2, G_TX_RENDERTILE, r.sFixed, (r.t + r.tileH - 1) << 5,
                                        r.dsdx, r.dtdy & 0xFFFF);
                }
            } else {
                gSPTextureRectangle(gDisplayListHead++, r.x << 2, r.y << 2, (r.x + r.w) << 2,
                                    (r.y + r.h) << 2, G_TX_RENDERTILE, r.sFixed, r.tFixed, r.dsdx, r.dtdy);
            }
            if (changed) {
                p->fadeLevel = 0xFF;
            }
            p->flags = flags;
        }
    }
}
