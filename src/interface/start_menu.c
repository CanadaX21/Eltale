/* The Start menu and its pages: status, map, elements, environment. (docs/INTERFACE.md) */
#include "common.h"
BSS_ORDER_PAD(0)
#include "interface/start_menu.h"
#include "system/dma.h"
#include "interface/save_menu.h"
#include "interface/save_format.h"
#include "audio/sound.h"
#include "actors/player_tables.h"
#include "interface/text.h"
#include "interface/message.h"
#include "system/controller.h"
#include "system/main.h"
#include "world/map.h"
#include "actors/player.h"
#include "segment_symbols.h"
BSS_ORDER_PAD(69)
#include "world/map_ids.h"
#include "interface/interface_data.h"
/* The Start menu (InitStartMenu to MapCursorToWorld): its code follows sound.c's in the ROM. Its .data
   (0x80060CB0-0x80061650) opens with the menu's tables, defined before DrawMapPage, whose static follows them. */
u64 __ull_div(u64 a, u64 b);      /* libultra __ull_div */

/* ---- this file's .bss (0x8008FB30-0x8008FB6F), in address order. IDO 5.3 lays a unit's .bss out by its variables' block numbers, so a declaration added or removed before them, in a
   header too, can change their order; BSS_ORDER_PAD keeps the original order and `python3 tools/bss_order.py fix`
   recomputes it (docs/DECLARATIONS.md). DrawEnvironmentPage's knob (0x8008FB58) is a static in that
   function, and the map cursor values after it are defined after that function. ---- */
s32 gPageTurnLeftX;               /* page turn: the x of the page on the left */
s32 gPageTurnRightX;               /* and of the page on the right */
s32 gPageTurnFrames;
u16 gMapFreeCursor;
u16 gMenuState;
s8 gRespawnOnExit;
s32 gMenuFrame;               /* menu frame counter */
f32 gCompassTargetX;
f32 gCompassTargetZ;
s32 gMapPageImageId;
s32 gMapPageMarker;
void InitStartMenu(void) {
    gMenuState = MENU_OPEN;
    gSaveMenuState = 0;
    gMapFreeCursor = 0;
}
void CloseStartMenu(void) {
    gMenuState = (gMenuState & MENU_PAGE) | MENU_OPEN;
    gSaveMenuState = 0;
    gMapFreeCursor = 0;
}
void StartMenu(mkst* dyn) {
    gSPDisplayList(gDisplayListHead++, gMenuRenderDL);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
    DrawMenuBackground();
    gMenuFrame++;
    if (gMenuState & MENU_SAVE) {
        SaveMenu();
    } else if (gMenuState & MENU_TURNING_PAGE) {
        TurnMenuPage();
    } else {
        switch ((u16)(gMenuState & MENU_PAGE)) {
            case 0:
                DrawStatusPage(0);
                break;
            case 1:
                DrawMapPage(0);
                break;
            case 2:
                DrawElementsPage(0);
                break;
            case 3:
                DrawEnvironmentPage(0);
                break;
        }
    }
    gMenuState &= ~MENU_SHEET_TLUT;
    gDPSetTextureLUT(gDisplayListHead++, G_TT_NONE);
    gDPSetBlendColor(gDisplayListHead++, 0, 0, 0, 1);
    if ((gButtonsPressed & (B_BUTTON | START_BUTTON)) && !(gMenuState & (MENU_SAVE | MENU_TURNING_PAGE | MENU_PAGE_MODE))) {
        gMenuState &= ~MENU_OPEN;
        PlaySound(0, SFX_DECIDE, 0xFF);
    }
    if (!(gMenuState & MENU_OPEN)) {
        if (gMenuState & MENU_SAVE) {
            switch ((u16)(gMenuState & SAVE_MODE_MASK)) {
                case SAVE_MODE_LOAD:
                    if (gSaveMenuState & SAVE_MENU_LOADED) {
                        gGameMode = MODE_GAMEPLAY;
                        gRespawnOnExit = 1;
                    } else {
                        gGameMode = MODE_TITLE;
                        gRespawnOnExit = 0;
                    }
                    break;
                case SAVE_MODE_DELETE:
                    gGameMode = MODE_TITLE;
                    break;
                case SAVE_MODE_SAVE:
                    gGameMode = MODE_GAMEPLAY;
                    break;
            }
        } else {
            gGameMode = MODE_GAMEPLAY;
        }
        CloseStartMenu();
    }
}
void TurnMenuPage(void) {
    s32 page;
    s32 dir;
    s32 off;
    s32 cur;
    s32 next;

    dir = 0;
    off = gPageTurnFrames * gPageTurnFrames * 0.3125;
    if (gMenuState & MENU_TURN_BACK) {
        gPageTurnLeftX = 320 - off;
        gPageTurnRightX = -off;
        cur = gPageTurnLeftX;
        next = gPageTurnRightX;
        if (gPageTurnFrames == 0) {
            dir = -1;
        }
    } else {
        gPageTurnLeftX = off;
        gPageTurnRightX = off - 320;
        cur = gPageTurnRightX;
        next = gPageTurnLeftX;
        if (gPageTurnFrames == 0) {
            dir = 1;
        }
    }
    page = gMenuState & MENU_PAGE;
    gPageTurnFrames--;
    switch (page) {
        case 0:
            DrawStatusPage(cur);
            if (gMenuState & MENU_TURN_BACK) {
                DrawEnvironmentPage(next);
            } else {
                DrawMapPage(next);
            }
            break;
        case 1:
            DrawMapPage(cur);
            if (gMenuState & MENU_TURN_BACK) {
                DrawStatusPage(next);
            } else {
                DrawElementsPage(next);
            }
            break;
        case 2:
            DrawElementsPage(cur);
            if (gMenuState & MENU_TURN_BACK) {
                DrawMapPage(next);
            } else {
                DrawEnvironmentPage(next);
            }
            break;
        case 3:
            DrawEnvironmentPage(cur);
            if (gMenuState & MENU_TURN_BACK) {
                DrawElementsPage(next);
            } else {
                DrawStatusPage(next);
            }
            break;
    }
    if (dir != 0) {
        gMenuState &= ~MENU_TURNING_PAGE;
        gMenuState &= ~MENU_TURN_BACK;
        page += dir;
        gMenuState &= ~MENU_PAGE;
        gMenuState |= page & MENU_PAGE;
    }
}
void DrawStatusPage(s32 arg0) {
    s32 y;
    s32 n;
    f32 f;
    BrianData1* stats;
    PlayerState* state;

    stats = &gBrianStats;
    state = &gPlayerState;
    gDPPipeSync(gDisplayListHead++);
    gDPSetEnvColor(gDisplayListHead++, 0xFF, 0xFF, 0xFF, 0xFF);
    DrawMenuSprite(0, arg0 + 0x28, 0x1E, 0xF0, 0x98);
    DrawMenuSprite(0x37, arg0 + 0x2B, 0xB7, 0xF0, 3);
    DrawMenuSprite(0x37, arg0 + 0x119, 0x24, 2, 0x96);
    DrawMenuSprite(0x37, arg0 + 0x27, 0x1D, 0xF2, 1);
    DrawMenuSprite(0x37, arg0 + 0x27, 0xB6, 0xF2, 1);
    DrawMenuSprite(0x37, arg0 + 0x27, 0x1D, 1, 0x9A);
    DrawMenuSprite(0x37, arg0 + 0x118, 0x1D, 1, 0x9A);
    DrawMenuSprite(0x38, arg0 + 0x29, 0x1F, 0xED, 1);
    DrawMenuSprite(0x38, arg0 + 0x29, 0x1F, 1, 0x95);
    DrawMenuSprite(0x39, arg0 + 0x29, 0xB4, 0xEE, 1);
    DrawMenuSprite(0x39, arg0 + 0x116, 0x1F, 1, 0x96);
    DrawMenuSprite(0x3C, arg0 + 0x3A, 0x1E, 0x15, 0x98);
    y = 0x4B;
    for (n = 0; n < 3; n++) {
        DrawMenuSprite(0x3D, arg0 + 0x5D, y, 0xA7, 2);
        y += 0x21;
    }
    y = 0x40;
    for (n = 0; n < 4; n++) {
        DrawMenuSprite(0x32, arg0 + 0x63, y, 0x3C, 7);
        y += 0x21;
    }
    y = 0x3C;
    for (n = 0; n < 4; n++) {
        DrawMenuSprite(0x20, arg0 + 0xC3, y, 0x13, 0xB);
        y += 0x21;
    }
    DrawMenuSprite(0x1B, arg0 + 0x38, 0x34, 0x18, 0xE);
    DrawMenuSprite(0x1C, arg0 + 0x37, 0x54, 0x1C, 0xD);
    DrawMenuSprite(0x1D, arg0 + 0x35, 0x78, 0x24, 0xF);
    DrawMenuSprite(0x1E, arg0 + 0x35, 0x99, 0x1C, 0xE);
    DrawMenuSprite(5, arg0 + 0x45, 0x1C, 8, 8);
    DrawMenuSprite(5, arg0 + 0xF3, 0x1C, 8, 8);
    n = (gMenuFrame >> 2) & 0xF;
    n = gArrowBobOffsets[n];
    DrawMenuSprite(6, arg0 + n + 0x36, 0x1A, 0xE, 0xB);
    DrawMenuSprite(7, arg0 - n + 0xFB, 0x1A, 0xE, 0xB);
    DrawMenuSprite(0x14, arg0 + 0x79, 0x35, 8, 0xA);
    DrawMenuSprite(0x14, arg0 + 0x79, 0x56, 8, 0xA);
    n = stats->maxHP;
    DrawMenuNumber(3, arg0 + 0x80, 0x35, n, 0xA);
    n = stats->maxMP;
    DrawMenuNumber(3, arg0 + 0x80, 0x56, n, 0xA);
    n = stats->currHP;
    DrawMenuNumber(3, arg0 + 0x64, 0x35, n, 0xA);
    n = stats->currMP;
    DrawMenuNumber(3, arg0 + 0x64, 0x56, n, 0xA);
    n = stats->def;
    DrawMenuNumber(3, arg0 + 0x80, 0x77, n, 0xA);
    n = stats->agi;
    DrawMenuNumber(3, arg0 + 0x80, 0x98, n, 0xA);
    n = gXPTable[stats->HPLevel];
    DrawMenuNumber(3, arg0 + 0xDA, 0x3B, stats->HPXP * 100 / n, 0xA);
    n = gXPTable[stats->MPLevel];
    if (state->flags & PLAYER_AT_50(ELEMENT_WATER)) {
        n *= 3;
    } else {
        n *= 4;
    }
    DrawMenuNumber(3, arg0 + 0xDA, 0x5C, stats->MPXP * 100 / n, 0xA);
    n = gXPTable[stats->defLevel];
    if (state->flags & PLAYER_AT_50(ELEMENT_EARTH)) {
        n = (f32)n * 0.8;
    }
    DrawMenuNumber(3, arg0 + 0xDA, 0x7D, stats->defXP * 100 / n, 0xA);
    n = gXPTable[stats->agiLevel];
    if (state->flags & PLAYER_AT_50(ELEMENT_WIND)) {
        n = (f32)n * 0.8;
    }
    DrawMenuNumber(3, arg0 + 0xDA, 0x9E, stats->agiXP * 100 / n, 0xA);
    f = stats->currHP;
    f /= stats->maxHP;
    f *= 50.0f;
    DrawMenuSprite(0x33, arg0 + 0x64, 0x41, f, 3);
    f = stats->currMP;
    f /= stats->maxMP;
    f *= 50.0f;
    DrawMenuSprite(0x33, arg0 + 0x64, 0x62, f, 3);
    f = stats->def;
    f /= 255.0f;
    f *= 50.0f;
    DrawMenuSprite(0x33, arg0 + 0x64, 0x83, f, 3);
    f = stats->agi;
    f /= 255.0f;
    f *= 50.0f;
    DrawMenuSprite(0x33, arg0 + 0x64, 0xA4, f, 3);
    DrawMenuSprite(0x15, arg0 + 0xF6, 0x3B, 8, 0xA);
    DrawMenuSprite(0x15, arg0 + 0xF6, 0x5C, 8, 0xA);
    DrawMenuSprite(0x15, arg0 + 0xF6, 0x7D, 8, 0xA);
    DrawMenuSprite(0x15, arg0 + 0xF6, 0x9E, 8, 0xA);
    DrawMenuSprite(0x1A, arg0 + 0x77, 0x19, 0x52, 0xD);
    if (!(gMenuState & MENU_TURNING_PAGE)) {
        if ((gStickX > 20) || (gButtonsHeld & R_TRIG)) {
            gMenuState |= MENU_TURNING_PAGE;
            gPageTurnFrames = 0x1F;
            PlaySound(0, SFX_CURSOR, 0xFF);
        } else if ((gStickX < -20) || (gButtonsHeld & Z_TRIG)) {
            gMenuState |= (MENU_TURNING_PAGE | MENU_TURN_BACK);
            gPageTurnFrames = 0x1F;
            PlaySound(0, SFX_CURSOR, 0xFF);
        }
    }
}

