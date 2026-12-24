/* The message windows, and the letters as they appear in them. (docs/INTERFACE.md) */
#include "common.h"
BSS_ORDER_PAD(0)
#include "interface/message.h"
#include "audio/sound.h"
#include "interface/text.h"
#include "system/controller.h"
#include "actors/npc_enemy.h"
#include "system/main.h"
#include "interface/save_menu.h"
#include "interface/interface_data.h"

/* The data this file defines (.data), in its storage order. */
s8 gTextSpeedFactors[8] = { -1, 0, 1, 2, 4, 8, 16, 30 };
WindowPlacement gWindowPlacements[8] = {   /* by window type: 0 the lower place, 1 the upper (the dialogue and the ending's
                                     * pages); no caller passes 2 or 3; 4 to 7 are zero (inferred length) */
    { 34, 148, 252, 68 },
    { 34, 20, 252, 68 },
    { 40, 30, 240, 52 },
    { 40, 150, 240, 52 },
    { 0, 0, 0, 0 },
    { 0, 0, 0, 0 },
    { 0, 0, 0, 0 },
    { 0, 0, 0, 0 },
};
WindowPlacement gChoiceBoxSize = { 180, 110, 30, 40 };
s8 gMessageSpeed = 2;
WindowOrder gEmptyWindowOrder = { { -1, -1, -1, -1 } };
QuillOffsets gQuillLift = { { 5, 3, 1, 0, 1, 2, 3, 4 } };
QuillOffsets gQuillWidth = { { 7, 5, 3, 0, 1, 3, 5, 7 } };
QuillOffsets gQuillShift = { { 3, 1, 0, 0, 0, 1, 2, 3 } };
BoxTextureImages gBoxTextureImages = { { gBoxFillTexture, gNameLabelTexture, gQuillTexture, gBoxEdgeTexture, gChoiceCursorTexture } };
BoxTextures gBoxTextures = { {
    { 16, 16, 0, 0, 4, 4 },
    { 40, 13, 0, 0, 0, 0 },
    { 12, 12, 0, 0, 0, 0 },
    { 1, 1, 2, 2, 0, 0 },
    { 12, 12, 0, 0, 0, 0 },
} };
/* ---- message.c's .bss (0x80090450-0x80092C70): the message windows. Defined in their storage order, the order its header declares them in: IDO 5.3 lays the unit's
   .bss out by those declarations (include/bss_order.h), and it 8-aligns every variable of 8 bytes or more. ---- */
s32 gMessageWindowsOpen;                 /* windows opened */
s32 gMessageChoice;
MessageLines gMessageLines;
Message gMessageWindows[4];              /* 4 message windows, 0x9FC each */
u8 gControllerConnected;                 /* lets a held stick close a window (IsStickHeld); only ever set to 0 */
u16 gStickHoldFrames;                    /* frames the stick has been held past radius 60 */

void ResetMessageWindows(s32 unused) {
    s32 i;

    for (i = 0; i != 4; i++) {
        ResetMessageWindow(i, 0);
    }
}
void ResetMessageWindow(s32 slot, u8 keepPos) {
    s32 i;
    s32 j;

    if (keepPos == 0) {
        gMessageWindows[slot].xpos = gMessageWindows[slot].ypos = 0;
        gMessageWindows[slot].flags = 0;
        gMessageWindows[slot].width = gMessageWindows[slot].height = 0;
    }
    gMessageWindows[slot].quillTimer = 1;
    gMessageWindows[slot].type = 0;
    gMessageWindows[slot].charDelay = 0;
    gMessageWindows[slot].charTimer = 0;
    gMessageWindows[slot].textPos = 0;
    gMessageWindows[slot].heldChar = TEXT_END;
    gMessageWindows[slot].choice = 0;
    gMessageWindows[slot].stickHeld = 0;
    for (i = 0; i < SPEAKER_NAME_SIZE; i++) {
        gMessageWindows[slot].name[i] = TEXT_END;
    }
    for (i = 0; i < MESSAGE_TEXT_SIZE; i++) {
        gMessageWindows[slot].text[i] = TEXT_END;
        gMessageWindows[slot].page[i] = TEXT_END;
    }
    gMessageWindows[slot].lineCount = 0;
    gMessageWindows[slot].unk3A = 0;
    for (i = 0; i < 0x18; i++) {
        for (j = 0; j < 4; j++) {
            gMessageWindows[slot].lines[j][i] = TEXT_END;
        }
    }
}
/* Opens a message window and returns its slot, or -1 with all four open. type 0 to 3 places a text window by
 * gWindowPlacements (0 the lower place, 1 the upper) with the name, text and lines gSpeakerName, gTextBuffer and
 * gMessageLines hold; -1 is a choice box of gMessageLines' lines, sized by SetMessageWindowSize; -2 and -3 are
 * the save menu's choice (MESSAGE_SAVE_MENU_CHOICE), which no call reaches. The new window takes place 4 and
 * opens over the next 10 drawn frames; every open window moves back a place (none past 1), and each that moves
 * stops being the front. Sets GAME_STATE_MESSAGE, which the field code clears once gMessageWindowsOpen is back
 * to 0. The slot taken is the first whose window is not MESSAGE_OPEN, a window still opening included: a second
 * open within the first's opening takes its slot again (or a lower free one, leaving two windows at place 4) and
 * counts gMessageWindowsOpen twice, which then never returns to 0. The game opens one window per message (every
 * caller is guarded: by GAME_STATE_MESSAGE, by gMessageWindowsOpen or by a state entered once per talk), and the
 * choice box only once its question is open. */
