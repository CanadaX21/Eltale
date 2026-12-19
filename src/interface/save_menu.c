/* The save pages (load, save, delete), and what is written to and read from a save. (docs/INTERFACE.md, docs/SAVE.md) */
#include "common.h"
BSS_ORDER_PAD(128)
#include "interface/save_menu.h"
#include "system/controller.h"
#include "audio/sound.h"
#include "interface/start_menu.h"
#include "interface/text.h"
#include "interface/message.h"
#include "interface/interface_data.h"
#include "interface/save_format.h"
#include "actors/boss.h"
#include "interface/hud_items.h"
#include "graphics/lighting.h"
#include "system/main.h"
#include "world/map.h"
#include "world/map_objects.h"
#include "actors/player.h"
#include "world/map_ids.h"
#include "world/spirits.h"

/* The data this file defines (.data). */
SaveListText gEmptySlotLabel = { { 0xA0, 0xC0, 0x91, 0x0A, 0x83, 0x0B, 0x01, 0x88, 0x08, 0x80, 0x1B, 0x85, 0x0F, 0xFF } };
                                    /* "{pal 0}{font 0}新しいデータ" (new data): the empty slot's label, copied by
                                     * DrawSaveList */
/* ---- save_menu.c's .bss (0x8008FB70-0x80090450): the save menu. Defined in their storage order, the order its header declares them in: IDO 5.3 lays the unit's
   .bss out by those declarations (include/bss_order.h), and it 8-aligns every variable of 8 bytes or more. The D_ name
   marked unreferenced is space no code addresses (an unknown variable). ---- */
u16 gSaveMenuState;
u8 gSavePrompt;                          /* the save menu's message box (index into gSavePromptBoxes /
                                            gSaveModePromptTexts / gTitleModePromptTexts) */
u8 gSaveMessage;                         /* the save menu's current message (index into gSaveMessageBoxes /
                                            gSaveMessageTexts) */
s32 gSavePakError;
u8 gSavePromptChoice;
s8 gSaveInputDelay;
s8 gSaveSlotCursor;
u8 gSaveListRepeat;                      /* the save list's stick repeat counter (DrawSaveList) */
u8 gPakRepairCount;
s8 gSaveSlots[2 * (SAVE_SLOTS + 1)];                       /* per save slot: [0] pak file, [1] its letter; 17 pairs (ScanSaveList
                                            fills 17): the 17th, after gSaveList's 16, ends the list */
SaveSlot gSaveList[SAVE_SLOTS];                  /* the save list: one record per pak save. A save's pak file holds the record
                                            at 0 (0x80 bytes) and the save data at 0x80 (0xE0 bytes), each written
                                            from a smaller variable (an entry here, 0x68; gSaveData, 0xC8), so each
                                            part also carries the 0x18 bytes of RAM after its variable: the next
                                            entry's start (after the 16th entry, gSaveData's), or after gSaveData,
                                            gSaveRecordBuffer's. The reads copy back only the first 0x68 and 0xC8 */
SaveData gSaveData;                      /* the save data (WritePakNote writes 0xE0 bytes from it: its 0xC8 and
                                            the first 0x18 of gSaveRecordBuffer) */
SaveSlot gSaveRecordBuffer;              /* one save record read from the pak */
u8 gSaveRecordBufferTail[SAVE_RECORD_BYTES - sizeof(SaveSlot)];                     /* the rest of the 0x80-byte pak record ReadPakNote reads into
                                            gSaveRecordBuffer (the code copies its first 0x68) */
u8 gPakReadBuffer[SAVE_DATA_BYTES];      /* the pak read buffer: a note's whole save data (LoadSaveSlot) */
/* sets the step (SAVE_STEP_) in gSaveMenuState's low three bits; one call also passes SAVE_MENU_PAK_INIT with it.
   Two statements, unbraced: the macro is why the target has a write of the state to itself on step 0 */
#define SET_SAVE_STATE(n) gSaveMenuState &= ~SAVE_MENU_STEP; gSaveMenuState |= (n)
void EnterSaveMode(s32 saveMode) {
    gGameMode = MODE_MENU;
    gMenuState = gMenuState | saveMode | MENU_SAVE;
    gSaveMenuState = SAVE_MENU_PAK_INIT;
    gSavePromptChoice = 0xFF;
    gSaveSlotCursor = 0;
    gSaveInputDelay = 0;
    gSavePrompt = 0;
    gSaveListRepeat = 0;
    gPakRepairCount = 0;
}
void SaveMenu(void) {
    DrawSaveListFrame();
    if (!(gSaveMenuState & SAVE_MENU_OPEN)) {
        if (gSaveMenuState & SAVE_MENU_MESSAGE) {
            OpenSaveMenu();
            gSaveMenuState |= SAVE_MENU_OPEN;
            gSaveMenuState &= ~SAVE_MENU_MESSAGE;
            gPakRepairCount = 0;
        } else {
            gSaveMenuState |= SAVE_MENU_MESSAGE;
            gSaveMessage = SAVE_MESSAGE_CHECKING;
        }
    }
    if (gSaveMenuState & SAVE_MENU_OPEN) {
        switch (gSaveMenuState & SAVE_MENU_STEP) {
            case SAVE_STEP_PROMPT:
                SaveMenuPrompt();
                break;
            case SAVE_STEP_LIST:
                DrawSaveList(0);
                break;
            case SAVE_STEP_ERASE:
                DeleteSaveSlot();
                break;
            case SAVE_STEP_LOAD:
                LoadSaveSlot();
                break;
            case SAVE_STEP_SAVE:
                SaveToPak();
                break;
            case SAVE_STEP_REPAIR:
                RepairSaveSlot();
                break;
            case SAVE_STEP_PAUSE:
                SaveMenuWait();
                break;
        }
    }
    if (gSaveMenuState & SAVE_MENU_MESSAGE) {
        DrawSaveMessage();
    }
    if (gSaveMenuState & SAVE_MENU_CLOSE) {
        gMenuState &= ~MENU_OPEN;
    }
}
void DrawSaveMessage(void) {
    s32 x;
    s32 y;
    s32 w;
    s32 h;

    x = gSaveMessageBoxes[gSaveMessage].x;
    y = gSaveMessageBoxes[gSaveMessage].y;
    w = gSaveMessageBoxes[gSaveMessage].w;
    h = gSaveMessageBoxes[gSaveMessage].h;
    DrawMenuSprite(0, x, y, w, h);
    DrawMenuSprite(0x37, x + 3, y + h, w, 3);
    DrawMenuSprite(0x37, x + w + 1, y + 6, 2, h - 5);
    DrawMenuSprite(0x37, x - 1, y - 1, w + 2, 1);
    DrawMenuSprite(0x37, x - 1, y + h, w + 2, 1);
    DrawMenuSprite(0x37, x - 1, y, 1, h);
    DrawMenuSprite(0x37, x + w, y, 1, h);
    DrawMenuSprite(0x38, x + 1, y + 1, w - 3, 1);
    DrawMenuSprite(0x38, x + 1, y + 2, 1, h - 4);
    DrawMenuSprite(0x39, x + 1, y + h - 2, w - 2, 1);
    DrawMenuSprite(0x39, x + w - 2, y + 1, 1, h - 3);
    DrawString(x + 6, y + 6, gSaveMessageTexts[gSaveMessage]);
    EndMenuDraw();
}
s32 osGbpakInit(OSMesgQueue *mq, OSPfs *pfs, int channel);
/* The save pages open: looks at the Controller Pak, then shows the saves on it, or the prompt that says what is
 * wrong. */
