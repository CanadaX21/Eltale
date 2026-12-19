/* The splash and intro: the three splash screens, and the screens of the start-up checks. (docs/PRESENTATION.md)
 *
 * The second of the overlay's two files of code (intro.c describes the overlay).
 * Ten functions: the three splash screens Intro_Update calls (Intro_PlayLicenseSplash, Intro_PlayImagineerSplash,
 * Intro_PlayInteractiveSplash: one frame each, the fade stepped), the three helpers they call to draw their images,
 * and the four screens of the start-up checks Intro_Update calls: no controller (Intro_DrawNoController), a
 * Controller Pak without room for the game's note (Intro_ShowPakFull, until A or START), no Controller Pak
 * (Intro_AskNoPak) and something else in its place (Intro_AskOtherPak), the last two asking whether to play on
 * without saving.
 * Its .data: the splash screens' fade and the two question screens' state; the images its functions draw are
 * intro_data.c's. Its .bss six bytes. The .bss is not cleared by the loader.
 */
#include "common.h"
#include "cutscenes/intro/intro.h"
#include "system/main.h"
#include "system/controller.h"

/* ---- .data ---- */
s32 gIntroFadeAlpha = 0;  /* a splash screen's alpha, 0 to 255 */
s32 gIntroFadePhase = 0;  /* a splash screen's fade (0 in, 1 held, 2 out) */
/* The two question screens' state: in the original each function's own statics (as statics IDO keeps a new value
 * in a register and tests it there, as the original does; as variables of the file it reloads them), here the
 * file's in the original build, where the two functions are assembly; the non-matching build's C holds them. */
#ifndef NON_MATCHING
u8 sNoPakPage = 0;   /* Intro_AskNoPak: 0 the question, 1 the request to connect a Controller Pak */
s8 sNoPakRow = 0;   /* a row the stick moves up and down; nothing draws it */
s8 sNoPakChoice = 0;   /* the answer, where the cursor stands */
u8 sOtherPakPage = 0;   /* Intro_AskOtherPak: the same three */
s8 sOtherPakRow = 0;
s8 sOtherPakChoice = 0;
#endif

/* ---- .bss (not cleared by the loader) ---- */
#ifndef NON_MATCHING
s8 sNoPakLastDir;   /* Intro_AskNoPak: the stick's directions last frame */
s8 sNoPakRowStep;   /* this and the next: the two steps last made; no code reads them */
s8 sNoPakChoiceStep;
s8 sOtherPakLastDir;   /* Intro_AskOtherPak: the same three */
s8 sOtherPakRowStep;
s8 sOtherPakChoiceStep;
#endif

/* one frame of the "Licensed by NINTENDO" screen (Intro_Update's step 0, which the step's first value, 1, skips: as
 * read from the code the screen is never shown): its image drawn at the fade's alpha, the step's timer counted down,
 * then the fade stepped: in by 16 a frame, held 90 frames, out by 16 a frame; once it is out, the phase and the timer
 * are back at 0, which tells Intro_Update the screen is over */
void Intro_PlayLicenseSplash(void) {
    gSPDisplayList(gDisplayListHead++, gIntroSetupDL);
    gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
    gDPSetCombineLERP(gDisplayListHead++, 0, 0, 0, TEXEL0, 0, 0, 0, ENVIRONMENT, 0, 0, 0, TEXEL0, 0, 0, 0, ENVIRONMENT);
    gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, gIntroFadeAlpha);
    Intro_DrawLicenseText();
    gIntroTimer--;
    switch (gIntroFadePhase) {
        case 0:
            gIntroFadeAlpha += 16;
            if (gIntroFadeAlpha >= 256) {
                gIntroFadeAlpha = 255;
                gIntroFadePhase++;
                gIntroTimer = 90;
            }
            break;
        case 1:
            if (gIntroTimer == 0) {
                gIntroFadePhase++;
                gIntroTimer = 32;
            }
            break;
        case 2:
            gIntroFadeAlpha -= 16;
            if (gIntroFadeAlpha < 0) {
                gIntroFadeAlpha = 0;
                gIntroFadePhase = 0;
                gIntroTimer = 0;
            }
            break;
    }
}
/* one frame of the Imagineer logo (Intro_Update's step 1): its image drawn at the fade's alpha, the step's timer
 * counted down, then the fade stepped: in by 8 a frame, held 100 frames, out by 8 a frame; once it is out, the phase
 * and the timer are back at 0, which tells Intro_Update the screen is over */
