/*
 * The title screen's drawing, the second of the overlay's three source files (title_screen.c describes the overlay):
 * TitleScreen_DrawMenu (the background, the logo, the menu and its cursor, the messages of each menu state) and its
 * data: the display lists, the menu words' rectangles, the cursor and the drawing's state. The .bss is not cleared
 * by the loader (title_screen.c).
 */
#include "common.h"
#include "interface/title/title.h"
#include "audio/audio.h"
#include "system/controller.h"
#include "system/main.h"
#include "interface/message.h"
#include "interface/text.h"
#include "audio/sound_ids.h"
#include "interface/interface_data.h"
#include "interface/title/title_data.h"

/* ---- .data ---- */
s32 gTitleMenuStarted = 0; /* 0 until TitleScreen_DrawMenu first runs, which then sets its state up */

/* the screen's set-up */
Gfx gTitleSetupDL[] = {
    gsDPPipeSync(),
    gsDPSetCycleType(G_CYC_1CYCLE),
    gsSPClearGeometryMode(0xFFFFFFFF),
    gsSPSetGeometryMode(G_SHADE | G_SHADING_SMOOTH),
    gsSPTexture(0x8000, 0x8000, 0, G_TX_RENDERTILE, G_ON),
    gsDPSetTextureConvert(G_TC_FILT),
    gsDPSetTextureDetail(G_TD_SHARPEN),
    /* render-mode flags given to the alpha compare: only its two low bits (none) take effect */
    gsDPSetAlphaCompare(AA_EN | CVG_X_ALPHA | ALPHA_CVG_SEL | FORCE_BL | G_RM_PASS),
    gsDPSetTexturePersp(G_TP_NONE),
    gsDPSetTextureFilter(G_TF_POINT),
    gsSPEndDisplayList(),
};

Gfx gTitleOpaqueModeDL[] = {
    gsDPPipeSync(),
    gsDPSetRenderMode(G_RM_OPA_SURF, G_RM_OPA_SURF2),
    gsDPSetCombineMode(G_CC_DECALRGBA, G_CC_DECALRGBA),
    gsSPEndDisplayList(),
};

Gfx gTitleTranslucentModeDL[] = {
    gsDPPipeSync(),
    gsDPSetRenderMode(G_RM_XLU_SURF, G_RM_XLU_SURF2),
    gsDPSetCombineMode(G_CC_DECALRGBA, G_CC_DECALRGBA),
    gsDPSetTextureLUT(G_TT_RGBA16),
    gsSPEndDisplayList(),
};

/* the three menu words, one slice of the image each */
Gfx gTitleMenuWord0DL[] = {
    gsDPLoadTextureTile_4b(gTitleMenuWords, G_IM_FMT_CI, 176, 0, 0, 0, 53, 11, 0, G_TX_NOMIRROR | G_TX_WRAP,
                           G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMASK, G_TX_NOMASK, G_TX_NOLOD, G_TX_NOLOD),
    gsSPTextureRectangle(0x00D4, 0x0280, 0x01AC, 0x02B0, G_TX_RENDERTILE, 0, 0, 0x0400, 0x0400),
    gsSPEndDisplayList(),
};

Gfx gTitleMenuWord1DL[] = {
    gsDPLoadTextureTile_4b(gTitleMenuWords, G_IM_FMT_CI, 176, 0, 54, 0, 108, 11, 0, G_TX_NOMIRROR | G_TX_WRAP,
                           G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMASK, G_TX_NOMASK, G_TX_NOLOD, G_TX_NOLOD),
    gsSPTextureRectangle(0x0204, 0x0280, 0x02E0, 0x02B0, G_TX_RENDERTILE, 0x06C0, 0, 0x0400, 0x0400),
    gsSPEndDisplayList(),
};

Gfx gTitleMenuWord2DL[] = {
    gsDPLoadTextureTile_4b(gTitleMenuWords, G_IM_FMT_CI, 176, 0, 109, 0, 174, 11, 0, G_TX_NOMIRROR | G_TX_WRAP,
                           G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMASK, G_TX_NOMASK, G_TX_NOLOD, G_TX_NOLOD),
    gsSPTextureRectangle(0x032C, 0x0280, 0x0434, 0x02B0, G_TX_RENDERTILE, 0x0DA0, 0, 0x0400, 0x0400),
    gsSPEndDisplayList(),
};