void OpenSaveMenu(void) {
    s32 mode;
    s32 err;
    PakNoteExts* pak;

    mode = gMenuState & SAVE_MODE_MASK;
    if (gSaveMenuState & SAVE_MENU_PAK_INIT) {
        err = osPfsInitPak(&gSiMesgQueue, &gPfs[gControllerChannel], gControllerChannel);
        if (err == PFS_ERR_NEW_PACK) {
            err = 0;
        } else if (err == PFS_ERR_ID_FATAL) {
            if (osMotorInit(&gSiMesgQueue, &gPfs[gControllerChannel], gControllerChannel) == 0) {
                err = PFS_ERR_NOPACK;   /* a Rumble or Transfer Pak answers: no Controller Pak */
            } else if (osGbpakInit(&gSiMesgQueue, &gPfs[gControllerChannel], gControllerChannel) == 0) {
                err = PFS_ERR_NOPACK;   /* a Rumble or Transfer Pak answers: no Controller Pak */
            } else {
                err = PFS_ERR_ID_FATAL;
            }
        }
        gSaveMenuState &= ~SAVE_MENU_PAK_INIT;
    }
    if (err == 0) {
        err = ScanControllerPak(gControllerChannel);
    }
    if (err != 0) {
        gSavePakError = err;
        if (-PakErrorCode(err) == -PAK_ERROR_NO_PAK) {
            if (mode == SAVE_MODE_SAVE) {
                gSavePrompt = SAVE_PROMPT_NO_PAK;
                gSaveInputDelay = 10;
            } else {
                gSavePrompt = SAVE_PROMPT_CONNECT_PAK;
                gSaveInputDelay = 10;
            }
        } else {
            gSavePrompt = SAVE_PROMPT_PAK_DAMAGED;
            gSaveInputDelay = 10;
        }
        SET_SAVE_STATE(SAVE_STEP_PROMPT);
        return;
    }
    if (mode == SAVE_MODE_SAVE) {
        pak = &gPakNotes[gControllerChannel];
        if (pak->freePages < SAVE_NOTE_PAGES) {
            if (pak->flags & PAK_NOTES_HAS_SAVES) {
                gSavePrompt = SAVE_PROMPT_OVERWRITE_ONLY;
            } else {
                gSavePrompt = SAVE_PROMPT_NO_SPACE;
            }
            gSaveInputDelay = 10;
            SET_SAVE_STATE(SAVE_STEP_PROMPT);
            return;
        }
        if (pak->flags & PAK_NOTES_FULL) {
            if (pak->flags & PAK_NOTES_HAS_SAVES) {
                gSavePrompt = SAVE_PROMPT_OVERWRITE_ONLY;
                gSaveSlotCursor = 0;
                gSaveMenuState &= ~SAVE_MENU_LOWER_ROW;
            } else {
                gSavePrompt = SAVE_PROMPT_NO_SPACE;
            }
            gSaveInputDelay = 10;
            SET_SAVE_STATE(SAVE_STEP_PROMPT);
            return;
        }
    } else {
        if (gPakRepairCount != 0) {
            pak = &gPakNotes[gControllerChannel];
            if (pak->freePages < SAVE_NOTE_PAGES || (pak->flags & PAK_NOTES_FULL)) {
                gSavePrompt = SAVE_PROMPT_NO_SPACE_HELP;
                gSaveInputDelay = 10;
                ScanSaveList();
                SET_SAVE_STATE(SAVE_STEP_PROMPT);
                gSaveSlotCursor = 0;
                gSaveMenuState &= ~SAVE_MENU_LOWER_ROW;
                return;
            }
        }
        if (!(gPakNotes[gControllerChannel].flags & PAK_NOTES_HAS_SAVES)) {
            if (mode == SAVE_MODE_LOAD) {
                gSavePrompt = SAVE_PROMPT_NO_ELTALE_DATA_LOAD;
                gSaveInputDelay = 10;
            } else {
                gSavePrompt = SAVE_PROMPT_NO_ELTALE_DATA_ERASE;
                gSaveInputDelay = 10;
            }
            SET_SAVE_STATE(SAVE_STEP_PROMPT);
            return;
        }
    }
    ScanSaveList();
    SET_SAVE_STATE(SAVE_STEP_LIST);
    gSaveSlotCursor = 0;
    gSaveMenuState &= ~SAVE_MENU_LOWER_ROW;
}
/* A prompt (gSavePrompt) and its answer, each frame of SAVE_STEP_PROMPT. After gSaveInputDelay frames the prompts
 * that only inform wait for A (B too for SAVE_PROMPT_BLANK_19) and end the menu or restart it; the others open
 * their choice box (SAVE_MENU_CHOICE_SHOWN) at once, A or B pressed or not (they add the decide sound): Repair /
 * Reconnect for SAVE_PROMPT_PAK_DAMAGED, else Yes / No. In the box the stick moves the quill and A answers: the
 * answer starts a step, shows another prompt, restarts the menu (SAVE_MENU_PAK_INIT) or closes it
 * (SAVE_MENU_CLOSE); B backs out to the list for the prompts that allow it. */
