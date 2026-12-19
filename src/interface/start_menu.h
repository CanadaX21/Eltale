#ifndef INTERFACE_START_MENU_H
#define INTERFACE_START_MENU_H

/* The Start menu and its pages: status, map, elements, environment. (docs/INTERFACE.md)
 * What src/interface/start_menu.c gives the others, declared once for every file that uses it. */

#include "common.h"

void InitStartMenu(void);
void CloseStartMenu(void);
void StartMenu(mkst* dyn);
void TurnMenuPage(void);
void DrawStatusPage(s32 arg0);
void DrawEnvironmentPage(s32 arg0);
void DrawMapPage(s32 arg0);
void DrawElementsPage(s32 x);
void DrawMenuSprite(s32 sprite, s32 x, s32 y, s32 w, s32 h);
void DrawElementGauge(s32 percent, s32 x);
void DrawMenuBackground(void);
void DrawMenuNumber(s32 digits, s32 x, s32 y, u32 value, s32 font);   /* draw a number with the sheet's digits (font = kind of '0') */
void DrawMenuNumberZeros(s32 digits, s32 x, s32 y, u32 value, s32 font);
void DrawMenuDigits(s32 digits, s32 x, s32 y, u32 value);
void MapCursorToWorld(void);

/* gMenuState's bits where game mode 2 (MODE_MENU) begins and ends; the rest of the menu's state stays numeric */
#define MENU_PAGE          0x0003  /* the page StartMenu draws: MENU_PAGE_STATUS, _MAP, _ELEMENTS, _ENVIRONMENT */
#define MENU_PAGE_STATUS       0
#define MENU_PAGE_MAP          1
#define MENU_PAGE_ELEMENTS     2
#define MENU_PAGE_ENVIRONMENT  3
#define MENU_SHEET_TLUT    0x0010  /* the sprite sheet's palette is the loaded TLUT (set where gMenuSheetPalette is
                                      loaded; cleared each frame and where another palette is loaded) */
#define MENU_PAGE_MODE     0x0020  /* a page's own mode holds B and Start: the map's free cursor, the sliders */
#define MENU_ROW_VOLUME    0x0100  /* the environment page's row: clear the message speed, set the music volume */
#define MENU_KNOB_MOVING   0x0200  /* the environment page's knob moves to its new stop */
#define MENU_STICK_HANDLED 0x0400  /* the environment page took the stick's push: no other until it returns */
#define MENU_SLIDERS       0x0800  /* the environment page's sliders are being set (A) */
#define MENU_TURN_BACK     0x1000  /* with MENU_TURNING_PAGE: the turn goes to the previous page */
#define MENU_TURNING_PAGE  0x2000  /* a page turns (TurnMenuPage) */
#define MENU_SAVE          0x4000  /* the save pages (SaveMenu): EnterSaveMode sets it with the save mode (SAVE_MODE_) */
#define MENU_OPEN          0x8000  /* the menu stays open; StartMenu clears it on B or Start and leaves for MODE_GAMEPLAY
                                      (after a load from the title too), or for MODE_TITLE when the title's load ends without one or
                                      after a delete */

typedef struct {
    u8 w;
    u8 h;
} SpriteSize;
typedef struct {
    s32 v[4];
} MenuBgRows;                        /* per background strip (four): a row count */
typedef struct {
    u8* p[4];
} MenuBgTextures;                    /* per background strip: its CI8 texture (64 wide) */
typedef struct {
    u16* p[4];
} GaugePalettes;                     /* the Elements gauge: a palette per layer */
typedef struct {
    u8* p[4][2];
} GaugeTextures;                     /* its two halves per layer */
typedef struct {
    u8 k[3];
} SliderKinds;                       /* the Environment page: the knob's sprite kinds */
typedef struct {
    s16 x;
    s16 kind;                        /* index into SliderKinds */
} SliderStop;
typedef struct {
    void* ram;
    u8* romStart;
    u8* romEnd;
} MapPageImage;                         /* a Map page image or card: where it loads, its ROM block */

/* The Map page's region images (assets/map_image_0 to 5): each a 256-colour palette, then MAP_PAGE_IMAGE_WIDTH x
 * MAP_PAGE_IMAGE_HEIGHT pixels, CI8. DrawMapPage draws one in MAP_PAGE_STRIPS loads of MAP_PAGE_STRIP_ROWS rows (a load
 * must fit the 2 KB of TMEM beside the palette, each row padded to 8 bytes), the last load the rows left. The six
 * share these sizes, which DrawMapPage's loads hold as immediates: an image of another size needs every image, these
 * and the page's frame changed together. A word card's size is data (gMapCardSizes). */
