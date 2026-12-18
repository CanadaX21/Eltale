/* The Controller Pak manager, a program that runs at every power-on, before the game. It shows itself when Start is
 * held then, or when the pak is damaged: the list of the notes, deleting one, repairing the pak, and what went wrong.
 * (docs/SAVE.md) */
#include "common.h"
BSS_ORDER_PAD(0)
#include "game/pak_menu.h"
#ifdef NON_MATCHING
#include "game/controller.h"   /* gControllerChannel, for ControllerPakMenu's equivalent C */
#endif
/* the module's data, written from the ROM by ./configure (eltail.jp.yaml): this unit's .data, before its
   functions' statics, as the original's one unit (IDO starts and pads a unit on 16 bytes; docs/ASSETS.md) */
#include "assets/pak_menu_module/pak_menu_data.textrecords.inc.c"

/* the menu's state, this unit's .bss, in its storage order */
OSPfsState gPakMenuNotes[16];
s32 gPakMenuLastGlyph;
RawWord D_80107284_DAB7F4;
s32 gPakMenuNoteErrors[16];
s16 gPakMenuState;
s16 gPakMenuNoteRow;
s16 gPakMenuDrawnRow;
u8 gPakMenuScrollAmt;
u8 gPakMenuDrawnScroll;
s16 gPakMenuHandX;
s16 gPakMenuHandY;
s16 gPakMenuChoice;
s32 gPakMenuFreePages;
s32 gPakMenuFrameReady;
s32 gPakMenuDrawBuffer;
OSMesgQueue* gPakMenuSiQueue;
OSMesgQueue* gPakMenuRetraceQueue;
OSMesg gPakMenuRetraceMesg;
s32 gPakMenuTextCursor;
s16 gPakMenuTextX;
s16 gPakMenuTextY;
/* The boot-time Controller Pak manager (the Controller Pak menu): mainproc copies this module to 0x80100000 (the RAM
   gameplay_common takes later; the module's .bss is neither copied nor cleared) and calls ControllerPakMenu before the
   scheduler starts. With no controller it returns at once; otherwise it reads the pads itself, and returns when the
   game's controller (gControllerChannel) has no pak, holds a Rumble Pak or a Transfer Pak (told apart after
   osPfsInitPak's PFS_ERR_ID_FATAL), or gives another pak error. With Start held at power-on, or with a memory pak
   whose ID area is damaged, it runs its own menu (eleven states: docs/SAVE.md), drawn by the CPU into two
   framebuffers (0x80200000 and 0x80225800, cleared first; the scheduler is not running): the pak's notes of every
   game with their names, extensions and pages, the free pages, a note's deletion, and the repair of a damaged pak
   (osPfsRepairId); then it returns to mainproc, which does not read the result (0 at once or on a pak error, 2 a
   good pak without Start, 3 left by the player).
   Its twin in Quest 64 lives in Quest's main code (Mallos31/Quest, src/328F0.c): the number, glyph, string, image,
   sprite-list and note-row drawing and the frame swap match it function for function. Eltale's own: the reset check in
   PakMenu_SwapFrame and PakMenu_DrawText (the game's text codes, drawn by the CPU), which the dialogs use. C: every
   function but the entry, which stays the original assembly: in C (Acranon's eltale-decomp has it so) it gives the
   original's code only with an empty block before state 0's osPfsNumFiles call: without it the zero stored in the
   file count goes into the call's delay slot, where the original stores it before the call's arguments (a C label
   there keeps the store's place but costs the branch before it its delay slot: not the original's form). Its other
   constructs have ordinary forms (docs/SAVE.md). The module is built -O2 -g3: Quest's matched C for its twins
   matches only there. */

/* N as three glyphs of the pak's character set (999 at most): a leading zero is a blank (glyph 15), digits are 16-25 */
void PakMenu_FormatNumber(u16 n, u8* digits) {
    if (n >= 1000) {
        n = 999;
    }
    digits[0] = (n / 100) + (n >= 100) + 15;
    digits[1] = ((n % 100) / 10) + (n >= 10) + 15;
    digits[2] = (n % 10) + 16;
}

/* one glyph at the text cursor in the current palette; colour 0 is not drawn. Code 1 is a narrow space, 0xA a new line
   (13 pixels down); a code under 15 or above gPakMenuLastGlyph draws glyph 0x3B. The sheet keeps eight glyphs of 8 x 12
   pixels to a row. */