void DrawEnvironmentPage(s32 arg0) {
    static s32 gEnvKnobX;       /* the moving knob's x */
    s32 bob;
    s32 sel;
    s32 y;
    SliderKinds kinds;

    kinds = gSliderKinds;
    gMessageSpeed = 4 - gMessageSpeed;
    DrawMenuSprite(0, arg0 + 0x28, 0x1E, 0xF0, 0x6C);
    DrawMenuSprite(0x37, arg0 + 0x2B, 0x8B, 0xF0, 3);
    DrawMenuSprite(0x37, arg0 + 0x119, 0x24, 2, 0x68);
    DrawMenuSprite(0x37, arg0 + 0x27, 0x1D, 0xF2, 1);
    DrawMenuSprite(0x37, arg0 + 0x27, 0x8A, 0xF2, 1);
    DrawMenuSprite(0x37, arg0 + 0x27, 0x1E, 1, 0x6D);
    DrawMenuSprite(0x37, arg0 + 0x118, 0x1E, 1, 0x6D);
    DrawMenuSprite(0x38, arg0 + 0x29, 0x1F, 0xED, 1);
    DrawMenuSprite(0x38, arg0 + 0x29, 0x20, 1, 0x68);
    DrawMenuSprite(0x39, arg0 + 0x29, 0x88, 0xEE, 1);
    DrawMenuSprite(0x39, arg0 + 0x116, 0x1F, 1, 0x69);
    DrawMenuSprite(0x3C, arg0 + 0x3A, 0x1E, 0x15, 0x6C);
    DrawMenuSprite(0x3D, arg0 + 0x5D, 0x56, 0xA7, 2);
    DrawMenuSprite(0x24, arg0 + 0x8D, 0x3E, 0x54, 7);
    DrawMenuSprite(0x24, arg0 + 0x8D, 0x6C, 0x54, 7);
    DrawMenuSprite(0x57, arg0 + 0xE9, 0x3C, 0x1A, 9);
    DrawMenuSprite(0x56, arg0 + 0x6C, 0x3C, 0x1A, 9);
    DrawMenuSprite(0x29, arg0 + 0xE9, 0x6B, 0x1A, 9);
    DrawMenuSprite(0x2A, arg0 + 0x6C, 0x6B, 0x1A, 9);
    DrawMenuSprite(0x22, arg0 + 0x31, 0x3B, 0x36, 0xC);
    DrawMenuSprite(0x23, arg0 + 0x35, 0x68, 0x2A, 0xC);
    DrawMenuSprite(5, arg0 + 0x45, 0x1C, 7, 7);
    DrawMenuSprite(5, arg0 + 0xF3, 0x1C, 7, 7);
    bob = gMenuFrame;
    bob >>= 2;
    bob &= 0xF;
    bob = gArrowBobOffsets[bob];
    DrawMenuSprite(6, arg0 + bob + 0x36, 0x1A, 0xE, 0xB);
    DrawMenuSprite(7, arg0 - bob + 0xFB, 0x1A, 0xE, 0xB);
    DrawMenuSprite(0x21, arg0 + 0x75, 0x18, 0x56, 0xE);
    DrawMenuSprite(0x25, arg0 + 0x8E, 0x3F, 0x50, 3);
    DrawMenuSprite(0x25, arg0 + 0x8E, 0x6D, 0x50, 3);
    DrawMenuSprite(0x27, arg0 + 0xB3, 0x39, 8, 0xB);
    DrawMenuSprite(0x27, arg0 + 0xB3, 0x67, 8, 0xB);
    if (gMenuState & MENU_KNOB_MOVING) {
        switch (gMenuState & MENU_ROW_VOLUME) {
            case 0:
                DrawMenuSprite(kinds.k[gMusicVolumeStops[gMusicVolumeSetting].kind], gMusicVolumeStops[gMusicVolumeSetting].x + arg0, 0x67, 8, 0xB);
                break;
            case 0x100:
                DrawMenuSprite(kinds.k[gMessageSpeedStops[gMessageSpeed].kind], gMessageSpeedStops[gMessageSpeed].x + arg0, 0x39, 8, 0xB);
                break;
        }
    } else {
        DrawMenuSprite(kinds.k[gMusicVolumeStops[gMusicVolumeSetting].kind], gMusicVolumeStops[gMusicVolumeSetting].x + arg0, 0x67, 8, 0xB);
        DrawMenuSprite(kinds.k[gMessageSpeedStops[gMessageSpeed].kind], gMessageSpeedStops[gMessageSpeed].x + arg0, 0x39, 8, 0xB);
    }
    if (gMenuState & MENU_TURNING_PAGE) {
        gMessageSpeed = 4 - gMessageSpeed;
        return;
    }
    if (!(gMenuState & MENU_SLIDERS)) {
        if ((gStickX > 20) || (gButtonsHeld & 0x10)) {
            gMenuState |= MENU_TURNING_PAGE;
            gPageTurnFrames = 0x1F;
            PlaySound(0, SFX_CURSOR, 0xFF);
        } else if ((gStickX < -20) || (gButtonsHeld & 0x2000)) {
            gMenuState |= (MENU_TURNING_PAGE | MENU_TURN_BACK);
            gPageTurnFrames = 0x1F;
            PlaySound(0, SFX_CURSOR, 0xFF);
        }
        if (gButtonsPressed & 0x8000) {
            gMenuState |= (MENU_SLIDERS | MENU_PAGE_MODE);
            PlaySound(0, SFX_DECIDE, 0xFF);
        }
    } else {
        if ((gButtonsPressed & 0x8000) && !(gMenuState & MENU_KNOB_MOVING)) {
            gMenuState &= ~(MENU_SLIDERS | MENU_ROW_VOLUME | MENU_PAGE_MODE);
            PlaySound(0, SFX_CANCEL, 0xFF);
            gMessageSpeed = 4 - gMessageSpeed;
            return;
        }
        sel = gMenuState & MENU_ROW_VOLUME;
        bob = gMenuFrame;
        bob >>= 1;
        bob &= 0xF;
        bob = gArrowBobOffsets[bob];
        if (gMenuState & MENU_KNOB_MOVING) {
            switch (sel) {
                case 0:
                    if (gEnvKnobX >= gMessageSpeedStops[gMessageSpeed].x && gEnvKnobX <= gMessageSpeedStops[gMessageSpeed].x) {
                        gMenuState &= ~MENU_KNOB_MOVING;
                        gMenuState &= ~MENU_STICK_HANDLED;
                        sel = kinds.k[gMessageSpeedStops[gMessageSpeed].kind];
                        if (gStickX < 20 && gStickX > -20) {
                            DrawMenuSprite(sel, gEnvKnobX + arg0, 0x39, 8, 0xB);
                        }
                        y = 0x3A;
                        sel = 0;
                    }
                    break;
                case 0x100:
                    if (gEnvKnobX >= gMusicVolumeStops[gMusicVolumeSetting].x && gEnvKnobX <= gMusicVolumeStops[gMusicVolumeSetting].x) {
                        gMenuState &= ~MENU_KNOB_MOVING;
                        gMenuState &= ~MENU_STICK_HANDLED;
                        sel = kinds.k[gMusicVolumeStops[gMusicVolumeSetting].kind];
                        if (gStickX < 20 && gStickX > -20) {
                            DrawMenuSprite(sel, gEnvKnobX + arg0, 0x67, 8, 0xB);
                        }
                        y = 0x65;
                        sel = 0x100;
                    }
                    break;
            }
        }
        if (!(gMenuState & MENU_KNOB_MOVING)) {
            switch (sel) {
                case 0:
                    y = 0x3A;
                    if (gStickY < -30 || gStickY > 30) {
                        if (!(gMenuState & MENU_STICK_HANDLED)) {
                            gMenuState &= ~MENU_ROW_VOLUME;
                            gMenuState |= MENU_ROW_VOLUME;
                            gMenuState |= MENU_STICK_HANDLED;
                            PlaySound(0, SFX_CURSOR, 0xFF);
                        }
                    } else if (gStickX < -20) {
                        if (!(gMenuState & MENU_STICK_HANDLED)) {
                            gEnvKnobX = gMessageSpeedStops[gMessageSpeed--].x;
                            if (gMessageSpeed < 0) {
                                gMessageSpeed = 0;
                            }
                            gMenuState |= (MENU_STICK_HANDLED | MENU_KNOB_MOVING);
                        }
                    } else if (gStickX > 20) {
                        if (!(gMenuState & MENU_STICK_HANDLED)) {
                            gEnvKnobX = gMessageSpeedStops[gMessageSpeed++].x;
                            if (gMessageSpeed > 4) {
                                gMessageSpeed = 4;
                            }
                            gMenuState |= (MENU_STICK_HANDLED | MENU_KNOB_MOVING);
                        }
                    } else {
                        gMenuState &= ~MENU_STICK_HANDLED;
                    }
                    break;
                case 0x100:
                    y = 0x65;
                    if (gStickY < -30 || gStickY > 30) {
                        if (!(gMenuState & MENU_STICK_HANDLED)) {
                            gMenuState &= ~MENU_ROW_VOLUME;
                            gMenuState |= 0;    /* the row field set to the speed row (0), as the other case sets 0x100: the target stores twice */
                            gMenuState |= MENU_STICK_HANDLED;
                            PlaySound(0, SFX_CURSOR, 0xFF);
                        }
                    } else if (gStickX < -20) {
                        if (!(gMenuState & MENU_STICK_HANDLED)) {
                            gEnvKnobX = gMusicVolumeStops[gMusicVolumeSetting--].x;
                            if (gMusicVolumeSetting < 0) {
                                gMusicVolumeSetting = 0;
                            }
                            gMenuState |= MENU_STICK_HANDLED;
                            gMenuState |= MENU_KNOB_MOVING;
                        }
                    } else if (gStickX > 20) {
                        if (!(gMenuState & MENU_STICK_HANDLED)) {
                            gEnvKnobX = gMusicVolumeStops[gMusicVolumeSetting++].x;
                            if (gMusicVolumeSetting > 4) {
                                gMusicVolumeSetting = 4;
                            }
                            gMenuState |= MENU_STICK_HANDLED;
                            gMenuState |= MENU_KNOB_MOVING;
                        }
                    } else {
                        gMenuState &= ~MENU_STICK_HANDLED;
                    }
                    break;
            }
        }
        if (gMenuState & MENU_KNOB_MOVING) {
            switch (sel) {
                case 0:
                if (gEnvKnobX < gMessageSpeedStops[gMessageSpeed].x) {
                    gEnvKnobX++;
                    sel = kinds.k[gMessageSpeedStops[gMessageSpeed - 1].kind];
                } else if (gEnvKnobX > gMessageSpeedStops[gMessageSpeed].x) {
                    gEnvKnobX--;
                    sel = kinds.k[gMessageSpeedStops[gMessageSpeed + 1].kind];
                } else {
                    gMenuState &= ~MENU_STICK_HANDLED;
                    sel = kinds.k[gMessageSpeedStops[gMessageSpeed].kind];
                }
                y = 0x3A;
                DrawMenuSprite(sel, gEnvKnobX + arg0, 0x39, 8, 0xB);
                break;
                case 0x100:
                if (gEnvKnobX < gMusicVolumeStops[gMusicVolumeSetting].x) {
                    gEnvKnobX++;
                    sel = kinds.k[gMusicVolumeStops[gMusicVolumeSetting - 1].kind];
                } else if (gEnvKnobX > gMusicVolumeStops[gMusicVolumeSetting].x) {
                    gEnvKnobX--;
                    sel = kinds.k[gMusicVolumeStops[gMusicVolumeSetting + 1].kind];
                } else {
                    gMenuState &= ~MENU_STICK_HANDLED;
                    sel = kinds.k[gMusicVolumeStops[gMusicVolumeSetting].kind];
                }
                y = 0x65;
                DrawMenuSprite(sel, gEnvKnobX + arg0, 0x67, 8, 0xB);
                break;
            }
        }
        DrawMenuSprite(1, arg0 - bob + 0x1E, y, 0x10, 0xD);
    }
    gMessageSpeed = 4 - gMessageSpeed;
}
/* the Start menu .bss after DrawEnvironmentPage's static (0x8008FB58): the map cursor saved by DrawMapPage */
f32 gMapCursorSavedX;
f32 gMapCursorSavedY;

