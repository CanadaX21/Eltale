#ifndef INTERFACE_HUD_ITEMS_H
#define INTERFACE_HUD_ITEMS_H

/* The HUD: gauges, spirits, compass, the enemy's card, status marks, the MISS label. Then the items: the inventory,
 * the item bar, using one. (docs/INTERFACE.md)
 * What src/interface/hud_items.c gives the others, declared once for every file that uses it. */

#include "common.h"
#include "raw_data.h"

void ResetHUD(void);
void DrawHUD(mkst* dyn);
void DrawHPMPGauge(ActorTransform* brian);
void DrawSpiritCounters(mkst* dyn, BrianData1* stats);
void DrawCompass(mkst* dyn);
void DrawSpellCross(mkst* dyn, PlayerState* player);
void DrawSpellBanner(PlayerState* state);
void SpiritGainWindow(mkst* dyn, PlayerState* player);
void UpdateTalkMarker(void);
void DrawSpiritMarker(void);
void DrawObjectMarker(void);
void DrawSignMarker(void);
void DrawEnemyMarker(u16 enemy);
void DrawEscapeLabel(void);
void UpdateStatusVisuals(MonsterBattleData* actor, u16 statusBits, u16 kind, s16 duration);
void DrawMonsterStatusIcons(MonsterBattleData* actor);
void ClearStatusEffects(MonsterBattleData* actor);
void func_80023DEC(void);
void func_80023DF4(void);
void func_80023DFC(void);
void func_80023E04(void);
void func_80023E0C(void);
void DrawMonsterCard(void);
void Init_MISS_Icon(void);
void Setup_MISS_Icon(MonsterBattleData* actor);
void Draw_MISS_Icon(void);
void DrawSpellLabel(s32 x, s32 y, u8* path, s32 presses, u16 context);
void DrawHUDText(s32 x, s32 y, s32 colour, u8* text);
s32 GetHUDTextWidth(u8* text);
void DrawNumber(u16 flags, s32 x, s32 y, s32 value);   /* draw a number */
void func_80024A4C(void);
void LoadHUDTexture(HudImage* tex, s32 s, s32 t, s32 width, s32 height);
void DrawClippedTexRect(s32 ulx, s32 uly, s32 lrx, s32 lry, s32 s, s32 t, s32 dsdx, s32 dtdy);
void DrawTexturePart(HudImage* image, s32 ulx, s32 uly, s32 lrx, s32 lry, s32 s, s32 t, s32 dsdx, s32 dtdy);
void Inventory_Init(void);
s32 InventoryHasRoom(void);
u32 CountItem(u8 itemID);
u32 CountInventory(void);
void AddItemToInventory(u8 itemID);
s32 CheckIfItemUsable(u8 itemIndex);
void UseItem(u8 itemID, MonsterBattleData* brian);
s32 RemoveKeyItem(u16 id);
void ItemMenu(void);

/* by ItemData.type: can the item be used now, and its use (hud_items.c's gItemCheckHandlers, gItemUseHandlers) */
typedef s32 (*ItemCheckHandler)(ActorTransform*, ItemData*);
typedef void (*ItemUseHandler)(MonsterBattleData*, ItemData*, u8, MonsterBattleData*);