/* the push-start image */
Gfx gTitlePushStartDL[] = {
    gsDPPipeSync(),
    gsDPSetRenderMode(G_RM_XLU_SURF, G_RM_XLU_SURF2),
    gsDPSetCombineLERP(0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0, 0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0),
    gsDPSetTextureLUT(G_TT_RGBA16),
    gsDPLoadTLUT_pal256(gTitlePushStartPalette),
    gsDPLoadTextureTile(gTitlePushStart, G_IM_FMT_CI, G_IM_SIZ_8b, 100, 0, 0, 0, 90, 14, 0, G_TX_NOMIRROR | G_TX_WRAP,
                        G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMASK, G_TX_NOMASK, G_TX_NOLOD, G_TX_NOLOD),
    gsSPTextureRectangle(0x01C8, 0x0280, 0x0334, 0x02BC, G_TX_RENDERTILE, 0, 0, 0x0400, 0x0400),
    gsSPEndDisplayList(),
};

Gfx gTitleEnvAlphaModeDL[] = {
    gsDPPipeSync(),
    gsDPSetCombineLERP(0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0, 0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0),
    gsSPEndDisplayList(),
};

/* the fade's rectangle: primitive colour and alpha */
Gfx gTitleFadeDL[] = {
    gsDPPipeSync(),
    gsDPSetCombineLERP(PRIMITIVE, TEXEL0, ENVIRONMENT, 0, 0, 0, 0, PRIMITIVE, 0, 0, 0, PRIMITIVE, 0, 0, 0, PRIMITIVE),
    gsSPEndDisplayList(),
};

/* the menu words' screen rectangles (x, y, the image's column, row, width, height); no code reads it */
s32 D_8020F488_DAE9A8[3][6] = {
    { 0x35, 0xA0, 0x00, 0, 0x36, 0xC },
    { 0x81, 0xA0, 0x36, 0, 0x37, 0xC },
    { 0xCB, 0xA0, 0x6D, 0, 0x42, 0xC },
};

/* ---- .bss ---- */
s8 gTitleOptionCursor;  /* the two-row choice's cursor (0 or 1), moved by the stick; TitleScreen_UpdateMenu reads it */
s32 gTitleBlinkAlpha;   /* the text's pulsing alpha (TitleScreen_UpdateMenu sets it each frame): the chosen row blinks */

/* The title screen's frame (TitleScreen_Update calls it with gTitleMenuState): the background (CI8, in 37 strips of
 * 6 rows and a last one of 2), the logo (7 strips of 10 rows and a last one of 6) and the copyright line; the stick read
 * into this frame's steps (a direction counts once, on the frame it is first pushed); then, by the menu state
 * (gTitleMenuState, TITLE_MENU_ in title.h):
 *   0, 1    PUSH START (gTitlePushStartDL);
 *   2       the menu: the stick moves the cursor over the three words (gTitleChoice's high nibble, TITLE_CHOICE_; the
 *           cursor sound on a move) and a row no other code reads (sRow);
 *   2, 7, 8 the two-row choice's cursor (gTitleOptionCursor, 0 or 1) moved too, with the cursor sound;
 *   2 to 15 the three menu words and the cursor on the chosen one, blinking (sCursorFrame); 3 and 5 draw the cursor
 *           through gTitleEnvAlphaModeDL (the environment's alpha);
 *   6 to 14 a message window over them: the Controller Pak's messages (6 full, 7 damaged, 8 no pak, 9 insert, 10
 *           repair; 11 to 14 keep the last), with the choice (Yes, No) and its pointer in 7, 8 and 11 to 14, the pointer
 *           drawn at gTitleBlinkAlpha in 11 to 14. The game never enters 6 to 14 (title_data.h).
 * The tests inside the cases (whether it is one of the states the case names) are the original's: the code compiles them. Its state is its
 * own statics, after the file's other .data and .bss as the original holds them. */
