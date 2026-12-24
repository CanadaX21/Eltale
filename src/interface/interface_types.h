#ifndef INTERFACE_INTERFACE_TYPES_H
#define INTERFACE_INTERFACE_TYPES_H

/* The types of the items, the message windows and the HUD. (docs/INTERFACE.md) */

#include "game_types.h"

/* ==== Items (docs/INTERFACE.md) ==== */
typedef struct {
    u16 canBeUsed;      /* ITEM_USE_ and ITEM_NOT_BOSS (below the struct) */
    u16 type;           /* ITEM_TYPE_ */
    s16 itemArg1;
    s16 itemArg2;
    u16 unk8;           /* 0 in every item record; never read */
    u16 unkA;           /* the same */
} ItemData;

/* The inventory (gInventory, src/interface/hud_items.c): its slots, each an ITEM_ id or ITEM_NONE. The array has one byte more, which
 * stays ITEM_NONE: where a walk of the list ends. The save's copy has a length of its own (SaveData.inventory). */
#define INVENTORY_SIZE        150
/* A defeated monster's drop is refused (UpdateBrian) while Brian holds this many of the item, or this many items in all. */
#define DROP_SAME_ITEM_LIMIT  3
#define DROP_INVENTORY_LIMIT  141

/* ItemData.canBeUsed (items 20-24 also carry 4, which no code reads) */
#define ITEM_USE_FIELD   0x1
#define ITEM_USE_BATTLE  0x2
#define ITEM_NOT_BOSS    0x8   /* not in a boss battle (CheckIfSpellItemUsable) */
/* ItemData.type: the handlers gItemCheckHandlers and gItemUseHandlers */
#define ITEM_TYPE_NONE   0     /* NoEffectItem: never usable (the key items, 20-24, among them) */
#define ITEM_TYPE_HEAL   1     /* itemArg1 HP, itemArg2 MP */
#define ITEM_TYPE_WINGS  2     /* itemArg1 the destination (gWingData) */
#define ITEM_TYPE_SPELL  3     /* itemArg1 the spell, cast SPELLSLOT_SURE */
#define ITEM_TYPE_UNUSED_F 0xF /* no item record has it: RemoveKeyItem, which nothing calls, takes out the first
                                 item of this type whose itemArg1 is the id it is given */

typedef struct {
    u16 mapID;
    u16 submapID;
    f32 xpos;
    f32 zpos;
    f32 yrot;
} WingDest;                /* a Wings destination (gWingData[itemArg1], UseWings): the map, the submap and Brian's place */

typedef struct {
    s16 healLightModel;
    u16 healLightColour;
    u16 healLightFlags;
    char unk6[2];                  /* 0, as unk16; no code reads them. Alignment alone would leave these gaps */
    f32 healItemLightWidth;
    f32 healItemLightHeight;
    s16 wingLightModel;
    u16 wingLightColour;
    u16 wingLightFlags;
    char unk16[2];
    f32 wingLightWidth;
    f32 wingLightHeight;
} BaseItemLightRingData;           /* the item lights (UseHealingItem, UseWings): each an effect model
                                     (gItemEffectModels), the colour and the flags SpawnEffectObject takes, and
                                     its size */

/* ==== Messages and the HUD (docs/INTERFACE.md, docs/TEXT.md) ==== */
/* The bytes of text a message holds: Message.text and .page, and gTextBuffer (npc_enemy.c). StartNPCText reads this
   many from the dialogue bank, the ending and the boss scenes copy this many into gTextBuffer, and
   text/encoding.json's NPC part gives the same limit (tools/text_build.py stops the build if the two differ). */
#define MESSAGE_TEXT_SIZE 0x4B0
/* The bytes of a speaker's name: gSpeakerName (npc_enemy.c) and Message.name hold this many. StartNPCText,
   StartNPCTextFromRAM, LoadSignText, the boss scenes and the ending copy this many into gSpeakerName, and
   OpenMessageWindow this many out of it, whatever the name's length (the window draws a name to its 0xFF).
   text/encoding.json's NPC name pools and sign names give the same limit (tools/text_build.py stops the build if
   they differ). */
#define SPEAKER_NAME_SIZE 0x20
/* Message.flags: a message window's state. src/interface/message.c is its only reader and writer, and every step after the
   open runs in DrawDialogueBox, in the frame's drawing. A window opens (MESSAGE_OPENING, 10 drawn frames), is open
   (MESSAGE_OPEN) as the front window (MESSAGE_FRONT) with text left (MESSAGE_TEXT_LEFT), types, waits at each full
   page (MESSAGE_PAGE_FULL), reaches its last page (MESSAGE_LAST_PAGE) and closes (MESSAGE_CLOSING, 8 drawn
   frames); its word is then 0. A text that asks (TEXT_CHOICE) opens a choice box (MESSAGE_CHOICE) in front of
   its window. Four windows at most: an open with all four open still moves each back a place (none past 1), and
   opens none. */
#define MESSAGE_PLACE              0x00000007  /* the window's place in the drawing order (not on screen): 1 to 4,
                                                 4 the front (drawn last); 0 a free slot. An open puts the new
                                                 window at 4 and moves each open one back a place (none past 1;
                                                 one that moves loses MESSAGE_FRONT); a close moves every other
                                                 placed window forward one */
#define MESSAGE_PLACE_FRONT        4
#define MESSAGE_CLOSE_AFTER_CHOICE 0x00040000  /* its text asked (TEXT_CHOICE): it closes by itself once it is the
                                                 front again, on its last page */