void Intro_PlayImagineerSplash(void) {
    gSPDisplayList(gDisplayListHead++, gIntroSetupDL);
    gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
    gDPSetCombineLERP(gDisplayListHead++, 0, 0, 0, TEXEL0, 0, 0, 0, ENVIRONMENT, 0, 0, 0, TEXEL0, 0, 0, 0, ENVIRONMENT);
    gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, gIntroFadeAlpha);
    Intro_DrawImagineerLogo();
    gIntroTimer--;
    switch (gIntroFadePhase) {
        case 0:
            gIntroFadeAlpha += 8;
            if (gIntroFadeAlpha >= 256) {
                gIntroFadeAlpha = 255;
                gIntroFadePhase++;
                gIntroTimer = 100;
            }
            break;
        case 1:
            if (gIntroTimer == 0) {
                gIntroFadePhase++;
                gIntroTimer = 32;
            }
            break;
        case 2:
            gIntroFadeAlpha -= 8;
            if (gIntroFadeAlpha < 0) {
                gIntroFadeAlpha = 0;
                gIntroFadePhase = 0;
                gIntroTimer = 0;
            }
            break;
    }
}
/* one frame of the "imagineer INTERACTIVE" screen (Intro_Update's step 2): its image drawn at the fade's alpha, the
 * step's timer counted down, then the fade stepped: in by 8 a frame, held 120 frames, out by 8 a frame; once it is out,
 * the phase and the timer are back at 0, which tells Intro_Update the screen is over */
