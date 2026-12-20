/* The title screen: its menu, what the buttons do there and what comes next. (docs/PRESENTATION.md)
 *
 * The overlay runs while the game mode is MODE_TITLE. It was built from three source files: this one (the entry, the
 * per-frame function, the state machine, the menu's input and the frames after a choice), title_menu.c (the drawing) and
 * title_fade.c (the fade): each of the overlay's sections is padded to 16 bytes at the same two points. LoadOvl_TitleScreen
 * copies the overlay to 0x8020C0D0, the slot the intro and the epilogue overlays also use; TitleLoop then calls the
 * slot's entry, TitleScreen_Init, and BuildFrame calls TitleScreen_Update once a frame. Its images, their palettes and
 * the prompts' texts lie after the three files' .data, each a piece of its own with its name (assets/interface/title/,
 * src/interface/title/title_data.h).
 *
 * Each entry starts afresh because the loader copies the whole image again: the copy restores every .data variable,
 * including TitleScreen_Step's and TitleScreen_DrawMenu's first-call flags, so both first-call blocks run again. The
 * entry alone does not reset the screen: it sets state 0, and only Step's first call moves it to state 3. A build
 * that keeps this overlay resident, or a port that initializes it once, must restore its .data on every entry;
 * otherwise Step stays in state 0 and the screen stays undrawn, ignoring the buttons.
 */
#include "common.h"
#include "interface/title/title.h"
#include "audio/audio.h"
#include "system/controller.h"
#include "system/main.h"
#include "system/overlay.h"

/* ---- .data ---- */
/* 0 nothing under way (the step holds the timer); 1 a choice, B or the push-start screen's timeout under way (the
   timer runs down and the step acts at 0); 2 the fade that ends the screen after B or the menu's idle limit */
s32 gTitleTransition = 0;

/* ---- .bss (all three files'). The loader does not clear it: it keeps what the slot held before (after the intro, the intro's own
   bytes). Each variable is set before its first read on every entry: by TitleScreen_Init, by Step's or DrawMenu's
   first call, or each frame before it is read. The stick's previous direction is read first, but a stale value can
   only hide a press already held, in a state that ignores it. New state needs the same: an initializer (it then
   lives in .data, restored by every copy), a value set in TitleScreen_Init, or a first-call block. State kept from
   one entry to the next lives in main, as the menu's last choice does (the selection byte). ---- */
s32 gTitleState;
s32 gTitleTimer;
s32 D_80226D98_DC62B8;
s32 gTitlePulseAlpha;
s32 gTitlePulseStep;
s32 gTitleMenuState;

/* The overlay's entry (the slot's first function: main calls it after loading any mode overlay). */
void TitleScreen_Init(void) {
    gTitleState = TITLE_STATE_NONE;
    gTitleMenuState = TITLE_MENU_PUSH_START;
    gTitleFadeFrames = 1;
    gTitleFadeKind = TITLE_FADE_NONE;
    gTitleTimer = 1;
    gTitlePulseAlpha = 0;
    gTitlePulseStep = 8;
    D_80226D98_DC62B8 = 0;
}

/* One frame of the title screen, called by BuildFrame: 0 once an option is chosen (main reads the selection byte),
   1 when the screen gives up and returns to the splash and intro, 2 to stay. */
s32 TitleScreen_Update(void) {
    if (TitleScreen_Step() == 0) {
        if (gTitleMenuState == TITLE_MENU_PUSH_START) {
            return 1;
        }
        if (gTitleMenuState == TITLE_MENU_DONE) {
            gTitleMenuState = TITLE_MENU_PUSH_START;
            return 0;
        }
    }
    return 2;
}

/* The screen's state machine, one step a frame. It returns the timer: 0 ends the screen (TitleScreen_Update then reads
   the menu state: TITLE_MENU_PUSH_START back to the splash and the intro, TITLE_MENU_DONE an option chosen). Its first
   call on each entry sets TITLE_STATE_ENTER (the copy of the overlay re-arms sStarted). The states, TITLE_STATE_:
   ENTER       one frame, then the push-start screen with a 5,400-frame wait and a 20-frame fade from black;
   PUSH_START  the push-start screen: left for the whole wait, it fades to black and the screen ends; Start, then 60
               frames, opens the menu;
   MENU        the menu: B, or 7,200 frames without a button or the stick, fades to black and ends the screen; a choice
               waits 60 frames, then moves on;
   CHOSEN      two frames, then LEAVE with a 60-frame fade to black, whichever option was chosen;
   PROMPTS     the two-option prompts (TITLE_MENU_NO_PAK, TITLE_MENU_PAK_DAMAGED) and their messages: never entered, as
               CHOSEN moves every choice to LEAVE and no code sets the menu states that open one;
   LEAVE       the screen drawn opaque until the timer runs out (TitleScreen_FinishSelection), the fade running. */
