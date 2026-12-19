#ifndef _VARIABLES_H_
#define _VARIABLES_H_

#include "structs.h"

/* The variables the game's C uses whose storage no C unit defines: assembly, binary pieces of the main
   image, link names (undefined_syms.jp.txt) and fixed addresses, each under a heading for where it lives.
   A variable a C unit defines is declared in that unit's header instead (docs/DECLARATIONS.md). */

/* Segmented addresses: display lists, vertices and matrices the code names by their RSP segment (1 and 2),
 * not by a RAM address: the RSP adds the base BuildFrame gives each segment. Segment 1 is extracted
 * (assets/segment1_gfx/). Segment 2 is the frame's own FrameDynamic (include/game_types.h), so its five names
 * here are only places in that structure. */
extern Gfx gFrameSetupDL[];   /* segment 1: the frame's setup, the first list of every frame (BuildFrame) */
extern Gfx gBrianSetupDL[];   /* segment 1: Brian's render setup (DrawBrian) */
extern Gfx gMapSetupDL[];   /* segment 1: the map's render setup (DrawMapFrame) */
extern Vtx gShadowQuadVtx[];   /* segment 1: the quad every shadow is drawn with (src/graphics/shadow.c) */
extern Gfx gShadowSetupDL[];   /* segment 1: the shadows' render setup, which loads their texture */
extern Gfx gItemTextSetupDL[];   /* segment 1: the setup before an item's name and description (ItemMenu) */
extern Mtx gSegment2Matrices[];   /* segment 2: FrameDynamic.mtx, the frame's matrices: [0] the projection, [3 + n] drawMtx[n] */
extern Mtx gSegment2OrthoMtx;   /* segment 2: its matrix 1, the HUD's orthographic projection */
extern Mtx gSegment2ViewMtx;   /* segment 2: its matrix 2, the view (UpdateCamera) */
extern Light gSegment2LookAtX;   /* segment 2: FrameDynamic.lookat, its x half */
extern Light gSegment2LookAtY;   /* segment 2: FrameDynamic.lookat, its y half */

/* Fixed RAM addresses: buffers the game places by address (link names). */
extern u8 gOverlaySlot[];   /* the overlay slot (link name: title_overlay_VRAM): the title, intro and epilogue overlays and the NPC areas' held objects load there */
extern u8 gPakManagerBuffer[];   /* where mainproc loads the Controller Pak manager at boot, before any map (0x80100000) */
extern u8 gGameplayCommonBuffer[];   /* where LoadMap loads gameplay_common, the block every map uses: the same address */
extern u8 gInteriorsCommonBuffer[];   /* where LoadMap loads interiors_common, right after it (0x8010FE00 in the original) */
extern u8 gEventBlob[];   /* the ending's data, the staff credits' data, or the file of the Map page on show (0x801C0000) */
extern u8 gFieldSharedBuffer[];   /* where LoadMap loads field_shared, the block maps 3, 5, 7 and 12 use (0x801E0000) */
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
extern u8 gGfxFifoBuffer[];   /* the graphics microcode's output buffer, 0x8000 bytes (0x8031C5A0) */
extern FontStrip gFontSheet[];   /* the text font's glyph sheet (0x803245A0) */
extern u16 gTextPalettes[];   /* four palettes of 16 RGBA5551 colours */
extern u8 gAudioHeapMemory[];   /* the audio heap's memory (0x68000 bytes) */
extern u16 gInventoryPalette[];   /* the item icons' two palettes, after the resident bank (tools/memory_layout.tsv; 0x803AC460 in the original) */
extern u16 gFramebuffer0[320 * 240];   /* framebuffer 0 */
extern u16 gFramebuffer1[320 * 240];   /* framebuffer 1 */

/* Main's RSP microcode, kept as its binary pieces. */
extern u64 gspF3DEXTextStart[];   /* the graphics microcode (its data says F3DEX 1.23): text at the address where the boot code ends */

/* The resident bank (0x8039ADB0): images the C names, typed from PNG sources by the bank's
   config and linked by name in undefined_syms.jp.txt. */
extern u8 gNumberPalette[];   /* the HUD sheet's palette, 256 RGBA16 (0x8039ADB0) */
extern u8 gHudTexture[];   /* the HUD sheet, CI8 176 x 74 (0x8039AFB0) */
extern u16 gDigitSheet[];   /* the digit sheet: 128 x 10, RGBA16 */
extern u8 gInfoWindowPalette[];   /* the info window's palette (0x8039EC90) */
extern u8 gInfoWindowTexture[];   /* the info window, CI8 216 x 80 (gInfoWindowImage) */

/* Other link names: a segment's address under the name the code uses. */
extern u8 gDialogueSignsRom[];   /* the signs' strings in the ROM, which LoadSignText reads from: dialogue_bank_ROM_START + (gDialogueSigns - dialogue_bank_VRAM) */
extern u8 gSegment1Gfx[];   /* link name: ALIGN (main_BSS_END, 0x10 */
extern u8 gEffectsBlock[];   /* link name: spell_bank_VRAM */
extern u16 gLavaPalette[];   /* a palette map 0x1D loads, rotated here */
extern u64 gspF3DEXDataStart[];   /* link name: main_VRAM + (main_tail_ROM_START - main_ROM_START)) + 0x910 */

/* Storage defined by assembly: src/system/math.c's six doubles, which the build takes from your ROM; that file says why. */
extern f64 gArctanHalfPi;   /* pi / 2: calc_arctan_in_radians, for an argument above 1 */
extern f64 gArctanMinusHalfPi;   /* -pi / 2: the same, below -1 */
extern f64 gAtan2HalfPi;   /* pi / 2: Atan2, x 0 and y not negative */
extern f64 gAtan2MinusHalfPi;   /* -pi / 2: Atan2, x 0 and y negative */
extern f64 gAtan2PiSubtracted;   /* pi: Atan2 subtracts it, x negative and y not positive */
extern f64 gAtan2PiAdded;   /* pi: Atan2 adds it, x negative and y positive */

#endif
