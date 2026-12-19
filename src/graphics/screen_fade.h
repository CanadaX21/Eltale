#ifndef GRAPHICS_SCREEN_FADE_H
#define GRAPHICS_SCREEN_FADE_H

/* The fade of the whole screen. (docs/VIEW.md)
 * What src/graphics/screen_fade.c gives the others, declared once for every file that uses it. */

#include "common.h"

void BuildColourRamp(void);   /* build the RGBA ramp (screen_fade.c) */
void DrawScreenFade(mkst* arg0);
void StartScreenFade(s32 frames, u16 flags, void* ramp);

/* gScreenFadeFlags, and the flags StartScreenFade takes (it adds FADE_ON and keeps FADE_SETUP). Quest 64's screen_dim.h
   calls the first three SCREEN_DIMMABLE, USE_TIMER and SCREEN_BRIGHTENING. */
#define FADE_ON        0x1  /* the fade is drawn (DrawScreenFade); it stops when its frames run out, unless FADE_HOLD */
#define FADE_HOLD      0x2  /* the fade stays at its last step when its frames run out: FadeScreenOut leaves the screen
                               dark or white until FadeScreenIn */
#define FADE_BRIGHTEN  0x4  /* the fade steps back through its colour ramp: the screen clears (FadeScreenIn) */
#define FADE_SETUP     0x8  /* DrawScreenFade adds the fade's render setup (the mode loops set it) */

typedef struct {
    u8 r, g, b, a;
} FadeRGBA;                         /* one fade colour */

/* The state src/graphics/screen_fade.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern u16 gScreenFadeFlags;   /* screen fade flags (screen_fade.c) */
extern u8 gFadeRamp[256][4];   /* RGBA: grey 0xDC, alpha ramping 0 -> 0xFE */
extern s32 gScreenFadeFrames;
extern FadeRGBA* gFadeRampEntry;   /* the fade's current colour ramp entry */

/* The initialised data src/graphics/screen_fade.c defines (.data), in its storage order. */
extern Vtx gScreenFadeQuad[4];   /* the fade's quad (gScreenFadeGfx) */
extern Gfx gScreenFadeGfx[];   /* the quad in the environment colour DrawScreenFade sets */
extern Gfx gScreenFadeSetupGfx[];   /* with FADE_SETUP: an opaque render setup, then black rectangles (0, 0)-(319, 40)
                                       and (0, 200)-(319, 239) */
extern FadeRGBA gFadeRampBlack16[16];   /* black, alpha 0x10 to 0xFF in 16 steps (FadeScreenOut, FadeScreenIn) */
extern FadeRGBA gFadeRampWhite16[16];   /* grey 0xDC, the same alphas */
extern FadeRGBA gFadeRampBlack32[40];   /* black, alpha 0x08 to 0xFF in 32 steps, then eight at 0xFF no fade reaches */
extern FadeRGBA gFadeRampWhite32[40];   /* grey 0xDC, the same */
extern FadeRGBA gCritFade[4];   /* a critical hit's flash: four grey steps */

#endif