void SaveMenuPrompt(void) {
    s32 x;
    s32 y;
    s32 w;
    s32 h;
    u8* text;

    if (gSavePrompt == SAVE_PROMPT_OVERWRITE || gSavePrompt == SAVE_PROMPT_ERASE ||
        gSavePrompt == SAVE_PROMPT_ERASE_OTHER || gSavePrompt == SAVE_PROMPT_CONTINUE) {
        DrawSaveList(1);
    }
    x = gSavePromptBoxes[gSavePrompt].x;
    y = gSavePromptBoxes[gSavePrompt].y;
    w = gSavePromptBoxes[gSavePrompt].w;
    h = gSavePromptBoxes[gSavePrompt].h;
    if (gMenuState & SAVE_MODE_SAVE) {
        text = gSaveModePromptTexts[gSavePrompt];
    } else {
        text = gTitleModePromptTexts[gSavePrompt];
    }
    DrawMenuSprite(0, x, y, w, h);
    DrawMenuSprite(0x37, x + 3, y + h, w, 3);
    DrawMenuSprite(0x37, x + w + 1, y + 6, 2, h - 5);
    DrawMenuSprite(0x37, x - 1, y - 1, w + 2, 1);
    DrawMenuSprite(0x37, x - 1, y + h, w + 2, 1);
    DrawMenuSprite(0x37, x - 1, y, 1, h);
    DrawMenuSprite(0x37, x + w, y, 1, h);
    DrawMenuSprite(0x38, x + 1, y + 1, w - 3, 1);
    DrawMenuSprite(0x38, x + 1, y + 2, 1, h - 4);
    DrawMenuSprite(0x39, x + 1, y + h - 2, w - 2, 1);
    DrawMenuSprite(0x39, x + w - 2, y + 1, 1, h - 3);
    DrawString(x + 6, y + 6, text);
    EndMenuDraw();
    if (gSaveInputDelay >= 0) {
        gSaveInputDelay--;
    }
    if (gSaveInputDelay < 0 && !(gSaveMenuState & SAVE_MENU_CHOICE_SHOWN)) {
        if (gButtonsPressed & A_BUTTON) {
            switch (gSavePrompt) {
                case SAVE_PROMPT_CONNECT_PAK:
                case SAVE_PROMPT_NO_ELTALE_DATA_LOAD:
                case SAVE_PROMPT_NO_ELTALE_DATA_ERASE:
                case SAVE_PROMPT_NO_GAME_DATA:
                case SAVE_PROMPT_ERASE_NOT_FOUND:
                case SAVE_PROMPT_BLANK_16:
                case SAVE_PROMPT_NO_SPACE:
                    gSaveMenuState |= SAVE_MENU_CLOSE;
                    PlaySound(0, SFX_DECIDE, 0xFF);
                    break;
                case SAVE_PROMPT_NO_SPACE_HELP:
                    gSaveMenuState = SAVE_MENU_PAK_INIT;
                    break;
            }
        }
        if (gButtonsPressed & (A_BUTTON | B_BUTTON)) {
            switch (gSavePrompt) {
                case SAVE_PROMPT_BLANK_19:
                    gSaveMenuState &= ~SAVE_MENU_MESSAGE;
                    gSaveMenuState &= ~SAVE_MENU_STEP;
                    gSaveMenuState &= ~SAVE_MENU_OPEN;
                    gSaveMenuState &= ~SAVE_MENU_LOWER_ROW;
                    gSaveSlotCursor = 0;
                    gSaveMenuState |= SAVE_MENU_PAK_INIT;
                    PlaySound(0, SFX_DECIDE, 0xFF);
                    break;
                case SAVE_PROMPT_PAK_DAMAGED:
                    gSaveMenuState |= SAVE_MENU_REPAIR_BOX;
                    gSaveMenuState |= SAVE_MENU_CHOICE_SHOWN;
                    gSavePromptChoice = 0;
                    gSaveInputDelay = 10;
                    PlaySound(0, SFX_DECIDE, 0xFF);
                    break;
                case SAVE_PROMPT_OVERWRITE:
                case SAVE_PROMPT_ERASE:
                case SAVE_PROMPT_REPAIR:
                case SAVE_PROMPT_QUIT:
                case SAVE_PROMPT_NO_PAK:
                case SAVE_PROMPT_NO_SAVE_DATA:
                case SAVE_PROMPT_OTHER_PAK_TO_SAVE:
                case SAVE_PROMPT_OVERWRITE_ONLY:
                case SAVE_PROMPT_ERASE_OTHER:
                case SAVE_PROMPT_CONTINUE:
                    gSaveMenuState &= ~SAVE_MENU_REPAIR_BOX;
                    gSaveMenuState |= SAVE_MENU_CHOICE_SHOWN;
                    if (gSavePrompt == SAVE_PROMPT_OVERWRITE || gSavePrompt == SAVE_PROMPT_ERASE ||
                        gSavePrompt == SAVE_PROMPT_REPAIR) {
                        gSavePromptChoice = 0;
                    } else {
                        gSavePromptChoice = 1;
                    }
                    gSaveInputDelay = 10;
                    PlaySound(0, SFX_DECIDE, 0xFF);
                    break;
            }
        } else {
            switch (gSavePrompt) {
                case SAVE_PROMPT_PAK_DAMAGED:
                    gSaveMenuState |= SAVE_MENU_REPAIR_BOX;
                    gSaveMenuState |= SAVE_MENU_CHOICE_SHOWN;
                    gSavePromptChoice = 0;
                    gSaveInputDelay = 10;
                    break;
                case SAVE_PROMPT_OVERWRITE:
                case SAVE_PROMPT_ERASE:
                case SAVE_PROMPT_REPAIR:
                case SAVE_PROMPT_QUIT:
                case SAVE_PROMPT_NO_PAK:
                case SAVE_PROMPT_NO_SAVE_DATA:
                case SAVE_PROMPT_OTHER_PAK_TO_SAVE:
                case SAVE_PROMPT_CONNECT_OTHER:
                case SAVE_PROMPT_OVERWRITE_ONLY:
                case SAVE_PROMPT_ERASE_OTHER:
                case SAVE_PROMPT_CONTINUE:
                    gSaveMenuState &= ~SAVE_MENU_REPAIR_BOX;
                    gSaveMenuState |= SAVE_MENU_CHOICE_SHOWN;
                    if (gSavePrompt == SAVE_PROMPT_OVERWRITE || gSavePrompt == SAVE_PROMPT_ERASE ||
                        gSavePrompt == SAVE_PROMPT_REPAIR || gSavePrompt == SAVE_PROMPT_CONNECT_OTHER) {
                        gSavePromptChoice = 0;
                    } else {
                        gSavePromptChoice = 1;
                    }
                    gSaveInputDelay = 10;
                    break;
            }
        }
    }
    if (gSaveMenuState & SAVE_MENU_CHOICE_SHOWN) {
        if (gSaveMenuState & SAVE_MENU_REPAIR_BOX) {
            x = gSavePromptBoxes[SAVE_LABEL_REPAIR].x;
            y = gSavePromptBoxes[SAVE_LABEL_REPAIR].y;
            w = gSavePromptBoxes[SAVE_LABEL_REPAIR].w;
            h = gSavePromptBoxes[SAVE_LABEL_REPAIR].h;
        } else {
            x = gSavePromptBoxes[SAVE_LABEL_YES].x;
            y = gSavePromptBoxes[SAVE_LABEL_YES].y;
            w = gSavePromptBoxes[SAVE_LABEL_YES].w;
            h = gSavePromptBoxes[SAVE_LABEL_YES].h;
        }
        DrawMenuSprite(0, x, y, w, h);
        DrawMenuSprite(0x37, x + 3, y + h, w, 3);
        DrawMenuSprite(0x37, x + w + 1, y + 6, 2, h - 5);
        DrawMenuSprite(0x37, x - 1, y - 1, w + 2, 1);
        DrawMenuSprite(0x37, x - 1, y + h, w + 2, 1);
        DrawMenuSprite(0x37, x - 1, y, 1, h);
        DrawMenuSprite(0x37, x + w, y, 1, h);
        DrawMenuSprite(0x38, x + 1, y + 1, w - 3, 1);
        DrawMenuSprite(0x38, x + 1, y + 2, 1, h - 4);
        DrawMenuSprite(0x39, x + 1, y + h - 2, w - 2, 1);
        DrawMenuSprite(0x39, x + w - 2, y + 1, 1, h - 3);
        if (gSaveMenuState & SAVE_MENU_REPAIR_BOX) {
            text = gSaveModePromptTexts[SAVE_LABEL_RECONNECT];
            DrawString(x + 6, y + 6, text);
            text = gSaveModePromptTexts[SAVE_LABEL_REPAIR];
            DrawString(x + 6, y + 0x13, text);
        } else {
            text = gSaveModePromptTexts[SAVE_LABEL_YES];
            DrawString(x + 6, y + 6, text);
            text = gSaveModePromptTexts[SAVE_LABEL_NO];
            DrawString(x + 6, y + 0x13, text);
        }
        EndMenuDraw();
        if (gSaveInputDelay < 0) {
            if (gStickY < -20 || gStickY > 20) {
                if (!(gSaveMenuState & SAVE_MENU_STICK_HELD)) {
                    gSavePromptChoice ^= 1;
                    gSaveMenuState |= SAVE_MENU_STICK_HELD;
                    PlaySound(0, SFX_CURSOR, 0xFF);
                }
            } else {
                gSaveMenuState &= ~SAVE_MENU_STICK_HELD;
            }
            EndMenuDraw();
            if (gSaveMenuState & SAVE_MENU_REPAIR_BOX) {
                DrawMenuSprite(4, gYesNoQuillPositions[gSavePromptChoice + 2][0], gYesNoQuillPositions[gSavePromptChoice + 2][1], 0xC, 0xC);
            } else {
                DrawMenuSprite(4, gYesNoQuillPositions[gSavePromptChoice][0], gYesNoQuillPositions[gSavePromptChoice][1], 0xC, 0xC);
            }
            if (gButtonsPressed & A_BUTTON) {
                if (gSavePromptChoice == 0) {
                    PlaySound(0, SFX_DECIDE, 0xFF);
                    switch (gSavePrompt) {
                        case SAVE_PROMPT_PAK_DAMAGED:
                            gSavePrompt = SAVE_PROMPT_CONNECT_OTHER;
                            gSaveInputDelay = 10;
                            break;
                        case SAVE_PROMPT_ERASE:
                            SET_SAVE_STATE(SAVE_STEP_ERASE);
                            gSaveMenuState |= SAVE_MENU_MESSAGE;
                            gSaveMessage = SAVE_MESSAGE_ERASING;
                            break;
                        case SAVE_PROMPT_OVERWRITE:
                            gSaveMenuState |= SAVE_MENU_MESSAGE;
                            gSaveMessage = SAVE_MESSAGE_SAVING;
                            SET_SAVE_STATE(SAVE_STEP_SAVE);
                            break;
                        case SAVE_PROMPT_REPAIR:
                            gSaveMenuState |= SAVE_MENU_MESSAGE;
                            gSaveMessage = SAVE_MESSAGE_REPAIRING;
                            SET_SAVE_STATE(SAVE_STEP_REPAIR);
                            break;
                        case SAVE_PROMPT_OVERWRITE_ONLY:
                            ScanSaveList();
                            SET_SAVE_STATE(SAVE_STEP_LIST);
                            break;
                        case SAVE_PROMPT_NO_SAVE_DATA:
                        case SAVE_PROMPT_OTHER_PAK_TO_SAVE:
                        case SAVE_PROMPT_CONNECT_OTHER:
                        case SAVE_PROMPT_ERASE_OTHER:
                        case SAVE_PROMPT_CONTINUE:
                            gSaveMenuState &= ~SAVE_MENU_MESSAGE;
                            gSaveMenuState &= ~SAVE_MENU_STEP;
                            gSaveMenuState &= ~SAVE_MENU_OPEN;
                            gSaveMenuState |= SAVE_MENU_PAK_INIT;
                            break;
                        case SAVE_PROMPT_NO_PAK:
                            gSaveMenuState |= SAVE_MENU_CLOSE;
                            break;
                        case SAVE_PROMPT_QUIT:
                            gSaveMenuState |= SAVE_MENU_CLOSE;
                            break;
                    }
                } else {
                    PlaySound(0, SFX_CANCEL, 0xFF);
                    switch (gSavePrompt) {
                        case SAVE_PROMPT_PAK_DAMAGED:
                            gSavePrompt = SAVE_PROMPT_REPAIR;
                            break;
                        case SAVE_PROMPT_OTHER_PAK_TO_SAVE:
                        case SAVE_PROMPT_CONNECT_OTHER:
                        case SAVE_PROMPT_ERASE_OTHER:
                        case SAVE_PROMPT_CONTINUE:
                            gSaveMenuState |= SAVE_MENU_CLOSE;
                            break;
                        case SAVE_PROMPT_NO_PAK:
                            gSaveMenuState &= ~SAVE_MENU_MESSAGE;
                            gSaveMenuState &= ~SAVE_MENU_STEP;
                            gSaveMenuState &= ~SAVE_MENU_OPEN;
                            gSaveMenuState |= SAVE_MENU_PAK_INIT;
                            break;
                        case SAVE_PROMPT_NO_SAVE_DATA:
                        case SAVE_PROMPT_OVERWRITE_ONLY:
                            gSavePrompt = SAVE_PROMPT_OTHER_PAK_TO_SAVE;
                            gSaveInputDelay = 10;
                            break;
                        case SAVE_PROMPT_OVERWRITE:
                        case SAVE_PROMPT_ERASE:
                        case SAVE_PROMPT_QUIT:
                            gSaveMenuState &= ~SAVE_MENU_STEP;
                            if (gSaveMenuState & SAVE_MENU_PAK_INIT) {
                                gSaveMenuState &= ~SAVE_MENU_OPEN;
                                gSaveMenuState |= SAVE_MENU_MESSAGE;
                            } else {
                                gSaveMenuState |= 0;
                            }
                            break;
                        case SAVE_PROMPT_REPAIR:
                            gSaveMenuState &= ~SAVE_MENU_MESSAGE;
                            SET_SAVE_STATE(SAVE_MENU_PAK_INIT | SAVE_STEP_PROMPT);
                            gSavePrompt = SAVE_PROMPT_QUIT;
                            break;
                    }
                }
                gSaveMenuState &= ~SAVE_MENU_CHOICE_SHOWN;
            } else if (gButtonsPressed & B_BUTTON) {
                switch (gSavePrompt) {
                    case SAVE_PROMPT_REPAIR:
                    case SAVE_PROMPT_QUIT:
                    case SAVE_PROMPT_NO_PAK:
                    case SAVE_PROMPT_NO_SAVE_DATA:
                    case SAVE_PROMPT_OTHER_PAK_TO_SAVE:
                    case SAVE_PROMPT_PAK_DAMAGED:
                    case SAVE_PROMPT_CONNECT_OTHER:
                    case SAVE_PROMPT_OVERWRITE_ONLY:
                    case SAVE_PROMPT_ERASE_OTHER:
                    case SAVE_PROMPT_CONTINUE:
                        break;
                    default:
                        gSaveMenuState &= ~SAVE_MENU_CHOICE_SHOWN;
                        gSaveInputDelay = 2;
                        SET_SAVE_STATE(SAVE_STEP_LIST);
                        break;
                }
            }
        }
    }
}
/* Draws the list of saves: the place, the hours and the numbers of each, the arrows and the hand. */
void DrawSaveList(s32 arg0) {
    s32 slot;               /* the first row's slot; later the menu state's mode bits (RULE-EXCEPTION R30: one stack word for both; a separate local moves the frame) */
    s32 n;                  /* set when the first row is the new-save line; later the arrows' bob offset (RULE-EXCEPTION R30: one stack word for both; a separate local moves the frame) */
    s32 minutes;
    s32 k;                  /* the place-name index; later the hours (RULE-EXCEPTION R30: one stack word for both; a separate local moves the frame) */
    s32 stop;
    s32 font;               /* the font of a row's numbers; between the rows, the second row's slot word (RULE-EXCEPTION R30: with no other value between the rows the second row's font stores move above its calls) */
    SaveListText text;

    n = 0;
    text = gEmptySlotLabel;
    if (gSaveMenuState & SAVE_MENU_LOWER_ROW) {
        if (gSaveSlotCursor == 0) {
            slot = gSaveSlotCursor;
            gSaveMenuState &= ~SAVE_MENU_LOWER_ROW;
        } else {
            slot = gSaveSlotCursor - 1;
        }
    } else {
        slot = gSaveSlotCursor;
    }
    if (gSaveSlots[slot * 2] != -2) {
        if (gSaveSlots[slot * 2 + 1] != -1) {
            if (slot == gSaveSlotCursor) {
                DrawMenuNumber(2, 0x6F, 0x36, slot, 0xA);
                DrawMenuSprite(0x36, 0x53, 0x35, 0x1C, 0xD);
                DrawMenuSprite(0x19, 0x92, 0x36, 8, 0xA);
                DrawMenuSprite(0x43, 0xD9, 0x35, 0x1C, 0xE);
                font = 0xA;
            } else {
                DrawMenuNumber(2, 0x6F, 0x36, slot, 0x48);
                DrawMenuSprite(0x45, 0x53, 0x35, 0x1C, 0xD);
                DrawMenuSprite(0x52, 0x92, 0x36, 8, 0xA);
                DrawMenuSprite(0x44, 0xD9, 0x35, 0x1C, 0xE);
                font = 0x48;
            }
            DrawMenuNumber(2, 0x65, 0x6C, gSaveList[slot].stats.spirits[0], 0xA);
            DrawMenuNumber(2, 0x8A, 0x6C, gSaveList[slot].stats.spirits[1], 0xA);
            DrawMenuNumber(2, 0xAF, 0x6C, gSaveList[slot].stats.spirits[2], 0xA);
            DrawMenuNumber(2, 0xD4, 0x6C, gSaveList[slot].stats.spirits[3], 0xA);
            /* the place name by the save's map: four of the maps hold two inns and tell them apart by the room
               (any other room gets the second), MAP_GREENOCH_BRANNOCH_HOUSES names its four inns' rooms, and the other maps listed have one
               inn each, so a save from any room of a listed map shows one of its inns. The game saves only at its
               17 inns, all listed. A save from a map not listed, or from another room of that one (an edited save, or
               a new inn there), leaves k as it was: unset on the first row; on the second the first row's hours (k
               counts them below: a wrong name below 17, a NULL entry at 17 and 18, read through as address 0, an
               exception on the N64, past gSavePlaceNames from 19), or unset when the first row's slot was skipped */
            switch (gSaveList[slot].map) {
                case MAP_MELRODE_HOUSES:
                    if (gSaveList[slot].room == 5) {
                        k = 0;
                    } else {
                        k = 16;
                    }
                    break;
                case MAP_DONDORAN_HOUSES:
                    if (gSaveList[slot].room == 7) {
                        k = 1;
                    } else {
                        k = 2;
                    }
                    break;
                case MAP_LARAPOOL_INN:
                    k = 4;
                    break;
                case MAP_LARAPOOL_HOUSES:
                    if (gSaveList[slot].room == 6) {
                        k = 3;
                    } else {
                        k = 5;
                    }
                    break;
                case MAP_NORMOON_HOUSES:
                    k = 6;
                    break;
                case MAP_LIMELIN_HOUSES:
                    if (gSaveList[slot].room == 22) {
                        k = 7;
                    } else {
                        k = 8;
                    }
                    break;
                case MAP_GREENOCH_BRANNOCH_HOUSES:
                    switch (gSaveList[slot].room) {
                        case 0:
                            k = 9;
                            break;
                        case 8:
                            k = 12;
                            break;
                        case 19:
                            k = 10;
                            break;
                        case 22:
                            k = 11;
                            break;
                    }
                    break;
                case MAP_SKYE_AND_SHIP_ROOMS:
                    k = 14;
                    break;
                case MAP_BLUE_CAVE:
                    k = 13;
                    break;
                case MAP_BRANNOCH_CASTLE:
                    k = 15;
                    break;
            }
            DrawString(0x51, 0x48, gSavePlaceNames[k]);
            EndMenuDraw();
            minutes = gSaveList[slot].playTime;
            k = 0;
            while (minutes >= 60) {
                minutes -= 60;
                k++;
            }
            DrawMenuNumber(3, 0x7E, 0x36, k, font);
            DrawMenuNumberZeros(2, 0x9A, 0x36, minutes, font);
            DrawMenuNumber(3, 0xC0, 0x36, gSaveList[slot].dayCount, font);
            DrawMenuDigits(3, 0x70, 0x58, gSaveList[slot].stats.currHP);
            DrawMenuDigits(3, 0xC0, 0x58, gSaveList[slot].stats.currMP);
        }
    } else {
        n = 1;
        DrawString(0x82, 0x33, text.c);
    }
    EndMenuDraw();
    slot++;
    font = gSaveSlots[slot * 2];
    if (font != -1 && n == 0) {
        if (font != -2) {
            if (gSaveSlots[slot * 2 + 1] != -1) {
                if (slot == gSaveSlotCursor) {
                    DrawMenuNumber(2, 0x6F, 0x83, slot, 0xA);
                    DrawMenuSprite(0x36, 0x53, 0x82, 0x1C, 0xD);
                    DrawMenuSprite(0x19, 0x92, 0x83, 8, 0xA);
                    DrawMenuSprite(0x43, 0xD9, 0x82, 0x1C, 0xE);
                    font = 0xA;
                } else {
                    DrawMenuNumber(2, 0x6F, 0x83, slot, 0x48);
                    DrawMenuSprite(0x45, 0x53, 0x82, 0x1C, 0xD);
                    DrawMenuSprite(0x52, 0x92, 0x83, 8, 0xA);
                    DrawMenuSprite(0x44, 0xD9, 0x82, 0x1C, 0xE);
                    font = 0x48;
                }
                DrawMenuNumber(2, 0x65, 0xBA, gSaveList[slot].stats.spirits[0], 0xA);
                DrawMenuNumber(2, 0x8A, 0xBA, gSaveList[slot].stats.spirits[1], 0xA);
                DrawMenuNumber(2, 0xAF, 0xBA, gSaveList[slot].stats.spirits[2], 0xA);
                DrawMenuNumber(2, 0xD4, 0xBA, gSaveList[slot].stats.spirits[3], 0xA);
                /* the second row's place name: as the first row's */
            switch (gSaveList[slot].map) {
                    case MAP_MELRODE_HOUSES:
                        if (gSaveList[slot].room == 5) {
                            k = 0;
                        } else {
                            k = 16;
                        }
                        break;
                    case MAP_DONDORAN_HOUSES:
                        if (gSaveList[slot].room == 7) {
                            k = 1;
                        } else {
                            k = 2;
                        }
                        break;
                    case MAP_LARAPOOL_INN:
                        k = 4;
                        break;
                    case MAP_LARAPOOL_HOUSES:
                        if (gSaveList[slot].room == 6) {
                            k = 3;
                        } else {
                            k = 5;
                        }
                        break;
                    case MAP_NORMOON_HOUSES:
                        k = 6;
                        break;
                    case MAP_LIMELIN_HOUSES:
                        if (gSaveList[slot].room == 22) {
                            k = 7;
                        } else {
                            k = 8;
                        }
                        break;
                    case MAP_GREENOCH_BRANNOCH_HOUSES:
                        switch (gSaveList[slot].room) {
                            case 0:
                                k = 9;
                                break;
                            case 8:
                                k = 12;
                                break;
                            case 19:
                                k = 10;
                                break;
                            case 22:
                                k = 11;
                                break;
                        }
                        break;
                    case MAP_SKYE_AND_SHIP_ROOMS:
                        k = 14;
                        break;
                    case MAP_BLUE_CAVE:
                        k = 13;
                        break;
                    case MAP_BRANNOCH_CASTLE:
                        k = 15;
                        break;
                }
                DrawString(0x51, 0x96, gSavePlaceNames[k]);
                EndMenuDraw();
                minutes = gSaveList[slot].playTime;
                k = 0;
                while (minutes >= 60) {
                    minutes -= 60;
                    k++;
                }
                DrawMenuNumber(3, 0x7E, 0x83, k, font);
                DrawMenuNumberZeros(2, 0x9A, 0x83, minutes, font);
                DrawMenuNumber(3, 0xC0, 0x83, gSaveList[slot].dayCount, font);
                DrawMenuDigits(3, 0x70, 0xA6, gSaveList[slot].stats.currHP);
                DrawMenuDigits(3, 0xC0, 0xA6, gSaveList[slot].stats.currMP);
            }
        } else {
            DrawString(0x82, 0x7F, text.c);
        }
    }
    EndMenuDraw();
    n = gMenuFrame;
    n >>= 2;
    n &= 0xF;
    n = gArrowBobOffsets[n];
    if (gSaveSlotCursor >= 2) {
        DrawMenuSprite(5, 0x38, 0x4D, 7, 7);
        DrawMenuSprite(0x53, 0x36, n + 0x3F, 0xC, 0x10);
    } else if (gSaveSlotCursor == 1 && !(gSaveMenuState & SAVE_MENU_LOWER_ROW)) {
        DrawMenuSprite(5, 0x38, 0x4D, 7, 7);
        DrawMenuSprite(0x53, 0x36, n + 0x3F, 0xC, 0x10);
    }
    if (slot < SAVE_SLOTS && gSaveSlots[(slot + 1) * 2] != -1) {
        DrawMenuSprite(5, 0x38, 0xA4, 7, 7);
        DrawMenuSprite(0x54, 0x36, 0xAC - n, 0xE, 0xB);
    }
    if (gSaveMenuState & SAVE_MENU_LOWER_ROW) {
        DrawMenuSprite(1, n + 0x42, 0x80, 0x10, 0xD);
    } else {
        DrawMenuSprite(1, n + 0x42, 0x37, 0x10, 0xD);
    }
    if (arg0 != 1) {
        stop = 0;
        if (gStickY < -20) {
            if (gSaveListRepeat == 0) {
                PlaySound(0, SFX_CURSOR, 0xFF);
                gSaveSlotCursor++;
                if (gSaveSlots[gSaveSlotCursor * 2] == -1) {
                    gSaveSlotCursor--;
                    stop = 1;
                }
                if (!(gSaveMenuState & SAVE_MENU_LOWER_ROW) && stop == 0) {
                    gSaveMenuState |= SAVE_MENU_LOWER_ROW;
                } else if (stop == 0) {
                    SET_SAVE_STATE(SAVE_STEP_PAUSE);
                    gSaveInputDelay = 4;
                }
            }
            gSaveListRepeat++;
            gSaveListRepeat &= 0xF;
        } else if (gStickY > 20) {
            if (gSaveListRepeat == 0) {
                PlaySound(0, SFX_CURSOR, 0xFF);
                gSaveSlotCursor--;
                if (gSaveSlotCursor < 0) {
                    gSaveSlotCursor = 0;
                    stop = 1;
                }
                if (gSaveMenuState & SAVE_MENU_LOWER_ROW) {
                    gSaveMenuState &= ~SAVE_MENU_LOWER_ROW;
                } else if (stop == 0) {
                    SET_SAVE_STATE(SAVE_STEP_PAUSE);
                    gSaveInputDelay = 4;
                }
            }
            gSaveListRepeat++;
            gSaveListRepeat &= 0xF;
        } else {
            gSaveListRepeat = 0;
        }
        if (gButtonsPressed & A_BUTTON) {
            slot = gMenuState & SAVE_MODE_MASK;
            PlaySound(0, SFX_DECIDE, 0xFF);
            switch (slot) {
                case SAVE_MODE_LOAD:
                    gSaveMenuState |= SAVE_MENU_MESSAGE;
                    gSaveMessage = SAVE_MESSAGE_LOADING;
                    SET_SAVE_STATE(SAVE_STEP_LOAD);
                    break;
                case SAVE_MODE_DELETE:
                    gSavePrompt = SAVE_PROMPT_ERASE;
                    gSaveInputDelay = 10;
                    SET_SAVE_STATE(SAVE_STEP_PROMPT);
                    break;
                case SAVE_MODE_SAVE:
                    if (gSaveSlots[gSaveSlotCursor * 2] == -2) {
                        gSaveMenuState |= SAVE_MENU_MESSAGE;
                        gSaveMessage = SAVE_MESSAGE_SAVING;
                        SET_SAVE_STATE(SAVE_STEP_SAVE);
                    } else {
                        gSavePrompt = SAVE_PROMPT_OVERWRITE;
                        gSaveInputDelay = 10;
                        SET_SAVE_STATE(SAVE_STEP_PROMPT);
                    }
                    break;
            }
        } else if (gButtonsPressed & (B_BUTTON | START_BUTTON)) {
            gSavePrompt = SAVE_PROMPT_QUIT;
            gSaveInputDelay = 10;
            SET_SAVE_STATE(SAVE_STEP_PROMPT);
            PlaySound(0, SFX_CANCEL, 0xFF);
        }
    }
}