/* ---- this file's .data (0x80060CB0-0x80061650) starts with the menu's tables, defined here because DrawMapPage's
   static (0x800615E0) follows them; the .bss above is all declared first, so these declarations move none of it ---- */
s8 gMusicVolumeSetting = 2;          /* the music volume setting: an index into gMusicVolumeLevels (sound.c) */
SpriteSize gMenuSpriteSizes[88] = {  /* the menu sprite sheet: width, height per kind */
    { 16, 16 }, { 16, 13 }, { 16, 16 }, { 16, 16 }, { 12, 12 }, { 8, 8 }, { 16, 11 }, { 16, 11 },
    { 12, 10 }, { 12, 10 }, { 8, 10 }, { 8, 10 }, { 8, 10 }, { 8, 10 }, { 8, 10 }, { 8, 10 },
    { 8, 10 }, { 8, 10 }, { 8, 10 }, { 8, 10 }, { 8, 10 }, { 8, 10 }, { 8, 10 }, { 8, 10 },
    { 8, 10 }, { 8, 10 }, { 82, 13 }, { 24, 15 }, { 28, 13 }, { 36, 15 }, { 28, 15 }, { 36, 13 },
    { 20, 11 }, { 86, 14 }, { 54, 12 }, { 42, 12 }, { 84, 7 }, { 80, 3 }, { 8, 11 }, { 8, 11 },
    { 8, 11 }, { 26, 9 }, { 26, 9 }, { 58, 16 }, { 12, 16 }, { 86, 13 }, { 12, 12 }, { 12, 12 },
    { 12, 12 }, { 12, 12 }, { 60, 7 }, { 52, 3 }, { 60, 20 }, { 32, 12 }, { 28, 13 }, { 4, 4 },
    { 4, 4 }, { 4, 4 }, { 4, 4 }, { 4, 4 }, { 4, 4 }, { 4, 4 }, { 100, 14 }, { 150, 2 },
    { 2, 120 }, { 4, 4 }, { 124, 12 }, { 28, 14 }, { 28, 14 }, { 28, 13 }, { 20, 14 }, { 24, 14 },
    { 8, 10 }, { 8, 10 }, { 8, 10 }, { 8, 10 }, { 8, 10 }, { 8, 10 }, { 8, 10 }, { 8, 10 },
    { 8, 10 }, { 8, 10 }, { 8, 10 }, { 12, 16 }, { 12, 16 }, { 8, 1 }, { 26, 9 }, { 26, 9 },
};
s8 gArrowBobOffsets[16] = { -1, -2, -2, -3, -3, -3, -3, -3, -3, -3, -3, -2, -2, -1, 0, 0 };   /* the arrows' bob, by (gMenuFrame >> 2) & 0xF */
u8* gMenuDigitTextures[89] = {        /* each sprite kind's pixels in the sheet; NULL ends the table */
    gMenuSprite00, gMenuSprite01, gMenuSprite02, gMenuSprite03,
    gMenuSprite04, gMenuSprite05, gMenuSprite06, gMenuSprite07,
    gMenuSprite08, gMenuSprite09, gMenuSprite10, gMenuSprite11,
    gMenuSprite12, gMenuSprite13, gMenuSprite14, gMenuSprite15,
    gMenuSprite16, gMenuSprite17, gMenuSprite18, gMenuSprite19,
    gMenuSprite20, gMenuSprite21, gMenuSprite22, gMenuSprite23,
    gMenuSprite24, gMenuSprite25, gMenuSprite26, gMenuSprite27,
    gMenuSprite28, gMenuSprite29, gMenuSprite30, gMenuSprite31,
    gMenuSprite32, gMenuSprite33, gMenuSprite34, gMenuSprite35,
    gMenuSprite36, gMenuSprite37, gMenuSprite38, gMenuSprite39,
    gMenuSprite40, gMenuSprite41, gMenuSprite42, gMenuSprite43,
    gMenuSprite44, gMenuSprite45, gMenuSprite46, gMenuSprite47,
    gMenuSprite48, gMenuSprite49, gMenuSprite50, gMenuSprite51,
    gMenuSprite52, gMenuSprite53, gMenuSprite54, gMenuSprite55,
    gMenuSprite56, gMenuSprite57, gMenuSprite58, gMenuSprite59,
    gMenuSprite60, gMenuSprite61, gMenuSprite62, gMenuSprite63,
    gMenuSprite64, gMenuSprite65, gMenuSprite66, gMenuSprite67,
    gMenuSprite68, gMenuSprite69, gMenuSprite70, gMenuSprite71,
    gMenuSprite72, gMenuSprite73, gMenuSprite74, gMenuSprite75,
    gMenuSprite76, gMenuSprite77, gMenuSprite78, gMenuSprite79,
    gMenuSprite80, gMenuSprite81, gMenuSprite82, gMenuSprite83,
    gMenuSprite84, gMenuSprite85, gMenuSprite86, gMenuSprite87,
    NULL,
};
Gfx gMenuSpriteSetup[3] = {   /* the menu sprite render setup */
    gsDPPipeSync(),
    gsDPSetCombineMode(G_CC_DECALRGBA, G_CC_DECALRGBA),
    gsSPEndDisplayList(),
};
Gfx gMenuSpriteSetupEnvAlpha[3] = {   /* the same, using the env colour's alpha */
    gsDPPipeSync(),
    gsDPSetCombineLERP(TEXEL0, 0, ENVIRONMENT, 0, TEXEL0, 0, ENVIRONMENT, 0, TEXEL0, 0, ENVIRONMENT, 0, TEXEL0, 0, ENVIRONMENT, 0),
    gsSPEndDisplayList(),
};
Gfx D_80060F08[4] = {   /* unreferenced: the same setup with the opaque render mode */
    gsDPPipeSync(),
    gsDPSetRenderMode(G_RM_OPA_SURF, G_RM_OPA_SURF2),
    gsDPSetCombineMode(G_CC_DECALRGBA, G_CC_DECALRGBA),
    gsSPEndDisplayList(),
};
f32 gMapCursorX = -1.0f;            /* the Map page's free cursor; -1 = not placed yet */
f32 gMapCursorY = -1.0f;
s8 gMapLocationTable[298][2] = {     /* the rooms, as (map, room), by the Map page's picture and the mark on it (MapCursorToWorld). Three pairs name no room: the inn's
                                        8, and MAP_SKYE_AND_SHIP_ROOMS 24 and 25; MAP_LIMELIN_HOUSES has rooms 24 and 25, which are in no pair */
    /* picture 0, the Holy Plains */
    { MAP_HOLY_PLAINS, 0 },
    { LOCATION_NEXT_MARK, -1 },      /* 0.0, Melrode */
    { MAP_MELRODE, 0 }, { MAP_MELRODE, 1 },
    { MAP_MELRODE_MONASTERY, 0 }, { MAP_MELRODE_MONASTERY, 1 }, { MAP_MELRODE_MONASTERY, 2 }, { MAP_MELRODE_MONASTERY, 3 },
    { MAP_MELRODE_MONASTERY, 4 }, { MAP_MELRODE_MONASTERY, 5 }, { MAP_MELRODE_MONASTERY, 6 }, { MAP_MELRODE_MONASTERY, 7 },
    { MAP_MELRODE_MONASTERY, 8 }, { MAP_MELRODE_MONASTERY, 9 }, { MAP_MELRODE_MONASTERY, 10 }, { MAP_MELRODE_MONASTERY, 11 },
    { MAP_MELRODE_MONASTERY, 12 }, { MAP_MELRODE_MONASTERY, 13 }, { MAP_MELRODE_MONASTERY, 14 }, { MAP_MELRODE_MONASTERY, 15 },
    { MAP_MELRODE_MONASTERY, 16 }, { MAP_MELRODE_MONASTERY, 17 },
    { MAP_MELRODE_HOUSES, 0 }, { MAP_MELRODE_HOUSES, 1 }, { MAP_MELRODE_HOUSES, 2 }, { MAP_MELRODE_HOUSES, 3 },
    { MAP_MELRODE_HOUSES, 4 }, { MAP_MELRODE_HOUSES, 5 }, { MAP_MELRODE_HOUSES, 6 }, { MAP_MELRODE_HOUSES, 7 },
    { MAP_MELRODE_HOUSES, 8 }, { MAP_MELRODE_HOUSES, 9 }, { MAP_MELRODE_HOUSES, 10 }, { MAP_MELRODE_HOUSES, 11 },
    { MAP_MELRODE_HOUSES, 12 },
    { LOCATION_NEXT_MARK, -1 },      /* 0.1, Dondoran */
    { MAP_DONDORAN, 0 },
    { MAP_DONDORAN_CASTLE, 0 }, { MAP_DONDORAN_CASTLE, 1 }, { MAP_DONDORAN_CASTLE, 2 }, { MAP_DONDORAN_CASTLE, 3 },
    { MAP_DONDORAN_CASTLE, 4 }, { MAP_DONDORAN_CASTLE, 5 }, { MAP_DONDORAN_CASTLE, 6 }, { MAP_DONDORAN_CASTLE, 7 },
    { MAP_DONDORAN_CASTLE, 8 }, { MAP_DONDORAN_CASTLE, 9 }, { MAP_DONDORAN_CASTLE, 10 }, { MAP_DONDORAN_CASTLE, 11 },
    { MAP_DONDORAN_CASTLE, 12 }, { MAP_DONDORAN_CASTLE, 14 }, { MAP_DONDORAN_CASTLE, 15 },
    { MAP_DONDORAN_HOUSES, 0 }, { MAP_DONDORAN_HOUSES, 1 }, { MAP_DONDORAN_HOUSES, 2 }, { MAP_DONDORAN_HOUSES, 3 },
    { MAP_DONDORAN_HOUSES, 4 }, { MAP_DONDORAN_HOUSES, 6 }, { MAP_DONDORAN_HOUSES, 7 }, { MAP_DONDORAN_HOUSES, 8 },
    { MAP_DONDORAN_HOUSES, 9 }, { MAP_DONDORAN_HOUSES, 10 }, { MAP_DONDORAN_HOUSES, 11 }, { MAP_DONDORAN_HOUSES, 12 },
    { MAP_DONDORAN_HOUSES, 13 }, { MAP_DONDORAN_HOUSES, 14 },
    { LOCATION_NEXT_MARK, -1 },      /* 0.2, a house */
    { MAP_DONDORAN_HOUSES, 5 },
    { LOCATION_NEXT_MARK, -1 },      /* 0.3, a house */
    { MAP_DONDORAN_HOUSES, 21 },
    { LOCATION_NEXT_MARK, -1 },      /* 0.4, Connor Forest */
    { MAP_CONNOR_FOREST, 0 }, { MAP_CONNOR_FOREST, 1 }, { MAP_CONNOR_FOREST, 2 },
    { LOCATION_NEXT_PICTURE, -1 },   /* 1, the Dondoran Flats */
    { MAP_DONDORAN_FLATS, 0 },
    { LOCATION_NEXT_MARK, -1 },      /* 1.0, a house */
    { MAP_DONDORAN_HOUSES, 15 }, { MAP_DONDORAN_HOUSES, 16 }, { MAP_DONDORAN_HOUSES, 17 }, { MAP_DONDORAN_HOUSES, 18 },
    { MAP_DONDORAN_HOUSES, 19 }, { MAP_DONDORAN_HOUSES, 20 },
    { LOCATION_NEXT_MARK, -1 },      /* 1.1, a ferry landing */
    { MAP_DONDORAN_FLATS, 1 },
    { LOCATION_NEXT_MARK, -1 },      /* 1.2, Glencoe Forest */
    { MAP_GLENCOE_FOREST, 0 }, { MAP_GLENCOE_FOREST, 1 }, { MAP_GLENCOE_FOREST, 2 },
    { LOCATION_NEXT_PICTURE, -1 },   /* 2, West Carmagh */
    { MAP_WEST_CARMAGH, 0 },
    { LOCATION_NEXT_MARK, -1 },      /* 2.0, a ferry landing */
    { MAP_WEST_CARMAGH, 1 },
    { LOCATION_NEXT_MARK, -1 },      /* 2.1, Larapool */
    { MAP_LARAPOOL, 0 }, { MAP_LARAPOOL, 1 }, { MAP_LARAPOOL, 2 },
    { MAP_LARAPOOL_INN, 0 }, { MAP_LARAPOOL_INN, 1 }, { MAP_LARAPOOL_INN, 2 }, { MAP_LARAPOOL_INN, 3 }, { MAP_LARAPOOL_INN, 4 },
    { MAP_LARAPOOL_INN, 5 }, { MAP_LARAPOOL_INN, 6 }, { MAP_LARAPOOL_INN, 7 }, { MAP_LARAPOOL_INN, 8 },
    { MAP_LARAPOOL_HOUSES, 0 }, { MAP_LARAPOOL_HOUSES, 1 }, { MAP_LARAPOOL_HOUSES, 2 }, { MAP_LARAPOOL_HOUSES, 3 },
    { MAP_LARAPOOL_HOUSES, 4 },
    { LOCATION_NEXT_MARK, -1 },      /* 2.2, Normoon */
    { MAP_NORMOON, 0 },
    { MAP_NORMOON_ROOMS, 0 }, { MAP_NORMOON_ROOMS, 1 }, { MAP_NORMOON_ROOMS, 2 }, { MAP_NORMOON_ROOMS, 3 },
    { MAP_NORMOON_HOUSES, 0 }, { MAP_NORMOON_HOUSES, 1 }, { MAP_NORMOON_HOUSES, 2 }, { MAP_NORMOON_HOUSES, 3 },
    { MAP_NORMOON_HOUSES, 4 }, { MAP_NORMOON_HOUSES, 5 }, { MAP_NORMOON_HOUSES, 6 }, { MAP_NORMOON_HOUSES, 7 },
    { MAP_NORMOON_HOUSES, 8 }, { MAP_NORMOON_HOUSES, 9 }, { MAP_NORMOON_HOUSES, 10 }, { MAP_NORMOON_HOUSES, 11 },
    { LOCATION_NEXT_MARK, -1 },      /* 2.3, a house */
    { MAP_LARAPOOL_HOUSES, 6 },
    { LOCATION_NEXT_MARK, -1 },      /* 2.4, a house */
    { MAP_LARAPOOL_HOUSES, 5 },
    { LOCATION_NEXT_MARK, -1 },      /* 2.5, a house */
    { MAP_LARAPOOL_HOUSES, 7 },
    { LOCATION_NEXT_MARK, -1 },      /* 2.6, Windward Forest */
    { MAP_WINDWARD_FOREST, 0 }, { MAP_WINDWARD_FOREST, 1 }, { MAP_WINDWARD_FOREST, 2 },
    { LOCATION_NEXT_MARK, -1 },      /* 2.7, Cull Hazard */
    { MAP_CULL_HAZARD, 0 },
    { LOCATION_NEXT_MARK, -1 },      /* 2.8, Blue Cave */
    { MAP_BLUE_CAVE, 0 }, { MAP_BLUE_CAVE, 1 }, { MAP_BLUE_CAVE, 2 }, { MAP_BLUE_CAVE, 3 }, { MAP_BLUE_CAVE, 4 },
    { LOCATION_NEXT_PICTURE, -1 },   /* 3, East Limelin */
    { MAP_EAST_LIMELIN, 0 },
    { LOCATION_NEXT_MARK, -1 },      /* 3.0, a ferry landing */
    { MAP_EAST_LIMELIN, 1 },
    { LOCATION_NEXT_MARK, -1 },      /* 3.1, Limelin */
    { MAP_LIMELIN, 0 }, { MAP_LIMELIN, 1 },
    { MAP_LIMELIN_HOUSES, 0 }, { MAP_LIMELIN_HOUSES, 1 }, { MAP_LIMELIN_HOUSES, 2 }, { MAP_LIMELIN_HOUSES, 3 },
    { MAP_LIMELIN_HOUSES, 4 }, { MAP_LIMELIN_HOUSES, 5 }, { MAP_LIMELIN_HOUSES, 6 }, { MAP_LIMELIN_HOUSES, 7 },
    { MAP_LIMELIN_HOUSES, 8 }, { MAP_LIMELIN_HOUSES, 9 }, { MAP_LIMELIN_HOUSES, 10 }, { MAP_LIMELIN_HOUSES, 11 },
    { MAP_LIMELIN_HOUSES, 12 }, { MAP_LIMELIN_HOUSES, 13 }, { MAP_LIMELIN_HOUSES, 14 }, { MAP_LIMELIN_HOUSES, 15 },
    { MAP_LIMELIN_HOUSES, 16 }, { MAP_LIMELIN_HOUSES, 17 }, { MAP_LIMELIN_HOUSES, 18 }, { MAP_LIMELIN_HOUSES, 19 },
    { MAP_LIMELIN_HOUSES, 20 }, { MAP_LIMELIN_HOUSES, 21 },
    { MAP_LIMELIN_CASTLE, 0 }, { MAP_LIMELIN_CASTLE, 1 }, { MAP_LIMELIN_CASTLE, 2 }, { MAP_LIMELIN_CASTLE, 3 },
    { MAP_LIMELIN_CASTLE, 4 }, { MAP_LIMELIN_CASTLE, 5 }, { MAP_LIMELIN_CASTLE, 6 }, { MAP_LIMELIN_CASTLE, 7 },
    { MAP_LIMELIN_CASTLE, 8 }, { MAP_LIMELIN_CASTLE, 9 }, { MAP_LIMELIN_CASTLE, 10 }, { MAP_LIMELIN_CASTLE, 11 },
    { MAP_LIMELIN_CASTLE, 12 },
    { LOCATION_NEXT_MARK, -1 },      /* 3.2, a house */
    { MAP_LIMELIN_HOUSES, 22 },
    { LOCATION_NEXT_MARK, -1 },      /* 3.3, a house */
    { MAP_LIMELIN_HOUSES, 23 },
    { LOCATION_NEXT_MARK, -1 },      /* 3.4, Baragoon Tunnel */
    { MAP_BARAGOON_TUNNEL, 0 },
    { LOCATION_NEXT_PICTURE, -1 },   /* 4, Dindom Dries */
    { MAP_DINDOM_DRIES, 0 },
    { LOCATION_NEXT_MARK, -1 },      /* 4.0, Greenoch */
    { MAP_GREENOCH_BRANNOCH_HOUSES, 0 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 1 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 2 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 3 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 4 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 5 },
    { LOCATION_NEXT_MARK, -1 },      /* 4.1, a house */
    { MAP_GREENOCH_BRANNOCH_HOUSES, 19 },
    { LOCATION_NEXT_MARK, -1 },      /* 4.2, a house */
    { MAP_GREENOCH_BRANNOCH_HOUSES, 20 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 21 },
    { LOCATION_NEXT_MARK, -1 },      /* 4.3, Boil Hole */
    { MAP_BOIL_HOLE, 0 },
    { LOCATION_NEXT_PICTURE, -1 },   /* 5, Baragoon Moor */
    { MAP_BRANNOCH_AND_MOOR, 2 },
    { LOCATION_NEXT_MARK, -1 },      /* 5.0, a house */
    { MAP_GREENOCH_BRANNOCH_HOUSES, 22 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 23 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 24 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 25 },
    { LOCATION_NEXT_MARK, -1 },      /* 5.1, Brannoch */
    { MAP_GREENOCH_BRANNOCH_HOUSES, 6 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 7 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 8 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 9 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 10 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 11 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 12 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 13 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 14 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 15 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 16 }, { MAP_GREENOCH_BRANNOCH_HOUSES, 17 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 18 },
    { MAP_BRANNOCH_AND_MOOR, 0 },
    { LOCATION_NEXT_MARK, -1 },      /* 5.2, Brannoch Castle */
    { MAP_BRANNOCH_CASTLE, 0 }, { MAP_BRANNOCH_CASTLE, 1 }, { MAP_BRANNOCH_CASTLE, 2 }, { MAP_BRANNOCH_CASTLE, 3 },
    { MAP_BRANNOCH_CASTLE, 4 }, { MAP_BRANNOCH_CASTLE, 5 }, { MAP_BRANNOCH_CASTLE, 6 }, { MAP_BRANNOCH_CASTLE, 7 },
    { MAP_BRANNOCH_CASTLE, 8 }, { MAP_BRANNOCH_CASTLE, 9 }, { MAP_BRANNOCH_CASTLE, 10 }, { MAP_BRANNOCH_CASTLE, 11 },
    { MAP_BRANNOCH_CASTLE, 12 }, { MAP_BRANNOCH_CASTLE, 13 }, { MAP_BRANNOCH_CASTLE, 14 }, { MAP_BRANNOCH_CASTLE, 15 },
    { MAP_BRANNOCH_AND_MOOR, 1 }, { MAP_BRANNOCH_AND_MOOR, 3 }, { MAP_BRANNOCH_AND_MOOR, 4 }, { MAP_BRANNOCH_AND_MOOR, 5 },
    { MAP_BRANNOCH_AND_MOOR, 6 }, { MAP_BRANNOCH_AND_MOOR, 7 },
    { LOCATION_NEXT_PICTURE, -1 },   /* 6, the Isle of Skye */
    { MAP_ISLE_OF_SKYE, 0 }, { MAP_ISLE_OF_SKYE, 1 },
    { MAP_SKYE_AND_SHIP_ROOMS, 0 }, { MAP_SKYE_AND_SHIP_ROOMS, 1 },
    { MAP_NEPTYS_LAIR, 0 },
    { LOCATION_NEXT_PICTURE, -1 },   /* 7, Loch Kilderey */
    { MAP_SKYE_AND_SHIP_ROOMS, 5 }, { MAP_SKYE_AND_SHIP_ROOMS, 8 }, { MAP_SKYE_AND_SHIP_ROOMS, 9 },
    { MAP_SKYE_AND_SHIP_ROOMS, 2 }, { MAP_SKYE_AND_SHIP_ROOMS, 3 }, { MAP_SKYE_AND_SHIP_ROOMS, 4 },
    { MAP_ISLE_OF_SKYE, 2 },
    { LOCATION_NEXT_PICTURE, -1 },   /* 8, Shamwood */
    { MAP_SHAMWOOD, 0 }, { MAP_SHAMWOOD, 1 },
    { MAP_SHAMWOOD_ROOMS, 0 }, { MAP_SHAMWOOD_ROOMS, 1 }, { MAP_SHAMWOOD_ROOMS, 2 },
    { LOCATION_NEXT_PICTURE, -1 },   /* 9, the World of Mammon */
    { MAP_MELRODE, 2 }, { MAP_MELRODE, 3 }, { MAP_MELRODE, 4 },
    { MAP_DONDORAN_CASTLE, 13 },
    { MAP_WORLD_OF_MAMMON, 0 }, { MAP_WORLD_OF_MAMMON, 1 }, { MAP_WORLD_OF_MAMMON, 2 }, { MAP_WORLD_OF_MAMMON, 3 },
    { MAP_WORLD_OF_MAMMON, 4 }, { MAP_WORLD_OF_MAMMON, 5 }, { MAP_WORLD_OF_MAMMON, 6 }, { MAP_WORLD_OF_MAMMON, 7 },
    { MAP_WORLD_OF_MAMMON, 8 }, { MAP_WORLD_OF_MAMMON, 9 }, { MAP_WORLD_OF_MAMMON, 10 },
    { MAP_MELRODE_HOUSES, 13 },
    { MAP_SKYE_AND_SHIP_ROOMS, 6 }, { MAP_SKYE_AND_SHIP_ROOMS, 7 }, { MAP_SKYE_AND_SHIP_ROOMS, 24 },
    { MAP_SKYE_AND_SHIP_ROOMS, 25 },
    { LOCATION_END, -1 },
};
s16 gMapPageMarkers[6][9][2] = {     /* per region map: its markers' x, y */
    { { 150, 10 }, { 90, 115 }, { 143, 128 }, { 131, 70 }, { 98, 167 }, { -1, -1 }, { -1, -1 }, { -1, -1 }, { -1, -1 } },
    { { 150, 162 }, { 132, 152 }, { 70, 80 }, { -1, -1 }, { -1, -1 }, { -1, -1 }, { -1, -1 }, { -1, -1 }, { -1, -1 } },
    { { 187, 88 }, { 134, 31 }, { 100, 164 }, { 171, 82 }, { 142, 140 }, { 107, 113 }, { 131, 155 }, { 96, 147 }, { 135, 17 } },
    { { 34, 63 }, { 182, 47 }, { 27, 74 }, { 185, 150 }, { 178, 166 }, { -1, -1 }, { -1, -1 }, { -1, -1 }, { -1, -1 } },
    { { 67, 54 }, { 122, 36 }, { 125, 62 }, { 24, 82 }, { -1, -1 }, { -1, -1 }, { -1, -1 }, { -1, -1 }, { -1, -1 } },
    { { 177, 88 }, { 88, 98 }, { 70, 97 }, { -1, -1 }, { -1, -1 }, { -1, -1 }, { -1, -1 }, { -1, -1 }, { -1, -1 } },
};
u16* gMapPagePalettes[6] = {          /* the region maps' palettes: each file's first 0x200 bytes, as loaded */
    gMapPageImage0Palette, gMapPageImage1Palette, gMapPageImage2Palette,
    gMapPageImage3Palette, gMapPageImage4Palette, gMapPageImage5Palette,
};
typedef char MapPageStripCount[MAP_PAGE_STRIPS == 24 ? 1 : -1];   /* MAP_PAGE_IMAGE_STRIPS lists 24 strips */
u8* gMapPageStrips[6][MAP_PAGE_STRIPS] = {   /* the region maps' strips, in each image as loaded */
    MAP_PAGE_IMAGE_STRIPS(gMapPageImage0Pixels),
    MAP_PAGE_IMAGE_STRIPS(gMapPageImage1Pixels),
    MAP_PAGE_IMAGE_STRIPS(gMapPageImage2Pixels),
    MAP_PAGE_IMAGE_STRIPS(gMapPageImage3Pixels),
    MAP_PAGE_IMAGE_STRIPS(gMapPageImage4Pixels),
    MAP_PAGE_IMAGE_STRIPS(gMapPageImage5Pixels),
};
s16 gMapPageScale[2][6] = {   /* the region maps' scale: [0] divides world x, [1] world z */
    { 26, 20, 24, 24, 34, 13 },
    { 26, 21, 23, 24, 28, 13 },
};
s16 gMapPageOrigin[2][6] = {   /* their origin, added after the scale */
    { 139, 125, 124, 124, 88, 133 },
    { 88, 95, 87, 78, 60, 96 },
};
MapPageImage gMapPageImages[10] = {  /* the six region maps, then the four cards: where each loads (its link address), its ROM block */
    { map_image_0_VRAM, map_image_0_ROM_START, map_image_0_ROM_END },
    { map_image_1_VRAM, map_image_1_ROM_START, map_image_1_ROM_END },
    { map_image_2_VRAM, map_image_2_ROM_START, map_image_2_ROM_END },
    { map_image_3_VRAM, map_image_3_ROM_START, map_image_3_ROM_END },
    { map_image_4_VRAM, map_image_4_ROM_START, map_image_4_ROM_END },
    { map_image_5_VRAM, map_image_5_ROM_START, map_image_5_ROM_END },
    { map_card_jp_6_VRAM, map_card_jp_6_ROM_START, map_card_jp_6_ROM_END },
    { map_card_jp_7_VRAM, map_card_jp_7_ROM_START, map_card_jp_7_ROM_END },
    { map_card_jp_8_VRAM, map_card_jp_8_ROM_START, map_card_jp_8_ROM_END },
    { map_card_jp_9_VRAM, map_card_jp_9_ROM_START, map_card_jp_9_ROM_END },
};
u16* gMapCardPalettes[4] = { gMapPageCard6Palette, gMapPageCard7Palette, gMapPageCard8Palette, gMapPageCard9Palette };   /* the cards' palettes, as loaded */
/* each card's halves, as loaded: [0] its first gMapCardSizes[n][1] rows, [1] the next [n][2] (no JP card has a second
   half, and the game points [1] at the first) */
