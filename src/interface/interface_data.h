#ifndef INTERFACE_INTERFACE_DATA_H
#define INTERFACE_INTERFACE_DATA_H

/* The interface data block's textures (main's data, 0x80061850-0x8006C0C0), as the project builds them from typed
 * sources: the message window's palette and art, the menu sprite sheet (its palette and stored blocks), the menu
 * background and the spirit gauges. Images are CI8 PNGs, palettes RGBA16 TLUTs; a raw piece keeps bytes the code
 * reads but no image claims. */

#include "common.h"
#include "interface/save_menu.h"

extern u16 gBoxPalette[];   /* the palette of the message windows' art (256 RGBA16): the five pictures below, which DrawBoxTexture draws by number */
extern u8 gBoxFillTexture[];   /* 0: the paper that fills a window, a 16 x 16 tile */
extern u8 gNameLabelTexture[];   /* 1: the word "Name" in script lettering, 40 x 13, before the speaker's name */
extern u8 gQuillTexture[];   /* 2: the quill that waits at a full page, 12 x 12 */
extern u8 gBoxEdgeTexture[];   /* 3: a window's dark edge and shadow: 16 x 1, of which the first texel is drawn */
extern u8 gChoiceCursorTexture[];   /* 4: the quill that points at the chosen line, 12 x 12 */
extern u16 gMenuSheetPalette[];   /* the menu sprite sheet palette (256 RGBA16) */
extern u8 gMenuSprite00[];   /* sprite kind 0 (16x16) */
extern u8 gMenuSprite01[];   /* sprite kind 1 (16x13) */
extern u8 gMenuSprite02[];   /* sprite kind 2 (16x16): 8 bytes stored; drawn at its size it reads the blocks after it */
extern u8 gMenuSprite03[];   /* sprite kind 3 (16x16): 8 bytes stored; drawn at its size it reads the blocks after it */
extern u8 gMenuSprite04[];   /* sprite kind 4 (12x12) */
extern u8 gMenuSprite05[];   /* sprite kind 5 (8x8) */
extern u8 gMenuSprite06[];   /* sprite kind 6 (16x11) */
extern u8 gMenuSprite07[];   /* sprite kind 7 (16x11) */
extern u8 gMenuSprite08[];   /* sprite kind 8 (12x10): 8 bytes stored; drawn at its size it reads the blocks after it */
extern u8 gMenuSprite09[];   /* sprite kind 9 (12x10): 8 bytes stored; drawn at its size it reads the blocks after it */
extern u8 gMenuSprite10[];   /* sprite kind 10 (8x10) */
extern u8 gMenuSprite11[];   /* sprite kind 11 (8x10) */
extern u8 gMenuSprite12[];   /* sprite kind 12 (8x10) */
extern u8 gMenuSprite13[];   /* sprite kind 13 (8x10) */
extern u8 gMenuSprite14[];   /* sprite kind 14 (8x10) */
extern u8 gMenuSprite15[];   /* sprite kind 15 (8x10) */
extern u8 gMenuSprite16[];   /* sprite kind 16 (8x10) */
extern u8 gMenuSprite17[];   /* sprite kind 17 (8x10) */
extern u8 gMenuSprite18[];   /* sprite kind 18 (8x10) */
extern u8 gMenuSprite19[];   /* sprite kind 19 (8x10) */
extern u8 gMenuSprite20[];   /* sprite kind 20 (8x10) */
extern u8 gMenuSprite21[];   /* sprite kind 21 (8x10) */
extern u8 gMenuSprite22[];   /* sprite kind 22 (8x10) */
extern u8 gMenuSprite23[];   /* sprite kind 23 (8x10) */
extern u8 gMenuSprite24[];   /* sprite kind 24 (8x10) */
extern u8 gMenuSprite25[];   /* sprite kind 25 (8x10) */
extern u8 gMenuSprite26[];   /* sprite kind 26 (82x13) */
extern u8 gMenuSprite27[];   /* sprite kind 27 (24x15) */
extern u8 gMenuSprite28[];   /* sprite kind 28 (28x13) */
extern u8 gMenuSprite29[];   /* sprite kind 29 (36x15) */
extern u8 gMenuSprite30[];   /* sprite kind 30 (28x15) */
extern u8 gMenuSprite31[];   /* sprite kind 31 (36x13): 8 bytes stored; drawn at its size it reads the blocks after it */
extern u8 gMenuSprite32[];   /* sprite kind 32 (20x11) */
extern u8 gMenuSprite33[];   /* sprite kind 33 (86x14) */
extern u8 gMenuSprite34[];   /* sprite kind 34 (54x12) */
extern u8 gMenuSprite35[];   /* sprite kind 35 (42x12) */
extern u8 gMenuSprite36[];   /* sprite kind 36 (84x7) */
extern u8 gMenuSprite37[];   /* sprite kind 37 (80x3) */
extern u8 gMenuSprite38[];   /* sprite kind 38 (8x11) */
extern u8 gMenuSprite39[];   /* sprite kind 39 (8x11) */
extern u8 gMenuSprite40[];   /* sprite kind 40 (8x11) */
extern u8 gMenuSprite41[];   /* sprite kind 41 (26x9) */
extern u8 gMenuSprite42[];   /* sprite kind 42 (26x9) */
extern u8 gMenuSprite43[];   /* sprite kind 43 (58x16) */
extern u8 gMenuSprite44[];   /* sprite kind 44 (12x16) */
extern u8 gMenuSprite45[];   /* sprite kind 45 (86x13) */
extern u8 gMenuSprite46[];   /* sprite kind 46 (12x12) */
extern u8 gMenuSprite47[];   /* sprite kind 47 (12x12) */
extern u8 gMenuSprite48[];   /* sprite kind 48 (12x12) */
extern u8 gMenuSprite49[];   /* sprite kind 49 (12x12) */
extern u8 gMenuSprite50[];   /* sprite kind 50 (60x7, 8 rows stored) */
extern u8 gMenuSprite51[];   /* sprite kind 51 (52x3) */
extern u8 gMenuSprite52[];   /* sprite kind 52 (60x20): 8 bytes stored; drawn at its size it reads the blocks after it */
extern u8 gMenuSprite53[];   /* sprite kind 53 (32x12): 8 bytes stored; drawn at its size it reads the blocks after it */
extern u8 gMenuSprite54[];   /* sprite kind 54 (28x13) */
extern u8 gMenuSprite55[];   /* sprite kind 55 (4x4) */
extern u8 gMenuSprite56[];   /* sprite kind 56 (4x4) */
extern u8 gMenuSprite57[];   /* sprite kind 57 (4x4) */
extern u8 gMenuSprite58[];   /* sprite kind 58 (4x4) */
extern u8 gMenuSprite59[];   /* sprite kind 59 (4x4) */
extern u8 gMenuSprite60[];   /* sprite kind 60 (4x4) */
extern u8 gMenuSprite61[];   /* sprite kind 61 (4x4) */
extern u8 gMenuSprite62[];   /* sprite kind 62 (100x14): 8 bytes stored; drawn at its size it reads the blocks after it */
extern u8 gMenuSprite63[];   /* sprite kind 63 (150x2) */
extern u8 gMenuSprite64[];   /* sprite kind 64 (2x120): 8 bytes stored; drawn at its size it reads the blocks after it */
extern u8 gMenuSprite65[];   /* sprite kind 65 (4x4): 8 bytes stored; drawn at its size it reads the blocks after it */
extern u8 gMenuSprite66[];   /* sprite kind 66 (124x12) */
extern u8 gMenuSprite67[];   /* sprite kind 67 (28x14) */
extern u8 gMenuSprite68[];   /* sprite kind 68 (28x14) */
extern u8 gMenuSprite69[];   /* sprite kind 69 (28x13) */
extern u8 gMenuSprite70[];   /* sprite kind 70 (20x14) */
extern u8 gMenuSprite71[];   /* sprite kind 71 (24x14) */
extern u8 gMenuSprite72[];   /* sprite kind 72 (8x10) */
extern u8 gMenuSprite73[];   /* sprite kind 73 (8x10) */
extern u8 gMenuSprite74[];   /* sprite kind 74 (8x10) */
extern u8 gMenuSprite75[];   /* sprite kind 75 (8x10) */
extern u8 gMenuSprite76[];   /* sprite kind 76 (8x10) */
extern u8 gMenuSprite77[];   /* sprite kind 77 (8x10) */
extern u8 gMenuSprite78[];   /* sprite kind 78 (8x10) */
extern u8 gMenuSprite79[];   /* sprite kind 79 (8x10) */
extern u8 gMenuSprite80[];   /* sprite kind 80 (8x10) */
extern u8 gMenuSprite81[];   /* sprite kind 81 (8x10) */
extern u8 gMenuSprite82[];   /* sprite kind 82 (8x10) */
extern u8 gMenuSprite83[];   /* sprite kind 83 (12x16) */
extern u8 gMenuSprite84[];   /* sprite kind 84 (12x16) */
extern u8 gMenuSprite85[];   /* sprite kind 85 (8x1) */
extern u8 gMenuSprite86[];   /* sprite kind 86 (26x9) */
extern u8 gMenuSprite87[];   /* sprite kind 87 (26x9) */
extern u16 gBackgroundPalette[];   /* the menu background palette (256 RGBA16) */
extern u8 gMenuBgTexture0[];   /* the menu background strip 0 (gMenuBgTextures) */
extern u8 gMenuBgTexture1[];   /* the menu background strip 1 (gMenuBgTextures) */
extern u8 gMenuBgTexture2[];   /* the menu background strip 2 (gMenuBgTextures) */
extern u8 gMenuBgTexture3[];   /* the menu background strip 3 (gMenuBgTextures) */
extern u16 gGaugeBackPalette[];   /* the Elements gauge, layer 0, the blue disc at the back: its palette (gGaugePalettes) */
extern u8 gGaugeBackLeft[];   /* its left half (gGaugeTextures) */
extern u8 gGaugeBackRight[];   /* its right half */
extern u16 gGaugeRingPalette[];   /* the Elements gauge, layer 3, the gold ring: its palette (gGaugePalettes) */
extern u8 gGaugeRingLeft[];   /* its left half (gGaugeTextures) */
extern u8 gGaugeRingRight[];   /* its right half */
extern u16 gGaugeShadePalette[];   /* the Elements gauge, layer 1, its shading, light in the middle and black at the rim, drawn at half strength: its palette (gGaugePalettes) */
extern u8 gGaugeShadeLeft[];   /* its left half (gGaugeTextures) */
extern u8 gGaugeShadeRight[];   /* its right half */
extern u16 gGaugeFillPalette[];   /* the Elements gauge, layer 2, the pale ball that fills the gauge from below: its palette (gGaugePalettes) */
extern u8 gGaugeFillLeft[];   /* its left half (gGaugeTextures) */
extern u8 gGaugeFillRight[];   /* its right half */
extern u8 gMenuSheetPixels[];   /* the sprite sheet's first block (gMenuSprite00) */

