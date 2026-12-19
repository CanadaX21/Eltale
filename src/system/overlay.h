#ifndef SYSTEM_OVERLAY_H
#define SYSTEM_OVERLAY_H

/* Loading the programs that are in RAM only at times: the title, the splash and intro, the epilogue.
 * (docs/PRESENTATION.md, docs/MEMORY.md)
 * What src/system/overlay.c gives the others, declared once for every file that uses it. */

#include "common.h"

void LoadOvl_TitleScreen(void);
void LoadOvl_Splash_and_Intro(void);
void LoadOvl_Epilogue(void);   /* the epilogue overlay; its segment keeps the historical name credits_overlay */

/* The data src/system/overlay.c defines (.data). */
extern s8 D_8006CC80;   /* 1 when START ended the splash or the intro, else 0 (BuildFrame); the title screen clears it on its first frame; no code reads it */

/* Storage at an address that the linker gives, not a C file (undefined_syms.jp.txt, tools/memory_layout.tsv) */
extern u8 gOverlaySlot[];   /* the overlay slot (link name: title_overlay_VRAM): the title, intro and epilogue overlays and the NPC areas' held objects load there */

#endif
