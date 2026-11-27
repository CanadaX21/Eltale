#include "common.h"
#include "game/intro.h"
#include "game/main.h"

/*
 * The splash and intro (game mode 4): the second of the overlay's two source files (intro.c describes the overlay).
 * Ten functions: the three splash screens Intro_Update calls (Intro_PlayLicenseSplash, Intro_PlayImagineerSplash,
 * Intro_PlayInteractiveSplash: one frame each, the fade stepped), the three helpers they call to draw their images,
 * and the four screens of the start-up checks Intro_Update calls: no controller (Intro_DrawNoController), a
 * Controller Pak without room for the game's note (Intro_ShowPakFull, until A or START), no Controller Pak
 * (Intro_AskNoPak) and something else in its place (Intro_AskOtherPak), the last two asking whether to play on
 * without saving.
 * Its .data is the images those functions draw, spans of the ROM read at build time
 * (as intro.c's); its .bss six bytes. The .bss is not cleared by the loader.
 */

/* ---- .data ---- */
GLOBAL_ASM(
.section .data
glabel D_80259250_E13430
.incbin "baserom.jp.z64", 0xE13430, 0x2D88
glabel D_8025BFD8_E161B8
.incbin "baserom.jp.z64", 0xE161B8, 0x208
glabel D_8025C1E0_E163C0
.incbin "baserom.jp.z64", 0xE163C0, 0x1118
glabel D_8025D2F8_E174D8
.incbin "baserom.jp.z64", 0xE174D8, 0x208
glabel D_8025D500_E176E0
.incbin "baserom.jp.z64", 0xE176E0, 0x2D88
glabel D_80260288_E1A468
.incbin "baserom.jp.z64", 0xE1A468, 0x208
glabel D_80260490_E1A670
.incbin "baserom.jp.z64", 0xE1A670, 0x1118
glabel D_802615A8_E1B788
.incbin "baserom.jp.z64", 0xE1B788, 0x208
glabel D_802617B0_E1B990
.incbin "baserom.jp.z64", 0xE1B990, 0x2D88
glabel D_80264538_E1E718
.incbin "baserom.jp.z64", 0xE1E718, 0x208
glabel D_80264740_E1E920
.incbin "baserom.jp.z64", 0xE1E920, 0x758
glabel D_80264E98_E1F078
.incbin "baserom.jp.z64", 0xE1F078, 0x208
glabel D_802650A0_E1F280
.incbin "baserom.jp.z64", 0xE1F280, 0x1FA8
glabel D_80267048_E21228
.incbin "baserom.jp.z64", 0xE21228, 0x208
glabel D_80267250_E21430
.incbin "baserom.jp.z64", 0xE21430, 0xDC8
glabel D_80268018_E221F8
.incbin "baserom.jp.z64", 0xE221F8, 0x208
glabel D_80268220_E22400
.incbin "baserom.jp.z64", 0xE22400, 0x60
glabel D_80268280_E22460
.incbin "baserom.jp.z64", 0xE22460, 0x200
)

/* ---- .bss (not cleared by the loader) ---- */
s8 D_80277080_E31260;            /* this and the next two: Intro_AskNoPak */
s8 D_80277081_E31261;
s8 D_80277082_E31262;
s8 D_80277083_E31263;            /* this and the next two: Intro_AskOtherPak */
s8 D_80277084_E31264;
s8 D_80277085_E31265;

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
/* "Licensed by NINTENDO" (CI4, 208 x 18) drawn at (60, 111) in two strips of 9 rows, with the combiner its caller set.
 * Still assembly. */
#pragma GLOBAL_ASM("asm/nonmatchings/intro_overlay/intro_screens/Intro_DrawLicenseText.s")
/* The Imagineer logo (CI4, 176 x 92) drawn in strips, with the combiner its caller set. Still assembly. */
#pragma GLOBAL_ASM("asm/nonmatchings/intro_overlay/intro_screens/Intro_DrawImagineerLogo.s")
/* "imagineer INTERACTIVE" (CI4, 176 x 40) drawn in strips, with the combiner its caller set. Still assembly. */
#pragma GLOBAL_ASM("asm/nonmatchings/intro_overlay/intro_screens/Intro_DrawInteractiveLogo.s")
/* "No Controller Pak is connected. You can play on, but you cannot save game data. Is that OK? Yes / No" (CI4,
 * 208 x 112) and the request to turn the power off, connect a Controller Pak and turn it on again (208 x 42), a choice
 * made with the stick and A, Z or START, B read too (its state D_80212258 to D_80212260 and D_80277080 to
 * D_80277082); Intro_Update goes on once it returns nonzero. Still assembly. */
#pragma GLOBAL_ASM("asm/nonmatchings/intro_overlay/intro_screens/Intro_AskNoPak.s")
/* "Turn off the power and connect a controller" (CI4, 208 x 42). Still assembly. */
#pragma GLOBAL_ASM("asm/nonmatchings/intro_overlay/intro_screens/Intro_DrawNoController.s")
/* "The Controller Pak does not have enough free space: this game's data needs 1 note and 2 pages; erase data you do
 * not need in the Controller Pak menu" (CI4, 208 x 112); nonzero once A or START is pressed. Still assembly. */
#pragma GLOBAL_ASM("asm/nonmatchings/intro_overlay/intro_screens/Intro_ShowPakFull.s")
/* "Something other than a Controller Pak is connected. You can play on, but you cannot save game data. Is that OK?
 * Yes / No" (CI4, 208 x 112) and the request to turn the power off, connect a Controller Pak and turn it on again
 * (208 x 42), a choice made with the stick and A, Z or START, B read too (its state D_80212264 to D_8021226C and
 * D_80277083 to D_80277085); Intro_Update goes on once it returns nonzero. Still assembly. */
#pragma GLOBAL_ASM("asm/nonmatchings/intro_overlay/intro_screens/Intro_AskOtherPak.s")
