#ifndef INTERFACE_SAVE_MENU_H
#define INTERFACE_SAVE_MENU_H

/* The save pages (load, save, delete), and what is written to and read from a save. (docs/INTERFACE.md, docs/SAVE.md)
 * What src/interface/save_menu.c gives the others, declared once for every file that uses it. */

#include "common.h"
#include "interface/save_format.h"

void EnterSaveMode(s32 saveMode);
void SaveMenu(void);
void DrawSaveMessage(void);
void OpenSaveMenu(void);
void SaveMenuPrompt(void);
void DrawSaveList(s32 arg0);
void SaveMenuWait(void);
void DeleteSaveSlot(void);
void LoadSaveSlot(void);
void SaveToPak(void);
void RepairSaveSlot(void);
void ScanSaveList(void);
void EndMenuDraw(void);
void DrawSaveListFrame(void);
void WriteSaveRecord(u32 slot);
void ReadSaveRecord(s32 slot);


/* gSaveMenuState: the save pages' state. src/interface/save_menu.c runs it; src/interface/start_menu.c clears it (InitStartMenu, CloseStartMenu)
 * and reads SAVE_MENU_LOADED when the Start menu closes. EnterSaveMode (the only setter of MENU_SAVE) starts it at
 * SAVE_MENU_PAK_INIT: SaveMenu draws the check message for a frame (SAVE_MENU_MESSAGE), then opens
 * (OpenSaveMenu: the pak initialised and scanned) and runs the step in the low bits each frame until
 * SAVE_MENU_CLOSE. A restart clears SAVE_MENU_OPEN and sets SAVE_MENU_PAK_INIT: the check runs again. */
#define SAVE_MENU_STEP        0x0007  /* the step SaveMenu runs (SAVE_STEP_, below) */
#define SAVE_MENU_STICK_HELD  0x0008  /* the stick is held: the Yes / No quill moves once per push */
#define SAVE_MENU_REPAIR_BOX  0x0010  /* the prompt's choice is Repair / Reconnect (box SAVE_LABEL_REPAIR, the
                                         labels' second and first, the quill's second pair of places), not Yes / No */
#define SAVE_MENU_LOWER_ROW   0x0020  /* the list's cursor is on its lower row (the upper shows the slot before);
                                         DrawSaveList clears it when the cursor is back on the first slot */
#define SAVE_MENU_LOADED      0x0080  /* a save was loaded: the Start menu's close enters play at it, not the title */
#define SAVE_MENU_CHOICE_SHOWN 0x0800 /* the prompt's choice box is shown and takes the stick, A and B: set once
                                         the prompt's delay has run out, A or B pressed or not; the answer clears it */
#define SAVE_MENU_PAK_INIT    0x1000  /* initialise the Controller Pak at the next open (osPfsInitPak; then the
                                         Rumble and Transfer Pak probes on a dead pak) */
#define SAVE_MENU_MESSAGE     0x2000  /* draw the progress message (gSaveMessage); before the open: the check
                                         message has been drawn, so the open runs this frame. The No to prompt 7
                                         after a declined repair (the one answer that finds SAVE_MENU_PAK_INIT set;
                                         the code tests it for 4 and 5 too) sets it, and a failed repair leaves
                                         it set, as they clear SAVE_MENU_OPEN: the box is drawn once more with
                                         gSaveMessage as it stands, and the menu reopens the next frame without
                                         the check message's frame */
#define SAVE_MENU_OPEN        0x4000  /* the pak is checked and the steps run */
#define SAVE_MENU_CLOSE       0x8000  /* close the save pages (SaveMenu clears MENU_OPEN) */
/* gSaveMenuState's step (SET_SAVE_STATE) */
#define SAVE_STEP_LIST    0   /* the save list (DrawSaveList) */
#define SAVE_STEP_REPAIR  1   /* RepairSaveSlot */
#define SAVE_STEP_LOAD    2   /* LoadSaveSlot */
#define SAVE_STEP_SAVE    3   /* SaveToPak */
#define SAVE_STEP_ERASE   4   /* DeleteSaveSlot */
#define SAVE_STEP_PROMPT  5   /* a prompt and its choice (SaveMenuPrompt) */
#define SAVE_STEP_PAUSE   6   /* the list's pause after it scrolls (SaveMenuWait) */
/* gSavePrompt: the prompt shown (gSavePromptBoxes; gSaveModePromptTexts in save mode, gTitleModePromptTexts in the
 * title's load and erase modes), named by its text. 0-3 are the choice labels, drawn in every mode. */
