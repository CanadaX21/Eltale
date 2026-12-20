#ifndef CUTSCENES_ENDING_DATA_H
#define CUTSCENES_ENDING_DATA_H

/* The ending's data (event_blob_a: EndingLoop loads it to gEventBlob), built from typed sources:
 * assets/cutscenes/ending/ending.textrecords.inc.c, which tools/splat_ext/textrecords.py writes from the ROM at
 * extraction, and its texts, assets/cutscenes/ending/ending.strings.txt (the dialogue's encoding). Each scene
 * (gEndingScenes, cutscenes/ending_text.h) names its NPC records and its timed text records (TimedTextPage), each its
 * text and its speaker's name: on screen a record is one message window, its text shown a screenful at a time
 * (docs/PRESENTATION.md); a text may change length, and every pointer to one follows.
 * CopyEndingSpeakerName copies MESSAGE_TEXT_SIZE bytes from a page's text and SPEAKER_NAME_SIZE from its
 * name, whatever the string's length: it reads the bytes after a shorter string (the original's; in the
 * original no copy runs past the file's end), and tools/text_build.py stops on a longer one. */

#include "common.h"
#include "cutscenes/ending_text.h"
#include "actors/npc_data.h"
#include "interface/dialogue.h"

/* The texts and the speakers' names, in ROM order */
extern u8 gEndingScene0Page0Name[];   /* scene 0 on map 30, page 0, the speaker's name */
extern u8 gEndingScene0Page0Text[];   /* scene 0 on map 30, page 0, the text */
extern u8 gEndingScene0Page1Name[];   /* scene 0 on map 30, page 1, the speaker's name */
extern u8 gEndingScene0Page1Text[];   /* scene 0 on map 30, page 1, the text */
extern u8 gEndingScene0Page2Name[];   /* scene 0 on map 30, page 2, the speaker's name */
extern u8 gEndingScene0Page2Text[];   /* scene 0 on map 30, page 2, the text */
extern u8 gEndingScene0Page3Name[];   /* scene 0 on map 30, page 3, the speaker's name */
extern u8 gEndingScene0Page3Text[];   /* scene 0 on map 30, page 3, the text */
extern u8 gEndingScene1Page0Name[];   /* scene 1 on map 6, page 0, the speaker's name */
extern u8 gEndingScene1Page0Text[];   /* scene 1 on map 6, page 0, the text */
extern u8 gEndingScene1Page1Name[];   /* scene 1 on map 6, page 1, the speaker's name */
extern u8 gEndingScene1Page1Text[];   /* scene 1 on map 6, page 1, the text */
extern u8 gEndingScene1Page2Name[];   /* scene 1 on map 6, page 2, the speaker's name */
extern u8 gEndingScene1Page2Text[];   /* scene 1 on map 6, page 2, the text */
extern u8 gEndingScene1Page3Name[];   /* scene 1 on map 6, page 3, the speaker's name */
extern u8 gEndingScene1Page3Text[];   /* scene 1 on map 6, page 3, the text */
extern u8 gEndingScene1Page4Name[];   /* scene 1 on map 6, page 4, the speaker's name */
extern u8 gEndingScene1Page4Text[];   /* scene 1 on map 6, page 4, the text */
extern u8 gEndingScene2Page0Name[];   /* scene 2 on map 17, page 0, the speaker's name */
extern u8 gEndingScene2Page0Text[];   /* scene 2 on map 17, page 0, the text */
extern u8 gEndingScene3Page0Name[];   /* scene 3 on map 26, page 0, the speaker's name */
extern u8 gEndingScene3Page0Text[];   /* scene 3 on map 26, page 0, the text */
extern u8 gEndingScene4Page0Name[];   /* scene 4 on map 1, page 0, the speaker's name */
extern u8 gEndingScene4Page0Text[];   /* scene 4 on map 1, page 0, the text */
extern u8 gEndingScene4Page1Name[];   /* scene 4 on map 1, page 1, the speaker's name */
extern u8 gEndingScene4Page1Text[];   /* scene 4 on map 1, page 1, the text */
extern u8 gEndingScene4Page2Name[];   /* scene 4 on map 1, page 2, the speaker's name */
extern u8 gEndingScene4Page2Text[];   /* scene 4 on map 1, page 2, the text */
extern u8 gEndingScene4Page3Name[];   /* scene 4 on map 1, page 3, the speaker's name */
extern u8 gEndingScene4Page3Text[];   /* scene 4 on map 1, page 3, the text */
extern u8 gEndingScene5Page0Name[];   /* scene 5 on map 7, page 0, the speaker's name */
extern u8 gEndingScene5Page0Text[];   /* scene 5 on map 7, page 0, the text */
extern u8 gEndingScene6Page0Name[];   /* scene 6 on map 12, page 0, the speaker's name */
extern u8 gEndingScene6Page0Text[];   /* scene 6 on map 12, page 0, the text */
extern u8 gEndingScene6Page1Name[];   /* scene 6 on map 12, page 1, the speaker's name */
extern u8 gEndingScene6Page1Text[];   /* scene 6 on map 12, page 1, the text */
extern u8 gEndingScene6Page2Name[];   /* scene 6 on map 12, page 2, the speaker's name */
extern u8 gEndingScene6Page2Text[];   /* scene 6 on map 12, page 2, the text */
extern u8 gEndingScene6Page3Name[];   /* scene 6 on map 12, page 3, the speaker's name */
extern u8 gEndingScene6Page3Text[];   /* scene 6 on map 12, page 3, the text */
extern u8 gEndingScene6Page4Name[];   /* scene 6 on map 12, page 4, the speaker's name */
extern u8 gEndingScene6Page4Text[];   /* scene 6 on map 12, page 4, the text */

/* Each scene's NPC records (SpawnNPCs: each must name the scene's submap) */
extern NpcRecord gEndingScene0Npcs[];
extern NpcRecord gEndingScene1Npcs[];
extern NpcRecord gEndingScene2Npcs[];
extern NpcRecord gEndingScene3Npcs[];
extern NpcRecord gEndingScene4Npcs[];
extern NpcRecord gEndingScene5Npcs[];
extern NpcRecord gEndingScene6Npcs[];

/* Each scene's timed text pages */
extern TimedTextPage gEndingScene0Pages[];   /* scene 0's text records, each a message window opened in turn by StepEndingText */
extern TimedTextPage gEndingScene1Pages[];   /* scene 1's text records, each a message window opened in turn by StepEndingText */
extern TimedTextPage gEndingScene2Pages[];   /* scene 2's text records, each a message window opened in turn by StepEndingText */
extern TimedTextPage gEndingScene3Pages[];   /* scene 3's text records, each a message window opened in turn by StepEndingText */
extern TimedTextPage gEndingScene4Pages[];   /* scene 4's text records, each a message window opened in turn by StepEndingText */
extern TimedTextPage gEndingScene5Pages[];   /* scene 5's text records, each a message window opened in turn by StepEndingText */
extern TimedTextPage gEndingScene6Pages[];   /* scene 6's text records, each a message window opened in turn by StepEndingText */

#endif