void Intro_PlayInteractiveSplash(void) {
    gSPDisplayList(gDisplayListHead++, gIntroSetupDL);
    gDPSetCombineLERP(gDisplayListHead++, 0, 0, 0, TEXEL0, 0, 0, 0, ENVIRONMENT, 0, 0, 0, TEXEL0, 0, 0, 0, ENVIRONMENT);
    gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
    gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, gIntroFadeAlpha);
    Intro_DrawInteractiveLogo();
    gIntroTimer--;
    switch (gIntroFadePhase) {
        case 0:
            gIntroFadeAlpha += 8;
            if (gIntroFadeAlpha >= 256) {
                gIntroFadeAlpha = 255;
                gIntroFadePhase++;
                gIntroTimer = 120;
            }
            break;
        case 1:
            if (gIntroTimer == 0) {
                gIntroFadePhase++;
                gIntroTimer = 32;
            }
            break;
        case 2:
            gIntroFadeAlpha -= 8;
            if (gIntroFadeAlpha < 0) {
                gIntroFadeAlpha = 0;
                gIntroFadePhase = 0;
                gIntroTimer = 0;
            }
            break;
    }
}
/* "Licensed by NINTENDO" (CI4, 208 x 18) drawn at (60, 111) in two strips of 9 rows, with the combiner its caller set. */
void Intro_DrawLicenseText(void) {
    s32 i;

    gDPPipeSync(gDisplayListHead++);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
    gDPLoadTLUT_pal16(gDisplayListHead++, 0, gIntroLicenseTextPalette);
    /* until a strip's bottom edge (i * 9 + 120) reaches the text's last row, 138: two strips */
    for (i = 0; i * 9 + 120 != 138; i++) {
        gDPLoadTextureTile_4b(gDisplayListHead++, gIntroLicenseText, G_IM_FMT_CI, 208, 0, 0, i * 9, 200, i * 9 + 8, 0,
                              0, 0, 0, 0, 0, 0);
        gSPTextureRectangle(gDisplayListHead++, 60 << 2, (i * 9 + 111) << 2, 261 << 2, (i * 9 + 120) << 2,
                            G_TX_RENDERTILE, 0, (i * 9) << 5, 1 << 10, 1 << 10);
    }
}
/* The Imagineer logo (CI4, 176 x 92) drawn in strips, with the combiner its caller set. */
void Intro_DrawImagineerLogo(void) {
    s32 i;
    s32 x;
    s16 rx;

    gDPPipeSync(gDisplayListHead++);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
    gDPLoadTLUT_pal16(gDisplayListHead++, 0, gIntroImagineerLogoPalette);
    x = 0;
    i = 8;
    do {
        gDPLoadTextureTile_4b(gDisplayListHead++, gIntroImagineerLogo, G_IM_FMT_CI, 176, 0, x, 0, x + 19, 91, 0, 0, 0, 0,
                              0, 0, 0);
        rx = x + 75;
        gSPTextureRectangle(gDisplayListHead++, rx << 2, 73 << 2, (s16)(rx + 20) << 2, 165 << 2, G_TX_RENDERTILE, x << 5,
                            0, 1 << 10, 1 << 10);
        x += 20;
    } while (--i != 0);
    gDPLoadTextureTile_4b(gDisplayListHead++, gIntroImagineerLogo, G_IM_FMT_CI, 176, 0, x, 0, x + 7, 91, 0, 0, 0, 0, 0, 0,
                          0);
    rx = x + 75;
    gSPTextureRectangle(gDisplayListHead++, rx << 2, 73 << 2, (s16)(rx + 8) << 2, 165 << 2, G_TX_RENDERTILE, x << 5, 0,
                        1 << 10, 1 << 10);
}
/* "imagineer INTERACTIVE" (CI4, 176 x 40) drawn in strips, with the combiner its caller set. */
void Intro_DrawInteractiveLogo(void) {
    s32 i;
    s32 x;
    s16 rx;

    gDPPipeSync(gDisplayListHead++);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
    gDPLoadTLUT_pal16(gDisplayListHead++, 0, gIntroInteractiveLogoPalette);
    x = 0;
    i = 3;
    do {
        gDPLoadTextureTile_4b(gDisplayListHead++, gIntroInteractiveLogo, G_IM_FMT_CI, 176, 0, x, 0, x + 47, 39, 0, 0, 0, 0,
                              0, 0, 0);
        rx = x + 75;
        gSPTextureRectangle(gDisplayListHead++, rx << 2, 99 << 2, (s16)(rx + 48) << 2, 139 << 2, G_TX_RENDERTILE, x << 5,
                            0, 1 << 10, 1 << 10);
        x += 48;
    } while (--i != 0);
    gDPLoadTextureTile_4b(gDisplayListHead++, gIntroInteractiveLogo, G_IM_FMT_CI, 176, 0, x, 0, x + 23, 39, 0, 0, 0, 0, 0, 0,
                          0);
    rx = x + 75;
    gSPTextureRectangle(gDisplayListHead++, rx << 2, 99 << 2, (s16)(rx + 24) << 2, 139 << 2, G_TX_RENDERTILE, x << 5, 0,
                        1 << 10, 1 << 10);
}
/* "No Controller Pak is connected. You can play on, but you cannot save game data. Is that OK? Yes / No" (CI4,
 * 208 x 112) and the request to turn the power off, connect a Controller Pak and turn it on again (208 x 42), a choice
 * made with the stick and A, Z or START, B read too (its state: the sNoPak
 * variables); Intro_Update goes on once it returns nonzero. Assembly in the original build (the non-matching
 * configuration compiles the equivalent C below): its frame (0x170 bytes) holds two used
 * words, the result and, in its lowest local word, the image pointer, stored once and reloaded for every strip
 * (so, by IDO's rules, an array element or a structure member), with 304 unused bytes between them and 8 above
 * the result. Written with libultra's macros and its state as statics, the rest is ordinary C; no set of ordinary
 * locals gives that frame (pads for the unused words, with the pointer as a one-element array, give the original's
 * code: the array, unlike the pads, changes how the pointer is kept). */