#define MESSAGE_SAVE_MENU_CHOICE   0x00080000  /* the save menu's window: OpenMessageWindow(-2) a text window whose
                                                 question would open a -3, (-3) a choice box whose answer goes to
                                                 gSavePromptChoice; the open skips the name, text, lines, type,
                                                 position, size and typing delay (it still sets the place). No call
                                                 passes -2, and -3 is passed only for a window that has it already,
                                                 so nothing in the game sets it */
#define MESSAGE_SKIP               0x00100000  /* A or Z while typing (always at message speed 0): the rest of the
                                                 page shows at once */
#define MESSAGE_BEHIND             0x00400000  /* a newer window is in front: set at each open and at TEXT_CHOICE,
                                                 cleared back in front; nothing reads it */
#define MESSAGE_CLOSING            0x01000000  /* the closing animation */
#define MESSAGE_LAST_PAGE          0x02000000  /* the text has ended: A or Z closes the window */
#define MESSAGE_PAGE_FULL          0x04000000  /* a full page waits for A or Z (the quill moves): PageMessage sets it
                                                 when the page's rows fill or at TEXT_PAGE, the skip at a full page
                                                 or a TEXT_PAGE */
#define MESSAGE_TEXT_LEFT          0x08000000  /* text is left to show: typing, or a full page waiting */
#define MESSAGE_OPENING            0x10000000  /* the opening animation */
#define MESSAGE_OPEN               0x20000000  /* past the opening animation (until the word is cleared) */
#define MESSAGE_CHOICE             0x40000000  /* a choice box: one option per line, the quill on Message.choice */
#define MESSAGE_FRONT              0x80000000  /* the front window: it types and pages, and takes A, Z and the stick */
/* OpenMessageWindow's type (Message.type, TimedTextPage.window): the two places on the screen, or a choice box */
#define MESSAGE_WINDOW_LOWER        0
#define MESSAGE_WINDOW_UPPER        1
#define MESSAGE_WINDOW_CHOICE       (-1)  /* a choice box, sized by its lines */
#define MESSAGE_WINDOW_SAVE_TEXT    (-2)  /* the save menu's two (MESSAGE_SAVE_MENU_CHOICE), which nothing in the game opens */
#define MESSAGE_WINDOW_SAVE_CHOICE  (-3)
typedef struct Message
{
    s32 flags;                      /* 0x00: MESSAGE_ (above) */
    s16 xpos;
    s16 ypos;
    s16 width;
    s16 height;
    s16 quillTimer;
    u8 type;                        /* 0x0E: the window's type: OpenMessageWindow's 0 to 3 (its place on screen,
                                       gWindowPlacements) or 0x80 for a choice box; 0 once reset. FindMessageWindow,
                                       which nothing calls, finds a window by it */
    u8 charDelay;                   /* 0x0F: frames per character */
    s8 charTimer;                   /* 0x10: frames left until the next character */
    s8 unk11;
    u16 textPos;                    /* 0x12: how far the text is typed (index into text) */
    u8 heldChar;                    /* 0x14: the character at textPos, held back while text[textPos] is 0xFF */
    s8 choice;                      /* 0x15: the option the quill points at (choice boxes) */
    u8 stickHeld;                   /* 0x16: set while the stick stays pushed (one step per push) */
    u8 name[SPEAKER_NAME_SIZE];     /* 0x17: speaker name, 0xFF-terminated (0xFF first = no name tag) */
    char unk37;
    s16 lineCount;                      /* lines in use */
    s16 unk3A;                          /* 0x3A: MessageLines.unk4 (0), but 0 for the save menu's choice box; nothing reads it */
    u8 lines[4][0x18];              /* 0x3C: the window's lines, 0xFF-terminated */
    u8 text[MESSAGE_TEXT_SIZE];     /* 0x9C: the message text (Eltale's 0x4B0, Quest 0x400): slots are 0x9FC */
    u8 page[MESSAGE_TEXT_SIZE];     /* 0x54C: the page being shown (PageMessage fills it, DrawMessageText draws it) */
} Message;

typedef struct {
    s32 lineCount;          /* lines in use */
    s32 unk4;               /* never set, so 0; OpenMessageWindow copies it to Message.unk3A, which nothing reads */
    u8* lines[4];           /* the lines to copy into the window */
} MessageLines;             /* gMessageLines */

typedef struct FontStrip {
    char texels[0x7B8];         /* 304 x 13 texels, CI4 */
} FontStrip;                     /* one strip of the font sheet (gFontSheet[], DrawString) */

typedef struct {
    void* image;            /* 0x00: the CI texture (LoadHUDTexture) */
    u16 ci4;                /* 0x04: 0 = CI8, else CI4 (loaded as 8-bit at half width) */
    u16 unk6;
    u32 width;              /* 0x08: texels per row */
    s32 height;             /* 0x0C: the image's height in texels (45 the HUD font's, 80 the info window's); no code reads it */
} HudImage;

typedef struct {
    u16 displayTimer;
    s16 unk2;       /* no code reads or writes it; alignment alone would leave this gap */
    Vec3f* pos;
    f32 offsetX;
    f32 offsetY;
    f32 offsetZ;
    u16 texS;       /* where the icon is on the status symbols image */
    u16 texT;
    u16 width;
    u16 height;
} MissIcon;

#endif