s32 OpenMessageWindow(s32 type) {
    s32 found;
    s32 i;
    s32 j;                  /* the byte counter; first the decremented place (RULE-EXCEPTION R30: a local of its own, or k, takes other registers) */
    s32 k;                  /* the line */
    u8* line;

    found = -1;
    for (i = 0; i < 4; i++) {
        if (gMessageWindows[i].flags & MESSAGE_OPEN) {
            j = (gMessageWindows[i].flags & MESSAGE_PLACE) - 1;
            if (j > 0) {
                gMessageWindows[i].flags &= ~MESSAGE_PLACE;
                gMessageWindows[i].flags |= j;
                gMessageWindows[i].flags &= ~MESSAGE_FRONT;
            }
            gMessageWindows[i].flags |= MESSAGE_BEHIND;
        } else if (found < 0) {
            gMessageWindows[i].flags |= MESSAGE_OPENING;
            if (type < 0) {
                gMessageWindows[i].flags |= MESSAGE_CHOICE;
                if (type == MESSAGE_WINDOW_SAVE_TEXT) {
                    gMessageWindows[i].flags |= MESSAGE_SAVE_MENU_CHOICE;
                    gMessageWindows[i].flags &= ~MESSAGE_CHOICE;
                }
                if (type == MESSAGE_WINDOW_SAVE_CHOICE) {
                    gMessageWindows[i].flags |= MESSAGE_SAVE_MENU_CHOICE;
                }
            }
            gMessageWindows[i].flags &= ~MESSAGE_PLACE;
            gMessageWindows[i].flags |= MESSAGE_PLACE_FRONT;
            if (!(gMessageWindows[i].flags & MESSAGE_SAVE_MENU_CHOICE)) {
                for (j = 0; j < SPEAKER_NAME_SIZE; j++) {
                    gMessageWindows[i].name[j] = gSpeakerName[j];
                }
                for (j = 0; j < MESSAGE_TEXT_SIZE; j++) {
                    gMessageWindows[i].text[j] = gTextBuffer[j];
                }
                for (k = 0; k < gMessageLines.lineCount; k++) {
                    line = gMessageLines.lines[k];
                    for (j = 0; j < 0x18; j++) {   /* BUG: 0x18 bytes of every line, past a shorter one (16 past each
                                                     of the inns' 8-byte choice lines); only up to the 0xFF is drawn */
                        gMessageWindows[i].lines[k][j] = line[j];
                    }
                }
                gMessageWindows[i].lineCount = gMessageLines.lineCount;
                gMessageWindows[i].unk3A = gMessageLines.unk4;
                if (type >= 0) {
                    gMessageWindows[i].type = type;
                    gMessageWindows[i].xpos = gWindowPlacements[type].x;
                    gMessageWindows[i].ypos = gWindowPlacements[type].y;
                    gMessageWindows[i].width = gWindowPlacements[type].width;
                    gMessageWindows[i].height = gWindowPlacements[type].height;
                } else {
                    gMessageWindows[i].xpos = gChoiceBoxSize.x;
                    gMessageWindows[i].ypos = gChoiceBoxSize.y;
                    gMessageWindows[i].width = gChoiceBoxSize.width;
                    gMessageWindows[i].height = gChoiceBoxSize.height;
                    gMessageWindows[i].type = 0x80;
                }
                gMessageWindows[i].charDelay = gTextSpeedFactors[0] + gMessageSpeed;
                gMessageWindows[i].charTimer = gTextSpeedFactors[0] + gMessageSpeed;
            }
            gMessageWindows[i].textPos = 1;
            gMessageWindows[i].heldChar = gMessageWindows[i].text[1];
            gMessageWindows[i].text[1] = TEXT_END;
            found = i;
            gMessageWindowsOpen++;
        }
    }
    gGameState |= GAME_STATE_MESSAGE;
    gControllerConnected = 0;
    return found;
}

/* The message windows, each drawn frame while GAME_STATE_MESSAGE is set (BuildFrame): every step of a window
 * after its open happens here, in the frame's drawing. The windows draw by place, 1 to 4 (4 last, in front).
 * Opening and closing windows animate; the front window types its text, waits at each full page and at its
 * last page for A or Z (MESSAGE_), or moves a choice box's quill with the stick and answers into gMessageChoice;
 * a closed window is freed and gMessageWindowsOpen counts down, which the field code waits for before control
 * returns. A question (TEXT_CHOICE) sizes and, after the loop, opens a choice box in front of its window. */