void SaveMenuWait(void) {

    gSaveInputDelay--;
    if (gSaveInputDelay < 0) {
        SET_SAVE_STATE(SAVE_STEP_LIST);
    }
}
void DeleteSaveSlot(void) {
    s32 err;
    s32 code;

    err = DeleteSaveNote(gControllerChannel, gSaveSlots[gSaveSlotCursor * 2 + 1]);
    if (err != 0) {
        gSavePakError = err;
        code = -PakErrorCode(err);
        switch (code) {
            case -PAK_ERROR_NO_PAK:
                gSavePrompt = SAVE_PROMPT_CONNECT_PAK;
                gSaveInputDelay = 0xA;
                break;
            case -PAK_ERROR_OTHER_PAK:
                gSavePrompt = SAVE_PROMPT_ERASE_NOT_FOUND;
                gSaveInputDelay = 0xA;
                break;
            default:
                gSavePrompt = SAVE_PROMPT_PAK_DAMAGED;
                gSaveInputDelay = 0xA;
                break;
        }
        SET_SAVE_STATE(SAVE_STEP_PROMPT);
        gSaveMenuState &= ~SAVE_MENU_MESSAGE;
    } else {
        SET_SAVE_STATE(SAVE_STEP_PROMPT);
        gSaveMenuState &= ~SAVE_MENU_MESSAGE;
        gSavePrompt = SAVE_PROMPT_ERASE_OTHER;
        gSaveInputDelay = 0xA;
        gSaveSlots[gSaveSlotCursor * 2 + 1] = -1;
    }
}
void LoadSaveSlot(void) {
    s32 err;

    err = ReadPakNote(gControllerChannel, gSaveSlots[gSaveSlotCursor * 2], SAVE_DATA_OFFSET, SAVE_DATA_BYTES, gPakReadBuffer);
    gSaveData = *(SaveData*)gPakReadBuffer;
    if (err != 0) {
        gSavePakError = err;
        switch (-PakErrorCode(err)) {
            case -PAK_ERROR_NO_PAK:
                gSavePrompt = SAVE_PROMPT_CONNECT_PAK;
                gSaveInputDelay = 0xA;
                break;
            case -PAK_ERROR_OTHER_PAK:
                gSavePrompt = SAVE_PROMPT_NO_GAME_DATA;
                gSaveInputDelay = 0xA;
                break;
            default:
                gSavePrompt = SAVE_PROMPT_PAK_DAMAGED;
                gSaveInputDelay = 0xA;
                break;
        }
        SET_SAVE_STATE(SAVE_STEP_PROMPT);
        gSaveMenuState &= ~SAVE_MENU_MESSAGE;
    } else {
        ReadSaveRecord(gSaveSlotCursor);
        gSaveMenuState |= SAVE_MENU_LOADED;
        gSaveMenuState |= SAVE_MENU_CLOSE;
    }
}
/* Writes a save to the Controller Pak: into a new note, or over the one chosen. */
void SaveToPak(void) {
    s32 i;
    s32 ret;
    s32 letter;
    s32 n;

    if (gSaveSlots[gSaveSlotCursor * 2] == -2) {
        n = gPakNotes[gControllerChannel].flags & PAK_NOTES_COUNT;
        for (letter = SAVE_NOTE_FIRST_EXTENSION - 1; letter >= 0;) {
            i = 0;
            letter++;
            do {
                if (letter == gSaveSlots[i * 2 + 1]) {
                    i = 0x7F;
                    break;
                }
                i++;
            } while (i < n);
            if (i != 0x7F) {
                n = letter;
                letter = -1;
            }
        }
        gSaveSlots[gSaveSlotCursor * 2 + 1] = n;
        if (gSaveSlotCursor + 1 < SAVE_SLOTS) {
            gSaveSlots[(gSaveSlotCursor + 1) * 2 + 1] = -2;
        }
        ret = AllocateSaveNote(gControllerChannel, n);
        if (ret >= 0) {
            gSaveSlots[gSaveSlotCursor * 2] = ret;
        } else { /* BUG: never runs: AllocateSaveNote returns u8, so ret >= 0 always holds, and a failed allocation
                    stores (u8)-err as the file. The original leaves this branch empty */
        }
        WriteSaveRecord(gSaveSlotCursor);
    } else {
        WriteSaveRecord(gSaveSlotCursor);
    }
    ret = WritePakNote(gControllerChannel, gSaveSlots[gSaveSlotCursor * 2], SAVE_RECORD_OFFSET, SAVE_RECORD_BYTES,
                       (u8*) &gSaveList[gSaveSlotCursor]);
    if (ret != 0) {
        gSavePakError = ret;
        switch (-PakErrorCode(ret)) {
            default:
                gSavePrompt = SAVE_PROMPT_PAK_DAMAGED;
                gSaveInputDelay = 10;
                break;
            case -PAK_ERROR_NO_PAK:
                gSavePrompt = SAVE_PROMPT_NO_PAK;
                gSaveInputDelay = 10;
                break;
            case -PAK_ERROR_OTHER_PAK:
                gSavePrompt = SAVE_PROMPT_NO_SAVE_DATA;
                gSaveInputDelay = 10;
                break;
        }
        SET_SAVE_STATE(SAVE_STEP_PROMPT);
        gSaveMenuState &= ~SAVE_MENU_MESSAGE;
        return;
    }
    ret = WritePakNote(gControllerChannel, gSaveSlots[gSaveSlotCursor * 2], SAVE_DATA_OFFSET, SAVE_DATA_BYTES,
                       (u8*) &gSaveData);
    if (ret != 0) {
        gSavePakError = ret;
        switch (-PakErrorCode(ret)) {
            default:
                gSavePrompt = SAVE_PROMPT_PAK_DAMAGED;
                gSaveInputDelay = 10;
                break;
            case -PAK_ERROR_NO_PAK:
                gSavePrompt = SAVE_PROMPT_NO_PAK;
                gSaveInputDelay = 10;
                break;
            case -PAK_ERROR_OTHER_PAK:
                gSavePrompt = SAVE_PROMPT_NO_SAVE_DATA;
                gSaveInputDelay = 10;
                break;
        }
        SET_SAVE_STATE(SAVE_STEP_PROMPT);
        gSaveMenuState &= ~SAVE_MENU_MESSAGE;
        return;
    }
    SET_SAVE_STATE(SAVE_STEP_PROMPT);
    gSaveMenuState &= ~SAVE_MENU_MESSAGE;
    gSavePrompt = SAVE_PROMPT_CONTINUE;
    gSaveInputDelay = 10;
}

