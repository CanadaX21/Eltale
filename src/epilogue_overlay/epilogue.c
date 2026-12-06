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

/* ---- .data ---- */
u32 gEpilogueList = 0;  /* the sprite list playing */
s32 gEpilogueListSpawned = 0;  /* every sprite of the list playing has spawned */
#ifndef NON_MATCHING
/* Epilogue_Update's static and the backdrop's (func_8020E9C8_E24F88's) in the original, after the file's other .data
 * as IDO places a function's statics; here their assembly's, the non-matching build's C holding them. */
s32 gEpilogueListIndex = 0;  /* which of the two display lists this frame builds (Epilogue_Update) */
RawWord D_8020F69C_E25C5C[] = { 0x46FFFE00 };  /* the backdrop's scroll, an f32 (32767.0) */
RawWord D_8020F6A0_E25C60[] = { 0x00000000 };  /* its frame count */
RawWord D_8020F6A4_E25C64[] = { 0x00000000 };  /* the first picture's fade level, an f32 */
RawWord D_8020F6A8_E25C68[] = { 0x00000000 };  /* the second picture's, an f32 */
RawWord D_8020F6AC_E25C6C[] = { 0x01000000 };  /* the first picture's fade mode, a u8 (1) at the start of its word */
RawWord D_8020F6B0_E25C70[] = { 0x00000000 };  /* the second picture's, a u8 */
RawWord D_8020F6B4_E25C74[] = { 0x00000000 };  /* its state, a u8 */
#endif

/* ---- .bss (not cleared by the loader) ---- */
s32 D_8022BB10;
s32 D_8022BB14;
s32 D_8022BB18;
s32 D_8022BB1C;
u32 gEpilogueSceneFrame;  /* the frames since the scene started (func_8020E9C8_E24F88 runs from frame 3960) */
s32 gEpilogueSpawnCount;  /* the sprites spawned so far, each slot keeping its number */
s32 gEpilogueSceneStarted;  /* set on the scene's first frame (Epilogue_Init clears it) */
u32 gEpilogueNextSprite;  /* the list's next sprite to spawn */
u32 gEpilogueAnchor;  /* the last sprite spawned with a delay, the leader of a group (0 until then) */
s32 gEpilogueSpawnTimer;  /* the frames since the last spawn (each sprite waits its delay) */
Scene2DSlot gEpilogueSlots[150];  /* the shared code indexes it by 0x50 (its +0x34 and slot 1 addressed too); 150 to the next object, as the intro's */
Gfx gEpilogueDisplayLists[2][2500];  /* the frames' two display lists, used in turn (Epilogue_Update) */
Gfx* gEpilogueSavedListHead;  /* main's display-list head while the frame builds its own */
#ifndef NON_MATCHING
s32 gEpilogueFrameCount;  /* counted with the scene's frames (cleared on its first), read by no other code: in the
                             original Epilogue_PlayScene's static, here its assembly's (NON_MATCHING's C holds it) */
#endif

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
 * result: 0 once the scene has ended (BuildFrame: on to the staff credits). Assembly in the original build; the non-matching configuration compiles the equivalent C below. */
#ifdef NON_MATCHING
/* Equivalent C: it compiles to the original's instructions. The original build keeps the assembly because this
 * function's static, the list index, lies before the backdrop's statics (IDO places a function's statics after the
 * file's other .data, in function order), which only the backdrop in C can hold. */