void DrawDialogueBox(void) {
    s32 i;                  /* the page-full routine's index; then the skipping run's line limit (RULE-EXCEPTION R30: one local, as the compiled code requires; a local per job makes the frame a word too big) */
    s32 place;
    u8 c;                   /* a window's kind; then the page-full routine's character; then the typed character (RULE-EXCEPTION R30: one local, as the compiled code requires; a local per job takes other registers) */
    s32 slot;
    Message* win;
    s32 limit;
    s32 x;
    s32 y;
    s32 n;                  /* the window loops' counter, the page-full and typing positions, the page clear's count and the skipping position (RULE-EXCEPTION R30: one local, as the compiled code requires; a local per job makes the frame a word too big) */
    s32 seen;               /* the page-full routine's code flags; then the skipping run's width sum (RULE-EXCEPTION R30: one local, as the compiled code requires; a local per job makes the frame a word too big) */
    WindowOrder order;
    s32 out;                /* the page-full copy's output index; then the typing speed (RULE-EXCEPTION R30: one local, as the compiled code requires; a local per job makes the frame a word too big) */
    s32 col;
    s32 quill;
    s32 resized;
    s32 open;
    s32 pauses;

    quill = 0;
    resized = 0;
    open = 0;
    pauses = 0;
    order = gEmptyWindowOrder;
    gSPDisplayList(gDisplayListHead++, gMenuRenderDL);
    gDPSetBlendColor(gDisplayListHead++, 0, 0, 0, 1);
    for (n = 0; n < 4; n++) {
        c = gMessageWindows[n].flags & MESSAGE_PLACE;
        switch (c) {        /* one line per case: a break on a line of its own changes how the assembler orders case 1 */
            case 1: order.slot[0] = n; break;
            case 2: order.slot[1] = n; break;
            case 3: order.slot[2] = n; break;
            case 4: order.slot[3] = n; break;
        }
        if (c != 0) {
            open++;
        }
    }
    for (place = 0; place < 4; place++) {
        gDPPipeSync(gDisplayListHead++);
        gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
        gDPPipeSync(gDisplayListHead++);
        gDPLoadTLUT_pal256(gDisplayListHead++, gBoxPalette);
        slot = order.slot[place];
        if (slot < 0) {
            continue;
        }
        win = &gMessageWindows[slot];
        if (win->flags & MESSAGE_OPENING) {
            /* opening */
            if (AnimateMessageWindow(slot) < 0) {
                win->flags &= ~MESSAGE_OPENING;
                win->flags |= (MESSAGE_FRONT | MESSAGE_OPEN | MESSAGE_TEXT_LEFT);
            }
        } else if (win->flags & MESSAGE_CLOSING) {
            /* closing: once the animation ends the window is freed, and every other placed window moves one place
             * forward; the one that reaches the front becomes the front window again. A window opened during the
             * closing animation is at the front already and goes past it, out of the drawing order (no flow in the
             * game opens one then) */
            if (AnimateMessageWindow(slot) < 0) {
                win->flags = 0;
                for (n = 0; n != 4; n++) {
                    c = gMessageWindows[n].flags & MESSAGE_PLACE;
                    if (c != 0) {
                        c++;
                        gMessageWindows[n].flags &= ~MESSAGE_PLACE;
                        gMessageWindows[n].flags |= c;
                        if (c >= 4) {
                            gMessageWindows[n].flags &= ~MESSAGE_BEHIND;
                            gMessageWindows[n].flags |= MESSAGE_FRONT;
                            if (win->flags & MESSAGE_SAVE_MENU_CHOICE) {   /* never true: the closing window's word is 0 by now */
                                ResetMessageWindow(n, 1);
                                gMessageWindows[n].flags |= MESSAGE_CLOSING;
                                gMessageWindows[n].flags &= ~MESSAGE_FRONT;
                            }
                        }
                    }
                }
                ResetMessageWindow(slot, 0);
                gMessageWindowsOpen--;
                if (open <= 0) {   /* never true: open counted the closing window too (the field code clears the bit) */
                    gGameState &= ~GAME_STATE_MESSAGE;
                }
            }
        } else {
            if (win->flags & MESSAGE_OPEN) {
            DrawMessageBox(slot);
            if (win->flags & MESSAGE_CHOICE) {
                /* a choice box: one n per option, the quill on the chosen one */
                gDPPipeSync(gDisplayListHead++);
                gDPSetEnvColor(gDisplayListHead++, 0xFF, 0xFF, 0xFF, 0xCC);
                x = win->xpos + 12;
                y = win->ypos + 6;
                for (limit = 0; limit < gMessageWindows[slot].lineCount; limit++) {
                    DrawString(x, y, gMessageWindows[slot].lines[limit]);
                    y += 13;
                }
                if (win->flags & MESSAGE_FRONT) {
                    if (gButtonsPressed & (A_BUTTON | Z_TRIG)) {
                        PlaySound(0, SFX_DECIDE, 0xFF);
                        if (win->flags & MESSAGE_SAVE_MENU_CHOICE) {
                            gSavePromptChoice = win->choice;
                        } else {
                            gMessageChoice = win->choice;
                        }
                        ResetMessageWindow(slot, 1);
                        win->flags |= MESSAGE_CLOSING;
                    } else {
                        if (gStickY > 20) {
                            if (win->stickHeld == 0) {
                                win->choice--;
                                win->stickHeld = 1;
                                PlaySound(0, SFX_CURSOR, 0xFF);
                            }
                        } else if (gStickY < -20) {
                            if (win->stickHeld == 0) {
                                win->choice++;
                                win->stickHeld = 1;
                                PlaySound(0, SFX_CURSOR, 0xFF);
                            }
                        } else {
                            win->stickHeld = 0;
                        }
                        if (win->choice >= win->lineCount) {
                            win->choice = 0;
                        } else if (win->choice < 0) {
                            win->choice = win->lineCount - 1;
                        }
                    }
                    if (!(win->flags & MESSAGE_CLOSING)) {
                        gDPPipeSync(gDisplayListHead++);
                        gDPSetEnvColor(gDisplayListHead++, 0xFF, 0xFF, 0xFF, 0xFF);
                        x = win->xpos - 2;
                        y = win->choice * 13 + win->ypos + 2;
                        gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
                        gDPLoadTLUT_pal256(gDisplayListHead++, gBoxPalette);
                        DrawBoxTexture(4, x, y, 12, 12);
                    }
                }
            } else if (gMessageWindows[slot].flags & MESSAGE_FRONT) {
                if (gMessageWindows[slot].flags & MESSAGE_TEXT_LEFT) {
                    if (gMessageWindows[slot].flags & MESSAGE_PAGE_FULL) {
                        /* the page is full: wait for the button, then start the next page with the last row, font and
                         * palette codes found back from the held byte, written over the text's first bytes as the
                         * scan goes (the palette code at text[0] is overwritten before it is read) */
                        quill = 1;
                        if (gButtonsPressed & (A_BUTTON | Z_TRIG)) {
                            n = gMessageWindows[slot].textPos;
                            out = -1;
                            seen = 0;
                            gMessageWindows[slot].text[n] = gMessageWindows[slot].heldChar;
                            i = n;
                            do {
                                c = gMessageWindows[slot].text[i--];
                                if (c >= TEXT_FONT && c < TEXT_NEWLINE && !(seen & 1)) {
                                    gMessageWindows[slot].text[++out] = c;
                                    seen |= 1;
                                }
                                if (c >= TEXT_ROW && c < TEXT_PALETTE && !(seen & 2)) {
                                    gMessageWindows[slot].text[++out] = c;
                                    seen |= 2;
                                }
                                if (c >= TEXT_PALETTE && c < TEXT_PALETTE + 0x10 && !(seen & 4)) {
                                    gMessageWindows[slot].text[++out] = c;
                                    seen |= 4;
                                }
                            } while (i >= 0);
                            do {
                                gMessageWindows[slot].text[++out] = gMessageWindows[slot].text[n++];
                            } while (gMessageWindows[slot].text[out] != TEXT_END);
                            gMessageWindows[slot].textPos = 1;
                            gMessageWindows[slot].heldChar = gMessageWindows[slot].text[1];
                            gMessageWindows[slot].text[1] = TEXT_END;
                            gMessageWindows[slot].flags &= ~MESSAGE_PAGE_FULL;
                            for (n = 0; n != MESSAGE_TEXT_SIZE; n++) {
                                gMessageWindows[slot].page[n] = TEXT_END;
                            }
                        }
                    } else {
                        /* typing: one character per charDelay frames; gMessageSpeed 0 = the whole page at once */
                        out = gMessageSpeed;
                        if (out != 0) {
                            if (!(gMessageWindows[slot].flags & MESSAGE_SKIP) && (gButtonsPressed & (A_BUTTON | Z_TRIG))) {
                                gMessageWindows[slot].flags |= MESSAGE_SKIP;
                            }
                        } else {
                            gMessageWindows[slot].flags |= MESSAGE_SKIP;
                        }
                        if (!(gMessageWindows[slot].flags & MESSAGE_SKIP)) {
                            gMessageWindows[slot].charTimer--;
                            if (gMessageWindows[slot].charTimer <= 0) {
                                gMessageWindows[slot].charTimer = gMessageWindows[slot].charDelay;
                                n = gMessageWindows[slot].textPos++;
                                gMessageWindows[slot].text[n] = gMessageWindows[slot].heldChar;
                                c = gMessageWindows[slot].heldChar;
                                gMessageWindows[slot].heldChar = gMessageWindows[slot].text[++n];
                                gMessageWindows[slot].text[n] = TEXT_END;
                                switch (c) {
                                    case TEXT_CHOICE:
                                        gMessageWindows[slot].flags |= MESSAGE_BEHIND;
                                        SetMessageWindowSize(slot);
                                        resized = 1;
                                        gMessageWindows[slot].flags |= MESSAGE_CLOSE_AFTER_CHOICE;
                                        break;
                                    case TEXT_PAGE:
                                        if (pauses != 0) {   /* never true in the game: pauses counts the steps
                                                                * other windows typed earlier this frame, and one
                                                                * window types; PageMessage ends the page */
                                            gMessageWindows[slot].flags |= MESSAGE_PAGE_FULL;
                                        }
                                        break;
                                    case TEXT_END:
                                        gMessageWindows[slot].flags |= MESSAGE_LAST_PAGE;
                                        gMessageWindows[slot].flags &= ~MESSAGE_TEXT_LEFT;
                                        ResetStickHeld();
                                        break;
                                    case TEXT_SPEED(1):
                                    case TEXT_SPEED(2):
                                    case TEXT_SPEED(3):
                                    case TEXT_SPEED(4):
                                    case TEXT_SPEED(5):
                                    case TEXT_SPEED(6):
                                    case TEXT_SPEED(7):
                                    case TEXT_SPEED(8):
                                        gMessageWindows[slot].charDelay = gTextSpeedFactors[c & 7] * out;
                                        gMessageWindows[slot].charTimer = gTextSpeedFactors[c & 7] * out;
                                    default:
                                        pauses++;
                                        PlaySound(0, SFX_TYPING, 0xFF);
                                        /* BUG: types on while the typed byte is a code, so a TEXT_END,
                                         * TEXT_PAGE or TEXT_CHOICE right after this code is typed without its
                                         * case: an end runs on past the text, unseen, unless the page is full
                                         * there (PageMessage then ends it); a page code still ends the page
                                         * (PageMessage), and unless the rows were full there the next page
                                         * loses the glyph after it (docs/INTERFACE.md) */
                                        if (c >= TEXT_CODE) {
                                            do {
                                                n = gMessageWindows[slot].textPos++;
                                                gMessageWindows[slot].text[n] = gMessageWindows[slot].heldChar;
                                                c = gMessageWindows[slot].heldChar;
                                                gMessageWindows[slot].heldChar = gMessageWindows[slot].text[++n];
                                                gMessageWindows[slot].text[n] = TEXT_END;
                                            } while (c >= TEXT_CODE);
                                        }
                                        break;
                                }
                            }
                        } else {
                            /* skipping: run to the end of the page */
                            col = 0;
                            n = win->textPos;
                            gMessageWindows[slot].text[n] = gMessageWindows[slot].heldChar;
                            seen = 0;
                            i = ((win->width - 20) / 10) * 4;
                            for (;;) {
                                if (gMessageWindows[slot].text[n] & TEXT_CODE) {
                                    if (gMessageWindows[slot].text[n] == TEXT_NEWLINE) {
                                        seen += (win->width - 20) / 10;
                                        if (col > seen) {
                                            col -= seen;
                                            col += seen;
                                        } else {
                                            col = 0;
                                            col += seen;
                                        }
                                        if (col >= i) {
                                            win->flags |= MESSAGE_PAGE_FULL;
                                            win->heldChar = win->text[++n];
                                            win->text[n] = TEXT_END;
                                            win->textPos++;
                                            break;
                                        }
                                    }
                                } else {
                                    col++;
                                    if (col >= i) {
                                        win->flags |= MESSAGE_PAGE_FULL;
                                        win->heldChar = win->text[++n];
                                        win->text[n] = TEXT_END;
                                        win->textPos++;
                                        break;
                                    }
                                    if (col > i) {
                                        win->heldChar = win->text[++n];
                                        win->text[n] = TEXT_END;
                                        win->textPos++;
                                        win->flags |= MESSAGE_PAGE_FULL;
                                        break;
                                    }
                                }
                                if (gMessageWindows[slot].text[n] == TEXT_CHOICE) {
                                    win->heldChar = win->text[++n];
                                    win->text[n] = TEXT_END;
                                    win->textPos++;
                                    break;
                                }
                                if (gMessageWindows[slot].text[n] == TEXT_PAGE) {
                                    win->heldChar = win->text[++n];
                                    win->text[n] = TEXT_END;
                                    win->textPos++;
                                    win->flags |= MESSAGE_PAGE_FULL;
                                    break;
                                }
                                if (gMessageWindows[slot].text[n] == TEXT_END) {
                                    win->heldChar = win->text[++n];
                                    win->text[n] = TEXT_END;
                                    win->text[n + 1] = TEXT_END;
                                    break;
                                }
                                n++;
                                win->textPos++;
                            }
                            switch (gMessageWindows[slot].text[n - 1]) {
                                case TEXT_CHOICE:
                                    win->flags |= MESSAGE_BEHIND;
                                    SetMessageWindowSize(slot);
                                    resized = 1;
                                    win->flags |= MESSAGE_CLOSE_AFTER_CHOICE;
                                    break;
                                case TEXT_PAGE:
                                    win->flags |= MESSAGE_PAGE_FULL;
                                    break;
                                case TEXT_END:
                                    win->flags |= MESSAGE_LAST_PAGE;
                                    win->flags &= ~MESSAGE_TEXT_LEFT;
                                    ResetStickHeld();
                                    break;
                            }
                            win->flags &= ~MESSAGE_SKIP;
                        }
                    }
                    PageMessage(slot);
                    DrawMessageText(slot);
                } else if (win->flags & MESSAGE_LAST_PAGE) {
                    /* the last page: close on A or Z (IsStickHeld never passes: gControllerConnected is only ever 0) */
                    if ((gButtonsPressed & (A_BUTTON | Z_TRIG)) || IsStickHeld() != 0) {
                        ResetMessageWindow(slot, 1);
                        win->flags |= MESSAGE_CLOSING;
                    } else {
                        if (win->flags & MESSAGE_CLOSE_AFTER_CHOICE) {
                            win->flags &= ~MESSAGE_CLOSE_AFTER_CHOICE;
                            ResetMessageWindow(slot, 1);
                            win->flags |= MESSAGE_CLOSING;
                        }
                        DrawMessageText(slot);
                    }
                }
            } else {
                DrawMessageText(slot);
            }
            }
            if (quill != 0) {
                DrawMoreTextQuill(slot);
            }
        }
    }
    if (resized != 0) {   /* a question was typed: slot is order.slot[3], the window at place 4 when the frame began,
                           * which in every flow the game has is the front window that typed it */
        if (gMessageWindows[slot].flags & MESSAGE_SAVE_MENU_CHOICE) {
            OpenMessageWindow(MESSAGE_WINDOW_SAVE_CHOICE);
        } else {
            OpenMessageWindow(MESSAGE_WINDOW_CHOICE);
        }
    }
    gDPSetTextureLUT(gDisplayListHead++, G_TT_NONE);
    gDPPipeSync(gDisplayListHead++);
    gDPSetBlendColor(gDisplayListHead++, 0, 0, 0, 1);
    gDPPipeSync(gDisplayListHead++);
}

