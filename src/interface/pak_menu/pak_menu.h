#ifndef INTERFACE_PAK_MENU_PAK_MENU_H
#define INTERFACE_PAK_MENU_PAK_MENU_H

/* The boot-time Controller Pak manager (src/interface/pak_menu/pak_menu.c): the data of its overlay that the C uses. */

#include "common.h"
#include "interface/text.h"
#include "raw_data.h"

/* one sprite of a drawn list, 16 bytes: its place, its size in pixels, its image and palette (two pixels a byte) */
typedef struct {
    s16 x;
    s16 y;
    u8 w;
    u8 h;
    u8 pad[2];                                  /* 0 in every list; nothing reads it */
    u8* image;
    u16* palette;
} PakSprite;

/* The functions src/interface/pak_menu/pak_menu.c defines. */
void PakMenu_FormatNumber(u16 n, u8* digits);
void PakMenu_DrawGlyph(s32 glyph);
void PakMenu_SetTextPos(s16 x, s16 y);
void func_80100284_DA47F4(void);
void PakMenu_DrawGlyphs(u8* glyphs, u32 count);
void PakMenu_SetPalette(s32 palette);
void PakMenu_DrawImage(s16 x, s16 y, s16 w, s16 h, u8* image, u16* palette, u8 mode);
void PakMenu_DrawSprites(PakSprite* list, s32 count);
void PakMenu_SwapFrame(void);
void PakMenu_DrawNoteRow(s32 row);
void PakMenu_DrawFreePages(u16 pages);
void PakMenu_DrawHand(void);
void PakMenu_DrawDialog(u8* message);
void PakMenu_DrawScreen(void);
s32 ControllerPakMenu(OSMesgQueue* siQueue, OSMesgQueue* retraceQueue);        /* the boot-time Controller Pak manager, src/interface/pak_menu/: 0, 2 or 3, which mainproc does not read */
void PakMenu_DrawText(s32 x, s32 y, u8* str);

/* The module's data, pak_menu.c's .data in this order: assets/interface/pak_menu/pak_menu_data.textrecords.inc.c,
 * which ./configure writes from the ROM and pak_menu.c includes (eltail.jp.yaml: the records, the six texts in
 * pak_menu_data.strings.txt, the images and palettes as PNG-backed arrays beside it). PakMenu_DrawText's two
 * statics follow them. */
