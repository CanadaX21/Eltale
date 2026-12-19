#ifndef INTERFACE_TEXT_H
#define INTERFACE_TEXT_H

/* Drawing text in the dialogue font. (docs/TEXT.md)
 * What src/interface/text.c gives the others, declared once for every file that uses it. */

#include "common.h"

/* A text's codes, as DrawString and the message windows read them (docs/TEXT.md; text/encoding.json, the tools'
 * definition). Bytes below TEXT_CODE are glyphs of the current row, 0x7F a space. A window's typing acts on
 * TEXT_PAGE, TEXT_CHOICE and TEXT_END only at the start of a step, after a glyph or after one of the three: any
 * other code carries its step on to the next glyph, typing what follows it without acting, and a page after the
 * first starts typing inside its carried codes, so nothing before its first glyph is acted on (DrawDialogueBox). */
#define TEXT_CODE     0x80  /* a byte from here up is a code, not a glyph */
#define TEXT_ROW      0x80  /* 0x80-0x9D: a row of the font sheet becomes the current row */
#define TEXT_PALETTE  0xA0  /* 0xA0-0xBF: a palette (gTextPalettes) */
#define TEXT_FONT     0xC0  /* 0xC0-0xCF: the font; 0xD0-0xDF the spacing */
#define TEXT_NEWLINE  0xE0  /* a new line (a window's row ends) */
#define TEXT_SPEED(n) (0xE0 + (n))   /* n 1-8: the typing delay becomes gTextSpeedFactors[n & 7] times gMessageSpeed */
#define TEXT_PAGE     0xF0  /* the end of a window's page, once a glyph is on it: it waits for A or Z */
#define TEXT_CHOICE   0xF2  /* a question: a choice box opens in front of the window with the lines gMessageLines
                               holds (the inns' Yes / No), and the window closes after the answer */
#define TEXT_MENU     0xFE  /* DrawString sets the menu's render state (gMenuRenderDL) */
#define TEXT_END      0xFF  /* the end of the text (also a window's empty buffers, and its held character: none) */

void string_copy(u8 *dst, u8 *src);
void loadTextTextureAndPal(void);
void DrawString(s32 x, s32 y, u8* str);

/* The state src/interface/text.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s32 gFont;   /* the current font */
extern s32 gFontSpacing;   /* extra spacing */

typedef struct {
    s32 width;                      /* a glyph's cell width (texels) */
    s32 height;
    s32 advance;                    /* pen advance after a glyph */
    s32 lineHeight;
} FontMetrics;                      /* gFontMetrics */

/* The data src/interface/text.c defines (.data), in its storage order. */
extern FontMetrics gFontMetrics[1];   /* the font's cell, advance and line height, indexed by gFont */
extern Gfx gMenuRenderDL[];   /* the render state for text and menu sprites */
extern s32 D_800617E8[8];   /* nothing references it */

/* Storage at an address that the linker gives, not a C file (undefined_syms.jp.txt, tools/memory_layout.tsv) */
extern FontStrip gFontSheet[];   /* the text font's glyph sheet (0x803245A0) */
extern u16 gTextPalettes[];   /* four palettes of 16 RGBA5551 colours */

#endif