s32 Epilogue_Update(void) {
    static s32 listIndex = 0;   /* which of the two display lists this frame builds */
    s32 ret;

    listIndex = (listIndex + 1) & 1;
    gEpilogueSavedListHead = gDisplayListHead;
    gDisplayListHead = gEpilogueDisplayLists[listIndex];
    gSPDisplayList(gDisplayListHead++, gEpilogueSetupDL);
    ret = Epilogue_PlayScene();
    gSPEndDisplayList(gDisplayListHead++);
    gDisplayListHead = gEpilogueSavedListHead;
    gSPDisplayList(gDisplayListHead++, gEpilogueDisplayLists[listIndex]);
    return ret;
}
#else
#pragma GLOBAL_ASM("asm/nonmatchings/epilogue_overlay/epilogue/Epilogue_Update.s")
#endif
/* One frame of the scene: the list's next sprites spawned into free slots once gEpilogueSpawnTimer reaches their
 * delay (a delay of 0: in the same frame, a member of the group gEpilogueAnchor leads, whose moves keep its offset from
 * the leader); the scene drawn in two passes (the background, then the rest; from the scene's frame 3960 on,
 * func_8020E9C8_E24F88(1, 1218) between them); then each shown sprite moved on to its next cue once all its steps have
 * run, its slot cleared after its last cue. The next list once every sprite of this one has spawned and every slot is
 * free. 1 while the scene plays, 0 once its last list has played. Assembly in the original build; the non-matching configuration compiles the equivalent C below. */
#ifdef NON_MATCHING
/* Equivalent C: the original build keeps the assembly. It compiles to the original's 426 instructions with two
 * differences of register use: the loop's slot pointer and index take each other's saved registers, and the list
 * index's address is kept in a register for the end, where the original forms it at each use. */