u8* gMapCardImages[4][2] = {
    { gMapPageCard6Pixels, gMapPageCard6Pixels }, { gMapPageCard7Pixels, gMapPageCard7Pixels },
    { gMapPageCard8Pixels, gMapPageCard8Pixels }, { gMapPageCard9Pixels, gMapPageCard9Pixels },
};
u8 gMapCardSizes[4][3] = { { 65, 18, 0 }, { 65, 19, 0 }, { 96, 17, 0 }, { 99, 18, 0 } };   /* their width, then the rows of each half */
s16 gMapCardPositions[4][2] = { { 127, 112 }, { 127, 112 }, { 112, 112 }, { 110, 112 } };   /* their x, y */
SliderKinds gSliderKinds = { { 0x28, 0x27, 0x26 } };
SliderStop gMessageSpeedStops[5] = { { 138, 0 }, { 159, 0 }, { 179, 1 }, { 199, 2 }, { 219, 2 } };
SliderStop D_800615C0[3] = { { 0, 0 }, { 0, 0 }, { 0, 0 } };   /* unreferenced: zero */
SliderStop gMusicVolumeStops[5] = { { 138, 0 }, { 159, 0 }, { 179, 1 }, { 199, 2 }, { 219, 2 } };
/* The Start menu's Map page: the picture of the region Brian is in, or a card with the place's name, his mark, and
 * the cursor that A sets free; and what the stick and the buttons do there. */