void PakMenu_DrawGlyph(s32 glyph) {
    u8 pixel;
    u16* dst;
    s32 i;
    s32 j;
    u32* src;

    if (glyph == 1) {
        gPakMenuTextCursor += 6;
        return;
    }
    if (glyph == 0xA) {
        gPakMenuTextY += 0xD;
        PakMenu_SetTextPos(gPakMenuTextX, gPakMenuTextY);
        return;
    }
    if (glyph < 0xF || gPakMenuLastGlyph < glyph) {
        glyph = 0x3B;
    }
    glyph -= 0xF;
    src = (u32*)((((glyph & 0xF8) * 0x60) / 2) + (((glyph & 7) * 8) / 2) + (s32)gPakMenuGlyphs);
    dst = (u16*)gPakMenuTextCursor;
    for (i = 0; i < 0xC; i++) {
        for (j = 28; j >= 0; j -= 4, dst++) {
            pixel = ((*src) >> j) % 0x10;
            if (pixel != 0) {
                *dst = gPakMenuPalette[pixel];
            }
        }
        dst += 0x138;
        src += 0x8;
    }
    gPakMenuTextCursor += 0x12;
}

/* the frame is 320 pixels wide, two bytes a pixel */
void PakMenu_SetTextPos(s16 x, s16 y) {
    gPakMenuTextX = x;
    gPakMenuTextY = y;
    gPakMenuTextCursor = (x + y * 0x140) * 2 + gPakMenuDrawBuffer;
}

/* empty, and nothing calls it; Quest 64's module has its string drawing here (func_80031F74) */
void func_80100284_DA47F4(void) {
}

void PakMenu_DrawGlyphs(u8* glyphs, u32 count) {
    while (count-- && *glyphs) {
        PakMenu_DrawGlyph(*glyphs++);
    }
}

/* 1 the list's colours, 3 the highlighted note row's */
void PakMenu_SetPalette(s32 palette) {
    gPakMenuPalette = &gPakMenuPalettes[palette * 4];
}

/* mode 5: one byte a pixel, every pixel drawn; mode 2: two pixels a byte (high nibble first), colour 0 not drawn */
void PakMenu_DrawImage(s16 x, s16 y, s16 w, s16 h, u8* image, u16* palette, u8 mode) {
    u16* dst;
    u8* src;
    s32 i;
    s32 j;
    u8 c;
    u16 hi;
    u16 lo;

    dst = (u16*)((x + y * 0x140) * 2 + gPakMenuDrawBuffer);
    src = image;
    if (mode == 5) {
        for (i = 0; i < h; i++) {
            for (j = 0; j < w; j++) {
                *dst++ = palette[*src++];
            }
            dst += 0x140 - w;
        }
    } else if (mode == 2) {
        for (i = 0; i < h; i++) {
            for (j = 0; j < w; j += 2) {
                c = *src++;
                hi = c >> 4;
                lo = c & 0xF;
                if (hi != 0) {
                    *dst++ = palette[hi];
                } else {
                    dst++;
                }
                if (lo != 0) {
                    *dst++ = palette[lo];
                } else {
                    dst++;
                }
            }
            dst += 0x140 - w;
        }
    }
}

void PakMenu_DrawSprites(PakSprite* list, s32 count) {
    s32 i;
    PakSprite* s;

    i = 0;
    if (count > 0) {
        s = list;
        do {
            PakMenu_DrawImage(s->x, s->y, s->w, s->h, s->image, s->palette, 2);
            i++;
            s++;
        } while (i != count);
    }
}

/* waits for the next retrace; the pre-NMI message (0x29D, the reset button) blanks the screen, else a drawn frame is
   shown and the other buffer becomes the one drawn */
void PakMenu_SwapFrame(void) {
    osWritebackDCacheAll();
    osRecvMesg(gPakMenuRetraceQueue, &gPakMenuRetraceMesg, OS_MESG_BLOCK);
    if ((s32)gPakMenuRetraceMesg == 0x29D) {
        osViBlack(TRUE);
    } else if (gPakMenuFrameReady != 0) {
        osViSwapBuffer((void*)gPakMenuFrameBuffers[gPakMenuFrameCount & 1]);
        gPakMenuDrawBuffer = gPakMenuFrameBuffers[++gPakMenuFrameCount & 1];
        gPakMenuFrameReady = 0;
    }
}

/* one row of the note list, 13 pixels apart from y 88: the row's number, and for a note in use its name, its extension
   after a dot and its pages; the row the hand is on is highlighted while a note is chosen */