#ifdef NON_MATCHING
/* Equivalent C: the original build keeps the assembly. Its code is the original's but for the frame: these
 * locals take 0x38 bytes where the original's 0x170 holds the image pointer in memory, reloaded for every strip,
 * and here the pointer stays in a register. Its state is its statics, as in the original: the page (the question,
 * or the request to connect a Controller Pak), a row the stick's up and down move (drawn by nothing), the answer
 * the stick's left and right move (the cursor's place), the stick's directions last frame, and the last two
 * steps (kept, read by nothing). */
s32 Intro_AskNoPak(void) {
    s32 ret = 0;
    u8* tex;
    s32 i;
    s8 dir;
    s8 pressed;
    s8 dRow;
    s8 dChoice;
    static u8 sNoPakPage = 0;
    static s8 sNoPakRow = 0;
    static s8 sNoPakChoice = 0;
    static s8 sNoPakLastDir;     /* read before any write on the question's first frame (the .bss is not cleared) */
    static s8 sNoPakRowStep;
    static s8 sNoPakChoiceStep;

    gSPDisplayList(gDisplayListHead++, gIntroSetupDL);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
    gDPSetCombineMode(gDisplayListHead++, G_CC_DECALRGBA, G_CC_DECALRGBA);
    gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
    dir = 0;
    if (gStickX > 20) {
        dir = 8;
    } else if (gStickX < -20) {
        dir = 4;
    }
    if (gStickY > 20) {
        dir |= 1;
    }
    if (gStickY < -20) {
        dir |= 2;
    }
    pressed = (dir ^ sNoPakLastDir) & dir;
    sNoPakLastDir = dir;
    dRow = 0;
    dChoice = 0;
    if (pressed & 1) {
        dRow = -1;
    }
    if (pressed & 2) {
        dRow = 1;
    }
    if (pressed & 4) {
        dChoice = -1;
    }
    if (pressed & 8) {
        dChoice = 1;
    }
    sNoPakRowStep = dRow;
    sNoPakRow += dRow;
    if (sNoPakRow < 0) {
        sNoPakRow = 0;
    } else if (sNoPakRow > 1) {
        sNoPakRow = 1;
    }
    sNoPakChoiceStep = dChoice;
    sNoPakChoice += dChoice;
    if (sNoPakChoice < 0) {
        sNoPakChoice = 0;
    } else if (sNoPakChoice > 1) {
        sNoPakChoice = 1;
    }
    switch (sNoPakPage) {
        case 0:
            gDPPipeSync(gDisplayListHead++);
            gDPLoadTLUT_pal16(gDisplayListHead++, 0, gIntroNoPakQuestionPalette);
            tex = gIntroNoPakQuestion;
            for (i = 0; i < 11; i++) {
                gDPLoadTextureTile_4b(gDisplayListHead++, tex, G_IM_FMT_CI, 208, 0, 0, i * 10, 199, i * 10 + 9, 0,
                                      0, 0, 0, 0, 0, 0);
                gSPTextureRectangle(gDisplayListHead++, 60 << 2, (i * 10 + 64) << 2, 260 << 2, (i * 10 + 74) << 2, G_TX_RENDERTILE,
                                    0, (i * 10) << 5, 1 << 10, 1 << 10);
            }
            gDPLoadTextureTile_4b(gDisplayListHead++, tex, G_IM_FMT_CI, 208, 0, 0, i * 10, 199, i * 10 + 1, 0, 0, 0, 0, 0, 0,
                                  0);
            gSPTextureRectangle(gDisplayListHead++, 60 << 2, (i * 10 + 64) << 2, 260 << 2, (i * 10 + 66) << 2, G_TX_RENDERTILE,
                                0, (i * 10) << 5, 1 << 10, 1 << 10);
            gDPPipeSync(gDisplayListHead++);
            gDPLoadTLUT_pal16(gDisplayListHead++, 0, gIntroCursorPalette);
            gDPLoadTextureTile_4b(gDisplayListHead++, gIntroCursor, G_IM_FMT_CI, 16, 0, 0, 0, 10, 10, 0, 0, 0, 0, 0, 0, 0);
            gSPTextureRectangle(gDisplayListHead++, (sNoPakChoice * 71 + 90) << 2, 157 << 2, (sNoPakChoice * 71 + 101) << 2, 168 << 2,
                                G_TX_RENDERTILE, 0, 0, 1 << 10, 1 << 10);
            if (gButtonsPressed & (A_BUTTON | Z_TRIG | START_BUTTON)) {
                if (sNoPakChoice == 1) {
                    sNoPakPage = 1;
                } else {
                    ret = 1;
                }
            }
            break;
        case 1:
            gDPPipeSync(gDisplayListHead++);
            gDPLoadTLUT_pal16(gDisplayListHead++, 0, gIntroInsertPakRequestPalette);
            tex = gIntroInsertPakRequest;
            for (i = 0; i < 4; i++) {
                gDPLoadTextureTile_4b(gDisplayListHead++, tex, G_IM_FMT_CI, 208, 0, 0, i * 10, 199, i * 10 + 9, 0,
                                      0, 0, 0, 0, 0, 0);
                gSPTextureRectangle(gDisplayListHead++, 60 << 2, (i * 10 + 99) << 2, 260 << 2, (i * 10 + 109) << 2, G_TX_RENDERTILE,
                                    0, (i * 10) << 5, 1 << 10, 1 << 10);
            }
            gDPLoadTextureTile_4b(gDisplayListHead++, tex, G_IM_FMT_CI, 208, 0, 0, i * 10, 199, i * 10 + 1, 0, 0, 0, 0, 0, 0,
                                  0);
            gSPTextureRectangle(gDisplayListHead++, 60 << 2, (i * 10 + 99) << 2, 260 << 2, (i * 10 + 101) << 2, G_TX_RENDERTILE,
                                0, (i * 10) << 5, 1 << 10, 1 << 10);
            if (gButtonsPressed & B_BUTTON) {
                sNoPakPage = 0;
            }
            break;
    }
    return ret;
}
#else
#pragma GLOBAL_ASM("asm/nonmatchings/cutscenes/intro/intro_screens/Intro_AskNoPak.s")
#endif
/* "Turn off the power and connect a controller" (CI4, 208 x 42). */
void Intro_DrawNoController(void) {
    s32 i;

    gSPDisplayList(gDisplayListHead++, gIntroSetupDL);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
    gDPSetCombineMode(gDisplayListHead++, G_CC_DECALRGBA, G_CC_DECALRGBA);
    gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
    gDPLoadTLUT_pal16(gDisplayListHead++, 0, gIntroNoControllerMessagePalette);
    for (i = 0; i < 4; i++) {
        gDPLoadTextureTile_4b(gDisplayListHead++, gIntroNoControllerMessage, G_IM_FMT_CI, 208, 0, 0, i * 10, 199, i * 10 + 9, 0,
                              0, 0, 0, 0, 0, 0);
        gSPTextureRectangle(gDisplayListHead++, 60 << 2, (i * 10 + 99) << 2, 260 << 2, (i * 10 + 109) << 2,
                            G_TX_RENDERTILE, 0, (i * 10) << 5, 1 << 10, 1 << 10);
    }
    gDPLoadTextureTile_4b(gDisplayListHead++, gIntroNoControllerMessage, G_IM_FMT_CI, 208, 0, 0, i * 10, 199, i * 10 + 1, 0, 0,
                          0, 0, 0, 0, 0);
    gSPTextureRectangle(gDisplayListHead++, 60 << 2, (i * 10 + 99) << 2, 260 << 2, (i * 10 + 101) << 2, G_TX_RENDERTILE,
                        0, (i * 10) << 5, 1 << 10, 1 << 10);
}
/* "The Controller Pak does not have enough free space: this game's data needs 1 note and 2 pages; erase data you do
 * not need in the Controller Pak menu" (CI4, 208 x 112); nonzero once A or START is pressed. */