void DrawMapPage(s32 arg0) {
    static s32 sLoadedMapImage = -1;
    s32 mx;
    s32 my;
    s32 x;
    s32 rows;
    s32 s;
    s32 n;
    s32 y;
    f32 d;

    s = 0;
    if (gMapPageImageId < 6) {
        if (gMapPageImageId != sLoadedMapImage) {
            dma_write(gMapPageImages[gMapPageImageId].romStart, gMapPageImages[gMapPageImageId].ram,
                      gMapPageImages[gMapPageImageId].romEnd - gMapPageImages[gMapPageImageId].romStart);
            sLoadedMapImage = gMapPageImageId;
        }
        mx = MAP_PAGE_IMAGE_WIDTH;
        rows = MAP_PAGE_STRIP_ROWS;
        x = arg0 + 39;
        y = 29;
        if (x < 0) {
            if (x + mx < 0) {
                rows = 0;
            } else {
                s = -x;
                x = 0;
                mx -= s;
                s <<= 5;
            }
        }
        if (x > 320) {
            rows = 0;
        } else if (x + mx > 320) {
            mx -= x + mx - 320;
            s = 0;
        }
        if (rows) {
            gDPPipeSync(gDisplayListHead++);
            gDPLoadTLUT_pal256(gDisplayListHead++, gMapPagePalettes[gMapPageImageId]);
            for (n = 0; n < MAP_PAGE_STRIPS; n++) {
                if (n == MAP_PAGE_STRIPS - 1) {
                    rows = MAP_PAGE_LAST_STRIP_ROWS;
                }
                gDPLoadTextureTile(gDisplayListHead++, gMapPageStrips[gMapPageImageId][n], G_IM_FMT_CI, G_IM_SIZ_8b,
                                   MAP_PAGE_IMAGE_WIDTH, rows, 0, 0, MAP_PAGE_IMAGE_WIDTH - 1, rows - 1, 0, G_TX_WRAP,
                                   G_TX_WRAP, G_TX_NOMASK, G_TX_NOMASK, G_TX_NOLOD, G_TX_NOLOD);
                gSPTextureRectangle(gDisplayListHead++, x << 2, y << 2, (x + mx) << 2, (y + rows) << 2,
                                    G_TX_RENDERTILE, s, 0, 1 << 10, 1 << 10);
                gDPPipeSync(gDisplayListHead++);
                y += rows;
            }
            EndMenuDraw();
        }
    } else {
        DrawMenuSprite(0, arg0 + 0x28, 0x1E, 0xF0, 0xB4);
        DrawMenuSprite(0x38, arg0 + 0x29, 0x1F, 0xED, 1);
        DrawMenuSprite(0x38, arg0 + 0x29, 0x20, 1, 0xB1);
        DrawMenuSprite(0x39, arg0 + 0x29, 0xD0, 0xEE, 1);
        DrawMenuSprite(0x39, arg0 + 0x117, 0x1F, 1, 0xB2);
        DrawMenuSprite(0x37, arg0 + 0x2C, 0xD4, 0xF0, 3);
        DrawMenuSprite(0x37, arg0 + 0x11A, 0x25, 2, 0xB2);
        DrawMenuSprite(0x37, arg0 + 0x27, 0x1D, 0xF2, 1);
        DrawMenuSprite(0x37, arg0 + 0x27, 0xD3, 0xF2, 1);
        DrawMenuSprite(0x37, arg0 + 0x27, 0x1E, 1, 0xB3);
        DrawMenuSprite(0x37, arg0 + 0x119, 0x1E, 1, 0xB3);
        if (gMapPageImageId != sLoadedMapImage) {
            dma_write(gMapPageImages[gMapPageImageId].romStart, gMapPageImages[gMapPageImageId].ram,
                      gMapPageImages[gMapPageImageId].romEnd - gMapPageImages[gMapPageImageId].romStart);
            sLoadedMapImage = gMapPageImageId;
        }
        n = gMapPageImageId - 6;
        mx = gMapCardSizes[n][0];
        rows = gMapCardSizes[n][1];
        x = gMapCardPositions[n][0] + arg0;
        y = gMapCardPositions[n][1];
        if (x < 0) {
            if (x + mx < 0) {
                rows = 0;
            } else {
                s = -x;
                x = 0;
                mx -= s;
                s <<= 5;
            }
        }
        if (x > 320) {
            rows = 0;
        } else if (x + mx > 320) {
            mx -= x + mx - 320;
            s = 0;
        }
        if (rows) {
            gDPLoadTLUT_pal256(gDisplayListHead++, gMapCardPalettes[n]);
            gMenuState &= ~MENU_SHEET_TLUT;
            gDPLoadTextureTile(gDisplayListHead++, gMapCardImages[n][0], G_IM_FMT_CI, G_IM_SIZ_8b, gMapCardSizes[n][0],
                               gMapCardSizes[n][1], 0, 0, gMapCardSizes[n][0] - 1, gMapCardSizes[n][1] - 1, 0, G_TX_WRAP,
                               G_TX_WRAP, G_TX_NOMASK, G_TX_NOMASK, G_TX_NOLOD, G_TX_NOLOD);
            gDPPipeSync(gDisplayListHead++);
            gSPTextureRectangle(gDisplayListHead++, x << 2, y << 2, (x + mx) << 2, (y + rows) << 2, G_TX_RENDERTILE,
                                s, 0, 1 << 10, 1 << 10);
            gDPPipeSync(gDisplayListHead++);
            gDPLoadTextureTile(gDisplayListHead++, gMapCardImages[n][1], G_IM_FMT_CI, G_IM_SIZ_8b, gMapCardSizes[n][0],
                               gMapCardSizes[n][2], 0, 0, gMapCardSizes[n][0] - 1, gMapCardSizes[n][2] - 1, 0, G_TX_WRAP,
                               G_TX_WRAP, G_TX_NOMASK, G_TX_NOMASK, G_TX_NOLOD, G_TX_NOLOD);
            gDPPipeSync(gDisplayListHead++);
            gSPTextureRectangle(gDisplayListHead++, x << 2, (y + gMapCardSizes[n][1]) << 2, (x + mx) << 2,
                                (y + rows + gMapCardSizes[n][2]) << 2, G_TX_RENDERTILE, s, 0, 1 << 10, 1 << 10);
            EndMenuDraw();
        }
    }
    DrawMenuSprite(5, arg0 + 0x45, 0x1C, 7, 7);
    DrawMenuSprite(5, arg0 + 0xF3, 0x1C, 7, 7);
    n = (gMenuFrame >> 2) & 0xF;
    n = gArrowBobOffsets[n];
    DrawMenuSprite(6, arg0 + n + 0x36, 0x1A, 0xE, 0xB);
    DrawMenuSprite(7, arg0 - n + 0xFB, 0x1A, 0xE, 0xB);
    DrawMenuSprite(0x2B, arg0 + 0x83, 0x18, 0x3A, 0x10);
    if (gMapPageImageId < 6) {
        if (gMapPageMarker < 0) {
            mx = gPlayerState.brian.transform.pos.x;
            mx /= gMapPageScale[0][gMapPageImageId];
            mx += gMapPageOrigin[0][gMapPageImageId];
            my = gPlayerState.brian.transform.pos.z;
            my /= gMapPageScale[1][gMapPageImageId];
            my += gMapPageOrigin[1][gMapPageImageId];
        } else {
            mx = gMapPageMarkers[gMapPageImageId][gMapPageMarker][0];
            my = gMapPageMarkers[gMapPageImageId][gMapPageMarker][1];
        }
        if (gMenuFrame & 0x20) {
            DrawMenuSprite(0x2C, arg0 + mx + 0x23, my + 0xD, 0xC, 0x10);
        }
        if (gMapPageMarker < 0) {
            if (gMapCursorX == -1.0f) {
                gMapCursorX = mx;
                gMapCursorY = my;
            }
            if (gMapFreeCursor) {
                d = gStickX;
                if (d > 0.0f) {
                    d -= 5.0f;
                    if (d < 0.0f) {
                        d = 0.0f;
                    }
                } else {
                    d += 5.0f;
                    if (d > 0.0f) {
                        d = 0.0f;
                    }
                }
                gMapCursorX += d * 0.08;
                d = gStickY;
                if (d > 0.0f) {
                    d -= 5.0f;
                    if (d < 0.0f) {
                        d = 0.0f;
                    }
                } else {
                    d += 5.0f;
                    if (d > 0.0f) {
                        d = 0.0f;
                    }
                }
                gMapCursorY -= d * 0.08;
                if (gMapCursorX < 6.0f) {
                    gMapCursorX = 6.0f;
                } else if (gMapCursorX > 236.0f) {
                    gMapCursorX = 236.0f;
                }
                if (gMapCursorY < 6.0f) {
                    gMapCursorY = 6.0f;
                } else if (gMapCursorY > 178.0f) {
                    gMapCursorY = 178.0f;
                }
            }
            mx = gMapCursorX;
            my = gMapCursorY;
            mx -= gMapPageOrigin[0][gMapPageImageId];
            my -= gMapPageOrigin[1][gMapPageImageId];
            gCompassTargetX = gMapPageScale[0][gMapPageImageId] * mx;
            gCompassTargetZ = gMapPageScale[1][gMapPageImageId] * my;
            x = -2;
            if (gMapFreeCursor) {
                y = -2;
                my = 6;
            } else {
                y = 0;
                my = 5;
            }
            DrawMenuSprite(0x55, arg0 + gMapCursorX + 39.0f + x, gMapCursorY + 29.0f - 1.0f, my, 1);
            DrawMenuSprite(4, arg0 + gMapCursorX + 39.0f - 2.0f, gMapCursorY + 29.0f - 12.0f + y, 0xC, 0xC);
        }
    }
    if (!(gMenuState & MENU_TURNING_PAGE)) {
        if (!gMapFreeCursor) {
            if ((gStickX > 20) || (gButtonsHeld & R_TRIG)) {
                gMenuState |= MENU_TURNING_PAGE;
                gPageTurnFrames = 0x1F;
                PlaySound(0, SFX_CURSOR, 0xFF);
            } else if ((gStickX < -20) || (gButtonsHeld & Z_TRIG)) {
                gMenuState |= (MENU_TURNING_PAGE | MENU_TURN_BACK);
                gPageTurnFrames = 0x1F;
                PlaySound(0, SFX_CURSOR, 0xFF);
            }
        }
        if ((gMapPageImageId < 6) && (gMapPageMarker < 0)) {
            if (!gMapFreeCursor) {
                gMapCursorSavedX = gMapCursorX;
                gMapCursorSavedY = gMapCursorY;
            }
            if (gButtonsPressed & A_BUTTON) {
                gMapFreeCursor ^= 1;
                gMenuState ^= MENU_PAGE_MODE;
                PlaySound(0, SFX_SWISH, 0xFF);
            } else if ((gButtonsPressed & B_BUTTON) && gMapFreeCursor) {
                gMapCursorX = gMapCursorSavedX;
                gMapCursorY = gMapCursorSavedY;
                PlaySound(0, SFX_SPELL_UNDO, 0xFF);
            }
        }
    }
}