s32 Epilogue_PlayScene(void) {
    Scene2DSprite* sprites;
    Scene2DCue* cues;
    u32 list;
    Scene2DSlot* p;
    s32 slot;
    s32 dx;
    s32 dy;
    s32 i;
    u32 idx;
    s32 flags;
    static s32 sFrameCount;   /* counted with the scene's frames, read by no code */

    if (gEpilogueSceneStarted == 0) {
        sFrameCount = 0;
        gEpilogueSceneFrame = 0;
        gEpilogueSceneStarted = 1;
    }
    gEpilogueSceneFrame++;
    sFrameCount++;
    gEpilogueSpawnTimer++;
    if (gEpilogueSpawnTimer >= gEpilogueScene.lists[gEpilogueList].sprites[gEpilogueNextSprite].delay &&
        gEpilogueScene.lists[gEpilogueList].sprites[gEpilogueNextSprite].slot == -1 && gEpilogueListSpawned == 0) {
        do {
            slot = Epilogue_FindFreeSlot();
            if (slot == -1) {
                break;
            }
            sprites = gEpilogueScene.lists[gEpilogueList].sprites;
            sprites[gEpilogueNextSprite].cue = 0;
            sprites[gEpilogueNextSprite].slot = slot;
            cues = gEpilogueCueLists[sprites[gEpilogueNextSprite].cueList].cues;
            Epilogue_SpawnSlot(slot,
                               SCENE2D_SLOT_USED | sprites[gEpilogueNextSprite].flags |
                                   cues[sprites[gEpilogueNextSprite].cue].flags,
                               sprites[gEpilogueNextSprite].x, sprites[gEpilogueNextSprite].y,
                               sprites[gEpilogueNextSprite].s, sprites[gEpilogueNextSprite].t,
                               sprites[gEpilogueNextSprite].w, sprites[gEpilogueNextSprite].h,
                               sprites[gEpilogueNextSprite].imageWidth, sprites[gEpilogueNextSprite].imageHeight,
                               sprites[gEpilogueNextSprite].image, sprites[gEpilogueNextSprite].palette,
                               cues[sprites[gEpilogueNextSprite].cue].frames, gEpilogueSpawnCount);
            gEpilogueSpawnCount++;
            if (sprites[gEpilogueNextSprite].delay == 0) {
                sprites[gEpilogueNextSprite].anchor = gEpilogueAnchor;
            } else {
                gEpilogueAnchor = gEpilogueNextSprite;
            }
            if (cues[sprites[gEpilogueNextSprite].cue].flags & (SCENE2D_CUE_MOVE | SCENE2D_CUE_MOVE_X | SCENE2D_CUE_MOVE_Y)) {
                if (sprites[gEpilogueNextSprite].delay == 0) {
                    dx = sprites[gEpilogueNextSprite].x - sprites[gEpilogueAnchor].x;
                    dy = sprites[gEpilogueNextSprite].y - sprites[gEpilogueAnchor].y;
                } else {
                    dx = 0;
                    dy = 0;
                }
                Epilogue_SetSlotMove(slot, cues[sprites[gEpilogueNextSprite].cue].x + dx,
                                     cues[sprites[gEpilogueNextSprite].cue].y + dy);
            }
            if (cues[sprites[gEpilogueNextSprite].cue].flags & SCENE2D_CUE_HOLD) {
                Epilogue_ClearHold(slot);
            }
            if (cues[sprites[gEpilogueNextSprite].cue].flags & (SCENE2D_CUE_GROW | SCENE2D_CUE_SHRINK)) {
                Epilogue_SetSlotEdges(slot);
            }
            gEpilogueNextSprite++;
            if (gEpilogueNextSprite >= gEpilogueScene.lists[gEpilogueList].count) {
                gEpilogueNextSprite = 0;
                gEpilogueListSpawned = 1;
                gEpilogueSpawnTimer = 0;
                break;
            }
            gEpilogueSpawnTimer = 0;
        } while (sprites[gEpilogueNextSprite].delay == 0);
    }
    Epilogue_DrawScene(1);
    if (gEpilogueSceneFrame >= 3960) {
        func_8020E9C8_E24F88(1, 1218);
    }
    Epilogue_DrawScene(0);
    for (i = 0, p = gEpilogueSlots; i < SCENE2D_SLOT_COUNT; i++, p++) {
        if (p->flags & SCENE2D_SLOT_USED) {
            idx = Epilogue_FindSprite(i, &list);
            if (idx != -1) {
                flags = p->flags;
                sprites = gEpilogueScene.lists[list].sprites;
                cues = gEpilogueCueLists[sprites[idx].cueList].cues;
                if (flags & SCENE2D_CUE_BACKGROUND) {
                    flags &= ~SCENE2D_CUE_BACKGROUND;
                }
                if (!(cues[sprites[idx].cue].flags & flags)) {
                    sprites[idx].cue++;
                    if (sprites[idx].cue >= gEpilogueCueLists[sprites[idx].cueList].count) {
                        Epilogue_ClearSlot(i);
                        sprites[idx].slot = -1;
                    } else {
                        p->flags &= ~SCENE2D_CUE_BACKGROUND;
                        p->flags |= cues[sprites[idx].cue].flags;
                        p->cueFrames = cues[sprites[idx].cue].frames;
                        if (cues[sprites[idx].cue].flags & (SCENE2D_CUE_MOVE | SCENE2D_CUE_MOVE_X | SCENE2D_CUE_MOVE_Y)) {
                            if (sprites[idx].delay == 0) {
                                dx = sprites[idx].x - sprites[(s32)sprites[idx].anchor].x;
                                dy = sprites[idx].y - sprites[(s32)sprites[idx].anchor].y;
                            } else {
                                dx = 0;
                                dy = 0;
                            }
                            Epilogue_SetSlotMove(i, cues[sprites[idx].cue].x + dx, cues[sprites[idx].cue].y + dy);
                        }
                        if (cues[sprites[idx].cue].flags & SCENE2D_CUE_HOLD) {
                            Epilogue_ClearHold(i);
                        }
                        if (cues[sprites[idx].cue].flags & (SCENE2D_CUE_GROW | SCENE2D_CUE_SHRINK)) {
                            Epilogue_SetSlotEdges(i);
                        }
                    }
                }
            }
        }
    }
    if (Epilogue_CountUsedSlots() == 0 && gEpilogueListSpawned != 0) {
        gEpilogueListSpawned = 0;
        gEpilogueList++;
        if (gEpilogueList >= gEpilogueScene.listCount) {
            gEpilogueList = 0;
            return 0;
        }
    }
    return 1;
}
#else
#pragma GLOBAL_ASM("asm/nonmatchings/epilogue_overlay/epilogue/Epilogue_PlayScene.s")
#endif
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
/* The backdrop behind the scene's end: two pictures of its table (entries picture and picture + 1), each drawn as 37
 * strips of 6 rows, 304 texels wide with wrap-around at the scroll, under two alpha fades; run each frame from the
 * scene's frame 3960 with (1, 1218), and (0, n) resets it. The table holds one entry, so that call reads entries 1
 * and 2 past it. The first picture fades in and, from its frame 9,900, out; the second fades in from there and out
 * from 10,530, where the music's fade-out starts (StartMusicFadeOut(480)); the scroll moves width / scrollFrames
 * texels a frame from frame 240 to 9,960. 1 once the second picture has faded out, else 0. In play it never runs: the
 * scene ends at its frame 3,571, when the last of its sprites has played its last cue, before the first call. Called,
 * it would read the painting palette's first 32 bytes as entries 1 and 2 of its one-entry table, and the width they
 * give (0xF7AFF7A7) would scroll the pictures out of the 32-bit range by the scene's frame 4,829, where the scroll's
 * conversion to an integer is out of range. Assembly in the original build; the non-matching configuration compiles
 * the equivalent C below. */