#define SAVE_LABEL_REPAIR                 0   /* also the Repair / Reconnect box's index */
#define SAVE_LABEL_RECONNECT              1
#define SAVE_LABEL_YES                    2   /* also the Yes / No box's index */
#define SAVE_LABEL_NO                     3
#define SAVE_PROMPT_OVERWRITE             4
#define SAVE_PROMPT_ERASE                 5
#define SAVE_PROMPT_REPAIR                6
#define SAVE_PROMPT_QUIT                  7
#define SAVE_PROMPT_CONNECT_PAK           8
#define SAVE_PROMPT_NO_ELTALE_DATA_LOAD   9   /* the load mode's; 9 and 10 share one text */
#define SAVE_PROMPT_NO_ELTALE_DATA_ERASE  10   /* the erase mode's */
#define SAVE_PROMPT_NO_GAME_DATA          11
#define SAVE_PROMPT_ERASE_NOT_FOUND       12
#define SAVE_PROMPT_NO_PAK                13
#define SAVE_PROMPT_NO_SAVE_DATA          14
#define SAVE_PROMPT_OTHER_PAK_TO_SAVE     15
#define SAVE_PROMPT_BLANK_16              16   /* its text holds only codes; set only by a repair that fails
                                                   with error 3, and never shown: the repair restarts the menu,
                                                   whose open sets its own prompt or shows the list (it
                                                   overwrites that branch's 8 and 17 too) */
#define SAVE_PROMPT_PAK_DAMAGED           17
#define SAVE_PROMPT_CONNECT_OTHER         18
#define SAVE_PROMPT_BLANK_19              19   /* its text holds only codes; no code shows it */
#define SAVE_PROMPT_NO_SPACE              20
#define SAVE_PROMPT_OVERWRITE_ONLY        21
#define SAVE_PROMPT_ERASE_OTHER           22
#define SAVE_PROMPT_CONTINUE              23
#define SAVE_PROMPT_NO_SPACE_HELP         24
/* gSaveMessage: the progress message (gSaveMessageTexts, gSaveMessageBoxes) */
#define SAVE_MESSAGE_CHECKING   0   /* checking the Controller Pak */
#define SAVE_MESSAGE_LOADING    1
#define SAVE_MESSAGE_SAVING     2
#define SAVE_MESSAGE_ERASING    3
#define SAVE_MESSAGE_REPAIRING  4

/* The state src/interface/save_menu.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern u16 gSaveMenuState;   /* SAVE_MENU_ (above) */
extern u8 gSavePrompt;   /* the save menu's message box (index into gSavePromptBoxes /
                                            gSaveModePromptTexts / gTitleModePromptTexts) */
extern u8 gSaveMessage;   /* the save menu's current message (index into gSaveMessageBoxes /
                                            gSaveMessageTexts) */
extern s32 gSavePakError;
extern u8 gSavePromptChoice;   /* the answer the quill stands on, 0 the first, 1 the second (0xFF as the save pages open) */
extern s8 gSaveInputDelay;
extern s8 gSaveSlotCursor;
extern u8 gSaveListRepeat;   /* the save list's stick repeat counter (DrawSaveList) */
extern u8 gPakRepairCount;
extern s8 gSaveSlots[2 * (SAVE_SLOTS + 1)];   /* per save slot: [0] pak file, [1] its letter; 17 pairs (ScanSaveList
                                            fills 17): the 17th, after gSaveList's 16, ends the list */
extern SaveSlot gSaveList[SAVE_SLOTS];   /* the save list: one record per pak save. A save's pak file holds the record
                                            at 0 (0x80 bytes) and the save data at 0x80 (0xE0 bytes), each written
                                            from a smaller variable (an entry here, 0x68; gSaveData, 0xC8), so each
                                            part also carries the 0x18 bytes of RAM after its variable: the next
                                            entry's start (after the 16th entry, gSaveData's), or after gSaveData,
                                            gSaveRecordBuffer's. The reads copy back only the first 0x68 and 0xC8 */
extern SaveData gSaveData;   /* the save data (WritePakNote writes 0xE0 bytes from it: its 0xC8 and
                                            the first 0x18 of gSaveRecordBuffer) */
extern SaveSlot gSaveRecordBuffer;   /* one save record read from the pak */
extern u8 gSaveRecordBufferTail[SAVE_RECORD_BYTES - sizeof(SaveSlot)];   /* the rest of the 0x80-byte pak record ReadPakNote reads into
                                            gSaveRecordBuffer (the code copies its first 0x68) */
extern u8 gPakReadBuffer[SAVE_DATA_BYTES];   /* the pak read buffer: a note's whole save data (LoadSaveSlot) */

/* The save / load menu: a unit of its own (Quest 64 splits its twin code at the same function, and this file's
   .rodata starts with its own string) */
typedef struct {
    u8 c[14];
} SaveListText;                     /* a short game-encoded text, 0xFF-terminated (DrawSaveList copies one to the stack) */
typedef struct {
    s16 x;
    s16 y;
    s16 w;
    s16 h;
} MenuBox;

/* The data src/interface/save_menu.c defines (.data). */
extern SaveListText gEmptySlotLabel;   /* the empty slot's label ("new data"), copied by DrawSaveList */

/* Storage the C does not define yet (assembly or binary), declared here for its type. */

#endif
