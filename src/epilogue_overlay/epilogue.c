#include "common.h"
#include "game/main.h"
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
/* the 2D scene engine's shared functions (src/scene2d/scene2d.inc.c), this overlay's own copy: Epilogue_<name> */
#define SCENE2D(name) Epilogue_##name
#define SCENE2D_HEADER gEpilogueScene
#define SCENE2D_SLOTS gEpilogueSlots
#include "../scene2d/scene2d.inc.c"
/* The scene's slots drawn in one pass (1: those whose flags have SCENE2D_CUE_BACKGROUND; 0: the others; any other
 * value: all), in the order they spawned (spawnNumber: a later spawn on top). For each slot its cue's steps run
 * first (the Step functions; a step's flag is cleared when it returns nonzero), and while SCENE2D_CUE_HOLD2 holds
 * it the slot is not drawn. Its rectangle (Scene2DRect) is clipped to the box Epilogue_Init sets (x 10 to 310,
 * y 1 to 224: the four words 10, 1, 300, 223), skipped when it lies wholly outside the box or overhangs it on all
 * four sides, and drawn from its image, at its fade's level while a fade runs, else at full alpha and brightness. */
void Epilogue_DrawScene(s32 pass) {
    s32 i;
    Scene2DRect rect;
    s32 k;
    Scene2DSlot* p;
    s32 slot;
    s32 flags;
    s32 fade;
    s32 fadeDone;
    s32 j;
#ifdef MATCHING_HACK_IDO
    s32 pad[2];   /* unused: frame space no value of the code holds (5 to 8 bytes here match) */
#endif
    Scene2DOrder order[SCENE2D_SLOT_COUNT];
    Scene2DOrder swap;

    for (i = 0; i < SCENE2D_SLOT_COUNT; i++) {
        order[i].slot = i;
        order[i].spawnNumber = gEpilogueSlots[i].spawnNumber;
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
    gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
    gDPSetTextureFilter(gDisplayListHead++, G_TF_POINT);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
    for (k = 0; k < SCENE2D_SLOT_COUNT; k++) {
        slot = order[k].slot;
        p = &gEpilogueSlots[slot];
        fadeDone = 0;
        fade = 0;
        if (!(p->flags & SCENE2D_SLOT_USED)) {
            continue;
        }
        if (pass == 1) {
            if (!(p->flags & SCENE2D_CUE_BACKGROUND)) {
                continue;
            }
        } else if (pass == 0) {
            if (p->flags & SCENE2D_CUE_BACKGROUND) {
                continue;
            }
        }
        flags = p->flags;
        if ((flags & SCENE2D_CUE_MOVE) && Epilogue_StepMove(slot, flags)) {
            flags &= ~SCENE2D_CUE_MOVE;
        }
        if ((flags & SCENE2D_CUE_MOVE_X) && Epilogue_StepMoveX(slot, flags)) {
            flags &= ~SCENE2D_CUE_MOVE_X;
        }
        if ((flags & SCENE2D_CUE_MOVE_Y) && Epilogue_StepMoveY(slot, flags)) {
            flags &= ~SCENE2D_CUE_MOVE_Y;
        }
        rect.x = p->x;
        rect.y = p->y;
        rect.s = p->s;
        rect.t = p->t;
        rect.w = p->w;
        rect.h = p->h;
        rect.tileW = p->w;
        rect.tileH = p->h;
        rect.dsdx = 0x400;
        rect.dtdy = 0x400;
        rect.sFixed = rect.s << 5;
        rect.tFixed = rect.t << 5;
        if ((flags & SCENE2D_CUE_GROW) && Epilogue_StepGrow(slot, flags, &rect)) {
            flags &= ~(SCENE2D_CUE_GROW | SCENE2D_CUE_GROW_X);
        }
        if ((flags & SCENE2D_CUE_SHRINK) && Epilogue_StepShrink(slot, flags, &rect)) {
            flags &= ~(SCENE2D_CUE_SHRINK | SCENE2D_CUE_SHRINK_X);
        }
        if (flags & SCENE2D_CUE_FADE_IN) {
            fade = SCENE2D_CUE_FADE_IN;
            if (Epilogue_StepFadeAlpha(slot, 0)) {
                flags &= ~SCENE2D_CUE_FADE_IN;
                fadeDone = 1;
            }
        }
        if (flags & SCENE2D_CUE_FADE_OUT) {
            fade |= SCENE2D_CUE_FADE_OUT;
            if (Epilogue_StepFadeAlpha(slot, 1)) {
                flags &= ~SCENE2D_CUE_FADE_OUT;
                fadeDone = 1;
            }
        }
        if (flags & SCENE2D_CUE_LIGHT_IN) {
            fade |= SCENE2D_CUE_LIGHT_IN;
            if (Epilogue_StepFadeLight(slot, 0)) {
                flags &= ~SCENE2D_CUE_LIGHT_IN;
                fadeDone = 1;
            }
        }
        if (flags & SCENE2D_CUE_LIGHT_OUT) {
            fade |= SCENE2D_CUE_LIGHT_OUT;
            if (Epilogue_StepFadeLight(slot, 1)) {
                flags &= ~SCENE2D_CUE_LIGHT_OUT;
                fadeDone = 1;
            }
        }
        if ((flags & SCENE2D_CUE_HOLD) && Epilogue_StepHold(slot)) {
            flags &= ~SCENE2D_CUE_HOLD;
        }
        if (flags & SCENE2D_CUE_HOLD2) {
            if (Epilogue_StepHold(slot)) {
                flags &= ~SCENE2D_CUE_HOLD2;
            }
            p->flags = flags;
            continue;
        }
        if (rect.x < D_8022BB10 && rect.y < D_8022BB14 && D_8022BB10 + D_8022BB18 < rect.x + rect.w &&
            D_8022BB14 + D_8022BB1C < rect.y + rect.h) {
            p->flags = flags;
            continue;
        }
        if (rect.x + rect.w < D_8022BB10 || rect.y + rect.h < D_8022BB14) {
            p->flags = flags;
            continue;
        }
        if (D_8022BB10 + D_8022BB18 < rect.x || D_8022BB14 + D_8022BB1C < rect.y) {
            p->flags = flags;
            continue;
        }
        if (D_8022BB10 + D_8022BB18 < rect.x + rect.w) {
            rect.w = D_8022BB10 + D_8022BB18 - rect.x;
        }
        if (D_8022BB14 + D_8022BB1C < rect.y + rect.h) {
            rect.h = D_8022BB14 + D_8022BB1C - rect.y;
        }
        if (rect.x < D_8022BB10) {
            rect.w = rect.w + rect.x - D_8022BB10;
            rect.s = p->s;
            rect.sFixed = ((D_8022BB10 - rect.x) << 5) + rect.sFixed;
            rect.x = D_8022BB10;
        }
        /* NOTE: the slot's y here, where the left clip tests the rectangle's x: the original's code (the rectangle's y
         * compiles one instruction shorter); guess: a growth may have moved the rectangle's top */
        if (p->y < D_8022BB14) {
            rect.h = rect.h + rect.y - D_8022BB14;
            rect.t = p->t;
            rect.tFixed = ((D_8022BB14 - rect.y) << 5) + rect.tFixed;
            rect.y = D_8022BB14;
        }
        if (fade == 0) {
            rect.brightness = 0xFF;
            rect.alpha = 0xFF;
        } else if (fade & (SCENE2D_CUE_FADE_IN | SCENE2D_CUE_FADE_OUT)) {
            rect.brightness = 0xFF;
            rect.alpha = p->fadeLevel;
        } else if (fade & (SCENE2D_CUE_LIGHT_IN | SCENE2D_CUE_LIGHT_OUT)) {
            rect.brightness = p->fadeLevel;
            rect.alpha = 0xFF;
        }
        gDPPipeSync(gDisplayListHead++);
        if ((flags & (SCENE2D_CUE_FADE_IN | SCENE2D_CUE_FADE_OUT | SCENE2D_CUE_LIGHT_IN | SCENE2D_CUE_LIGHT_OUT)) ||
            fadeDone) {
            gSPDisplayList(gDisplayListHead++, gEpilogueCombineDL2);
            gDPSetEnvColor(gDisplayListHead++, rect.brightness, rect.brightness, rect.brightness, rect.alpha);
        } else {
            gSPDisplayList(gDisplayListHead++, gEpilogueCombineDL0);
        }
        gDPPipeSync(gDisplayListHead++);
        if (p->flags & (SCENE2D_CI8 | SCENE2D_CI4)) {
            if (p->flags & SCENE2D_CI8) {
                gDPLoadTLUT_pal256(gDisplayListHead++, p->palette);
                gDPLoadTextureTile(gDisplayListHead++, p->image, G_IM_FMT_CI, G_IM_SIZ_8b, p->imageWidth, 0, rect.s,
                                   rect.t, rect.s + rect.tileW - 1, rect.t + rect.tileH - 1, 0, 0, 0, 0, 0, 0, 0);
            } else if (p->flags & SCENE2D_CI4) {
                gDPLoadTLUT_pal16(gDisplayListHead++, 0, p->palette);
                gDPLoadTextureTile_4b(gDisplayListHead++, p->image, G_IM_FMT_CI, p->imageWidth, 0, rect.s, rect.t,
                                      rect.s + rect.tileW - 1, rect.t + rect.tileH - 1, 0, 0, 0, 0, 0, 0, 0);
            }
        } else {
            gDPSetTextureLUT(gDisplayListHead++, G_TT_NONE);
            gDPLoadTextureTile(gDisplayListHead++, p->image, G_IM_FMT_RGBA, G_IM_SIZ_16b, p->imageWidth, 0, rect.s,
                               rect.t, rect.s + rect.tileW - 1, rect.t + rect.tileH - 1, 0, 0, 0, 0, 0, 0, 0);
        }
        if (p->flags & (SCENE2D_FLIP_S | SCENE2D_FLIP_T)) {
            if (p->flags & SCENE2D_FLIP_S) {
                rect.dsdx = -0x400;
                gSPTextureRectangle(gDisplayListHead++, rect.x << 2, rect.y << 2, (rect.x + rect.w) << 2,
                                    (rect.y + rect.h) << 2, G_TX_RENDERTILE, (rect.s + rect.tileW - 1) << 5, rect.tFixed,
                                    rect.dsdx & 0xFFFF, rect.dtdy);
            } else {
                rect.dtdy = -0x400;
                gSPTextureRectangle(gDisplayListHead++, rect.x << 2, rect.y << 2, (rect.x + rect.w) << 2,
                                    (rect.y + rect.h) << 2, G_TX_RENDERTILE, rect.sFixed, (rect.t + rect.tileH - 1) << 5,
                                    rect.dsdx, rect.dtdy & 0xFFFF);
            }
        } else {
            gSPTextureRectangle(gDisplayListHead++, rect.x << 2, rect.y << 2, (rect.x + rect.w) << 2,
                                (rect.y + rect.h) << 2, G_TX_RENDERTILE, rect.sFixed, rect.tFixed, rect.dsdx, rect.dtdy);
        }
        if (fadeDone) {
            p->fadeLevel = 0xFF;
        }
        p->flags = flags;
    }
}
/* The backdrop behind the scene's end, read in outline only (Acranon's decompilation reads it as two 304-wide pictures
 * scrolled with wrap-around under two alpha fades): run each frame from the scene's frame 3960 with (1, 1218);
 * (0, n) resets it. Two fades (their levels floats, D_8020F6A4 and D_8020F6A8) timed by D_8020F6A0 (compared with
 * 9,900; at 10,530 the music's fade-out, StartMusicFadeOut(480)); 1 once both are done (D_8020F6B4 2). Still
 * assembly. */
#pragma GLOBAL_ASM("asm/nonmatchings/epilogue_overlay/epilogue/func_8020E9C8_E24F88.s")