extern u16 gPakMenuHandPalette[];              /* the hand cursor's 16 colours */
extern u8 gPakMenuHandImage[];                 /* the hand cursor, 16 x 14 */
extern u16 gPakMenuBackgroundPalette[];        /* the background tile's 16 colours */
extern u8 gPakMenuBackgroundImage[];           /* the screen's woven background, a 32 x 32 tile the screen's sprites repeat; its bottom row drawn 4 rows high */
extern u8 gPakMenuBackgroundEndImage[];        /* the background's right column, a 32 x 32 tile drawn in its left 18 columns (the rest colour 0) */
extern u16 gPakMenuPanelPalette[];             /* the panel's 16 colours */
extern u8 gPakMenuPanelTopLeftImage[];         /* the panel's top left corner, 16 x 16 */
extern u8 gPakMenuPanelTopImage[];             /* the panel's top edge, 16 x 16 */
extern u8 gPakMenuPanelTopRightImage[];        /* the panel's top right corner, 16 x 16 */
extern u8 gPakMenuPanelLeftImage[];            /* the panel's left edge, 16 x 16; the rule's row draws its top 6 rows */
extern u8 gPakMenuPanelCentreImage[];          /* the panel's inside, 16 x 16; the rule's row draws its top 6 rows */
extern u8 gPakMenuPanelRightImage[];           /* the panel's right edge, 16 x 16; the rule's row draws its top 6 rows */
extern u8 gPakMenuPanelListLeftImage[];        /* the note list's band, its left edge, 16 x 16 */
extern u8 gPakMenuPanelListCentreImage[];      /* the note list's band, 16 x 16 */
extern u8 gPakMenuPanelListRightImage[];       /* the note list's band, its right edge, 16 x 16 */
extern u8 gPakMenuPanelBottomLeftImage[];      /* the panel's bottom left corner, 16 x 18 */
extern u8 gPakMenuPanelBottomImage[];          /* the panel's bottom edge, 16 x 18 */
extern u8 gPakMenuPanelBottomRightImage[];     /* the panel's bottom right corner, 16 x 18 */
extern u16 gPakMenuWindowPalette[];            /* the message window's 16 colours */
extern u8 gPakMenuWindowTopLeftImage[];        /* the message window's top left corner, 16 x 16 */
extern u8 gPakMenuWindowTopImage[];            /* the message window's top edge, 16 x 16 */
extern u8 gPakMenuWindowTopRightImage[];       /* the message window's top right corner, 16 x 16 */
extern u8 gPakMenuWindowLeftImage[];           /* the message window's left edge, 16 x 16 */
extern u8 gPakMenuWindowCentreImage[];         /* the message window's inside, 16 x 16 */
extern u8 gPakMenuWindowRightImage[];          /* the message window's right edge, 16 x 16 */
extern u8 gPakMenuWindowBottomLeftImage[];     /* the message window's bottom left corner, 16 x 16 */
extern u8 gPakMenuWindowBottomImage[];         /* the message window's bottom edge, 16 x 16 */
extern u8 gPakMenuWindowBottomRightImage[];    /* the message window's bottom right corner, 16 x 16 */
extern u16 gPakMenuArrowPalette[];             /* the scroll arrows' 16 colours */
extern u8 gPakMenuArrowUpImage[];              /* the scroll arrow up, 16 x 15; its record draws 16 x 22, taking the down arrow image's first 7 rows, its dot, below it */
extern u8 gPakMenuArrowDownImage[];            /* the scroll arrow down under its dot, 16 x 22 */
extern u16 gPakMenuTitlePalette[];             /* the title's 16 colours */
extern u8 gPakMenuTitleImage[];                /* the title, 160 x 14, the words Controller Pak menu */
extern u16 gPakMenuChooseNotePalette[];        /* the top row's left choice's 16 colours */
extern u8 gPakMenuChooseNoteImage[];           /* the top row's left choice, 64 x 12, the words choose a note */
extern u16 gPakMenuExitPalette[];              /* the top row's right choice's 16 colours */
extern u8 gPakMenuExitImage[];                 /* the top row's right choice, 32 x 12, the word exit */
extern u16 gPakMenuNumberPalette[];            /* the note list's number heading's 16 colours */
extern u8 gPakMenuNumberImage[];               /* the note list's number heading, 32 x 11, the letters NO. */
extern u16 gPakMenuNamePalette[];              /* the note list's name heading's 16 colours */
extern u8 gPakMenuNameImage[];                 /* the note list's name heading, 32 x 12, the word name */
extern u16 gPakMenuPagesPalette[];             /* the note list's pages heading's 16 colours */
extern u8 gPakMenuPagesImage[];                /* the note list's pages heading, 32 x 12, the word pages */
extern u16 gPakMenuFreePagesPalette[];         /* the free pages' label's 16 colours */
extern u8 gPakMenuFreePagesImage[];            /* the free pages' label, 80 x 12, the words remaining pages */
extern u16 gPakMenuCancelPalette[];            /* the bottom row's right choice's 16 colours */
extern u8 gPakMenuCancelImage[];               /* the bottom row's right choice, 64 x 12, the word cancel */
extern u16 gPakMenuDeletePalette[];            /* the bottom row's left choice's 16 colours */
extern u8 gPakMenuDeleteImage[];               /* the bottom row's left choice, 32 x 12, the word delete */
extern u16 gPakMenuRulePalette[];              /* the dashed rule's 16 colours */
extern u8 gPakMenuRuleImage[];                 /* the dashed rule, 112 x 2, drawn four times above and below the list */
extern PakSprite gPakMenuScreenSprites[];      /* the screen, 235 sprites, its background, panel, note list band, labels and rules */
extern PakSprite gPakMenuDialogWindow[];       /* a message window, 75 sprites in 15 x 5 tiles */
extern PakSprite gPakMenuDialogChoices[];      /* the row under the window, 22 sprites in two tile rows, where the dialogs show their two choices */
extern PakSprite gPakMenuArrowUp;              /* the scroll arrow up, drawn while the list is scrolled; it draws 16 x 22 from a 16 x 15 image, so its last 7 rows are the down arrow image's first 7, its dot */
extern PakSprite gPakMenuArrowDown;            /* the scroll arrow down, drawn while more notes follow */
extern u8 gPakMenuDeleteMessage[];             /* the delete confirmation, PAK_MENU_CONFIRM_DELETE */
extern u8 gPakMenuNoPakMessage[];              /* no pak, PAK_MENU_NO_PAK, after PFS_ERR_NOPACK or a pak pulled out of the first four screens */
extern u8 gPakMenuDeleteErrorMessage[];        /* the delete failed, PAK_MENU_DELETE_FAILED, after another osPfsDeleteFile error */
extern u8 gPakMenuDamagedMessage[];            /* the damaged pak and its repair, PAK_MENU_DAMAGED and PAK_MENU_REPAIRED */
extern u8 gPakMenuRepairDeclinedMessage[];     /* repair declined, PAK_MENU_REPAIR_DECLINED, the damaged-pak dialog's right choice */
extern u8 gPakMenuRepairFailedMessage[];       /* the repair failed, PAK_MENU_REPAIR_FAILED, after 181 tries of it or its check */
extern s32 gPakMenuFrameCount;                 /* frames shown, its low bit picks the buffer drawn next */
extern s32 gPakMenuFrameBuffers[2];            /* the two frame buffers, fixed RAM 0x80200000 and 0x80225800 */
extern FontMetrics gPakMenuFontMetrics[1];     /* PakMenu_DrawText's font metrics, one FontMetrics, cell 10 x 13, advance 10, line height 14, indexed by its font */
extern u16 gPakMenuTextPalette[];              /* the 8 colours PakMenu_DrawText draws the game's font with; a colour is drawn where its low bit is set */
extern u32 gPakMenuGlyphs[];                   /* the pak's character set, 136 glyphs of 8 x 12 eight to a row; its pixels 0 to 3, drawn in a palette of gPakMenuPalettes */
extern u16 gPakMenuPalettes[];                 /* the glyph palettes, seven of four colours, one a row; PakMenu_SetPalette picks one */
extern u16* gPakMenuPalette;                   /* the palette glyphs are drawn with, gPakMenuPalettes' second at first */