/* ---- the rest of this file's .data (0x800615E4-0x80061650), after DrawMapPage's static at 0x800615E0: the
   definitions keep this place in the text, so nothing above declares them. */
GaugePalettes gGaugePalettes = { { gGaugeBackPalette, gGaugeShadePalette, gGaugeFillPalette, gGaugeRingPalette } };
GaugeTextures gGaugeTextures = { { { gGaugeBackLeft, gGaugeBackRight }, { gGaugeShadeLeft, gGaugeShadeRight }, { gGaugeFillLeft, gGaugeFillRight }, { gGaugeRingLeft, gGaugeRingRight } } };
MenuBgRows gStripTexHeights = { { 32, 32, 32, 24 } };        /* the strips' texture heights */
MenuBgRows gStripHeights = { { 26, 26, 26, 20 } };        /* the strips' heights on screen */
MenuBgTextures gMenuBgTextures = { { gMenuBgTexture0, gMenuBgTexture1, gMenuBgTexture2, gMenuBgTexture3 } };
DigitText gZeroDigitText = { { 0xA0, 0xC0, 0x80, 0x00, 0xFF } };

void DrawElementsPage(s32 x) {
    s32 n;
    s32 stick;
    f32 bar;

    DrawMenuSprite(0, x + 0x28, 0x1E, 0xF0, 0x9F);
    DrawMenuSprite(0x37, x + 0x2B, 0xBE, 0xF0, 3);
    DrawMenuSprite(0x37, x + 0x119, 0x24, 2, 0x9A);
    DrawMenuSprite(0x37, x + 0x27, 0x1D, 0xF2, 1);
    DrawMenuSprite(0x37, x + 0x27, 0xBD, 0xF2, 1);
    DrawMenuSprite(0x37, x + 0x27, 0x1E, 1, 0x9F);
    DrawMenuSprite(0x37, x + 0x118, 0x1E, 1, 0x9F);
    DrawMenuSprite(0x38, x + 0x29, 0x1F, 0xED, 1);
    DrawMenuSprite(0x38, x + 0x29, 0x20, 1, 0x9B);
    DrawMenuSprite(0x39, x + 0x29, 0xBB, 0xEE, 1);
    DrawMenuSprite(0x39, x + 0x116, 0x1F, 1, 0x9C);
    DrawMenuSprite(5, x + 0x45, 0x1C, 7, 7);
    DrawMenuSprite(5, x + 0xF3, 0x1C, 7, 7);

    n = (gMenuFrame >> 2) & 0xF;
    n = gArrowBobOffsets[n];

    DrawMenuSprite(6, x + n + 0x36, 0x1A, 0xE, 0xB);
    DrawMenuSprite(7, (x - n) + 0xFB, 0x1A, 0xE, 0xB);
    DrawMenuSprite(0x2D, x + 0x75, 0x19, 0x56, 0xD);

    DrawMenuSprite(0x32, x + 0xA5, 0x35, 0x35, 6);
    DrawMenuSprite(0x32, x + 0x31, 0x78, 0x35, 6);
    DrawMenuSprite(0x32, x + 0xD9, 0x78, 0x35, 6);
    DrawMenuSprite(0x32, x + 0xA5, 0xAE, 0x35, 6);

    DrawMenuSprite(0x14, x + 0x86, 0x34, 8, 0xA);
    DrawMenuSprite(0x14, x + 0x47, 0x6B, 8, 0xA);
    DrawMenuSprite(0x14, x + 0xF0, 0x6B, 8, 0xA);
    DrawMenuSprite(0x14, x + 0x86, 0xAD, 8, 0xA);

    DrawMenuSprite(0x2E, x + 0x9A, 0x3D, 0xC, 0xC);
    DrawMenuSprite(0x2F, x + 0x67, 0x6F, 0xC, 0xC);
    DrawMenuSprite(0x30, x + 0xCC, 0x6F, 0xC, 0xC);
    DrawMenuSprite(0x31, x + 0x9A, 0xA1, 0xC, 0xC);
    DrawMenuSprite(0x15, x + 0xA7, 0x92, 8, 0xA);

    DrawMenuNumber(2, x + 0x8D, 0x34, 0x32U, 0xA);
    DrawMenuNumber(2, x + 0x4E, 0x6B, 0x32U, 0xA);
    DrawMenuNumber(2, x + 0xF7, 0x6B, 0x32U, 0xA);
    DrawMenuNumber(2, x + 0x8D, 0xAD, 0x32U, 0xA);
    n = gBrianStats.spirits[0];
    DrawMenuNumber(2, x + 0x78, 0x34, n, 0xA);
    n = gBrianStats.spirits[1];
    DrawMenuNumber(2, x + 0x39, 0x6B, n, 0xA);
    n = gBrianStats.spirits[3];
    DrawMenuNumber(2, x + 0xE2, 0x6B, n, 0xA);
    n = gBrianStats.spirits[2];
    DrawMenuNumber(2, x + 0x78, 0xAD, n, 0xA);

    bar = gBrianStats.spirits[0];
    bar /= 50.0f;
    bar *= 50.0f;
    DrawMenuSprite(0x33, x + 0xA6, 0x36, bar, 3);
    bar = gBrianStats.spirits[1];
    bar /= 50.0f;
    bar *= 50.0f;
    DrawMenuSprite(0x33, x + 0x32, 0x79, bar, 3);
    bar = gBrianStats.spirits[3];
    bar /= 50.0f;
    bar *= 50.0f;
    DrawMenuSprite(0x33, x + 0xDA, 0x79, bar, 3);
    bar = gBrianStats.spirits[2];
    bar /= 50.0f;
    bar *= 50.0f;
    DrawMenuSprite(0x33, x + 0xA6, 0xAF, bar, 3);

    n = (gBrianStatsExp * 100) / gSpiritExpTable[gBrianStatsSpiritLevel];
    if (n > 100) {
        n = 100;
    }
    DrawMenuNumber(3, x + 0x91, 0x92, n, 0xA);
    DrawElementGauge(n, x);
    if (!(gMenuState & MENU_TURNING_PAGE)) {
        stick = gStickX;
        if ((stick > 20) || (gButtonsHeld & R_TRIG)) {
            gMenuState |= MENU_TURNING_PAGE;
            gPageTurnFrames = 0x1F;
            PlaySound(0, SFX_CURSOR, 0xFF);
        } else if ((stick < -20) || (gButtonsHeld & Z_TRIG)) {
            gMenuState |= (MENU_TURNING_PAGE | MENU_TURN_BACK);
            gPageTurnFrames = 0x1F;
            PlaySound(0, SFX_CURSOR, 0xFF);
        }
    }
}
/* Draws one picture of the menus' sheet, by its kind, at a place and in a size. */
void DrawMenuSprite(s32 sprite, s32 x, s32 y, s32 w, s32 h) {
    s32 pal;
    s32 cms;
    s32 cmt;
    s32 masks;
    s32 maskt;
    s32 shifts;
    s32 shiftt;
    s32 s;
    s32 t;
    s32 dsdx;
    s32 dtdy;
    s32 uls;
    s32 lrx;
    s32 lrs;
    s32 lrt;
    u8* image;
    s32 width;
    s32 alpha;
    s32 skip;

    alpha = 0;
    skip = 0;
    image = gMenuDigitTextures[sprite];
    lrs = gMenuSpriteSizes[sprite].w - 1;
    lrt = gMenuSpriteSizes[sprite].h - 1;
    width = gMenuSpriteSizes[sprite].w;
    maskt = 0;
    masks = 0;
    t = 0;
    s = 0;
    dsdx = dtdy = 0x400;
    pal = 0;
    cms = 0;
    cmt = 0;
    shifts = 0;
    shiftt = 0;
    uls = 0;
    switch (sprite) {
        case 0:
            maskt = 4;
            masks = 4;
            s = (x & 0xF) << 5;
            t = (y & 0xF) << 5;
            break;
        case 0x3C:
            alpha = -0x80;
            dtdy = 0;
            dsdx = 0;
            break;
        case 0x3E:
            alpha = 0x50;
            break;
        case 0x37:
        case 0x38:
        case 0x39:
            dtdy = 0;
            dsdx = 0;
            break;
        case 0x3D:
            dsdx = 0;
            break;
    }
    if (x < 0) {
        if (x + w < 0) {
            skip = -1;
        } else {
            lrx = -x; /* RULE-EXCEPTION R30: one local for the left overhang and the right edge: a second one makes the frame a word too big */
            x = 0;
            w -= lrx;
            s += lrx << 5;
        }
    }
    if (x > 320) {
        skip = -1;
    } else {
        lrx = x + w;
        if (lrx > 320) {
            w = w - lrx + 320;
        }
    }
    if (w <= 0 || h <= 0) {
        skip = -1;
    }
    if (skip >= 0) {
        lrx = x + w;
        gDPPipeSync(gDisplayListHead++);
        gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
        gDPSetTextureFilter(gDisplayListHead++, G_TF_BILERP);
        gDPPipeSync(gDisplayListHead++);
        if (alpha == 0) {
            gSPDisplayList(gDisplayListHead++, gMenuSpriteSetup);
        } else {
            gSPDisplayList(gDisplayListHead++, gMenuSpriteSetupEnvAlpha);
            gDPPipeSync(gDisplayListHead++);
            gDPSetEnvColor(gDisplayListHead++, 0xFF, 0xFF, 0xFF, alpha);
        }
        if (!(gMenuState & MENU_SHEET_TLUT)) {
            gDPPipeSync(gDisplayListHead++);
            gDPLoadTLUT_pal256(gDisplayListHead++, gMenuSheetPalette);
            gMenuState |= MENU_SHEET_TLUT;
        }
        gDPLoadTextureTile(gDisplayListHead++, image, G_IM_FMT_CI, G_IM_SIZ_8b, width, 0, uls, 0, lrs, lrt, pal,
                           cms, cmt, masks, maskt, shifts, shiftt);
        gSPTextureRectangle(gDisplayListHead++, x << 2, y << 2, lrx << 2, (y + h) << 2, G_TX_RENDERTILE, s, t, dsdx,
                            dtdy);
        gDPPipeSync(gDisplayListHead++);
    }
}