/* The save and title pages' texts and tables, the save places' names (main's data, 0x8006C0C0-0x8006CC80): one
 * C unit the textrecords type writes from the ROM (assets/interface/save_menu/save_menu.textrecords.inc.c), its texts
 * in save_menu.strings.txt beside it, encoded at build time. The save menu (src/interface/save_menu.c) reads them; the
 * last three bytes are the intro's (Intro_Update, src/cutscenes/intro/intro.c, keeps its Controller Pak check's state there). */
extern u8 gSaveTextCheckingPak[];   /* the message while the Controller Pak is checked, gSaveMessageTexts[0] */
extern u8 gSaveTextLoading[];   /* while data is loaded, gSaveMessageTexts[1] */
extern u8 gSaveTextSaving[];   /* while data is saved, gSaveMessageTexts[2] */
extern u8 gSaveTextErasing[];   /* while data is erased, gSaveMessageTexts[3] */
extern u8 gSaveTextRepairing[];   /* while the Controller Pak is repaired, gSaveMessageTexts[4] */
extern u8 gSaveLabelRepair[];   /* the Repair choice, prompt 0 in both tables */
extern u8 gSaveLabelReconnect[];   /* the Reconnect choice, prompt 1 */
extern u8 gSaveLabelYes[];   /* the Yes choice, prompt 2 */
extern u8 gSaveLabelNo[];   /* the No choice, prompt 3 */
extern u8 gSavePromptOverwrite[];   /* prompt 4, overwrite the game data? */
extern u8 gSavePromptErase[];   /* prompt 5, erase the data? */
extern u8 gSaveModePromptRepair[];   /* prompt 6 in save mode, repairing may erase data; No ends the menu */
extern u8 gTitleModePromptQuit[];   /* prompt 7 in title mode, end the menu? */
extern u8 gSavePromptConnectPak[];   /* prompt 8, connect a Controller Pak; A ends the menu */
extern u8 gSavePromptNoEltaleData[];   /* prompts 9 and 10, no Eltale game data; A ends the menu */
extern u8 gSavePromptNoEltaleDataUnused[];   /* no table points at it, prompt 9 with another last sentence */
extern u8 gSavePromptNoGameData[];   /* prompt 11, no game data found */
extern u8 gSavePromptEraseNotFound[];   /* prompt 12, the data to erase is not found */
extern u8 gSavePromptNoPak[];   /* prompt 13, no Controller Pak; end the menu without saving? */
extern u8 gSavePromptNoSaveData[];   /* prompt 14, no save data found; play on without saving? */
extern u8 gSavePromptOtherPakToSave[];   /* prompt 15, connect another Controller Pak to save; No plays on */
extern u8 gSavePromptBlank16[];   /* prompt 16, only the codes a text starts with */
extern u8 gSavePromptPakDamaged[];   /* prompt 17, the Controller Pak is damaged; repair or reconnect */
extern u8 gSaveModePromptConnectOther[];   /* prompt 18 in save mode, connect another Controller Pak; No ends the menu */
extern u8 gSavePromptBlank19[];   /* prompt 19, only the codes a text starts with */
extern u8 gSavePromptNoSpace[];   /* prompt 20, not enough free space, 1 note and 2 pages needed; A ends the menu */
extern u8 gSavePromptOverwriteOnly[];   /* prompt 21, no room for new data, but overwriting is possible */
extern u8 gSavePromptEraseOther[];   /* prompt 22, erase other data? */
extern u8 gSavePromptContinue[];   /* prompt 23, go on with the save menu? */
extern u8 gTitleModePromptConnectOther[];   /* prompt 18 in title mode, the same text as in save mode */
extern u8 gSavePromptNoSpaceHelp[];   /* prompt 24, not enough free space, and how to make room */
extern u8 gSaveModePromptQuit[];   /* prompt 7 in save mode, the same text as in title mode */
extern u8 gTitleModePromptRepair[];   /* prompt 6 in title mode, the same text as in save mode */
extern u8* gSaveMessageTexts[];   /* the save menu's progress messages, by gSaveMessage */
extern MenuBox gSaveMessageBoxes[];   /* their boxes, by gSaveMessage */
extern u8* gSaveModePromptTexts[];   /* the prompts in save mode, after the inn's rest, by gSavePrompt; [0..3] the choice labels, drawn in every mode */
extern u8* gTitleModePromptTexts[];   /* the prompts in the title's load and erase modes, by gSavePrompt */
extern MenuBox gSavePromptBoxes[];   /* the prompts' boxes, by gSavePrompt */
extern s16 gYesNoQuillPositions[][2];   /* the quill's places by gSavePromptChoice: [choice] in the Yes / No box, [choice + 2] in the Repair / Reconnect box */
extern u8 gSavePlaceName00[];   /* the save list's place name 0, gSavePlaceNames[0] */
extern u8 gSavePlaceName01[];   /* the save list's place name 1, gSavePlaceNames[1] */
extern u8 gSavePlaceName02[];   /* the save list's place name 2, gSavePlaceNames[2] */
extern u8 gSavePlaceName03[];   /* the save list's place name 3, gSavePlaceNames[3] */
extern u8 gSavePlaceName04[];   /* the save list's place name 4, gSavePlaceNames[4] */
extern u8 gSavePlaceName05[];   /* the save list's place name 5, gSavePlaceNames[5] */
extern u8 gSavePlaceName06[];   /* the save list's place name 6, gSavePlaceNames[6] */
extern u8 gSavePlaceName07[];   /* the save list's place name 7, gSavePlaceNames[7] */
extern u8 gSavePlaceName08[];   /* the save list's place name 8, gSavePlaceNames[8] */
extern u8 gSavePlaceName09[];   /* the save list's place name 9, gSavePlaceNames[9] */
extern u8 gSavePlaceName10[];   /* the save list's place name 10, gSavePlaceNames[10] */
extern u8 gSavePlaceName11[];   /* the save list's place name 11, gSavePlaceNames[11] */
extern u8 gSavePlaceName12[];   /* the save list's place name 12, gSavePlaceNames[12] */
extern u8 gSavePlaceName13[];   /* the save list's place name 13, gSavePlaceNames[13] */
extern u8 gSavePlaceName14[];   /* the save list's place name 14, gSavePlaceNames[14] */
extern u8 gSavePlaceName15[];   /* the save list's place name 15, gSavePlaceNames[15] */
extern u8 gSavePlaceName16[];   /* the save list's place name 16, gSavePlaceNames[16] */
extern u8* gSavePlaceNames[];   /* the save list's place names, by the place DrawSaveList derives from the save's map and room, 0-16; the last two are NULL */
extern u8 D_8006CC74;   /* the intro's Intro_Update (src/cutscenes/intro/intro.c) stores 0xFF here; no code reads it */
extern u8 gIntroFirstFrameDone;   /* 0 until Intro_Update has let a frame pass before its first step; nothing clears it, so an intro that plays again does not wait */
extern u8 gIntroPakChecked;   /* set when Intro_Update's Controller Pak check is over; nothing clears it, so the check is made once after power-on */