s32 TitleScreen_Step(void) {
    static u8 sChoiceDelay = 0;   /* 0x8020F1E4: TITLE_STATE_CHOSEN's frames */
    static u32 sIdleFrames = 0;   /* 0x8020F1E8: the menu's frames without a button or the stick */
    static u16 sHadInput = 0;     /* 0x8020F1EC: a button or the stick last frame: the idle count starts again */
    static u8 sStarted = 0;       /* 0x8020F1F0: set by the first call on each entry */

    if (sStarted == 0) {
        gTitleState = TITLE_STATE_ENTER;
        gTitleTimer = 1;
        gTitleMenuState = TITLE_MENU_PUSH_START;
        D_8006CC80 = 0;
        sStarted++;
    }
    switch (gTitleState) {
        case TITLE_STATE_ENTER:
            if (--gTitleTimer == 0) {
                gTitleTimer = 5400;
                gTitleState++;
                gTitleFadeFrames = 20;
                gTitleFadeKind = TITLE_FADE_FROM_BLACK;
            }
            break;
        case TITLE_STATE_PUSH_START:
            TitleScreen_UpdateMenu();
            if (gTitleFadeKind == TITLE_FADE_FROM_BLACK) {
                TitleScreen_UpdateFade();
            }
            if (gTitleTimer == 0 && gTitleMenuState == TITLE_MENU_PUSH_START && gTitleTransition == 0) {
                gTitleTransition = 1;
                gTitleFadeFrames = 60;
                gTitleFadeKind = TITLE_FADE_TO_BLACK;
                gTitleTimer = 60;
            }
            if (gTitleTransition == 1) {
                TitleScreen_UpdateFade();
                if (gTitleFadeKind == TITLE_FADE_NONE) {
                    gTitlePulseAlpha = 0;
                    gTitlePulseStep = 8;
                    gTitleTimer = 0;
                    gTitleState = TITLE_STATE_NONE;
                    gTitleTransition = 0;
                    gTitleMenuState = TITLE_MENU_PUSH_START;
                }
            }
            if (gTitleTimer == 0 && gTitleMenuState == TITLE_MENU_STARTED) {
                gTitleMenuState = TITLE_MENU_CHOOSING;
                gTitleTimer = 2;
                gTitleState++;
            }
            break;
        case TITLE_STATE_MENU:
            TitleScreen_UpdateMenu();
            if (sHadInput == 0) {
                sIdleFrames++;
            } else {
                sIdleFrames = 0;
            }
            if (!(gButtonsPressed & (A_BUTTON | B_BUTTON | Z_TRIG | START_BUTTON)) && gStickX >= -19 && gStickX < 20 &&
                gStickY >= -19 && gStickY < 20) {
                sHadInput = 0;
            } else {
                sHadInput = 1;
            }
            if (sIdleFrames > 7200) {
                sHadInput = 0;
                gTitleMenuState = TITLE_MENU_BACK;
                gTitleTransition = 1;
                gTitleTimer = 2;
                sIdleFrames = 0;
            }
            if (gTitleTransition == 0) {
                gTitleTimer = 20;
            }
            if (gTitleTimer == 0 && (gTitleMenuState == TITLE_MENU_CHOSEN || gTitleMenuState == TITLE_MENU_BACK)) {
                if (gTitleMenuState == TITLE_MENU_BACK) {
                    gTitleTransition = 2;
                    gTitleFadeFrames = 60;
                    gTitleFadeKind = TITLE_FADE_TO_BLACK;
                }
                gTitleTimer = 60;
                if (gTitleMenuState == TITLE_MENU_CHOSEN) {
                    gTitleMenuState = TITLE_MENU_CHOICE_SHOWN;
                    gTitleState++;
                    gTitlePulseAlpha = 255;
                    gTitlePulseStep = 0;
                    gTitleTransition = 0;
                }
            }
            if (gTitleTransition == 2) {
                TitleScreen_UpdateFade();
                if (gTitleFadeKind == TITLE_FADE_NONE) {
                    gTitlePulseAlpha = 0;
                    gTitlePulseStep = 8;
                    gTitleTimer = 0;
                    D_80226D98_DC62B8 = 0;
                    gTitleState = TITLE_STATE_ENTER;
                    gTitleMenuState = TITLE_MENU_PUSH_START;
                    gTitleTransition = 0;
                }
            }
            break;
        case TITLE_STATE_CHOSEN:
            TitleScreen_UpdateMenu();
            if (sChoiceDelay < 2) {
                sChoiceDelay++;
            } else if ((gTitleChoice & TITLE_CHOICE_MASK) == TITLE_CHOICE_NEW_GAME) {
                /* NOTE: the original tests the chosen option, then does the same for both: every choice goes to
                   TITLE_STATE_LEAVE, so TITLE_STATE_PROMPTS is never entered */
                gTitleState = TITLE_STATE_LEAVE;
                gTitleFadeFrames = 60;
                gTitleFadeKind = TITLE_FADE_TO_BLACK;
            } else {
                gTitleState = TITLE_STATE_LEAVE;
                gTitleFadeFrames = 60;
                gTitleFadeKind = TITLE_FADE_TO_BLACK;
            }
            break;
        case TITLE_STATE_PROMPTS:
            TitleScreen_UpdateMenu();
            if (gTitleTransition == 0) {
                gTitleTimer = 20;
            }
            if (gTitleMenuState == TITLE_MENU_CHOOSING) {
                gTitleState = TITLE_STATE_MENU;
            }
            if (gTitleTimer == 0 && (gTitleMenuState == TITLE_MENU_NO_PAK_YES || gTitleMenuState == TITLE_MENU_NO_PAK_NO || gTitleMenuState == TITLE_MENU_PAK_DAMAGED_YES ||
                                     gTitleMenuState == TITLE_MENU_PAK_DAMAGED_NO || gTitleMenuState == TITLE_MENU_INSERT_PAK || gTitleMenuState == TITLE_MENU_PAK_REPAIR)) {
                if (gTitleMenuState == TITLE_MENU_INSERT_PAK) {
                    gTitleTimer = 10;
                    gTitleState = TITLE_STATE_MENU;
                    gTitleTransition = 0;
                    gTitleMenuState = TITLE_MENU_CHOOSING;
                }
                if (gTitleMenuState == TITLE_MENU_PAK_REPAIR) {
                    gTitleTimer = 10;
                    gTitleState = TITLE_STATE_MENU;
                    gTitleTransition = 0;
                    gTitleMenuState = TITLE_MENU_CHOOSING;
                }
                if (gTitleMenuState == TITLE_MENU_NO_PAK_NO) {
                    gTitleTimer = 5;
                    gTitleMenuState = TITLE_MENU_INSERT_PAK;
                    gTitleTransition = 0;
                }
                if (gTitleMenuState == TITLE_MENU_NO_PAK_YES) {
                    gTitleTimer = 60;
                    gTitleState++;
                    gTitleMenuState = TITLE_MENU_DONE;
                    gTitlePulseAlpha = 0;
                    gTitlePulseStep = 256;
                    gTitleFadeFrames = 60;
                    gTitleFadeKind = TITLE_FADE_TO_BLACK;
                    gTitleTransition = 0;
                }
                if (gTitleMenuState == TITLE_MENU_PAK_DAMAGED_YES) {
                    gTitleTimer = 5;
                    gTitleMenuState = TITLE_MENU_PAK_REPAIR;
                    gTitleTransition = 0;
                }
                if (gTitleMenuState == TITLE_MENU_PAK_DAMAGED_NO) {
                    gTitleTimer = 10;
                    gTitleState = TITLE_STATE_MENU;
                    gTitleMenuState = TITLE_MENU_CHOOSING;
                    gTitleTransition = 0;
                }
            }
            break;
        case TITLE_STATE_LEAVE:
            TitleScreen_FinishSelection();
            TitleScreen_UpdateFade();
            break;
    }
    if (gTitleTimer == 0) {
        sHadInput = 0;
        sIdleFrames = 0;
    }
    return gTitleTimer;
}

