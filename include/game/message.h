#ifndef GAME_MESSAGE_H
#define GAME_MESSAGE_H

/* The functions of src/game/message.c, declared once for every file that calls them. */

#include "common.h"

void ResetMessageWindows(s32 unused);
void ResetMessageWindow(s32 slot, u8 keepPos);
s32 OpenMessageWindow(s32 type);
void DrawDialogueBox(void);
s32 AnimateMessageWindow(s32 slot);
void DrawMessageText(s32 slot);
void DrawMessageBox(s32 slot);
void PageMessage(s32 slot);
void DrawMoreTextQuill(s32 slot);
void SetMessageWindowSize(s32 slot);
s32 FindMessageWindow(s32 type, s32 place);
void DrawBoxTexture(s32 texture, s32 x, s32 y, s32 w, s32 h);
void DrawMenuBox(s32 x, s32 y, s32 w, s32 h);
void ResetStickHeld(void);
s32 IsStickHeld(void);

/* The state src/game/message.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s32 gMessageWindowsOpen;   /* windows opened */
extern s32 gMessageChoice;   /* the message's Yes / No: 0 = Yes (BrianState_TalkEnd) */
extern MessageLines gMessageLines;
extern Message gMessageWindows[4];   /* 4 message windows, 0x9FC each */
extern u8 gControllerConnected;   /* lets a held stick close a window (IsStickHeld); only ever set to 0 */
extern u16 gStickHoldFrames;   /* frames the stick has been held past radius 60 */

typedef struct {
    s16 x;
    s16 y;
    s16 width;
    s16 height;
} WindowPlacement;
typedef struct {
    u8 v[8];
} QuillOffsets;                     /* per animation frame (DrawMoreTextQuill) */
typedef struct {
    s32 width;
    s32 height;
    s32 cms;
    s32 cmt;
    s32 masks;
    s32 maskt;
} BoxTexture;                       /* one window texture (DrawBoxTexture) */
typedef struct {
    BoxTexture e[5];
} BoxTextures;                      /* D_800616E4, copied to the stack */
typedef struct {
    u8* tex[5];
} BoxTextureImages;                 /* D_800616D0, copied to the stack */
typedef struct {
    s8 slot[4];
} WindowOrder;                      /* the draw order: a window index per place, -1 = none (DrawDialogueBox) */

/* The data src/game/message.c defines (.data), in its storage order. */
extern s8 D_80061660[8];   /* the character delay for each speed code, by its low three bits */
extern WindowPlacement D_80061668[8];   /* window placement by type */
extern WindowPlacement gChoiceBoxSize;   /* the message window being sized */
extern s8 gMessageSpeed;   /* the message speed (the page shows 4 - it) */
extern WindowOrder D_800616B4;   /* all -1: DrawDialogueBox's starting draw order */
extern QuillOffsets gQuillLift;   /* the more-text quill's lift per frame */
extern QuillOffsets gQuillWidth;   /* its width per frame */
extern QuillOffsets gQuillShift;   /* its shift per frame */
extern BoxTextureImages D_800616D0;   /* the window frame's five images, copied to the stack */
extern BoxTextures D_800616E4;   /* their sizes and wrap modes, copied to the stack */

#endif