void TitleScreen_DrawMenu(s32 menuState) {
    static s32 sCursorFrame = 0;   /* 0x8020F4D0: the cursors' blink, 0 to 31 */
    static s8 sRow = 0;            /* 0x8020F4D4: a row the stick moves (0 to 2) in state 2; nothing else reads it */
    static s8 sWord = 0;           /* 0x8020F4D8: the menu word the cursor is on (0 to 2) */
    static s16 sWordCursor[3][2] = { { 0x2A, 0xA0 }, { 0x77, 0xA1 }, { 0xBF, 0xA0 } };   /* 0x8020F4DC */
    static s8 sStickPrev;          /* last frame's stick directions: 1 up, 2 down, 4 left, 8 right */
    static s8 sStepY;              /* this frame's newly pushed direction: -1 up, 1 down, else 0 */
    static s8 sStepX;              /* -1 left, 1 right, else 0 */
    static u8* sMessage;           /* the message drawn in states 6 to 14 */
    s32 i;
    s32 blink;
    s8 held;
    s8 pressed;
#ifdef MATCHING_HACK_IDO
    s8 pad[3];   /* unused: frame space no value of the code holds (3 to 6 bytes here match) */
#endif

    if (gTitleMenuStarted == 0) {
        sCursorFrame = 0;
        gTitleOptionCursor = 0;
        if (gTitleChoice & TITLE_CHOICE_MASK) {
            sWord = ((gTitleChoice >> 4) & 0xF) - 1;
        } else {
            sWord = 0;
        }
        sMessage = gTitlePakFullText;
        gTitleMenuStarted = 1;
    }

    gSPDisplayList(gDisplayListHead++, gTitleOpaqueModeDL);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
    gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
    gDPPipeSync(gDisplayListHead++);
    gDPLoadTLUT_pal256(gDisplayListHead++, gTitleBackgroundPalette);
    for (i = 0; i < 37; i++) {
        gDPLoadTextureTile(gDisplayListHead++, gTitleBackground, G_IM_FMT_CI, G_IM_SIZ_8b, 320, 0, 0, i * 6, 319,
                           i * 6 + 5, 0, 0, 0, 0, 0, 0, 0);
        gSPTextureRectangle(gDisplayListHead++, 0 << 2, (i * 6) << 2, 320 << 2, (i * 6 + 6) << 2, G_TX_RENDERTILE, 0,
                            (i * 6) << 5, 1 << 10, 1 << 10);
    }
    gDPLoadTextureTile(gDisplayListHead++, gTitleBackground, G_IM_FMT_CI, G_IM_SIZ_8b, 320, 0, 0, i * 6, 319, i * 6 + 1,
                       0, 0, 0, 0, 0, 0, 0);
    gSPTextureRectangle(gDisplayListHead++, 0 << 2, (i * 6) << 2, 320 << 2, (i * 6 + 2) << 2, G_TX_RENDERTILE, 0,
                        (i * 6) << 5, 1 << 10, 1 << 10);

    gDPPipeSync(gDisplayListHead++);
    gDPLoadTLUT_pal256(gDisplayListHead++, gTitleLogoPalette);
    for (i = 0; i < 7; i++) {
        gDPLoadTextureTile(gDisplayListHead++, gTitleLogo, G_IM_FMT_CI, G_IM_SIZ_8b, 194, 0, 0, i * 10, 193,
                           i * 10 + 9, 0, 0, 0, 0, 0, 0, 0);
        gSPTextureRectangle(gDisplayListHead++, 63 << 2, (i * 10 + 69) << 2, 257 << 2, (i * 10 + 79) << 2,
                            G_TX_RENDERTILE, 0, (i * 10) << 5, 1 << 10, 1 << 10);
    }
    gDPLoadTextureTile(gDisplayListHead++, gTitleLogo, G_IM_FMT_CI, G_IM_SIZ_8b, 194, 0, 0, i * 10, 193, i * 10 + 5, 0,
                       0, 0, 0, 0, 0, 0);
    gSPTextureRectangle(gDisplayListHead++, 63 << 2, (i * 10 + 69) << 2, 257 << 2, (i * 10 + 75) << 2,
                        G_TX_RENDERTILE, 0, (i * 10) << 5, 1 << 10, 1 << 10);

    gDPPipeSync(gDisplayListHead++);
    gDPLoadTLUT_pal16(gDisplayListHead++, 0, gTitleCopyrightPalette);
    gDPLoadTextureTile_4b(gDisplayListHead++, gTitleCopyright, G_IM_FMT_CI, 160, 0, 0, 0, 146, 9, 0, 0, 0, 0, 0, 0, 0);
    gSPTextureRectangle(gDisplayListHead++, 85 << 2, 178 << 2, 232 << 2, 188 << 2, G_TX_RENDERTILE, 0, 0 << 5, 1 << 10,
                        1 << 10);
    gDPLoadTextureTile_4b(gDisplayListHead++, gTitleCopyright, G_IM_FMT_CI, 160, 0, 0, 10, 146, 15, 0, 0, 0, 0, 0, 0,
                          0);
    gSPTextureRectangle(gDisplayListHead++, 85 << 2, 188 << 2, 232 << 2, 194 << 2, G_TX_RENDERTILE, 0, 10 << 5, 1 << 10,
                        1 << 10);

    held = 0;
    if (gStickX > 20) {
        held = 8;
    } else if (gStickX < -20) {
        held = 4;
    }
    if (gStickY > 20) {
        held |= 1;
    }
    if (gStickY < -20) {
        held |= 2;
    }
    sStepY = 0;
    pressed = (held ^ sStickPrev) & held;
    sStickPrev = held;
    sStepX = 0;
    if (pressed & 1) {
        sStepY = -1;
    }
    if (pressed & 2) {
        sStepY = 1;
    }
    if (pressed & 4) {
        sStepX = -1;
    }
    if (pressed & 8) {
        sStepX = 1;
    }

    switch (menuState) {
        case TITLE_MENU_PUSH_START:
        case TITLE_MENU_STARTED:
            if (menuState < TITLE_MENU_CHOOSING) {
                gSPDisplayList(gDisplayListHead++, gTitlePushStartDL);
            }
            break;
        case TITLE_MENU_CHOOSING:
            if (menuState == TITLE_MENU_CHOOSING) {
                sRow += sStepY;
                if (sRow < 0) {
                    sRow = 0;
                } else if (sRow >= 3) {
                    sRow = 2;
                } else if (sStepY != 0) {
                    sCursorFrame = 0;
                }
                if ((sWord += sStepX) < 0) {
                    sWord = 0;
                } else if (sWord >= 3) {
                    sWord = 2;
                } else if (sStepX != 0) {
                    sCursorFrame = 0;
                }
                if (sStepX != 0) {
                    PushSoundQueue(SFX_CURSOR, 0xFF, 0x40);
                }
                gTitleChoice &= 0xF;
                gTitleChoice |= (sWord + 1) << 4;
            }
        case TITLE_MENU_PAK_FULL:
        case TITLE_MENU_PAK_DAMAGED:
        case TITLE_MENU_NO_PAK:
            if (menuState != TITLE_MENU_PAK_FULL) {
                gTitleOptionCursor += sStepY;
                if (sStepY != 0) {
                    PushSoundQueue(SFX_CURSOR, 0xFF, 0x40);
                }
                if (gTitleOptionCursor < 0) {
                    gTitleOptionCursor = 0;
                } else if (gTitleOptionCursor >= 2) {
                    gTitleOptionCursor = 1;
                }
            }
        case TITLE_MENU_CHOSEN:
        case TITLE_MENU_BACK:
        case TITLE_MENU_CHOICE_SHOWN:
        case TITLE_MENU_INSERT_PAK:
        case TITLE_MENU_PAK_REPAIR:
        case TITLE_MENU_NO_PAK_YES:
        case TITLE_MENU_NO_PAK_NO:
        case TITLE_MENU_PAK_DAMAGED_YES:
        case TITLE_MENU_PAK_DAMAGED_NO:
        case TITLE_MENU_DONE:
            gSPDisplayList(gDisplayListHead++, gTitleTranslucentModeDL);
            gDPPipeSync(gDisplayListHead++);
            gDPLoadTLUT_pal16(gDisplayListHead++, 0, gTitleMenuWordsPalette);
            gSPDisplayList(gDisplayListHead++, gTitleMenuWord0DL);
            gSPDisplayList(gDisplayListHead++, gTitleMenuWord1DL);
            gSPDisplayList(gDisplayListHead++, gTitleMenuWord2DL);
            if (menuState == TITLE_MENU_CHOSEN || menuState == TITLE_MENU_CHOICE_SHOWN) {
                gDPPipeSync(gDisplayListHead++);
                gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
                gSPDisplayList(gDisplayListHead++, gTitleEnvAlphaModeDL);
            }
            if (++sCursorFrame >= 32) {
                sCursorFrame = 0;
            }
            if (sCursorFrame > 16) {
                blink = 8 - sCursorFrame / 4;
            } else {
                blink = sCursorFrame / 4;
            }
            gDPPipeSync(gDisplayListHead++);
            gDPLoadTLUT_pal16(gDisplayListHead++, 0, gTitleCursorPalette);
            gDPLoadTextureTile_4b(gDisplayListHead++, gTitleCursor, G_IM_FMT_CI, 16, 0, 0, 0, 10, 10, 0, 0, 0, 0, 0, 0,
                                  0);
            gSPTextureRectangle(gDisplayListHead++, sWordCursor[sWord][0] << 2, sWordCursor[sWord][1] << 2,
                                (sWordCursor[sWord][0] + 11) << 2, (sWordCursor[sWord][1] + 11) << 2,
                                G_TX_RENDERTILE, 0, 0, 1 << 10, 1 << 10);
            if (menuState == TITLE_MENU_PAK_FULL || menuState == TITLE_MENU_PAK_DAMAGED || menuState == TITLE_MENU_NO_PAK || menuState == TITLE_MENU_INSERT_PAK || menuState == TITLE_MENU_PAK_REPAIR ||
                menuState == TITLE_MENU_NO_PAK_YES || menuState == TITLE_MENU_NO_PAK_NO || menuState == TITLE_MENU_PAK_DAMAGED_YES || menuState == TITLE_MENU_PAK_DAMAGED_NO) {
                if (menuState == TITLE_MENU_PAK_FULL) {
                    sMessage = gTitlePakFullText;
                } else if (menuState == TITLE_MENU_PAK_DAMAGED) {
                    sMessage = gTitlePakDamagedText;
                } else if (menuState == TITLE_MENU_NO_PAK) {
                    sMessage = gTitleNoPakText;
                } else if (menuState == TITLE_MENU_INSERT_PAK) {
                    sMessage = gTitleInsertPakText;
                } else if (menuState == TITLE_MENU_PAK_REPAIR) {
                    sMessage = gTitlePakRepairText;
                }
                gDPPipeSync(gDisplayListHead++);
                gDPLoadTLUT_pal256(gDisplayListHead++, gBoxPalette);
                gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, 255);
                DrawBoxTexture(0, 0x3E, 0x28, 0xC4, 0x67);
                DrawBoxTexture(3, 0x102, 0x2A, 2, 0x67);
                DrawBoxTexture(3, 0x40, 0x8F, 0xC4, 2);
                gDPPipeSync(gDisplayListHead++);
                DrawBoxTexture(3, 0x3E, 0x28, 0xC4, 1);
                DrawBoxTexture(3, 0x3E, 0x8E, 0xC4, 1);
                DrawBoxTexture(3, 0x3E, 0x28, 1, 0x67);
                DrawBoxTexture(3, 0x101, 0x28, 1, 0x67);
                gDPPipeSync(gDisplayListHead++);
                gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
                gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
                gDPLoadTLUT_pal256(gDisplayListHead++, gTitleWindowTilePalette);
                gDPPipeSync(gDisplayListHead++);
                gDPLoadTextureTile(gDisplayListHead++, gTitleWindowTile0, G_IM_FMT_CI, G_IM_SIZ_8b, 4, 4, 0, 0, 3, 3,
                                   0, G_TX_CLAMP, G_TX_CLAMP, 0, 0, 0, 0);
                gSPTextureRectangle(gDisplayListHead++, 64 << 2, 42 << 2, 256 << 2, 43 << 2, G_TX_RENDERTILE, 0, 0,
                                    1 << 10, 1 << 10);
                gDPPipeSync(gDisplayListHead++);
                gDPLoadTextureTile(gDisplayListHead++, gTitleWindowTile0, G_IM_FMT_CI, G_IM_SIZ_8b, 4, 4, 0, 0, 3, 3,
                                   0, G_TX_CLAMP, G_TX_CLAMP, 0, 0, 0, 0);
                gSPTextureRectangle(gDisplayListHead++, 64 << 2, 42 << 2, 65 << 2, 140 << 2, G_TX_RENDERTILE, 0, 0,
                                    1 << 10, 1 << 10);
                gDPPipeSync(gDisplayListHead++);
                gDPLoadTextureTile(gDisplayListHead++, gTitleWindowTile1, G_IM_FMT_CI, G_IM_SIZ_8b, 4, 4, 0, 0, 3, 3,
                                   0, G_TX_CLAMP, G_TX_CLAMP, 0, 0, 0, 0);
                gSPTextureRectangle(gDisplayListHead++, 64 << 2, 141 << 2, 256 << 2, 142 << 2, G_TX_RENDERTILE, 0, 0,
                                    1 << 10, 1 << 10);
                gDPPipeSync(gDisplayListHead++);
                gDPLoadTextureTile(gDisplayListHead++, gTitleWindowTile1, G_IM_FMT_CI, G_IM_SIZ_8b, 4, 4, 0, 0, 3, 3,
                                   0, G_TX_CLAMP, G_TX_CLAMP, 0, 0, 0, 0);
                gSPTextureRectangle(gDisplayListHead++, 256 << 2, 42 << 2, 257 << 2, 142 << 2, G_TX_RENDERTILE, 0, 0,
                                    1 << 10, 1 << 10);
                gDPPipeSync(gDisplayListHead++);
                gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, 255);
                DrawString(0x44, 0x2E, sMessage);
                if (menuState == TITLE_MENU_NO_PAK || menuState == TITLE_MENU_PAK_DAMAGED || menuState == TITLE_MENU_NO_PAK_YES || menuState == TITLE_MENU_NO_PAK_NO || menuState == TITLE_MENU_PAK_DAMAGED_YES ||
                    menuState == TITLE_MENU_PAK_DAMAGED_NO) {
                    DrawString(0x94, 0x73, gTitleYesText);
                    DrawString(0x94, 0x80, gTitleNoText);
                    if (menuState == TITLE_MENU_NO_PAK_YES || menuState == TITLE_MENU_NO_PAK_NO || menuState == TITLE_MENU_PAK_DAMAGED_YES || menuState == TITLE_MENU_PAK_DAMAGED_NO) {
                        gDPPipeSync(gDisplayListHead++);
                        gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
                        gSPDisplayList(gDisplayListHead++, gTitleEnvAlphaModeDL);
                        gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, gTitleBlinkAlpha);
                    }
                    gDPPipeSync(gDisplayListHead++);
                    gSPDisplayList(gDisplayListHead++, gTitleEnvAlphaModeDL);
                    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
                    gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
                    gDPLoadTLUT_pal256(gDisplayListHead++, gTitlePromptIconsPalette);
                    gDPLoadTextureTile(gDisplayListHead++, gTitlePromptIcons, G_IM_FMT_CI, G_IM_SIZ_8b, 128, 0, 100, 0,
                                       113, 9, 0, 0, 0, 0, 0, 0, 0);
                    gSPTextureRectangle(gDisplayListHead++, (blink + 123) << 2, (gTitleOptionCursor * 13 + 118) << 2,
                                        (blink + 137) << 2, (gTitleOptionCursor * 13 + 128) << 2, G_TX_RENDERTILE,
                                        100 << 5, 0, 1 << 10, 1 << 10);
                    gDPLoadTextureTile(gDisplayListHead++, gTitlePromptIcons, G_IM_FMT_CI, G_IM_SIZ_8b, 128, 0, 51, 0,
                                       57, 6, 0, 0, 0, 0, 0, 0, 0);
                    gSPTextureRectangle(gDisplayListHead++, 114 << 2, (gTitleOptionCursor * 13 + 120) << 2, 121 << 2,
                                        (gTitleOptionCursor * 13 + 127) << 2, G_TX_RENDERTILE, 51 << 5, 0, 1 << 10,
                                        1 << 10);
                    gDPLoadTextureTile(gDisplayListHead++, gTitlePromptIcons, G_IM_FMT_CI, G_IM_SIZ_8b, 128, 0, 72, 0,
                                       85, 13, 0, 0, 0, 0, 0, 0, 0);
                    gSPTextureRectangle(gDisplayListHead++, (blink + 122) << 2, (gTitleOptionCursor * 13 + 116) << 2,
                                        (blink + 136) << 2, (gTitleOptionCursor * 13 + 130) << 2, G_TX_RENDERTILE,
                                        72 << 5, 0, 1 << 10, 1 << 10);
                    gDPLoadTextureTile(gDisplayListHead++, gTitlePromptIcons, G_IM_FMT_CI, G_IM_SIZ_8b, 128, 0, 22, 0,
                                       28, 6, 0, 0, 0, 0, 0, 0, 0);
                    gSPTextureRectangle(gDisplayListHead++, 114 << 2, (gTitleOptionCursor * 13 + 118) << 2, 121 << 2,
                                        (gTitleOptionCursor * 13 + 125) << 2, G_TX_RENDERTILE, 22 << 5, 0, 1 << 10,
                                        1 << 10);
                }
            }
            break;
    }
}
