#ifndef _VARIABLES_H_
#define _VARIABLES_H_

#include "structs.h"

/* The variables the game's C uses whose storage no C unit defines yet: assembly, binary pieces of the main
   image, link names (undefined_syms.jp.txt) and fixed addresses, each under a heading for where it lives.
   A variable a C unit defines is declared in that unit's header instead (docs/DECLARATIONS.md). */

/* Segmented addresses: display lists, vertices and matrices the code names by their RSP segment (1 and 2),
 * not by a RAM address. The segments' contents are assembly or binary. */
extern Gfx D_1000010[];   /* segment 1: the frame's setup (BuildFrame) */
extern Gfx D_10000A0[];   /* Brian's render setup */
extern Gfx D_10000E8[];   /* segment 1: the map's render setup (DrawMapFrame) */
extern Vtx D_1000230[];   /* segment 1: the shadow quad */
extern Gfx D_1000270[];   /* segment 1: the shadows' render setup */
extern Gfx D_1000388[];   /* segment address 0x1000388 */
extern Mtx D_2000000[];   /* segment 2: this frame's matrices */
extern Mtx D_2000040;   /* segment 2: the HUD's orthographic projection */
extern Mtx D_2000080;   /* segment address 0x2000080 */
extern Light D_2008A40;   /* segment 2: FrameDynamic.lookat, its x and y halves */
extern Light D_2008A50;   /* segment address 0x2008A50 */

/* Fixed RAM addresses: buffers the game places by address (link names). */
extern u8 gOverlaySlot[];   /* the overlay slot (link name: title_overlay_VRAM): the title, intro and epilogue overlays and the NPC areas' held objects load there */
extern u8 D_80100000[];   /* 0x80100000 */
extern u8 D_8010FE00[];   /* 0x8010FE00 */
extern u8 gEventBlob[];   /* 0x801C0000 */
extern u8 D_801E0000[];   /* 0x801E0000 */
extern u8 gMonsterFileBuffer[];   /* the area's monster set (LoadMonsterSet) (Quest gMonsterFileBuffer) */
extern u8 gNpcFileBuffer[];   /* the NPC area's file (LoadNPCArea), right after the held objects: a set and an NPC area
                                 are never loaded together, and both start at 0x8020E6F0 in the original
                                 (tools/memory_layout.tsv) */
extern u8 gShannonActorData[];   /* Shannon's block (tools/memory_layout.tsv; 0x802A0000) */
extern void* gBossVAddr;   /* the boss buffer, after Shannon's block (tools/memory_layout.tsv; 0x802A7BC0 in the original) */
extern u16 gDepthBuffer[];   /* the depth buffer */
extern u64 gRspDramStack[];   /* the RSP's DRAM stack */
extern u64 gRspYieldBuffer[];   /* its yield buffer */
extern GfxFrame gFrames[2];   /* the two frames' graphics tasks */
extern u8 gGfxFifoBuffer[];   /* 0x8031C5A0 */
extern FontStrip gFontSheet[];   /* 0x803245A0 */
extern u16 gTextPalettes[];   /* four palettes of 16 RGBA5551 colours */
extern u8 gAudioHeapMemory[];   /* the audio heap's memory (0x68000 bytes) */
extern u16 gInventoryPalette[];   /* the item icons' two palettes, after the resident bank (tools/memory_layout.tsv; 0x803AC460 in the original) */
extern u16 gFramebuffer0[320 * 240];   /* framebuffer 0 */
extern u16 gFramebuffer1[320 * 240];   /* framebuffer 1 */

/* Main's RSP microcode, kept as its binary pieces. */
extern u64 gspF3DEXTextStart[];   /* the graphics microcode (its data says F3DEX 1.23): text at the address where the boot code ends */

/* The cutscene bank (resident from boot, 0x8039ADB0): images the C names, typed from PNG sources by the bank's
   config and linked by name in undefined_syms.jp.txt. */
extern u8 gNumberPalette[];   /* 0x8039ADB0 */
extern u8 gHudTexture[];   /* 0x8039AFB0 */
extern u16 gDigitSheet[];   /* the digit sheet: 128 x 10, RGBA16 */
extern u8 gInfoWindowPalette[];   /* 0x8039EC90 */
extern u8 gInfoWindowTexture[];   /* the info window, CI8 216 x 80 (gInfoWindowImage) */

/* Other link names: a segment's address under the name the code uses. */
extern u8 D_D37700[];   /* link name: dialogue_bank_ROM_START + (gDialogueSigns - dialogue_bank_VRAM): the signs' strings (LoadSignText) */
extern u8 gSegment1Gfx[];   /* link name: ALIGN (main_BSS_END, 0x10 */
extern u8 gEffectsBlock[];   /* link name: spell_bank_VRAM */
extern u16 gLavaPalette[];   /* a palette map 0x1D loads, rotated here */
extern u64 gspF3DEXDataStart[];   /* link name: main_VRAM + (main_tail_ROM_START - main_ROM_START)) + 0x910 */

/* Storage defined by assembly. */
extern f64 D_8006F570;   /* assembly: asm/data/70170.rodata.s */
extern f64 D_8006F578;   /* assembly: asm/data/70170.rodata.s */
extern f64 D_8006F580;   /* assembly: asm/data/70170.rodata.s */
extern f64 D_8006F588;   /* assembly: asm/data/70170.rodata.s */
extern f64 D_8006F590;   /* assembly: asm/data/70170.rodata.s */
extern f64 D_8006F598;   /* assembly: asm/data/70170.rodata.s */

#endif