void RepairSaveSlot(void) {
    s32 err;

    osSyncPrintf("Repair Info %d %d\n", gSaveSlotCursor, gSavePakError);
    err = RepairPak(gSaveSlots[gSaveSlotCursor * 2], gSavePakError);
    if (err != 0) {
        gSavePakError = err;
        switch (-PakErrorCode(err)) {
            case -PAK_ERROR_NO_PAK:
                gSavePrompt = SAVE_PROMPT_CONNECT_PAK;
                gSaveInputDelay = 0xA;
                break;
            case -PAK_ERROR_DAMAGED:
                gSavePrompt = SAVE_PROMPT_BLANK_16;
                gSaveInputDelay = 0xA;
                break;
            default:
                gSavePrompt = SAVE_PROMPT_PAK_DAMAGED;
                gSaveInputDelay = 0xA;
                break;
        }
        gSaveMenuState &= ~SAVE_MENU_STEP;
        gSaveMenuState &= ~SAVE_MENU_OPEN;
        gSaveMenuState |= SAVE_MENU_PAK_INIT;
    } else {
        gSaveMenuState &= ~SAVE_MENU_MESSAGE;
        gSaveMenuState &= ~SAVE_MENU_STEP;
        gSaveMenuState &= ~SAVE_MENU_OPEN;
        gSaveMenuState |= SAVE_MENU_PAK_INIT;
        gPakRepairCount++;
    }
}
/* Build the save list for the pak in controller gControllerChannel (Quest func_8002DD18; spelling from Rainchus's
   decomp.me scratch Fus0c): clear the 17 slot records, list this game's notes (pak file, letter), add a
   "new save" slot (-2) when the pak has room, then read every listed note's record into gSaveList. */