/* The resident bank's item tail (RAM 0x803AAA40-0x803AB390): one C unit the textrecords type writes from the ROM
 * (assets/interface/items/items.textrecords.inc.c), its texts in assets/interface/items/items.strings.txt, encoded at
 * build time. The item code (src/interface/hud_items.c), Brian (player.c) and the pickup message (map_objects.c) read it. */
extern WingDest gWingData[];   /* the Wings' destinations by the item's itemArg1, UseWings; the map, the submap, Brian's x, z and yaw */
/* The item ids. Each id has a name and a description (gItemNamePtrs, gItemDescriptionPtrs: ITEM_COUNT rows each),
 * an icon in its slot of the icon block (item_icon_00 to item_icon_31: ItemMenu reads slot id from the ROM, so an id
 * of 32 or more would read past the block, into the text palettes) and a record (gItemData), all by id. The
 * original's records stop one short: item 25 has a name, a description and an icon but no record, and
 * gItemData[25] reads the first name's bytes, harmlessly (docs/INTERFACE.md, "Memory hazards"). The generated
 * tables check their rows against these counts when they build (tools/splat_ext/anim.py, COUNT_CHECKS). A build
 * that adds an item raises ITEM_COUNT, gives item 25 a record first and makes ITEM_RECORD_COUNT equal ITEM_COUNT:
 * every table indexed by an item id then has a row for every id. */