s32 Intro_ShowPakFull(void) {
    s32 done = 0;
    s32 i;

    gSPDisplayList(gDisplayListHead++, gIntroSetupDL);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
    gDPSetCombineMode(gDisplayListHead++, G_CC_DECALRGBA, G_CC_DECALRGBA);
    gDPSetRenderMode(gDisplayListHead++, G_RM_OPA_SURF, G_RM_OPA_SURF2);
    gDPLoadTLUT_pal16(gDisplayListHead++, 0, gIntroPakFullMessagePalette);
    for (i = 0; i < 11; i++) {
        gDPLoadTextureTile_4b(gDisplayListHead++, gIntroPakFullMessage, G_IM_FMT_CI, 208, 0, 0, i * 10, 199, i * 10 + 9, 0,
                              0, 0, 0, 0, 0, 0);
        gSPTextureRectangle(gDisplayListHead++, 60 << 2, (i * 10 + 64) << 2, 260 << 2, (i * 10 + 74) << 2,
                            G_TX_RENDERTILE, 0, (i * 10) << 5, 1 << 10, 1 << 10);
    }
    gDPLoadTextureTile_4b(gDisplayListHead++, gIntroPakFullMessage, G_IM_FMT_CI, 208, 0, 0, i * 10, 199, i * 10 + 1, 0, 0,
                          0, 0, 0, 0, 0);
    gSPTextureRectangle(gDisplayListHead++, 60 << 2, (i * 10 + 64) << 2, 260 << 2, (i * 10 + 66) << 2, G_TX_RENDERTILE,
                        0, (i * 10) << 5, 1 << 10, 1 << 10);
    if (gButtonsPressed & (A_BUTTON | START_BUTTON)) {
        done = 1;
    }
    return done;
}
/* "Something other than a Controller Pak is connected. You can play on, but you cannot save game data. Is that OK?
 * Yes / No" (CI4, 208 x 112) and the request to turn the power off, connect a Controller Pak and turn it on again
 * (208 x 42), a choice made with the stick and A, Z or START, B read too (its state: the
 * sOtherPak variables); Intro_Update goes on once it returns nonzero. Assembly in the original build, for
 * Intro_AskNoPak's reason (its frame); the non-matching configuration compiles the equivalent C below. */