/* One frame of a window's opening (10 frames) or closing (8), growing from or shrinking to its centre; quillTimer
 * counts the frames. Returns -1 on the last one, else 0. The steps are whole pixels, so a width that 10 does not
 * divide jumps to its full size at the end. */
s32 AnimateMessageWindow(s32 slot) {
    Message* msg;
    s32 ret;
    s16 cx;
    s16 cy;
    s32 w;
    s32 h;
    s32 x;
    s32 y;
    u32 steps;

    msg = &gMessageWindows[slot];
    ret = 0;
    cx = msg->xpos + (msg->width >> 1);
    cy = msg->ypos + (msg->height >> 1);
    if (msg->flags & MESSAGE_OPENING) {
        steps = 10;
        w = msg->width / steps;
        w = msg->quillTimer * w;
        h = msg->height / steps;
        h = msg->quillTimer * h;
    } else {
        steps = 8;
        w = msg->width / 8U;
        w = (9 - msg->quillTimer) * w;
        h = msg->height / 8U;
        h = (9 - msg->quillTimer) * h;
    }
    x = cx - (w >> 1);
    y = cy - (h >> 1);
    DrawBoxTexture(0, x, y, w, h);
    DrawBoxTexture(3, x + w, y + 3, 3, h);
    DrawBoxTexture(3, x + 3, y + h, w, 3);
    DrawBoxTexture(3, x, y, w, 1);
    DrawBoxTexture(3, x, y + h - 1, w, 1);
    DrawBoxTexture(3, x, y, 1, h);
    DrawBoxTexture(3, x + w - 1, y, 1, h);
    msg->quillTimer++;
    if (steps < msg->quillTimer) {
        ret = -1;
    }
    return ret;
}
void DrawMessageText(s32 slot) {
    s32 x;
    s32 y;

    gDPPipeSync(gDisplayListHead++);
    gDPSetEnvColor(gDisplayListHead++, 255, 255, 255, 204);
    if (gMessageWindows[slot].name[0] != TEXT_END) {
        x = gMessageWindows[slot].xpos + 27;
        y = gMessageWindows[slot].ypos + 4;
        DrawBoxTexture(1, x, y, 40, 13);
        x = gMessageWindows[slot].xpos + 73;
        y = gMessageWindows[slot].ypos + 4;
        DrawString(x, y, gMessageWindows[slot].name);
        x = gMessageWindows[slot].xpos + 10;
        y = gMessageWindows[slot].ypos + 20;
        DrawString(x, y, gMessageWindows[slot].page);
    } else {
        x = gMessageWindows[slot].xpos + 10;
        y = gMessageWindows[slot].ypos + 12;
        DrawString(x, y, gMessageWindows[slot].page);
    }
}