void ScanSaveList(void) {
    s32 i;
    s32 n;
    s32 ret;
    s32 err;

    err = 0;
    for (i = 0; i < SAVE_SLOTS + 1; i++) {
        gSaveSlots[i * 2] = -1;
        gSaveSlots[i * 2 + 1] = -1;
    }
    n = 0;
    for (i = 0; i < PAK_NOTES; i++) {
        if (gPakNotes[gControllerChannel].ext[i] != 0x7F && gPakNotes[gControllerChannel].ext[i] >= 0) {
            gSaveSlots[n * 2] = i;
            gSaveSlots[n * 2 + 1] = gPakNotes[gControllerChannel].ext[i];
            n++;
        }
    }
    if (gMenuState & SAVE_MODE_SAVE) {
        if (gPakNotes[gControllerChannel].freePages >= SAVE_NOTE_PAGES && !(gPakNotes[gControllerChannel].flags & PAK_NOTES_FULL)) {
            gSaveSlots[n * 2] = -2;
        }
    }
    gSaveSlotCursor = 0;
    for (i = 0; i < SAVE_SLOTS; i++) {
        if (gSaveSlots[i * 2] >= 0) {
            ret = ReadPakNote(gControllerChannel, gSaveSlots[i * 2], SAVE_RECORD_OFFSET, SAVE_RECORD_BYTES,
                              (u8*)&gSaveRecordBuffer);
            gSaveList[i] = gSaveRecordBuffer;
            if (ret != 0) {
                gSavePakError = err;                  /* BUG: stores and decodes err (0 the first time), not ret */
                err = -PakErrorCode(err);
                if (err == -PAK_ERROR_NO_PAK) {
                    gSavePrompt = SAVE_PROMPT_CONNECT_PAK;
                    gSaveInputDelay = 10;
                } else {
                    gSavePrompt = SAVE_PROMPT_PAK_DAMAGED;
                    gSaveInputDelay = 10;
                }
                SET_SAVE_STATE(SAVE_STEP_PROMPT);
            } else if (gSaveList[i].cleared != 0) {
                gGameState |= GAME_STATE_CLEARED;
            }
        }
    }
}
void EndMenuDraw(void) {
    gSPDisplayList(gDisplayListHead++, gMenuRenderDL);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
    gMenuState &= ~MENU_SHEET_TLUT;
}
void DrawSaveListFrame(void) {
    DrawMenuSprite(0, 0x3C, 0x22, 0xC8, 0xAB);
    DrawMenuSprite(0x37, 0x3F, 0xCE, 0xC8, 3);
    DrawMenuSprite(0x37, 0x105, 0x28, 2, 0xA9);
    DrawMenuSprite(0x37, 0x3B, 0x21, 0xCA, 1);
    DrawMenuSprite(0x37, 0x3B, 0xCD, 0xCA, 1);
    DrawMenuSprite(0x37, 0x3B, 0x21, 1, 0xAD);
    DrawMenuSprite(0x37, 0x104, 0x21, 1, 0xAD);
    DrawMenuSprite(0x38, 0x3D, 0x23, 0xC5, 1);
    DrawMenuSprite(0x38, 0x3D, 0x23, 1, 0xA8);
    DrawMenuSprite(0x39, 0x3D, 0xCB, 0xC6, 1);
    DrawMenuSprite(0x39, 0x102, 0x23, 1, 0xA9);
    DrawMenuSprite(0x3F, 0x5A, 0x2E, 0x96, 2);
    DrawMenuSprite(0x3F, 0x5A, 0x44, 0x96, 2);
    DrawMenuSprite(0x3F, 0x5A, 0x7B, 0x96, 2);
    DrawMenuSprite(0x3F, 0x5A, 0x91, 0x96, 2);
    DrawMenuSprite(0x42, 0x5E, 0x67, 0x7C, 0xC);
    DrawMenuSprite(0x42, 0x5E, 0xB5, 0x7C, 0xC);
    DrawMenuSprite(0x46, 0x55, 0x58, 0x14, 0xE);
    DrawMenuSprite(0x47, 0xA2, 0x58, 0x18, 0xE);
    DrawMenuSprite(0x46, 0x55, 0xA6, 0x14, 0xE);
    DrawMenuSprite(0x47, 0xA2, 0xA6, 0x18, 0xE);
}
/* Copies the game's variables into a save: its record in the list, and gSaveData. ReadSaveRecord copies them back,
 * field for field. */