void PakMenu_DrawNoteRow(s32 row) {
    u8 digits[3];
    s16 y;

    gPakMenuLastGlyph = 0x94;
    if (row == gPakMenuNoteRow && gPakMenuState >= PAK_MENU_NOTES && gPakMenuState < PAK_MENU_DAMAGED) {
        PakMenu_SetPalette(3);
    } else {
        PakMenu_SetPalette(1);
    }
    if (gPakMenuNoteErrors[row + gPakMenuScrollAmt] == 0) {
        y = row * 13 + 0x58;
        PakMenu_SetTextPos(0x52, y);
        PakMenu_DrawGlyphs((u8*)gPakMenuNotes[row + gPakMenuScrollAmt].game_name, 16);
        /* RULE-EXCEPTION R19: the SDK's ext_name is char; the pak's character codes are read unsigned */
        if ((u8)gPakMenuNotes[row + gPakMenuScrollAmt].ext_name[0] != 0) {
            PakMenu_DrawGlyph(0x3C);
            /* RULE-EXCEPTION R36: the cursor is loaded and stored back unchanged, as in Quest 64's func_8003232C (a
               shift of 0 in the original; the bytes need the load and the store) */
            gPakMenuTextCursor = gPakMenuTextCursor;
            PakMenu_DrawGlyph((u8)gPakMenuNotes[row + gPakMenuScrollAmt].ext_name[0]);
        }
        PakMenu_SetTextPos(0x100, y);
        PakMenu_FormatNumber((gPakMenuNotes[row + gPakMenuScrollAmt].file_size + 0xFF) >> 8, digits);
        PakMenu_DrawGlyphs(digits, 3);
    }
    y = row * 13 + 0x58;
    if (gPakMenuScrollAmt + row < 9) {
        PakMenu_SetTextPos(0x3C, y);
        PakMenu_DrawGlyph(gPakMenuScrollAmt + row + 0x11);
    } else {
        PakMenu_SetTextPos(0x37, y);
        PakMenu_DrawGlyph(0x11);
        PakMenu_SetTextPos(0x3D, y);
        PakMenu_DrawGlyph(gPakMenuScrollAmt + row + 7);
    }
    PakMenu_SetTextPos(0x43, y);
    PakMenu_DrawGlyph(0x3E);
    gPakMenuLastGlyph = 0x62;
}

void PakMenu_DrawFreePages(u16 pages) {
    u8 digits[3];

    PakMenu_SetPalette(1);
    PakMenu_FormatNumber(pages, digits);
    PakMenu_SetTextPos(0xC8, 0xAD);
    PakMenu_DrawGlyphs(digits, 3);
}

void PakMenu_DrawHand(void) {
    PakMenu_DrawImage(gPakMenuHandX, gPakMenuHandY, 0x10, 0xE, gPakMenuHandImage, gPakMenuHandPalette, 2);
}

/* the screen, then a message window over it with MESSAGE in the game's font */
void PakMenu_DrawDialog(u8* message) {
    PakMenu_DrawScreen();
    PakMenu_DrawSprites(gPakMenuDialogWindow, 0x4B);
    PakMenu_DrawSprites(gPakMenuDialogChoices, 0x16);
    PakMenu_DrawText(0x34, 0x4E, message);
}

/* one frame: the screen, the free pages, the scroll arrows the list needs (16 notes, six rows), the six note rows */
void PakMenu_DrawScreen(void) {
    s32 row;

    PakMenu_DrawSprites(gPakMenuScreenSprites, 0xEB);
    PakMenu_DrawFreePages(gPakMenuFreePages);
    if (gPakMenuScrollAmt != 0) {
        PakMenu_DrawSprites(&gPakMenuArrowUp, 1);
    }
    if (gPakMenuScrollAmt < 0xA) {
        PakMenu_DrawSprites(&gPakMenuArrowDown, 1);
    }
    row = 0;
    do {
        PakMenu_DrawNoteRow(row);
        row++;
    } while (row != 6);
    gPakMenuFrameReady = 1;
}

/* The boot-time Controller Pak manager, called by mainproc before the scheduler starts. It reads the pads itself and
 * draws by the CPU into two framebuffers of its own. It returns at once with no controller, no pak on the game's
 * controller, a Rumble or Transfer Pak, or another pak error; it shows its menu when Start is held at power-on, or on
 * its own when a pak's ID area is damaged, and runs its states (gPakMenuState) one pass of its loop a frame until the
 * player leaves. 0 (nothing to do, or a pak error), 2 (a good pak without Start) or 3 (left by the player), which
 * mainproc does not read. */
#ifdef NON_MATCHING
/* Equivalent C: the original build keeps the assembly. It compiles to the original's instructions but at one place:
 * the original stores `count = 0` before the arguments of the osPfsNumFiles call that follows it, a block boundary
 * between the two that no ordinary statement gives; here the store lands in the call's delay slot. Both run it before
 * the call. */
/* the stick as four direction bits, in the C buttons' places of a button word: right 1, left 2, down 4, up 8 */
#define PAD_STICK_BITS(pad) (((u16) ((pad).stick_y > 32) << 3) | ((u16) ((pad).stick_y < -32) << 2) | ((u16) ((pad).stick_x < -32) << 1) | (u16) ((pad).stick_x > 32))