/* One frame of the menu: draws the screen through TitleScreen_DrawMenu with the text's alpha pulsing between 0 and
   255, then, while no fade runs, answers the buttons of the current menu state with a sound, the next menu state and
   the timer the step waits on, and sets gTitleTransition where the step must act once the timer runs out. The timer
   runs down every frame. */
void TitleScreen_UpdateMenu(void) {
    gSPDisplayList(gDisplayListHead++, gTitleSetupDL);
    gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, gTitlePulseAlpha);
    TitleScreen_DrawMenu(gTitleMenuState);
    gTitlePulseAlpha += gTitlePulseStep;
    if (gTitlePulseAlpha >= 256) {
        gTitlePulseAlpha = 255;
        gTitlePulseStep = -gTitlePulseStep;
    } else if (gTitlePulseAlpha < 0) {
        gTitlePulseAlpha = 0;
        gTitlePulseStep = -gTitlePulseStep;
    }
    gTitleBlinkAlpha = gTitlePulseAlpha;
    if (gTitleFadeKind == TITLE_FADE_NONE) {
        if (gTitleMenuState == TITLE_MENU_PUSH_START && (gButtonsPressed & START_BUTTON)) {
            PushSoundQueue(SFX_DECIDE, 255, 64);
            gTitlePulseAlpha = 0;
            gTitlePulseStep = 128;
            gTitleMenuState = TITLE_MENU_STARTED;
            gTitleTimer = 60;
        } else if (gTitleMenuState == TITLE_MENU_CHOOSING) {
            if (gButtonsPressed & (A_BUTTON | Z_TRIG | START_BUTTON)) {
                PushSoundQueue(SFX_DECIDE, 255, 64);
                gTitlePulseAlpha = 0;
                gTitlePulseStep = 128;
                gTitleMenuState = TITLE_MENU_CHOSEN;
                gTitleTimer = 60;
                gTitleTransition = 1;
            } else if (gButtonsPressed & B_BUTTON) {
                PushSoundQueue(SFX_CANCEL, 255, 64);
                gTitlePulseAlpha = 255;
                gTitlePulseStep = 128;
                gTitleMenuState = TITLE_MENU_BACK;
                gTitleTimer = 2;
                gTitleTransition = 1;
            }
        } else if (gTitleMenuState == TITLE_MENU_NO_PAK || gTitleMenuState == TITLE_MENU_PAK_DAMAGED) {
            if (gButtonsPressed & (A_BUTTON | Z_TRIG | START_BUTTON)) {
                PushSoundQueue(SFX_DECIDE, 255, 64);
                gTitlePulseAlpha = 0;
                gTitlePulseStep = 128;
                gTitleTransition = 1;
                gTitleTimer = 60;
                if (gTitleOptionCursor == 0) {
                    if (gTitleMenuState == TITLE_MENU_NO_PAK) {
                        gTitleMenuState = TITLE_MENU_NO_PAK_YES;
                    } else {
                        gTitleMenuState = TITLE_MENU_PAK_DAMAGED_YES;
                    }
                } else if (gTitleMenuState == TITLE_MENU_NO_PAK) {
                    gTitleMenuState = TITLE_MENU_NO_PAK_NO;
                } else {
                    gTitleMenuState = TITLE_MENU_PAK_DAMAGED_NO;
                }
            } else if (gButtonsPressed & B_BUTTON) {
                PushSoundQueue(SFX_CANCEL, 255, 64);
                gTitlePulseAlpha = 255;
                gTitlePulseStep = 128;
                gTitleMenuState = TITLE_MENU_CHOOSING;
                gTitleTimer = 2;
                gTitleTransition = 1;
            }
        } else if (gTitleMenuState == TITLE_MENU_PAK_FULL) {
            if (gButtonsPressed & (A_BUTTON | B_BUTTON | Z_TRIG | START_BUTTON)) {
                PushSoundQueue(SFX_CANCEL, 255, 64);
                gTitlePulseAlpha = 255;
                gTitlePulseStep = 128;
                gTitleMenuState = TITLE_MENU_CHOOSING;
                gTitleTimer = 2;
            }
        } else if (gTitleMenuState == TITLE_MENU_INSERT_PAK) {
            if (gButtonsPressed & (A_BUTTON | Z_TRIG | START_BUTTON)) {
                PushSoundQueue(SFX_DECIDE, 255, 64);
                gTitleTransition = 1;
            }
        } else if (gTitleMenuState == TITLE_MENU_PAK_REPAIR && (gButtonsPressed & (A_BUTTON | Z_TRIG | START_BUTTON))) {
            PushSoundQueue(SFX_DECIDE, 255, 64);
            gTitleTransition = 1;
        }
    }
    gTitleTimer--;
}

/* The last frames after a choice: the screen drawn fully opaque until the timer runs out, then the menu state that
   makes TitleScreen_Update report the choice. */
void TitleScreen_FinishSelection(void) {
    gSPDisplayList(gDisplayListHead++, gTitleSetupDL);
    gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, 255);
    TitleScreen_DrawMenu(gTitleMenuState);
    if (--gTitleTimer == 0) {
        gTitleMenuState = TITLE_MENU_DONE;
    }
}