#ifdef NON_MATCHING
/* Equivalent C: Acranon's form without two constructs that act only on the register allocation (the picture's
 * fourth word read into a local nothing uses, and the two pictures' scroll positions summed into a local nothing
 * uses, which IDO removes only after allocating): 817 instructions where the original has 815, its saved registers
 * given out differently. */
s32 func_8020E9C8_E24F88(s32 picture, s32 scrollFrames) {
    f32 delta;
    s32 i;
    s32 x;
    u16* tlut;
    u8* img;
    u32 width;
    static f32 sScroll = 32767.0f;    /* the pictures' scroll, in texels */
    static s32 sFrame = 0;            /* the frames since the backdrop started */
    static f32 sFirstAlpha = 0.0f;    /* the first picture's fade level */
    static f32 sSecondAlpha = 0.0f;   /* the second picture's */
    static u8 sFirstFade = 1;         /* the first picture's fade: 0 none, 1 in, 2 out */
    static u8 sSecondFade = 0;        /* the second picture's */
    static u8 sDone = 0;              /* 1 once the scroll has stopped, 2 once the second picture has faded out */

    if (picture == 0) {
        sScroll = 32767.0f;
        sDone = 0;
        return 0;
    }
    if (sDone == 2) {
        return 1;
    }
    gDPPipeSync(gDisplayListHead++);
    gDPSetRenderMode(gDisplayListHead++, G_RM_AA_XLU_SURF, G_RM_AA_XLU_SURF2);
    gSPDisplayList(gDisplayListHead++, gEpilogueCombineDL1);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
    if (sFrame == 0x26AC) {
        sFirstFade = 2;
        sSecondFade = 1;
    } else if (sFrame == 10530.0) {
        sSecondFade = 2;
        StartMusicFadeOut(0x1E0);
    }
    switch (sFirstFade) {
        case 0:
            delta = 0.0f;
            break;
        case 1:
            delta = 1.0666667f;
            break;
        case 2:
            delta = -0.7111111f;
            break;
        default:
            delta = 0.0f;
            break;
    }
    sFirstAlpha += delta;
    if (sFirstAlpha > 255.0f) {
        sFirstAlpha = 255.0f;
        sFirstFade = 0;
    } else if (sFirstAlpha <= 0.0f) {
        sFirstAlpha = 0.0f;
        sFirstFade = 0;
    }
    if (sFrame < 0x2814) {
        gDPPipeSync(gDisplayListHead++);
        gDPSetEnvColor(gDisplayListHead++, 255, 255, 255, (s32) sFirstAlpha);
        width = D_80210800_E26DC0[picture].width;
        tlut = D_80210800_E26DC0[picture].palette;
        img = D_80210800_E26DC0[picture].image;
        gDPLoadTLUT_pal256(gDisplayListHead++, tlut);
        for (i = 0; i < 37; i++) {
            x = (s32) sScroll % width;
            gDPLoadTextureTile(gDisplayListHead++, img, G_IM_FMT_CI, G_IM_SIZ_8b, width, 0, x, (i * 6), 303, (i * 6) + 5, 0, 0, 0, 0, 0, 0, 0);
            gSPTextureRectangle(gDisplayListHead++, 0, (i * 6) << 2, (304 - x) << 2, ((i * 6) + 6) << 2, G_TX_RENDERTILE, x << 5, (i * 6) << 5, 0x400, 0x400);
            gDPLoadTextureTile(gDisplayListHead++, img, G_IM_FMT_CI, G_IM_SIZ_8b, width, 0, 0, (i * 6), x - 1, (i * 6) + 5, 0, 0, 0, 0, 0, 0, 0);
            gSPTextureRectangle(gDisplayListHead++, (304 - x) << 2, (i * 6) << 2, 304 << 2, ((i * 6) + 6) << 2, G_TX_RENDERTILE, 0, (i * 6) << 5, 0x400, 0x400);
        }
    }
    switch (sSecondFade) {
        case 0:
            delta = 0.0f;
            break;
        case 1:
            delta = 0.7111111f;
            break;
        case 2:
            delta = -0.42666668f;
            break;
        default:
            delta = 0.0f;
            break;
    }
    sSecondAlpha += delta;
    if (sSecondAlpha > 255.0f) {
        sSecondAlpha = 255.0f;
        sSecondFade = 0;
    } else if (sSecondAlpha <= 0.0f) {
        sSecondAlpha = 0.0f;
        sSecondFade = 0;
        if (sDone == 1) {
            sDone = 2;
        }
    }
    if (sFrame >= 0x26AC) {
        gDPPipeSync(gDisplayListHead++);
        gDPSetEnvColor(gDisplayListHead++, 255, 255, 255, (s32) sSecondAlpha);
        width = D_80210800_E26DC0[picture + 1].width;
        tlut = D_80210800_E26DC0[picture + 1].palette;
        img = D_80210800_E26DC0[picture + 1].image;
        gDPLoadTLUT_pal256(gDisplayListHead++, tlut);
        for (i = 0; i < 37; i++) {
            x = (s32) sScroll % width;
            gDPLoadTextureTile(gDisplayListHead++, img, G_IM_FMT_CI, G_IM_SIZ_8b, width, 0, x, (i * 6), 303, (i * 6) + 5, 0, 0, 0, 0, 0, 0, 0);
            gSPTextureRectangle(gDisplayListHead++, 0, (i * 6) << 2, (304 - x) << 2, ((i * 6) + 6) << 2, G_TX_RENDERTILE, x << 5, (i * 6) << 5, 0x400, 0x400);
            gDPLoadTextureTile(gDisplayListHead++, img, G_IM_FMT_CI, G_IM_SIZ_8b, width, 0, 0, (i * 6), x - 1, (i * 6) + 5, 0, 0, 0, 0, 0, 0, 0);
            gSPTextureRectangle(gDisplayListHead++, (304 - x) << 2, (i * 6) << 2, 304 << 2, ((i * 6) + 6) << 2, G_TX_RENDERTILE, 0, (i * 6) << 5, 0x400, 0x400);
        }
    }
    sFrame++;
    if ((sFrame >= 240.0) && (sFrame < 0x26E8)) {
        sScroll -= (f32) width / (f32) scrollFrames;
    } else if (sFrame == 0x26E8) {
        sDone = 1;
    }
    return 0;
}
#else
#pragma GLOBAL_ASM("asm/nonmatchings/epilogue_overlay/epilogue/func_8020E9C8_E24F88.s")
#endif