void DrawElementGauge(s32 percent, s32 x) {
    s32 layer;
    s32 half;
    s32 clip;       /* width clipped off the left, then negative when this half is off screen */
    GaugePalettes pals;
    GaugeTextures tex;
    s32 top;
    s32 y;
    s32 w;
    s32 h = 50;     /* never read: every case below sets h */
    s32 tw;
    s32 th;
    s32 xx;
    s32 right;
    s32 s;
    s32 t;
    s32 x0;

    x0 = x;
    pals = gGaugePalettes;
    tex = gGaugeTextures;
    for (layer = 0; layer != 4; layer++) {
        gDPPipeSync(gDisplayListHead++);
        gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
        gDPSetTextureFilter(gDisplayListHead++, G_TF_BILERP);
        gDPPipeSync(gDisplayListHead++);
        if (layer != 1) {
            gSPDisplayList(gDisplayListHead++, gMenuSpriteSetup);
        } else {
            gSPDisplayList(gDisplayListHead++, gMenuSpriteSetupEnvAlpha);
            gDPSetEnvColor(gDisplayListHead++, 0xFF, 0xFF, 0xFF, 0x80);
        }
        gDPPipeSync(gDisplayListHead++);
        gDPLoadTLUT_pal256(gDisplayListHead++, pals.p[layer]);
        for (half = 0; half != 2; half++) {
            s = 0;
            switch (layer) {
                case 2:
                    xx = x0 + 0x87;
                    top = 50 - percent / 2;
                    y = top + 0x52;
                    w = 25;
                    h = 50;
                    tw = 25;
                    th = 50;
                    t = top << 5;
                    break;
                case 3:
                    top = 0;
                    t = 0;
                    y = 0x4F;
                    w = 28;
                    h = 56;
                    tw = 28;
                    th = 56;
                    xx = x0 + 0x84;
                    break;
                default:
                    top = 0;
                    t = 0;
                    y = 0x52;
                    w = 25;
                    h = 50;
                    tw = 25;
                    th = 50;
                    xx = x0 + 0x87;
                    break;
            }
            xx += w * half;
            if (xx < 0 && xx + w >= 0) {
                clip = -xx; /* RULE-EXCEPTION R30: one local for both uses: a second one makes the frame a word too big */
                xx = 0;
                w -= clip;
                s = clip << 5;
            }
            if (xx > 320) {
                clip = -1;
            } else {
                clip = 0;
                right = xx + w;
                if (right > 320) {
                    w = w - right + 320;
                }
            }
            if (w <= 0) {
                clip = -1;
            }
            if (clip >= 0) {
                gDPLoadTextureTile(gDisplayListHead++, tex.p[layer][half], G_IM_FMT_CI, G_IM_SIZ_8b, tw, th, 0, top, tw - 1,
                                   th - 1, 0, G_TX_WRAP, G_TX_WRAP, G_TX_NOMASK, G_TX_NOMASK, G_TX_NOLOD, G_TX_NOLOD);
                gSPTextureRectangle(gDisplayListHead++, xx << 2, y << 2, (xx + w) << 2, (y + h - top) << 2,
                                    G_TX_RENDERTILE, s, t, 1 << 10, 1 << 10);
                gDPPipeSync(gDisplayListHead++);
            }
        }
    }
    gMenuState &= ~MENU_SHEET_TLUT;
}