#define ITEM_COUNT 26
#define ITEM_RECORD_COUNT 25
extern ItemData gItemData[];   /* the item records by item id, 0-24; item 25 has a name and a description but no record */
extern u8 gItemName00[];   /* item 0's name, gItemNamePtrs[0], Spirit Light */
extern u8 gItemName01[];   /* item 1's name, gItemNamePtrs[1], Fresh Bread */
extern u8 gItemName02[];   /* item 2's name, gItemNamePtrs[2], Honey Bread */
extern u8 gItemName03[];   /* item 3's name, gItemNamePtrs[3], Healing Potion */
extern u8 gItemName04[];   /* item 4's name, gItemNamePtrs[4], Dragon's Potion */
extern u8 gItemName05[];   /* item 5's name, gItemNamePtrs[5], Dew Drop */
extern u8 gItemName06[];   /* item 6's name, gItemNamePtrs[6], Mint Leaves */
extern u8 gItemName07[];   /* item 7's name, gItemNamePtrs[7], Heroes Drink */
extern u8 gItemName08[];   /* item 8's name, gItemNamePtrs[8], Silent Flute */
extern u8 gItemName09[];   /* item 9's name, gItemNamePtrs[9], Siren's Bell */
extern u8 gItemName10[];   /* item 10's name, gItemNamePtrs[10], Replica Doll */
extern u8 gItemName11[];   /* item 11's name, gItemNamePtrs[11], Giant's Shoes */
extern u8 gItemName12[];   /* item 12's name, gItemNamePtrs[12], Silver Amulet */
extern u8 gItemName13[];   /* item 13's name, gItemNamePtrs[13], Golden Amulet */
extern u8 gItemName14[];   /* item 14's name, gItemNamePtrs[14], White Wings */
extern u8 gItemName15[];   /* item 15's name, gItemNamePtrs[15], Yellow Wings */
extern u8 gItemName16[];   /* item 16's name, gItemNamePtrs[16], Blue Wings */
extern u8 gItemName17[];   /* item 17's name, gItemNamePtrs[17], Green Wings */
extern u8 gItemName18[];   /* item 18's name, gItemNamePtrs[18], Red Wings */
extern u8 gItemName19[];   /* item 19's name, gItemNamePtrs[19], Black Wings */
extern u8 gItemName20[];   /* item 20's name, gItemNamePtrs[20], Earth Orb */
extern u8 gItemName21[];   /* item 21's name, gItemNamePtrs[21], Wind Jade */
extern u8 gItemName22[];   /* item 22's name, gItemNamePtrs[22], Water Jewel */
extern u8 gItemName23[];   /* item 23's name, gItemNamePtrs[23], Fire Ruby */
extern u8 gItemName24[];   /* item 24's name, gItemNamePtrs[24], Eletale Book */
extern u8 gItemName25[];   /* item 25's name, gItemNamePtrs[25], Dark Gaol Key */
extern u8 gItemDescription00[];   /* item 0's description, gItemDescriptionPtrs[0] */
extern u8 gItemDescription01[];   /* item 1's description, gItemDescriptionPtrs[1] */
extern u8 gItemDescription02[];   /* item 2's description, gItemDescriptionPtrs[2] */
extern u8 gItemDescription03[];   /* item 3's description, gItemDescriptionPtrs[3] */
extern u8 gItemDescription04[];   /* item 4's description, gItemDescriptionPtrs[4] */
extern u8 gItemDescription05[];   /* item 5's description, gItemDescriptionPtrs[5] */
extern u8 gItemDescription06[];   /* item 6's description, gItemDescriptionPtrs[6] */
extern u8 gItemDescription07[];   /* item 7's description, gItemDescriptionPtrs[7] */
extern u8 gItemDescription08[];   /* item 8's description, gItemDescriptionPtrs[8] */
extern u8 gItemDescription09[];   /* item 9's description, gItemDescriptionPtrs[9] */
extern u8 gItemDescription10[];   /* item 10's description, gItemDescriptionPtrs[10] */
extern u8 gItemDescription11[];   /* item 11's description, gItemDescriptionPtrs[11] */
extern u8 gItemDescription12[];   /* item 12's description, gItemDescriptionPtrs[12] */
extern u8 gItemDescription13[];   /* item 13's description, gItemDescriptionPtrs[13] */
extern u8 gItemDescription14[];   /* item 14's description, gItemDescriptionPtrs[14] */
extern u8 gItemDescription15[];   /* item 15's description, gItemDescriptionPtrs[15] */
extern u8 gItemDescription16[];   /* item 16's description, gItemDescriptionPtrs[16] */
extern u8 gItemDescription17[];   /* item 17's description, gItemDescriptionPtrs[17] */
extern u8 gItemDescription18[];   /* item 18's description, gItemDescriptionPtrs[18] */
extern u8 gItemDescription19[];   /* item 19's description, gItemDescriptionPtrs[19] */
extern u8 gItemDescription20[];   /* item 20's description, gItemDescriptionPtrs[20] */
extern u8 gItemDescription21[];   /* item 21's description, gItemDescriptionPtrs[21] */
extern u8 gItemDescription22[];   /* item 22's description, gItemDescriptionPtrs[22] */
extern u8 gItemDescription23[];   /* item 23's description, gItemDescriptionPtrs[23] */
extern u8 gItemDescription24[];   /* item 24's description, gItemDescriptionPtrs[24] */
extern u8 gItemDescription25[];   /* item 25's description, gItemDescriptionPtrs[25] */
extern u8* gItemNamePtrs[];   /* the item names by item id */
extern u8* gItemDescriptionPtrs[];   /* the item descriptions by item id */
extern EffectSpawnDef gItemEffectModels[];   /* the item lights' effect models, UseHealingItem and UseWings */
extern BaseItemLightRingData gBaseItemLightRingData;   /* the item lights' models, colours, flags and sizes */

#endif