void DrawMessageBox(s32 slot) {
    Message* msg;
    s32 x;
    s32 y;

    gDPPipeSync(gDisplayListHead++);
    gDPSetEnvColor(gDisplayListHead++, 255, 255, 255, 204);
    msg = &gMessageWindows[slot];
    DrawBoxTexture(0, msg->xpos, msg->ypos, msg->width, msg->height);
    DrawBoxTexture(3, msg->width + msg->xpos, msg->ypos + 2, 2, msg->height);
    DrawBoxTexture(3, msg->xpos + 2, msg->height + msg->ypos, msg->width, 2);
    gDPPipeSync(gDisplayListHead++);
    gDPSetEnvColor(gDisplayListHead++, 255, 255, 255, 255);
    x = msg->xpos;
    y = msg->ypos;
    DrawBoxTexture(3, x, y, msg->width, 1);
    DrawBoxTexture(3, x, msg->height + y - 1, msg->width, 1);
    DrawBoxTexture(3, x, y, 1, msg->height);
    DrawBoxTexture(3, msg->width + x - 1, y, 1, msg->height);
}
/* Fills the window's page buffer from its text: up to `rows` rows of `cols` glyphs. In the text, bytes below 0x80
 * are glyphs; 0xE0 ends a row, 0xFF ends the text, and 0xF0 ends the page once a glyph is on it. A row that runs
 * out of columns takes the control codes after it through an 0xE0 among them (and the byte after that), or gets
 * an 0xE0 of its own. A page that ends inside the text is marked (MESSAGE_PAGE_FULL) and terminated; when a character
 * is held from the previous page, it is put back and the character after this page is held instead. */