void WriteSaveRecord(u32 slot) {
    SaveSlot* s;
    u8* dst;
    u8* src;
    s32 i;

    s = &gSaveList[slot];
    s->stats = gBrianStats;
    s->playTime = gPlayTime;
    s->dayCount = gDayCount;
    s->map = gCurrentMap;
    s->room = gCurrentSubmap;
    s->returnMap = gReturnDest;
    s->returnRoom = gReturnRoom;
    s->returnEntrance = gReturnEntrance;
    s->exitMap = gExitDest;
    s->exitRoom = gExitRoom;
    s->exitEntrance = gExitEntrance;
    s->respawnMap = gSavedMap;
    s->respawnRoom = gSavedSubmap;
    s->respawnEntrance = gSavedEntrance;
    s->messageSpeed = gMessageSpeed;
    s->musicVolume = gMusicVolumeSetting;
    if (gGameState & GAME_STATE_CLEARED) {
        s->cleared = 1;
    } else {
        s->cleared = 0;
    }
    dst = gSaveData.objectsOpened;
    src = gObjectsOpened;
    i = sizeof(gSaveData.objectsOpened);
    while (i != 0) {
        *dst++ = *src++;
        i--;
    }
    dst = gSaveData.spiritsFound;
    src = gSpiritsFound;
    i = sizeof(gSaveData.spiritsFound);
    while (i != 0) {
        *dst++ = *src++;
        i--;
    }
    dst = gSaveData.inventory;
    src = gInventory;
    i = sizeof(gSaveData.inventory);
    while (i != 0) {
        *dst++ = *src++;
        i--;
    }
    dst = &gSaveData.storyFlags;
    src = gStoryFlags;
    i = sizeof(gSaveData.storyFlags);
    while (i != 0) {
        *dst++ = *src++;
        i--;
    }
}
/* Copies a save, its record in the list and gSaveData, into the game's variables; the counterpart of
 * WriteSaveRecord. */