#define MAP_PAGE_IMAGE_WIDTH 244
#define MAP_PAGE_IMAGE_HEIGHT 185
#define MAP_PAGE_STRIP_ROWS 8
#define MAP_PAGE_STRIPS ((MAP_PAGE_IMAGE_HEIGHT + MAP_PAGE_STRIP_ROWS - 1) / MAP_PAGE_STRIP_ROWS)   /* 24 */
#define MAP_PAGE_LAST_STRIP_ROWS (MAP_PAGE_IMAGE_HEIGHT - (MAP_PAGE_STRIPS - 1) * MAP_PAGE_STRIP_ROWS)   /* 1 */
/* strip n of a region image's pixels; an image's 24 strips, a row of gMapPageStrips (start_menu.c checks the count) */
#define MAP_PAGE_STRIP(pixels, n) ((pixels) + MAP_PAGE_IMAGE_WIDTH * MAP_PAGE_STRIP_ROWS * (n))
#define MAP_PAGE_IMAGE_STRIPS(pixels) {                                                                                \
    MAP_PAGE_STRIP(pixels, 0), MAP_PAGE_STRIP(pixels, 1), MAP_PAGE_STRIP(pixels, 2), MAP_PAGE_STRIP(pixels, 3),        \
    MAP_PAGE_STRIP(pixels, 4), MAP_PAGE_STRIP(pixels, 5), MAP_PAGE_STRIP(pixels, 6), MAP_PAGE_STRIP(pixels, 7),        \
    MAP_PAGE_STRIP(pixels, 8), MAP_PAGE_STRIP(pixels, 9), MAP_PAGE_STRIP(pixels, 10), MAP_PAGE_STRIP(pixels, 11),      \
    MAP_PAGE_STRIP(pixels, 12), MAP_PAGE_STRIP(pixels, 13), MAP_PAGE_STRIP(pixels, 14), MAP_PAGE_STRIP(pixels, 15),    \
    MAP_PAGE_STRIP(pixels, 16), MAP_PAGE_STRIP(pixels, 17), MAP_PAGE_STRIP(pixels, 18), MAP_PAGE_STRIP(pixels, 19),    \
    MAP_PAGE_STRIP(pixels, 20), MAP_PAGE_STRIP(pixels, 21), MAP_PAGE_STRIP(pixels, 22), MAP_PAGE_STRIP(pixels, 23),    \
}
typedef struct {
    u8 c[5];
} DigitText;                          /* a one-glyph text: the glyph code at c[3] */

/* The state src/interface/start_menu.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s32 gPageTurnLeftX;   /* page turn: the x of the page on the left */
extern s32 gPageTurnRightX;   /* and of the page on the right */
extern s32 gPageTurnFrames;
extern u16 gMapFreeCursor;
extern u16 gMenuState;
extern s8 gRespawnOnExit;
extern s32 gMenuFrame;   /* menu frame counter */
extern f32 gCompassTargetX;   /* compass target x */
extern f32 gCompassTargetZ;   /* compass target z */
extern s32 gMapPageImageId;
extern s32 gMapPageMarker;
extern f32 gMapCursorSavedX;
extern f32 gMapCursorSavedY;

/* The data src/interface/start_menu.c defines. */
extern s8 gMusicVolumeSetting;   /* the music volume setting: an index into gMusicVolumeLevels (sound.c) */
extern SpriteSize gMenuSpriteSizes[88];   /* the menu sprite sheet: size per kind */
extern s8 gArrowBobOffsets[16];   /* the arrows' bob, by (gMenuFrame >> 2) & 0xF */
extern u8* gMenuDigitTextures[89];   /* its pixels per kind (CI8) */
extern Gfx gMenuSpriteSetup[3];   /* the menu sprite render setup */
extern Gfx gMenuSpriteSetupEnvAlpha[3];   /* the same, using the env colour's alpha */
extern Gfx D_80060F08[4];
extern f32 gMapCursorX;   /* the Map page's free cursor; -1 = not placed yet */
extern f32 gMapCursorY;
/* gMapLocationTable's rows that are not rooms */
#define LOCATION_NEXT_PICTURE  (-1)   /* the next picture's rooms follow: the ones without a mark first */
#define LOCATION_NEXT_MARK     (-2)   /* the rooms of the picture's next mark follow */
#define LOCATION_END           (-8)
extern s8 gMapLocationTable[298][2];
extern s16 gMapPageMarkers[6][9][2];
extern u16* gMapPagePalettes[6];
extern u8* gMapPageStrips[6][MAP_PAGE_STRIPS];
extern s16 gMapPageScale[2][6];
extern s16 gMapPageOrigin[2][6];
extern MapPageImage gMapPageImages[10];   /* the six region maps, then the four cards */
extern u16* gMapCardPalettes[4];   /* the cards' palettes, as loaded */
extern u8* gMapCardImages[4][2];   /* their halves' pixels, as loaded */
extern u8 gMapCardSizes[4][3];   /* their width, then the rows of each half */
extern s16 gMapCardPositions[4][2];   /* their x, y */
extern SliderKinds gSliderKinds;
extern SliderStop gMessageSpeedStops[5];   /* message speed: the knob's five stops */
extern SliderStop D_800615C0[3];   /* unreferenced: zero */
extern SliderStop gMusicVolumeStops[5];   /* music volume: the knob's five stops */
extern GaugePalettes gGaugePalettes;
extern GaugeTextures gGaugeTextures;
extern MenuBgRows gStripTexHeights;   /* the strips' texture heights */
extern MenuBgRows gStripHeights;   /* the strips' heights on screen */
extern MenuBgTextures gMenuBgTextures;
extern DigitText gZeroDigitText;

/* The Map page's files (assets/map_image_N, assets/map_card_jp_N), each linked where DrawMapPage loads it
 * (gMapPageImages): its palette, then its pixels (undefined_syms.jp.txt names splat's labels). */
extern u16 gMapPageImage0Palette[];
extern u8 gMapPageImage0Pixels[];
extern u16 gMapPageImage1Palette[];
extern u8 gMapPageImage1Pixels[];
extern u16 gMapPageImage2Palette[];
extern u8 gMapPageImage2Pixels[];
extern u16 gMapPageImage3Palette[];
extern u8 gMapPageImage3Pixels[];
extern u16 gMapPageImage4Palette[];
extern u8 gMapPageImage4Pixels[];
extern u16 gMapPageImage5Palette[];
extern u8 gMapPageImage5Pixels[];
extern u16 gMapPageCard6Palette[];
extern u8 gMapPageCard6Pixels[];
extern u16 gMapPageCard7Palette[];
extern u8 gMapPageCard7Pixels[];
extern u16 gMapPageCard8Palette[];
extern u8 gMapPageCard8Pixels[];
extern u16 gMapPageCard9Palette[];
extern u8 gMapPageCard9Pixels[];

#endif
