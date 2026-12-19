/* Reading the ROM into RAM (dma_write), and a number's digits for the menus and the HUD (count_digits).
 * (docs/NEW_FILES.md) */
#include "common.h"
#include "system/dma.h"
#include "system/main.h"

/* ---- dma.c's .bss (0x8008CEA0-0x8008CEC0): dma_write's request. ---- */
OSIoMesg gDmaIoMesg;
/* Copies from the ROM to RAM, in pieces of 0x4000 bytes, and returns when all of it is there. Every file of the game
 * comes in through it but the sounds and the songs. */
void dma_write(u8* devAddr, void* vaddr, u32 nbytes) {
    u32 chunk;

    osInvalICache(vaddr, (s32) nbytes);
    osInvalDCache(vaddr, (s32) nbytes);
    if (nbytes != 0) {
        do {
            if ((s32) nbytes >= 0x4001) {
                chunk = 0x4000;
            } else {
                chunk = nbytes;
            }
            osPiStartDma(&gDmaIoMesg, 0, 0, (u32) devAddr, vaddr, chunk, &gDmaQueue);
            osRecvMesg(&gDmaQueue, NULL, OS_MESG_BLOCK);
            nbytes -= chunk;
            devAddr = &devAddr[chunk];
            vaddr = (void*)((u8*)vaddr + chunk);
        } while (nbytes != 0);
    }
}
/* A number as its decimal digits, for the menus and the HUD: one digit a byte (0 to 9, not characters), the first one
 * first, then 0xFF. It returns how many there are. NUMBER_5 and NUMBER_2 fix their number, with zeros in front;
 * NUMBER_BLANKS makes those zeros blanks. (The match is from the Quest 64 decompilation, which credits it to "a
 * mysterious stranger".) */
s32 count_digits(s32 value, u8 *str_ptr, u16 flags)
{
    u32 char_count;
    s32 continue_loop;
    s32 power;
    u8 *i_ptr;
    u32 i;
    if (flags & NUMBER_5)
    {
        power = 10000;
        char_count = 4;
    }
    else
        if (flags & NUMBER_2)
    {
        power = 10;
        char_count = 1;
    }
    else
    {
        char_count = 0;
        for (power = 10; power <= value; power *= 10)
        {
            char_count++;
        }

        power /= 10;
    }
    i_ptr = str_ptr;
    for (i = char_count; i > 0; i--) { *i_ptr = value / power;
        value %= power;
        power /= 10;
        i_ptr++;
    }

    i_ptr[0] = (u8) value;
    i_ptr[1] = 0xFF;
    if (flags & NUMBER_BLANKS)   /* the zeros in front become blanks */
    {
        continue_loop = 1;
        i_ptr = str_ptr;
        for (i = char_count; (i != 0) && continue_loop; i--)
        {
            if (!(*i_ptr))
            {
                *i_ptr = ' ';
            }
            else
            {
                continue_loop = 0;
            }
            i_ptr++;
        }

    }
    return char_count + 1;   /* char_count counts all but the last */
}