void PageMessage(s32 slot) {
    Message* msg;
    s32 cols;
    s32 n;
    s32 out;
    s32 in;
    s32 row;
    s32 col;
    s32 rows;
    s32 j;
    s32 wrap;
    s32 k;

    msg = &gMessageWindows[slot];
    cols = (msg->width - 20) / 10 + 1;
    n = 0;
    rows = (msg->height - 20) / 13;
    out = -1;
    in = -1;
    row = 0;
    while (row++ < rows) {
        for (col = 0; col < cols;) {
            gMessageWindows[slot].page[++out] = gMessageWindows[slot].text[++in];
            if (gMessageWindows[slot].page[out] & TEXT_CODE) {
                if (gMessageWindows[slot].page[out] == TEXT_NEWLINE || gMessageWindows[slot].page[out] == TEXT_END) {
                    break;
                }
                if (gMessageWindows[slot].page[out] == TEXT_PAGE && n != 0) {
                    break;
                }
            } else {
                col++;
                n++;
            }
        }
        if (gMessageWindows[slot].page[out] == TEXT_END) {
            break;
        }
        if (gMessageWindows[slot].page[out] == TEXT_PAGE) {
            msg->flags |= MESSAGE_PAGE_FULL;
            break;
        }
        if (gMessageWindows[slot].page[out] == TEXT_NEWLINE) {
            continue;
        }
        if (gMessageWindows[slot].page[out] != TEXT_NEWLINE) { /* always true here: the original tests it again */
            wrap = -1;
            j = in;
            while (gMessageWindows[slot].text[++j] >= TEXT_CODE) {
                if (gMessageWindows[slot].text[j] == TEXT_NEWLINE) {
                    for (k = j - in; k > 0; k--) {
                        gMessageWindows[slot].page[++out] = gMessageWindows[slot].text[++in];
                    }
                    gMessageWindows[slot].page[++out] = gMessageWindows[slot].text[++in];
                    wrap = 0;
                    break;
                }
            }
            if (wrap != 0) {
                gMessageWindows[slot].page[++out] = TEXT_NEWLINE;
            }
        }
    }
    if (gMessageWindows[slot].page[out] != TEXT_END && gMessageWindows[slot].page[out] != TEXT_PAGE) {
        msg->flags |= MESSAGE_PAGE_FULL;
        msg->page[out + 1] = TEXT_END;
        if (msg->heldChar != TEXT_END) {
            /* RULE-EXCEPTION R30: the page index is reused for the saved text position; a separate local takes
             * another register and moves the held character and the 0xFF store with it */
            out = msg->textPos;
            msg->text[out] = msg->heldChar;
            msg->textPos = in + 1;
            msg->heldChar = msg->text[in + 1];
            msg->text[in + 1] = TEXT_END;
        } else {
            msg->flags |= MESSAGE_LAST_PAGE;
            msg->flags &= ~MESSAGE_TEXT_LEFT;
            ResetStickHeld();
        }
    }
}