#ifdef NON_MATCHING
/* Equivalent C: the original build keeps the assembly. Its code is the original's but for the frame: these
 * locals take 0x38 bytes where the original's 0x170 holds the image pointer in memory, reloaded for every strip,
 * and here the pointer stays in a register. Its state is its statics, as in the original: the page (the question,
 * or the request to connect a Controller Pak), a row the stick's up and down move (drawn by nothing), the answer
 * the stick's left and right move (the cursor's place), the stick's directions last frame, and the last two
 * steps (kept, read by nothing). */
s32 Intro_AskOtherPak(void) {
    s32 ret = 0;
    u8* tex;
    s32 i;
    s8 dir;
    s8 pressed;
    s8 dRow;
    s8 dChoice;
    static u8 sOtherPakPage = 0;
    static s8 sOtherPakRow = 0;
    static s8 sOtherPakChoice = 0;
    static s8 sOtherPakLastDir;  /* read before any write on the question's first frame (the .bss is not cleared) */
    static s8 sOtherPakRowStep;
    static s8 sOtherPakChoiceStep;

    gSPDisplayList(gDisplayListHead++, gIntroSetupDL);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
    gDPSetCombineMode(gDisplayListHead++, G_CC_DECALRGBA, G_CC_DECALRGBA);
    gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
    dir = 0;
    if (gStickX > 20) {
        dir = 8;
    } else if (gStickX < -20) {
        dir = 4;
    }
    if (gStickY > 20) {
        dir |= 1;
    }
    if (gStickY < -20) {
        dir |= 2;
    }
    pressed = (dir ^ sOtherPakLastDir) & dir;
    sOtherPakLastDir = dir;
    dRow = 0;
    dChoice = 0;
    if (pressed & 1) {
        dRow = -1;
    }
    if (pressed & 2) {
        dRow = 1;
    }
    if (pressed & 4) {
        dChoice = -1;
    }
    if (pressed & 8) {
        dChoice = 1;
    }
    sOtherPakRowStep = dRow;
    sOtherPakRow += dRow;
    if (sOtherPakRow < 0) {
        sOtherPakRow = 0;
    } else if (sOtherPakRow > 1) {
        sOtherPakRow = 1;
    }
    sOtherPakChoiceStep = dChoice;
    sOtherPakChoice += dChoice;
    if (sOtherPakChoice < 0) {
        sOtherPakChoice = 0;
    } else if (sOtherPakChoice > 1) {
        sOtherPakChoice = 1;
    }
    switch (sOtherPakPage) {
        case 0:
            gDPPipeSync(gDisplayListHead++);
            gDPLoadTLUT_pal16(gDisplayListHead++, 0, gIntroOtherPakQuestionPalette);
            tex = gIntroOtherPakQuestion;
            for (i = 0; i < 11; i++) {
                gDPLoadTextureTile_4b(gDisplayListHead++, tex, G_IM_FMT_CI, 208, 0, 0, i * 10, 199, i * 10 + 9, 0,
                                      0, 0, 0, 0, 0, 0);
                gSPTextureRectangle(gDisplayListHead++, 60 << 2, (i * 10 + 64) << 2, 260 << 2, (i * 10 + 74) << 2, G_TX_RENDERTILE,
                                    0, (i * 10) << 5, 1 << 10, 1 << 10);
            }
            gDPLoadTextureTile_4b(gDisplayListHead++, tex, G_IM_FMT_CI, 208, 0, 0, i * 10, 199, i * 10 + 1, 0, 0, 0, 0, 0, 0,
                                  0);
            gSPTextureRectangle(gDisplayListHead++, 60 << 2, (i * 10 + 64) << 2, 260 << 2, (i * 10 + 66) << 2, G_TX_RENDERTILE,
                                0, (i * 10) << 5, 1 << 10, 1 << 10);
            gDPPipeSync(gDisplayListHead++);
            gDPLoadTLUT_pal16(gDisplayListHead++, 0, gIntroCursorPalette);
            gDPLoadTextureTile_4b(gDisplayListHead++, gIntroCursor, G_IM_FMT_CI, 16, 0, 0, 0, 10, 10, 0, 0, 0, 0, 0, 0, 0);
            gSPTextureRectangle(gDisplayListHead++, (sOtherPakChoice * 74 + 90) << 2, 157 << 2, (sOtherPakChoice * 74 + 101) << 2, 168 << 2,
                                G_TX_RENDERTILE, 0, 0, 1 << 10, 1 << 10);
            if (gButtonsPressed & (A_BUTTON | Z_TRIG | START_BUTTON)) {
                if (sOtherPakChoice == 1) {
                    sOtherPakPage = 1;
                } else {
                    ret = 1;
                }
            }
            break;
        case 1:
            gDPPipeSync(gDisplayListHead++);
            gDPLoadTLUT_pal16(gDisplayListHead++, 0, gIntroInsertPakRequestPalette);
            tex = gIntroInsertPakRequest;
            for (i = 0; i < 4; i++) {
                gDPLoadTextureTile_4b(gDisplayListHead++, tex, G_IM_FMT_CI, 208, 0, 0, i * 10, 199, i * 10 + 9, 0,
                                      0, 0, 0, 0, 0, 0);
                gSPTextureRectangle(gDisplayListHead++, 60 << 2, (i * 10 + 99) << 2, 260 << 2, (i * 10 + 109) << 2, G_TX_RENDERTILE,
                                    0, (i * 10) << 5, 1 << 10, 1 << 10);
            }
            gDPLoadTextureTile_4b(gDisplayListHead++, tex, G_IM_FMT_CI, 208, 0, 0, i * 10, 199, i * 10 + 1, 0, 0, 0, 0, 0, 0,
                                  0);
            gSPTextureRectangle(gDisplayListHead++, 60 << 2, (i * 10 + 99) << 2, 260 << 2, (i * 10 + 101) << 2, G_TX_RENDERTILE,
                                0, (i * 10) << 5, 1 << 10, 1 << 10);
            if (gButtonsPressed & B_BUTTON) {
                sOtherPakPage = 0;
            }
            break;
    }
    return ret;
}
#else
#pragma GLOBAL_ASM("asm/nonmatchings/cutscenes/intro/intro_screens/Intro_AskOtherPak.s")
#endif