void ReadSaveRecord(s32 slot) {
    SaveSlot* s;
    u8* src;
    u8* dst;
    s32 i;

    s = &gSaveList[slot];
    gBrianStats = s->stats;
    gPlayTime = s->playTime;
    gDayCount = s->dayCount;
    gCurrentMap = s->map;
    gCurrentSubmap = s->room;
    gReturnDest = s->returnMap;
    gReturnRoom = s->returnRoom;
    gReturnEntrance = s->returnEntrance;
    gExitDest = s->exitMap;
    gExitRoom = s->exitRoom;
    gExitEntrance = s->exitEntrance;
    gSavedMap = s->respawnMap;
    gSavedSubmap = s->respawnRoom;
    gSavedEntrance = s->respawnEntrance;
    gMessageSpeed = s->messageSpeed;
    gMusicVolumeSetting = s->musicVolume;
    if (s->cleared != 0) {
        gGameState |= GAME_STATE_CLEARED;
    }
    src = gSaveData.objectsOpened;
    dst = gObjectsOpened;
    i = sizeof(gSaveData.objectsOpened);
    while (i != 0) {
        *dst++ = *src++;
        i--;
    }
    src = gSaveData.spiritsFound;
    dst = gSpiritsFound;
    i = sizeof(gSaveData.spiritsFound);
    while (i != 0) {
        *dst++ = *src++;
        i--;
    }
    src = gSaveData.inventory;
    dst = gInventory;
    i = sizeof(gSaveData.inventory);
    while (i != 0) {
        *dst++ = *src++;
        i--;
    }
    src = &gSaveData.storyFlags;
    dst = gStoryFlags;
    i = sizeof(gSaveData.storyFlags);
    while (i != 0) {
        *dst++ = *src++;
        i--;
    }
}