/* The data src/interface/hud_items.c defines (.data, 0x8004F2C0-0x8004F4D0) */
extern s32 D_8004F2C0;   /* unreferenced */
extern u8 gUnlearnedSpellName[];   /* the placeholder for a spell not learned yet ("つかえません", HUD font) */
extern u8 gElementColours[];   /* per element: red, green, blue, 0 */
extern u16 gStatusIconBits[];   /* the status icons' bits */
extern u16 gStatusFxBits[];   /* the status effects' bits */
extern s32 gSpiritGlowBits[4];   /* per element: the spirit counters' glow bit */
extern f32 gSpellCrossFlashPos[];   /* per element: an x, y pair, read flat */
extern f32 gSpiritGainFlashPos[];   /* per element: an x, y pair, read flat */
extern s32 gSpiritMaxBits[];   /* per element: a flag for the player flags (SpiritGainWindow) */
extern s32 D_8004F354[77];   /* unreferenced */
extern u8 D_8004F488[];   /* unreferenced */
extern u8 gSpellLabelColours[];   /* label colour by availability */
extern ItemCheckHandler gItemCheckHandlers[];   /* by ItemData.type (Quest D_8004D480) */
extern ItemUseHandler gItemUseHandlers[];   /* by ItemData.type */
extern u16 gItemMenuBobPhase;   /* the phase of ItemMenu's bobbing cursor and arrows */
s32 NoEffectItem(ActorTransform* pos, ItemData* item);
s32 CheckIfHealingNeeded(ActorTransform* brian, ItemData* item);
s32 CheckIfTeleportPossible(ActorTransform* brian, ItemData* item);
s32 CheckIfSpellItemUsable(ActorTransform* brian, ItemData* item);
void UseNoEffectItem(MonsterBattleData* user, ItemData* item);
void UseHealingItem(MonsterBattleData* BrianData, ItemData* item);
void UseWings(ActorTransform* brian, ItemData* item);
void UseSpellItem(MonsterBattleData* brian, ItemData* item);
void DrawItemBox(s32 ulx, s32 uly, s32 width, s32 height);

/* The state src/interface/hud_items.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern u16 gTalkMarkerBobPhase;   /* the talk marker's bob phase */
extern u16 gSpiritGainFlags;   /* SPIRIT_GAIN_GIVEN */
#define SPIRIT_GAIN_GIVEN  0x1  /* the spirit has gone to an element, which flashes while the window closes */
extern s32 gClipLeft;   /* clip rectangle: left */
extern s32 gClipTop;   /* top */
extern s32 gClipRight;   /* right */
extern u16 gSpiritMarkerBobPhase;   /* the icon's bob phase */
extern s32 gClipBottom;   /* bottom */
extern MissIcon gMISSData[8];
extern u32 gSpiritFlashTimer;   /* unsigned: DrawSpiritCounters fades it with a divu */
extern u32 gSpiritGainElement;
extern OddVector gHudVector;   /* (Quest D_8008C748) a scratch: the compass marker's rotated offset (x, y; DrawCompass)
                                   and a status visual's effect size (UpdateStatusVisuals) */
extern u16 gMarkerBobPhase;   /* the object marker icon's bob phase */
extern u16 gSignMarkerBobPhase;   /* the sign marker icon's bob phase */
extern u16 gEnemyMarkerBobPhase;   /* the enemy marker's bob phase */
extern u16 gItemBarSlide;   /* the item bar's slide */
extern u16 gHudSlideState;   /* HUD_SLIDE_ */
#define HUD_SLIDE_NONE  0
#define HUD_SLIDE_OUT   1  /* the gauges and the spirits slide off to the left, and stay there, while a message is open */
#define HUD_SLIDE_BACK  2  /* and back */
extern u16 gHudHpBarWidth;   /* the HP bar width drawn last (eases toward the stat) */
extern u16 gHudMpBarWidth;   /* the MP bar width drawn last */
extern u16 gSpellBannerFade;   /* spell-name banner fade-in frames */
extern u16 gSpellCrossFlags;   /* SPELL_CROSS_ */
#define SPELL_CROSS_FLASHES    0x1  /* the button just pressed flashes; clear after a press that was taken back */
#define SPELL_CROSS_SLIDES_IN  0x2  /* the cross and the spell's name slide in: the first press */
extern u16 gSpellBannerTimer;
extern u16 gSpiritGainGlow;   /* the spirit-gain window's glow frames */
extern u16 gMonsterCardTimer;   /* the enemy info window's slide-in counter */
extern s32 D_8008C164;   /* lighting.c sets it to 7 (ResetTimeOfDay); no code reads it */
extern s32 gFieldFreeze;
extern s32 gInputFreeze;
extern s32 gPendingSound;   /* a sound waiting to start, -1 = none */
extern s32 gScreenOffsetX;   /* the 2D draw offset x */
extern s32 gScreenOffsetY;   /* the 2D draw offset y */
extern s32 gMarkerScreenY;   /* the marker's screen y (0xF0 = off screen) */
extern u16 gSpiritGlowAngle;
extern s32 D_8008C188[2];   /* unreferenced (8 bytes: gItemLightRingSize, 8-aligned, starts after them) */
extern OddVector gItemLightRingSize;   /* the item lights' effect size (UseHealingItem, UseWings) */
extern s32 gItemScroll;
extern s32 gItemCursor;
extern s32 gItemStickTravel;   /* how far the stick has pushed since the item bar last moved: past 250 either way it moves (ItemMenu) */
extern s32 D_8008C1A8[2];   /* unreferenced (8 bytes: gVisibleInvItemIDs, 8-aligned, starts after them) */
extern u8 gVisibleInvItemIDs[8];
extern u8 gItemIconCache[0x800];   /* the eight cached item icons, 16 x 16 CI8 (0x100 bytes each) */
extern u8 gInventory[INVENTORY_SIZE + 1];   /* the inventory: ITEM_ ids, ITEM_NONE = empty (Quest gInventory): the slots
                                            the item code walks, and the byte after them, which Inventory_Init
                                            clears and the save copies with them (SaveData.inventory) */

