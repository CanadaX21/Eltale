#ifndef INTERFACE_TITLE_TITLE_DATA_H
#define INTERFACE_TITLE_TITLE_DATA_H

/* The title's prompt texts (title_overlay, built from typed sources in assets/interface/title/:
 * title_texts.textrecords.inc.c and title_texts.strings.txt, the dialogue's encoding): TitleScreen_DrawMenu shows them in
 * menu states the game never enters (6 to 14). The unit opens with the cursor's 256-colour table's last 8
 * bytes, which nothing reads: IDO pads a unit's .data to a multiple of 16 bytes, and the texts' 0x1A8 bytes
 * alone would become 0x1B0. */

#include "common.h"
#include "raw_data.h"

extern RawByte gTitleCursorPaletteEnd[];   /* the cursor's table's last 8 bytes (unread) */
extern u8 gTitlePakFullText[];
extern u8 gTitlePakDamagedText[];
extern u8 gTitleNoPakText[];
extern u8 gTitleInsertPakText[];
extern u8 gTitlePakRepairText[];
extern u8 gTitleYesText[];
extern u8 gTitleNoText[];

#endif