/* gPakMenuState. docs/SAVE.md has a table of what each screen does and where it leads */
#define PAK_MENU_SCAN             0    /* no screen: the pak's notes and free pages are read */
#define PAK_MENU_TOP_ROW          1    /* choose a note, or leave */
#define PAK_MENU_NOTES            2    /* the hand moves over the list */
#define PAK_MENU_CONFIRM_DELETE   3    /* delete this note? */
#define PAK_MENU_NOTE_CHOICES     4    /* the chosen note's row: delete, cancel */
#define PAK_MENU_DAMAGED          5    /* the pak is damaged: repair it? */
#define PAK_MENU_REPAIRED         6    /* the repair has run: the pak is opened again */
#define PAK_MENU_DELETE_FAILED    7
#define PAK_MENU_NO_PAK           8
#define PAK_MENU_REPAIR_DECLINED  9
#define PAK_MENU_REPAIR_FAILED    10

/* The menu's state, pak_menu.c's .bss (0x280 bytes at 0x80107080), in its storage order (docs/DECLARATIONS.md):
 * the module's loader neither copies nor clears it (docs/SAVE.md). */
extern OSPfsState gPakMenuNotes[];             /* the pak's 16 notes, as osPfsFileState reads them */
extern s32 gPakMenuLastGlyph;                  /* the highest glyph code PakMenu_DrawGlyph draws */
extern RawWord D_80107284_DAB7F4;              /* 4 bytes of the state nothing reads */
extern s32 gPakMenuNoteErrors[];               /* osPfsFileState's result for each note: 0 for a note in use */
extern s16 gPakMenuState;                      /* what the menu shows and waits for, PAK_MENU_ (below) */
extern s16 gPakMenuNoteRow;                    /* the note row the hand is on */
extern s16 gPakMenuDrawnRow;                   /* the note row the list was last drawn with */
extern u8 gPakMenuScrollAmt;                   /* the note list's scroll */
extern u8 gPakMenuDrawnScroll;                 /* the scroll it was last drawn with */
extern s16 gPakMenuHandX;                      /* the hand cursor's position */
extern s16 gPakMenuHandY;
extern s16 gPakMenuChoice;                     /* a two-way choice: 0 the left, 1 the right */
extern s32 gPakMenuFreePages;                  /* the pak's free bytes (osPfsFreeBlocks), then its free pages */
extern s32 gPakMenuFrameReady;                 /* a frame is drawn and waits for the swap */
extern s32 gPakMenuDrawBuffer;                 /* the frame being drawn: its byte address */
extern OSMesgQueue* gPakMenuSiQueue;           /* the SI message queue (ControllerPakMenu's first argument) */
extern OSMesgQueue* gPakMenuRetraceQueue;      /* the scheduler's retrace queue (its second) */
extern OSMesg gPakMenuRetraceMesg;             /* the last message from it */
extern s32 gPakMenuTextCursor;                 /* where the next glyph is drawn: a byte address in the frame */
extern s16 gPakMenuTextX;                      /* the text position */
extern s16 gPakMenuTextY;

#endif