void DrawMoreTextQuill(s32 slot) {
    s32 x;
    s32 y;
    s32 frame;
    QuillOffsets lift;
    QuillOffsets width;
    QuillOffsets shift;

    lift = gQuillLift;
    width = gQuillWidth;
    shift = gQuillShift;
    gDPPipeSync(gDisplayListHead++);
    gDPSetEnvColor(gDisplayListHead++, 255, 255, 255, 255);
    gDPPipeSync(gDisplayListHead++);
    gDPSetTextureLUT(gDisplayListHead++, G_TT_RGBA16);
    gDPPipeSync(gDisplayListHead++);
    gDPLoadTLUT_pal256(gDisplayListHead++, gBoxPalette);
    gMessageWindows[slot].quillTimer++;
    frame = (gMessageWindows[slot].quillTimer >> 1) & 7;
    x = gMessageWindows[slot].xpos + gMessageWindows[slot].width - 11;
    y = gMessageWindows[slot].ypos + gMessageWindows[slot].height - 3;
    x = x - shift.v[frame];
    DrawBoxTexture(3, x, y, width.v[frame], 1);
    x = gMessageWindows[slot].xpos + gMessageWindows[slot].width - 12;
    y = gMessageWindows[slot].ypos + gMessageWindows[slot].height - 15;
    x = lift.v[frame] + x;
    y = y - lift.v[frame];
    DrawBoxTexture(2, x, y, 12, 12);
}