s32 ControllerPakMenu(OSMesgQueue* siQueue, OSMesgQueue* retraceQueue) {
    OSContPad pads[4];
    u32* p;
    u16 btn;
    u16 dir;
    u16 dir2;
    u16 repeat;
    u16 blink;
    u32 timer;
    OSPfs pfs;
    OSPfs pfs2;
    s32 count;
    s32 maxFiles;
    s32 ret;
    s32 ret2;
    s32 ret3;
    s32 sub;
    s32 i;
    u16 held;
    u16 cur;
    OSPfsState* file;

    gPakMenuSiQueue = siQueue;
    gPakMenuRetraceQueue = retraceQueue;
    if (gControllerBits == 0) {
        return 0;
    }
    osContStartReadData(siQueue);
    osRecvMesg(siQueue, &gPakMenuRetraceMesg, 1);
    osContGetReadData(pads);
    if (!(gContStatus[gControllerChannel].status & CONT_CARD_ON)) {
        return 0;
    }
    ret = osPfsInitPak(siQueue, &pfs, gControllerChannel);
    if (ret == PFS_ERR_ID_FATAL) {
        ret2 = osMotorInit(siQueue, &pfs2, gControllerChannel);
    } else {
        ret2 = PFS_ERR_DEVICE;
    }
    if ((ret == PFS_ERR_ID_FATAL) && (ret2 == PFS_ERR_DEVICE)) {
        ret3 = osGbpakInit(siQueue, &pfs2, gControllerChannel);
    } else {
        ret3 = PFS_ERR_DEVICE;
    }
    if ((ret != 0) && (ret != PFS_ERR_ID_FATAL)) {
        return 0;
    }
    if (ret2 == 0) {
        return 0;
    }
    if (ret3 == 0) {
        return 0;
    }
    if (ret == 0) {
        gPakMenuState = PAK_MENU_SCAN;
    } else {
        gPakMenuState = PAK_MENU_DAMAGED;
    }
    if (!(pads[gControllerChannel].button & START_BUTTON) && (gPakMenuState != PAK_MENU_DAMAGED)) {
        return 2;
    }
    for (p = (u32*) 0x80200000; p != (u32*) 0x8024B000; p++) {
        *p = 0;
    }
    osViBlack(0);
    gPakMenuFrameReady = 1;
    PakMenu_SwapFrame();
    gPakMenuLastGlyph = 0x62;
    repeat = 0;
    held = 0;
    btn = 0x400;
    blink = 0;
    sub = 0;

    while (TRUE) {
        ret2 = gPakMenuNoteRow + gPakMenuScrollAmt;
        switch (gPakMenuState) {
            case PAK_MENU_SCAN:
                if (sub == 0) {
                    count = 0;
                    ret = osPfsNumFiles(&pfs, &maxFiles, &count);
                    if (ret == 0) {
                        for (i = 0; i < 16; i++) {
                            gPakMenuNoteErrors[i] = osPfsFileState(&pfs, i, (OSPfsState*)(gPakMenuNotes + i));
                        }
                        ret = osPfsFreeBlocks(&pfs, &gPakMenuFreePages);
                    }
                    switch (ret) {
                        case 0:
                            gPakMenuChoice = 1;
                            gPakMenuState = PAK_MENU_TOP_ROW;
                            gPakMenuFreePages >>= 8;
                            break;
                        case PFS_ERR_NOPACK:
                            gPakMenuState = PAK_MENU_NO_PAK;
                            break;
                        case PFS_ERR_NEW_PACK:
                            sub = 1;
                            break;
                        case PFS_ERR_ID_FATAL:
                            gPakMenuState = PAK_MENU_DAMAGED;
                            break;
                        default:
                            return 0;
                    }
                }
                if (sub != 0) {
                    ret = osPfsInitPak(siQueue, &pfs, gControllerChannel);
                    if (ret == 0) {
                        gPakMenuState = PAK_MENU_SCAN;
                    } else if (ret == PFS_ERR_NOPACK) {
                        gPakMenuState = PAK_MENU_NO_PAK;
                    } else if (ret == PFS_ERR_NEW_PACK) {
                        gPakMenuState = PAK_MENU_SCAN;
                    } else if (ret == PFS_ERR_ID_FATAL) {
                        gPakMenuState = PAK_MENU_DAMAGED;
                    } else {
                        return 0;
                    }
                }
                gPakMenuDrawnRow = gPakMenuNoteRow = gPakMenuDrawnScroll = gPakMenuScrollAmt = 0;
                sub = 0;
                break;
            case PAK_MENU_TOP_ROW:
                if (sub == 0) {
                    sub++;
                    gPakMenuHandY = 0x36;
                    if (count == 0) {
                        gPakMenuChoice = 1;
                    }
                    gPakMenuHandX = (gPakMenuChoice != 0) ? 0xBA : 0x4C;
                    PakMenu_DrawScreen();
                    PakMenu_DrawHand();
                } else if ((gPakMenuChoice == 0) && (btn & 0x8000)) {
                    gPakMenuState = PAK_MENU_NOTES;
                    sub = 0;
                } else if (btn & 0xC000) {
                    return 3;
                } else if ((count != 0) && (((btn & 2) && (gPakMenuChoice != 0)) || ((btn & 1) && (gPakMenuChoice == 0)))) {
                    if (btn & 2) {
                        gPakMenuChoice = 0;
                        gPakMenuHandX = 0x4C;
                    } else {
                        gPakMenuChoice = 1;
                        gPakMenuHandX = 0xBA;
                    }
                    PakMenu_DrawScreen();
                    PakMenu_DrawHand();
                }
                break;
            case PAK_MENU_NOTES:
                if (sub == 0) {
                    gPakMenuHandX = 0x26;
                    gPakMenuHandY = (gPakMenuNoteRow * 13) + 0x58;
                    PakMenu_DrawScreen();
                    PakMenu_DrawHand();
                    sub++;
                } else if (btn & 0x4000) {
                    gPakMenuState = PAK_MENU_TOP_ROW;
                    sub = 0;
                    gPakMenuChoice = 0;
                } else if (btn & 0x8000) {
                    if (gPakMenuNoteErrors[ret2] == 0) {
                        gPakMenuState = PAK_MENU_NOTE_CHOICES;
                        sub = 0;
                        gPakMenuChoice = 1;
                    }
                } else {
                    if (held & 4) {
                        if (gPakMenuNoteRow >= 5) {
                            if (gPakMenuScrollAmt < 10) {
                                gPakMenuScrollAmt++;
                            }
                            gPakMenuNoteRow = 5;
                        } else {
                            gPakMenuNoteRow++;
                        }
                    }
                    if (held & 8) {
                        if (gPakMenuNoteRow == 0) {
                            if (gPakMenuScrollAmt != 0) {
                                gPakMenuScrollAmt--;
                            }
                        } else {
                            gPakMenuNoteRow--;
                        }
                    }
                    if ((gPakMenuNoteRow != gPakMenuDrawnRow) || (gPakMenuScrollAmt != gPakMenuDrawnScroll)) {
                        gPakMenuDrawnRow = gPakMenuNoteRow;
                        gPakMenuDrawnScroll = gPakMenuScrollAmt;
                        PakMenu_DrawScreen();
                        gPakMenuHandX = 0x26;
                        gPakMenuHandY = (gPakMenuNoteRow * 13) + 0x58;
                        PakMenu_DrawHand();
                    }
                }
                break;
            case PAK_MENU_CONFIRM_DELETE:
                if (sub == 0) {
                    gPakMenuHandY = 0xA2;
                    sub++;
                    gPakMenuHandX = (gPakMenuChoice != 0) ? 0xA6 : 0x60;
                    PakMenu_DrawScreen();
                    PakMenu_DrawDialog(gPakMenuDeleteMessage);
                    PakMenu_DrawHand();
                }
                if ((gPakMenuChoice == 0) && (btn & 0x8000)) {
                    file = &gPakMenuNotes[ret2];
                    ret = osPfsDeleteFile(&pfs, file->company_code, file->game_code, file->game_name, file->ext_name);
                    sub = 0;
                    if (ret != 0) {
                        if (ret == PFS_ERR_NOPACK) {
                            gPakMenuState = PAK_MENU_NO_PAK;
                        } else {
                            gPakMenuState = PAK_MENU_DELETE_FAILED;
                        }
                    } else {
                        gPakMenuNoteErrors[ret2] = -1;
                        gPakMenuFreePages += (u8) ((gPakMenuNotes[ret2].file_size + 0xFF) >> 8);
                        count--;
                        if (count != 0) {
                            gPakMenuState = PAK_MENU_NOTES;
                        } else {
                            gPakMenuState = PAK_MENU_TOP_ROW;
                        }
                    }
                } else if (btn & 0xC000) {
                    gPakMenuState = PAK_MENU_NOTE_CHOICES;
                    sub = 0;
                    gPakMenuChoice = 0;
                } else if (((btn & 2) && (gPakMenuChoice != 0)) || ((btn & 1) && (gPakMenuChoice == 0))) {
                    if (btn & 2) {
                        gPakMenuChoice = 0;
                        gPakMenuHandX = 0x60;
                    } else {
                        gPakMenuChoice = 1;
                        gPakMenuHandX = 0xA6;
                    }
                    PakMenu_DrawScreen();
                    PakMenu_DrawDialog(gPakMenuDeleteMessage);
                    PakMenu_DrawHand();
                }
                break;
            case PAK_MENU_NOTE_CHOICES:
                if (sub == 0) {
                    gPakMenuHandY = 0xC0;
                    sub++;
                    gPakMenuHandX = (gPakMenuChoice != 0) ? 0x9C : 0x59;
                    PakMenu_DrawScreen();
                    PakMenu_DrawHand();
                } else if ((gPakMenuChoice == 0) && (btn & 0x8000)) {
                    gPakMenuState = PAK_MENU_CONFIRM_DELETE;
                    sub = 0;
                    gPakMenuChoice = 1;
                } else if (btn & 0xC000) {
                    gPakMenuState = PAK_MENU_NOTES;
                    sub = 0;
                } else if (((btn & 2) && (gPakMenuChoice != 0)) || ((btn & 1) && (gPakMenuChoice == 0))) {
                    if (btn & 2) {
                        gPakMenuChoice = 0;
                        gPakMenuHandX = 0x59;
                    } else {
                        gPakMenuChoice = 1;
                        gPakMenuHandX = 0x9C;
                    }
                    PakMenu_DrawScreen();
                    PakMenu_DrawHand();
                }
                break;
            case PAK_MENU_DAMAGED:
                if (sub == 0) {
                    count = gPakMenuFreePages = 0;
                    sub++;
                    for (i = 0; i < 16; i++) {
                        gPakMenuNoteErrors[i] = -1;
                    }
                    if (gPakMenuChoice != 0) {
                        gPakMenuHandX = 0xA6;
                    } else {
                        gPakMenuHandX = 0x60;
                    }
                    gPakMenuHandY = 0xA2;
                    PakMenu_DrawScreen();
                    PakMenu_DrawDialog(gPakMenuDamagedMessage);
                    PakMenu_DrawHand();
                } else if (sub == 1) {
                    if (btn & 0x8000) {
                        sub++;
                        if (gPakMenuChoice == 0) {
                            timer = 0;
                            blink = 0;
                        } else {
                            gPakMenuState = PAK_MENU_REPAIR_DECLINED;
                            sub = 0;
                            gPakMenuChoice = 0;
                        }
                    } else if (((btn & 2) && (gPakMenuChoice != 0)) || ((btn & 1) && (gPakMenuChoice == 0))) {
                        if (btn & 2) {
                            gPakMenuChoice = 0;
                            gPakMenuHandX = 0x60;
                        } else {
                            gPakMenuChoice = 1;
                            gPakMenuHandX = 0xA6;
                        }
                        PakMenu_DrawScreen();
                        PakMenu_DrawDialog(gPakMenuDamagedMessage);
                        PakMenu_DrawHand();
                    }
                    break;
                } else {
                    timer++;
                    if (blink == 0) {
                        gPakMenuHandX = (gPakMenuChoice != 0) ? 0xA6 : 0x60;
                        gPakMenuHandY = 0xA2;
                        PakMenu_DrawScreen();
                        PakMenu_DrawDialog(gPakMenuDamagedMessage);
                        if (gPakMenuFrameCount & 1) {
                            PakMenu_DrawHand();
                        }
                    }
                    ret = osPfsRepairId(&pfs);
                    if (ret == 0) {
                        gPakMenuState = PAK_MENU_REPAIRED;
                        sub = 0;
                    } else if (ret == PFS_ERR_NOPACK) {
                        gPakMenuState = PAK_MENU_NO_PAK;
                        sub = 0;
                    } else if (timer >= 181) {
                        gPakMenuState = PAK_MENU_REPAIR_FAILED;
                        sub = 0;
                    }
                }
                break;
            case PAK_MENU_REPAIRED:
                if (sub == 0) {
                    sub++;
                    timer = 0;
                    blink = 0;
                } else {
                    timer++;
                    if (blink == 0) {
                        gPakMenuHandX = (gPakMenuChoice != 0) ? 0xA6 : 0x60;
                        gPakMenuHandY = 0xA2;
                        PakMenu_DrawScreen();
                        PakMenu_DrawDialog(gPakMenuDamagedMessage);
                        if (gPakMenuFrameCount & 1) {
                            PakMenu_DrawHand();
                        }
                    }
                    ret = osPfsInitPak(siQueue, &pfs, gControllerChannel);
                    if (ret == 0) {
                        gPakMenuState = PAK_MENU_SCAN;
                        sub = 0;
                    } else if (ret == PFS_ERR_NOPACK) {
                        gPakMenuState = PAK_MENU_NO_PAK;
                        sub = 0;
                    } else if (timer >= 181) {
                        gPakMenuState = PAK_MENU_REPAIR_FAILED;
                        sub = 0;
                    }
                }
                break;
            case PAK_MENU_DELETE_FAILED:
                if (sub == 0) {
                    gPakMenuHandX = 0x88;
                    sub++;
                    gPakMenuHandY = 0xA2;
                    PakMenu_DrawScreen();
                    PakMenu_DrawDialog(gPakMenuDeleteErrorMessage);
                    PakMenu_DrawHand();
                } else if (sub == 1) {
                    if (btn & 0x8000) {
                        sub++;
                    }
                } else {
                    ret = osPfsInitPak(siQueue, &pfs, gControllerChannel);
                    if (ret == 0) {
                        gPakMenuState = PAK_MENU_SCAN;
                        sub = 0;
                    } else if (ret == PFS_ERR_ID_FATAL) {
                        gPakMenuState = PAK_MENU_DAMAGED;
                        sub = 0;
                    } else if (ret == PFS_ERR_NOPACK) {
                        gPakMenuState = PAK_MENU_NO_PAK;
                        sub = 0;
                    }
                }
                break;
            case PAK_MENU_NO_PAK:
                if (sub == 0) {
                    count = gPakMenuFreePages = 0;
                    sub++;
                    for (i = 0; i < 16; i++) {
                        gPakMenuNoteErrors[i] = -1;
                    }
                    if (gPakMenuChoice != 0) {
                        gPakMenuHandX = 0xA6;
                    } else {
                        gPakMenuHandX = 0x60;
                    }
                    gPakMenuHandY = 0xA2;
                    PakMenu_DrawScreen();
                    PakMenu_DrawDialog(gPakMenuNoPakMessage);
                    PakMenu_DrawHand();
                } else if (sub == 1) {
                    if (btn & 0x8000) {
                        sub++;
                        timer = 0;
                    } else if (((btn & 2) && (gPakMenuChoice != 0)) || ((btn & 1) && (gPakMenuChoice == 0))) {
                        if (btn & 2) {
                            gPakMenuChoice = 0;
                            gPakMenuHandX = 0x60;
                        } else {
                            gPakMenuChoice = 1;
                            gPakMenuHandX = 0xA6;
                        }
                        PakMenu_DrawScreen();
                        PakMenu_DrawDialog(gPakMenuNoPakMessage);
                        PakMenu_DrawHand();
                    }
                } else if (sub == 2) {
                    if (gPakMenuChoice == 0) {
                        if (blink == 0) {
                            PakMenu_DrawScreen();
                            PakMenu_DrawDialog(gPakMenuNoPakMessage);
                            if (gPakMenuFrameCount & 1) {
                                PakMenu_DrawHand();
                            }
                        }
                        ret = osPfsInitPak(siQueue, &pfs, gControllerChannel);
                        if (ret == 0) {
                            gPakMenuState = PAK_MENU_SCAN;
                            sub = 0;
                        } else if (ret == PFS_ERR_ID_FATAL) {
                            gPakMenuState = PAK_MENU_DAMAGED;
                            sub = 0;
                        }
                        if (++timer >= 181) {
                            sub = 0;
                        }
                    } else {
                        return 3;
                    }
                }
                break;
            case PAK_MENU_REPAIR_DECLINED:
                if (sub == 0) {
                    sub++;
                    if (gPakMenuChoice != 0) {
                        gPakMenuHandX = 0xA6;
                    } else {
                        gPakMenuHandX = 0x60;
                    }
                    gPakMenuHandY = 0xA2;
                    PakMenu_DrawScreen();
                    PakMenu_DrawDialog(gPakMenuRepairDeclinedMessage);
                    PakMenu_DrawHand();
                } else if (sub == 1) {
                    if (btn & 0x8000) {
                        sub++;
                    } else if (((btn & 2) && (gPakMenuChoice != 0)) || ((btn & 1) && (gPakMenuChoice == 0))) {
                        if (btn & 2) {
                            gPakMenuChoice = 0;
                            gPakMenuHandX = 0x60;
                        } else {
                            gPakMenuChoice = 1;
                            gPakMenuHandX = 0xA6;
                        }
                        PakMenu_DrawScreen();
                        PakMenu_DrawDialog(gPakMenuRepairDeclinedMessage);
                        PakMenu_DrawHand();
                    }
                } else if (gPakMenuChoice == 0) {
                    ret = osPfsInitPak(siQueue, &pfs, gControllerChannel);
                    if (ret == 0) {
                        gPakMenuState = PAK_MENU_SCAN;
                        sub = 0;
                    } else if (ret == PFS_ERR_ID_FATAL) {
                        gPakMenuState = PAK_MENU_DAMAGED;
                        sub = 0;
                    } else if (ret == PFS_ERR_NOPACK) {
                        gPakMenuState = PAK_MENU_NO_PAK;
                        sub = 0;
                    }
                } else {
                    return 3;
                }
                break;
            case PAK_MENU_REPAIR_FAILED:
                if (sub == 0) {
                    sub++;
                    if (gPakMenuChoice != 0) {
                        gPakMenuHandX = 0xA6;
                    } else {
                        gPakMenuHandX = 0x60;
                    }
                    gPakMenuHandY = 0xA2;
                    PakMenu_DrawScreen();
                    PakMenu_DrawDialog(gPakMenuRepairFailedMessage);
                    PakMenu_DrawHand();
                } else if (sub == 1) {
                    if (btn & 0x8000) {
                        sub++;
                    } else if (((btn & 2) && (gPakMenuChoice != 0)) || ((btn & 1) && (gPakMenuChoice == 0))) {
                        if (btn & 2) {
                            gPakMenuChoice = 0;
                            gPakMenuHandX = 0x60;
                        } else {
                            gPakMenuChoice = 1;
                            gPakMenuHandX = 0xA6;
                        }
                        PakMenu_DrawScreen();
                        PakMenu_DrawDialog(gPakMenuRepairFailedMessage);
                        PakMenu_DrawHand();
                    }
                } else if (gPakMenuChoice == 0) {
                    ret = osPfsInitPak(siQueue, &pfs, gControllerChannel);
                    if (ret == 0) {
                        gPakMenuState = PAK_MENU_SCAN;
                        sub = 0;
                    } else if (ret == PFS_ERR_ID_FATAL) {
                        gPakMenuState = PAK_MENU_DAMAGED;
                        sub = 0;
                    } else if (ret == PFS_ERR_NOPACK) {
                        gPakMenuState = PAK_MENU_NO_PAK;
                        sub = 0;
                    }
                } else {
                    return 3;
                }
                break;
        }
        if ((gPakMenuState != PAK_MENU_SCAN) && (gPakMenuState < PAK_MENU_DAMAGED)) {
            osContStartQuery(siQueue);
            osRecvMesg(siQueue, &gPakMenuRetraceMesg, 1);
            osContGetQuery(gContStatus);
            if (gContStatus[gControllerChannel].status & 2) {
                gPakMenuState = PAK_MENU_NO_PAK;
                sub = 0;
            }
        }
        blink++;
        if (blink >= 20) {
            blink = 0;
        }
        osContStartReadData(siQueue);
        PakMenu_SwapFrame();
        osRecvMesg(siQueue, &gPakMenuRetraceMesg, 1);
        dir = PAD_STICK_BITS(pads[gControllerChannel]);
        btn = pads[gControllerChannel].button | dir;
        osContGetReadData(pads);
        dir2 = PAD_STICK_BITS(pads[gControllerChannel]);
        cur = pads[gControllerChannel].button | dir2;
        held = cur & btn;
        if (held) {
            repeat++;
            if (((repeat >> 5) == 0) || (repeat & 7)) {
                held = 0;
            }
        } else {
            repeat = 0;
        }
        btn = cur & (cur ^ btn);
        if (btn) {
            held = btn;
            repeat = 0;
        }
    }
}
#else
#pragma GLOBAL_ASM("asm/nonmatchings/overlays/pak_menu/pak_menu/ControllerPakMenu.s")
#endif

