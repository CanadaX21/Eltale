#ifndef SYSTEM_DMA_H
#define SYSTEM_DMA_H

/* Reading the ROM into RAM (dma_write), and a number's digits for the menus and the HUD (count_digits).
 * (docs/NEW_FILES.md)
 * What src/system/dma.c gives the others, declared once for every file that uses it. */

#include "common.h"

void dma_write(u8* devAddr, void* vaddr, u32 nbytes);   /* DMA from ROM */
/* count_digits' flags, DrawNumber's too */
#define NUMBER_BLANKS  0x1  /* a blank for each leading zero */
#define NUMBER_5       0x2  /* five places */
#define NUMBER_2       0x4  /* two places; with neither, as many as the value has */
s32 count_digits(s32 value, u8 *str_ptr, u16 flags);

/* The state src/system/dma.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern OSIoMesg gDmaIoMesg;

#endif