/* Measures a choice box from its lines, 13 pixels a line and 10 a character with a margin, and leaves the size in
 * gChoiceBoxSize, from which the opening window takes it. Bytes from TEXT_CODE up count as no character. */
void SetMessageWindowSize(s32 slot) {
    s32 longest;
    s32 i;
    s32 len;
    s32 j;
    s16 lines;

    longest = 0;
    lines = gMessageWindows[slot].lineCount;
    gChoiceBoxSize.height = lines * 13 + 12;
    for (i = 0; i < lines; i++) {
        j = 0;
        len = 0;
        while (gMessageWindows[slot].lines[i][j] != TEXT_END) {
            if (gMessageWindows[slot].lines[i][j] < TEXT_CODE) {
                len++;
            }
            j++;
        }
        if (longest < len) {
            longest = len;
        }
    }
    gChoiceBoxSize.width = longest * 10 + 0x18;
}
/* The slot of the window of this type (type >= 0), else of the window at this place; -1 if none. No code calls
 * it. */
s32 FindMessageWindow(s32 type, s32 place) {
    Message* win;
    s32 i;
    s32 ret = -1;

    if (type >= 0) {
        for (i = 0, win = gMessageWindows; i < 4; i++, win++) {
            if (type == win->type) {
                ret = i;
                break;
            }
        }
    } else {
        for (i = 0, win = gMessageWindows; i < 4; i++, win++) {
            if ((win->flags & MESSAGE_PLACE) == place) {
                ret = i;
                break;
            }
        }
    }
    return ret;
}
void DrawBoxTexture(s32 texture, s32 x, s32 y, s32 w, s32 h) {
    s32 i;
    BoxTextureImages images = gBoxTextureImages;
    BoxTextures textures = gBoxTextures;

    i = texture;
    gDPPipeSync(gDisplayListHead++);
    gDPLoadTextureTile(gDisplayListHead++, images.tex[i], G_IM_FMT_CI, G_IM_SIZ_8b, textures.e[i].width,
                       textures.e[i].height, 0, 0, textures.e[i].width - 1, textures.e[i].height - 1, 0,
                       textures.e[i].cms, textures.e[i].cmt, textures.e[i].masks, textures.e[i].maskt, G_TX_NOLOD, G_TX_NOLOD);
    gDPPipeSync(gDisplayListHead++);
    if (texture == 0) {
        gSPTextureRectangle(gDisplayListHead++, x << 2, y << 2, (x + w) << 2, (y + h) << 2, G_TX_RENDERTILE,
                            (x & 0xF) << 5, (y & 0xF) << 5, 1 << 10, 1 << 10);
    } else {
        gSPTextureRectangle(gDisplayListHead++, x << 2, y << 2, (x + w) << 2, (y + h) << 2, G_TX_RENDERTILE, 0, 0,
                            1 << 10, 1 << 10);
    }
    if (texture >= 3) { /* a clamp to the last of four textures; nothing reads i after it */
        i = 3;
    } else {
        i = texture;
    }
    gDPPipeSync(gDisplayListHead++);
}

void DrawMenuBox(s32 x, s32 y, s32 w, s32 h) {
    gDPPipeSync(gDisplayListHead++);
    gDPSetEnvColor(gDisplayListHead++, 255, 255, 255, 204);
    DrawBoxTexture(0, x, y, w, h);
    DrawBoxTexture(3, x + w, y + 2, 2, h);
    DrawBoxTexture(3, x + 2, y + h, w, 2);
    gDPPipeSync(gDisplayListHead++);
    gDPSetEnvColor(gDisplayListHead++, 255, 255, 255, 255);
    DrawBoxTexture(3, x, y, w, 1);
    DrawBoxTexture(3, x, y + h - 1, w, 1);
    DrawBoxTexture(3, x, y, 1, h);
    DrawBoxTexture(3, x + w - 1, y, 1, h);
}
void ResetStickHeld(void) {
    gStickHoldFrames = 0;
}
s32 IsStickHeld(void) {
    s32 held = 0;
    u32 dist;

    if (gControllerConnected != 0) {
        dist = gStickX * gStickX + gStickY * gStickY;
        if (dist > 60 * 60) {
            gStickHoldFrames++;
            if (gStickHoldFrames >= 5) {
                held = 1;
            }
        } else {
            gStickHoldFrames = 0;
        }
    }
    return held;
}