/* The data src/interface/hud_items.c defines. */
extern const char D_8006F530[];

typedef struct {
    s16 s;
    s16 t;
    u16 w;
    u16 h;
} IconRect;                          /* a rectangle in the icon sheet */

/* The HUD's art and records in the resident bank: one C unit from the HUD font to the item records
   (assets/interface/hud/hud_data.records.inc.c, written from the ROM at extraction; its images the PNGs beside it),
   since every image from the font's first palette on lies 8 bytes past a 16-byte boundary. Textures and palettes
   are u64 arrays, kept on the 8-byte boundaries the RDP loads from; what no code, list or data word refers
   to is raw. */
extern u64 gHudFontTexture[];   /* the HUD font, CI4 144 x 45 (gHudFontImage) */
extern u64 gHudFontPalette0[];   /* the HUD font's palettes, 16 colours each, by DrawHUDText's colour (gHudFontPalettes) */
extern RawByte D_803A3EF8[];   /* 480 bytes no code, list or data word refers to */
extern u64 gHudFontPalette1[];
extern u64 gHudFontPalette2[];
extern u64 gStatusSymbolsPalette[];   /* the status symbols' 256 colours */
extern u64 gStatusSymbolsTexture[];   /* the status symbols, CI8 128 x 64 (gStatusSymbolsImage) */
extern RawByte D_803A6318[];   /* 512 bytes nothing refers to (they read as 256 RGBA16 colours) */
extern RawByte D_803A6518[];   /* 2,560 bytes nothing refers to */
extern u64 gTalkMarkerPalette[];   /* the four markers' palettes and images, which their icon lists load */
extern u64 gTalkMarkerTexture[];   /* CI8 64 x 29 */
extern u64 gObjectMarkerPalette[];
extern u64 gObjectMarkerTexture[];   /* CI8 16 x 30 */
extern u64 gSpiritMarkerPalette[];
extern u64 gSpiritMarkerTexture[];   /* CI8 24 x 30 */
extern u64 gEnemyMarkerPalette[];
extern u64 gEnemyMarkerTexture[];   /* CI8 24 x 42 */
extern HudImage gHudImage;   /* the HUD sheet (the compass, the HP and MP frame, the item box) */
extern RawWord D_803A8708[4];   /* 16 bytes in HudImage's shape (no texture, 64 x 32); nothing reads them */
extern HudImage gInfoWindowImage;   /* the info window */
extern HudImage gStatusSymbolsImage;   /* the status symbols */
extern RawWord D_803A8738[4];   /* 16 bytes in HudImage's shape naming the HUD font, as gHudFontImage does; nothing reads them */
extern HudImage gHudFontImage;   /* the HUD font (DrawHUDText) */
extern u64 gHudFontPalette3[];   /* gHudFontPalettes[3]: no caller of DrawHUDText passes colour 3 */
extern u64* gHudFontPalettes[];   /* the HUD font's palettes by colour (DrawHUDText) */
extern Gfx gHudRenderSetup[];   /* the HUD's render setup */
extern Gfx D_803A8830[];   /* a list nothing calls: it loads the digit sheet */
extern u64 D_803A8890[];   /* I8 40 x 61, labels: Time, Amb, D1, D2, Fog, FogD; only D_803A9218 loads it */
extern Gfx D_803A9218[];   /* a list nothing calls: it draws D_803A8890 */
extern u64 D_803A92E0[];   /* I8 40 x 96, labels: X, Y, Z, Dist, Cofs, Tofs, Crx, Cry, Angle; only D_803AA1E0 loads it */
extern Gfx D_803AA1E0[];   /* a list nothing calls: it draws D_803A92E0 */
extern Vtx gSpiritFlashVtx[];   /* gSpiritFlashGfx's vertices */
extern Gfx gSpiritFlashGfx[];   /* the spirit flash */
extern Vtx gSpiritGlowVtx[];   /* gSpiritGlowGfx's vertices */
extern Gfx gSpiritGlowGfx[];   /* the spirit glow */
extern Gfx gTalkMarkerIcon[];   /* the talk marker icon (64 x 29; UpdateTalkMarker, DrawSignMarker) */
extern Gfx gObjectMarkerIcon[];   /* the object marker icon (16 x 30) */
extern Gfx gSpiritMarkerIcon[];   /* the spirit marker icon (24 x 30) */
extern Gfx gEnemyMarkerIcon[];   /* the enemy marker icon (24 x 42) */
extern IconRect gStatusIcons[];   /* the status icons' rectangles in the status symbols image, by status (0: none) */
extern EffectSpawnDef gStatusFxModels[];   /* the status effects' models (gStatusFxDefs[].model) */
extern StatusFxDef gStatusFxDefs[];   /* the status effects, by kind */
extern Vtx gCompassDialVtx[];   /* gCompassDialGfx's vertices */
extern Gfx gCompassDialGfx[];   /* the compass dial */
extern Gfx gItemMenuSetupGfx[];   /* the item menu's render setup (ItemMenu) */
extern Gfx gItemCursorGfx[];   /* loads the item cursor, the quill (12 x 12 in the HUD sheet), before ItemMenu draws it */
extern Gfx gItemBoxGfx[];   /* the item box (DrawItemBox) */
extern Gfx gItemLabelGfx[];   /* draws the item box's label, "Item" (ItemMenu) */
extern Gfx gItemNameLabelGfx[];   /* draws the name box's label, "Name" (ItemMenu) */
extern Gfx gItemIconGreyGfx[];   /* loads the item icons' grey palette, &gInventoryPalette[256], before ItemMenu draws them */