void DrawMenuBackground(void) {
    s32 i;
    s32 y;
    MenuBgRows rows;
    MenuBgRows spans;
    MenuBgTextures tex;

    rows = gStripTexHeights;
    spans = gStripHeights;
    tex = gMenuBgTextures;
    gDPPipeSync(gDisplayListHead++);
    gDPLoadTLUT_pal256(gDisplayListHead++, gBackgroundPalette);
    gMenuState &= ~MENU_SHEET_TLUT;
    y = 22;
    for (i = 0; i < 4; i++) {
        gDPLoadTextureTile(gDisplayListHead++, tex.p[i], G_IM_FMT_CI, G_IM_SIZ_8b, 64, rows.v[i], 0, 0, 63, rows.v[i] - 1,
                           0, G_TX_MIRROR, G_TX_WRAP, 6, 5, G_TX_NOLOD, G_TX_NOLOD);
        gSPTextureRectangle(gDisplayListHead++, 23 << 2, y << 2, 297 << 2, (y + spans.v[i]) << 2, G_TX_RENDERTILE, 0, 0,
                            0x4A8, 0x4E6);
        gDPPipeSync(gDisplayListHead++);
        y += spans.v[i];
    }
    y = 120;
    for (i = 3; i >= 0; i--) {
        gDPLoadTextureTile(gDisplayListHead++, tex.p[i], G_IM_FMT_CI, G_IM_SIZ_8b, 64, rows.v[i], 0, 0, 63, rows.v[i] - 1,
                           0, G_TX_MIRROR, G_TX_WRAP, 6, 5, G_TX_NOLOD, G_TX_NOLOD);
        gSPTextureRectangle(gDisplayListHead++, 23 << 2, y << 2, 297 << 2, (y + spans.v[i]) << 2, G_TX_RENDERTILE, 0,
                            (rows.v[i] - 1) << 5, 0x4A8, -0x4E6);
        gDPPipeSync(gDisplayListHead++);
        y += spans.v[i];
    }
}
void DrawMenuNumber(s32 digits, s32 x, s32 y, u32 value, s32 font) {
    s32 j;
    u64 div;
    s64 v;
    s8 buf[10];                         /* the decimal digits, units first */
    s32 n;                              /* the digit being counted, then the index of the digit being drawn */
    s32 i;                              /* the digit loop's counter, then the sum of the digits drawn so far */
    s32 xoff;

    div = 1000000000;
    v = value;
    xoff = 0;
    j = 9;
    if (digits >= 10) {
        digits = 9;
    }
    /* RULE-EXCEPTION R30: i is reused as the running digit sum and n as the drawing index; a separate sum (118
       declaration orders) or a separate index (three positions) gives other registers */
    for (i = 0; i < 9; i++) {
        n = 0;
        for (;;) {
            v -= div;
            if (v < 0) {
                v += div;
                break;
            }
            n++;
        }
        buf[j] = n;
        j--;
        div = __ull_div(div, 10);
    }
    buf[0] = v;
    i = 0;
    if (!(gMenuState & MENU_SHEET_TLUT)) {
        gDPPipeSync(gDisplayListHead++);
        gDPLoadTLUT_pal256(gDisplayListHead++, gMenuSheetPalette);
        gMenuState |= MENU_SHEET_TLUT;
    }
    for (n = digits - 1; n >= 0; n--) {
        i += buf[n];
        if (i != 0 || n == 0) {
            gDPLoadTextureTile(gDisplayListHead++, gMenuDigitTextures[buf[n] + font], G_IM_FMT_CI, G_IM_SIZ_8b, 8, 10, 0, 0, 7, 9,
                               0, G_TX_WRAP, G_TX_WRAP, 3, 4, G_TX_NOLOD, G_TX_NOLOD);
            gSPTextureRectangle(gDisplayListHead++, (x + xoff) << 2, y << 2, (x + xoff + 8) << 2, (y + 10) << 2,
                                G_TX_RENDERTILE, 0, 0, 1 << 10, 1 << 10);
            gDPPipeSync(gDisplayListHead++);
        }
        xoff += 7;
    }
}
void DrawMenuNumberZeros(s32 digits, s32 x, s32 y, u32 value, s32 font) {
    s32 i;
    s32 j;
    u64 div;
    s64 v;
    s8 buf[10];                         /* the decimal digits, units first */
    s32 n;                              /* the digit being counted, then the index of the digit being drawn */
    s32 xoff;

    div = 1000000000;
    v = value;
    xoff = 0;
    j = 9;
    if (digits >= 10) {
        digits = 9;
    }
    for (i = 0; i < 9; i++) {
        n = 0;
        for (;;) {
            v -= div;
            if (v < 0) {
                v += div;
                break;
            }
            n++;
        }
        buf[j] = n;
        j--;
        div = __ull_div(div, 10);
    }
    buf[0] = v;
    if (!(gMenuState & MENU_SHEET_TLUT)) {
        gDPPipeSync(gDisplayListHead++);
        gDPLoadTLUT_pal256(gDisplayListHead++, gMenuSheetPalette);
        gMenuState |= MENU_SHEET_TLUT;
    }
    /* RULE-EXCEPTION R30: n is reused as the index; a separate index local (tried at every declaration position:
       above buf it grows the frame, below it the registers differ) or i / j does not match */
    for (n = digits - 1; n >= 0; n--) {
        gDPLoadTextureTile(gDisplayListHead++, gMenuDigitTextures[buf[n] + font], G_IM_FMT_CI, G_IM_SIZ_8b, 8, 10, 0, 0, 7, 9, 0,
                           G_TX_WRAP, G_TX_WRAP, 3, 4, G_TX_NOLOD, G_TX_NOLOD);
        gSPTextureRectangle(gDisplayListHead++, (x + xoff) << 2, y << 2, (x + xoff + 8) << 2, (y + 10) << 2,
                            G_TX_RENDERTILE, 0, 0, 1 << 10, 1 << 10);
        gDPPipeSync(gDisplayListHead++);
        xoff += 7;
    }
}
void DrawMenuDigits(s32 digits, s32 x, s32 y, u32 value) {
    s32 j;
    u64 div;
    s64 v;
    s8 buf[10];                         /* the decimal digits, units first */
    s32 n;                              /* the digit being counted, then the index of the digit being drawn */
    DigitText text;
    s32 i;                              /* the digit loop's counter, then the sum of the digits drawn so far */

    div = 1000000000;
    v = value;
    text = gZeroDigitText;
    j = 9;
    if (digits >= 10) {
        digits = 9;
    }
    /* RULE-EXCEPTION R30: i is reused as the running digit sum and n as the drawing index (as in DrawMenuNumber);
       separate locals or j as the index give other registers */
    for (i = 0; i < 9; i++) {
        n = 0;
        for (;;) {
            v -= div;
            if (v < 0) {
                v += div;
                break;
            }
            n++;
        }
        buf[j] = n;
        j--;
        div = __ull_div(div, 10);
    }
    buf[0] = v;
    i = 0;
    for (n = digits - 1; n >= 0; n--) {
        i += buf[n];
        if (i != 0 || n == 0) {
            text.c[3] = buf[n];
            DrawString(x, y, (u8*)&text);
        }
        x += 10;
    }
}
void MapCursorToWorld(void) {
    f32 dx;
    f32 dz;
    s32 i = 0;
    s32 image = 0;
    s32 marker = -1;

    while (gMapLocationTable[i][0] != LOCATION_END) {
        switch (gMapLocationTable[i][0]) {
            case LOCATION_NEXT_MARK:
                i++;
                marker++;
                break;
            case LOCATION_NEXT_PICTURE:
                i++;
                image++;
                marker = -1;
                break;
        }
        if (gCurrentMap == gMapLocationTable[i][0] && gCurrentSubmap == gMapLocationTable[i][1]) {
            break;
        }
        i++;
    }
    gMapPageImageId = image;
    gMapPageMarker = marker;
    if (gMapPageImageId < 6 && gMapPageMarker < 0) {
        if (gMapCursorX == -1.0f) {
            gMapCursorX = 115.0f;
            gMapCursorY = 86.0f;
        }
        dx = gMapCursorX;
        dz = gMapCursorY;
        dx -= gMapPageOrigin[0][gMapPageImageId];
        dz -= gMapPageOrigin[1][gMapPageImageId];
        gCompassTargetX = gMapPageScale[0][gMapPageImageId] * dx;
        gCompassTargetZ = gMapPageScale[1][gMapPageImageId] * dz;
    }
}