/* a string in the game's text codes, drawn by the CPU into the frame being drawn: a row select picks one strip
   of the font sheet (a FontStrip, 304 x 13 CI4), a glyph is drawn from it in gPakMenuTextPalette where a colour's
   low bit is set, 0x7F is a space, 0xE0 a new line; {font N} and {spacing N} stay in force across calls (its two
   statics, never reset; the unit's last data); a palette code does nothing here */
void PakMenu_DrawText(s32 x, s32 y, u8* str) {
    s32 rowOff = 0;
    s32 curX = x;
    s32 curY = y;
    FontMetrics* f;
    u16* dst;
    u8* src;
    s32 rows;
    s32 n;
    u16 px;
    s32 arg;
    static s32 font = 0;
    static s32 spacing = 0;

    for (; *str != 0xFF; str++) {
        if (*str & 0x80) {
            arg = *str & 0x1F;
            switch (*str & 0x60) {
                case 0x00:
                    rowOff = (arg * 0x130) / 2 * 13;
                    break;
                case 0x20:
                    break;
                case 0x40:
                    if (arg < 0x10) {
                        font = arg;
                    } else {
                        spacing = arg;
                    }
                    break;
                case 0x60:
                    switch (arg) {
                        case 0:
                            curX = x;
                            curY += gPakMenuFontMetrics[font].lineHeight;
                            break;
                        case 30:
                            break;
                    }
                    break;
            }
        } else {
            f = &gPakMenuFontMetrics[font];
            if (*str == 0x7F) {
                curX += f->advance + spacing;
            } else {
                dst = (u16*)((curY * 320 + curX) * 2 + gPakMenuDrawBuffer);
                arg = *str & 0x7F;
                src = (u8*)gFontSheet + (f->width >> 1) * arg + rowOff;
                for (rows = f->height; rows != 0;) {
                    for (n = f->width >> 1; n != 0; n--) {
                        if ((px = gPakMenuTextPalette[(*src & 0xF0) >> 4]) & 1) {
                            *dst = px;
                        }
                        dst++;
                        if ((px = gPakMenuTextPalette[*src++ & 0xF]) & 1) {
                            *dst = px;
                        }
                        dst++;
                    }
                    dst += 320 - f->width;
                    src += 0x98 - (f->width >> 1);
                    rows--;
                }
                curX += f->advance + spacing;
            }
        }
    }
}