/* Extracted display lists that this module draws (assets/graphics/setup/). The code names them by their RSP segment, not
 * by a RAM address: the RSP adds the base that BuildFrame gives each segment. */
extern Gfx gItemTextSetupDL[];   /* segment 1: the setup before an item's name and description (ItemMenu) */

/* A place in the frame's FrameDynamic, by its segment address */
extern Mtx gSegment2OrthoMtx;   /* segment 2: its matrix 1, the HUD's orthographic projection */

/* Pictures of the resident bank that the C reads by name (undefined_syms.jp.txt) */
extern u8 gNumberPalette[];   /* the HUD sheet's palette, 256 RGBA16 (0x8039ADB0) */
extern u8 gHudTexture[];   /* the HUD sheet, CI8 176 x 74 (0x8039AFB0) */
extern u8 gInfoWindowPalette[];   /* the info window's palette (0x8039EC90) */
extern u8 gInfoWindowTexture[];   /* the info window, CI8 216 x 80 (gInfoWindowImage) */

/* Storage at an address that the linker gives, not a C file (undefined_syms.jp.txt, tools/memory_layout.tsv) */
extern u16 gInventoryPalette[];   /* the item icons' two palettes, after the resident bank (tools/memory_layout.tsv; 0x803AC460 in the original) */

#endif
