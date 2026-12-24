# The interface: menus, messages, the HUD, items

[Documentation](README.md) · Rendering and presentation

The game draws its interface in 2D over the scene: the Start menu's pages, the save pages, message windows, the HUD and
the item bar. This page first describes where the code and data are and how the 2D layer is drawn. It then covers the
Start menu and its states, the message windows, the save pages, the HUD, and items from the inventory to their use. The
final sections explain how to change the interface's data, the constraints on a modified build, the memory hazards
present in the original, and what a port must replace.

**To change something, start here.**

| To change | Open | Read on |
|---|---|---|
| how many items Brian can carry | `INVENTORY_SIZE`, `src/interface/interface_types.h` | [What an item's record affects](#what-an-items-record-affects): the limit on drops and the save do not follow |
| what an item does | its record in `assets/interface/items/items.textrecords.inc.c`; `UseItem`, `src/interface/hud_items.c` | [Items, end to end](#items-end-to-end) |
| a page of the Start menu | `src/interface/start_menu.c` | [The Start menu](#the-start-menu) |
| a text or a picture | `assets/` | [Changing the interface](#changing-the-interface) |

`assets/` is not in the repository: `./configure` writes it from your ROM ([ASSETS.md](ASSETS.md)).

**Where to find the rest.** [TEXT.md](TEXT.md) has the text encodings, [SAVE.md](SAVE.md) the save records and the
Controller Pak, [BATTLE.md](BATTLE.md) the battle's drop roll.

**On this page:** [Where it lives](#where-it-lives) · [How the 2D layer draws](#how-the-2d-layer-draws) · [The Start
menu](#the-start-menu) · [The Map page](#the-map-page) · [Message windows](#message-windows) · [The save
pages](#the-save-pages) · [The HUD](#the-hud) · [Items, end to end](#items-end-to-end) · [Changing the
interface](#changing-the-interface) · [Original and modified builds](#original-and-modified-builds) · [Memory
hazards](#memory-hazards) · [For a port](#for-a-port) · [Limits](#limits)

## Where it lives

| Unit | Header | What |
|---|---|---|
| `src/interface/hud_items.c` | `interface/hud_items.h` | the HUD (`DrawHUD` and its parts), the HUD font (`DrawHUDText`), the inventory and the item code (`Inventory_Init` to `DrawItemBox`) |
| `src/interface/start_menu.c` | `interface/start_menu.h` | the Start menu: its pages, the sprite sheet (`DrawMenuSprite`), the background, the number drawing |
| `src/interface/save_menu.c` | `interface/save_menu.h` | the save pages (their screens; the records are [SAVE.md](SAVE.md)'s) |
| `src/interface/message.c` | `interface/message.h` | message windows (`OpenMessageWindow`, `DrawDialogueBox`) |
| `src/interface/text.c` | `interface/text.h` | `DrawString`, the dialogue font's drawing |

The data, all built from typed sources (`./configure` writes them from your ROM; [ASSETS.md](ASSETS.md)):

| Data | RAM | Source |
|---|---|---|
| main's interface block, its art | 0x80061850-0x8006C0C0 | 101 images and palettes in `assets/interface/windows/` and `menus/` (94 CI8 images, 7 TLUTs): the message window's palette and art, the menu sprite sheet's palette and its 90 blocks (78 images, 12 kept raw), the menu background, the Elements gauge |
| main's interface block, its texts and tables | 0x8006C0C0-0x8006CC80 | one C unit `assets/interface/save_menu/save_menu.textrecords.inc.c`, its texts in `assets/interface/save_menu/save_menu.strings.txt` |
| the HUD's constants and the item handler tables | 0x8004F2C0-0x8004F4D0 | `src/interface/hud_items.c`'s .data |
| the window and menu tables | 0x80061650-0x80061850 | the .data of `src/interface/save_menu.c`, `message.c`, `text.c`, `controller.c` |
| the HUD's art before the font (in the resident bank) | 0x8039ADB0-0x803A3230 | images and palettes in `assets/interface/hud/`, and 32 bytes nothing refers to |
| the HUD's art from the font on, its records and lists (resident bank) | 0x803A3230-0x803AAA40 | one C unit `assets/interface/hud/hud_data.records.inc.c`: the images PNG-backed arrays (the PNGs beside it), the records, display lists and vertices typed |
| the item records, names and descriptions (resident bank) | 0x803AAA40-0x803AB390 | one C unit `assets/interface/items/items.textrecords.inc.c`, its texts in `assets/interface/items/items.strings.txt` |
| the item icons and their two palettes | ROM 0xD384B0-0xD3A8B0 (read by DMA) | `assets/interface/items/icons/` |
| the Map page's region maps and word cards | ROM 0xF2FB70-0xF74890, one file at a time loaded to its link address (0x801C0000) | a folder each in `assets/interface/map_page/` ([The Map page](#the-map-page)) |

The names are declared in `src/interface/interface_data.h` (the typed units') and the units' own headers.

## How the 2D layer draws

- Coordinates are the 320 x 240 screen's; a texture rectangle (`gSPTextureRectangle`) takes them in quarter pixels.
- The art is colour-indexed: CI8 images with a 256-colour RGBA16 palette loaded as a TLUT (`gDPLoadTLUT_pal256`), and
  the HUD font in CI4 with 16-colour palettes. The Start menu sets its render state with `gMenuRenderDL` (main), the HUD
  with `gHudRenderSetup` (the bank).
- **The menu sprite sheet.** `DrawMenuSprite(kind, x, y, w, h)` draws `gMenuDigitTextures[kind]` (88 entries, NULL after
  them) on `gMenuSheetPalette`, sized by `gMenuSpriteSizes[kind]` ({w, h}). The sheet is 90 stored blocks, each followed
  by an end-command word ([ASSETS.md](ASSETS.md), "How the original stored its graphics"); an entry points at its
  block's start (`gMenuSprite00` to `gMenuSprite87`). Sprite 50's block stores 60 x 8 for a 60 x 7 view; ten kinds (2,
  3, 8, 9, 31, 52, 53, 62, 64, 65) point at blocks of 8 stored bytes and are never drawn; two blocks no entry names.
- **The menu background**: four CI8 strips 64 wide (`gMenuBgTextures`, heights `gStripTexHeights` 32, 32, 32, 24) on
  `gBackgroundPalette` (`DrawMenuBackground`), drawn at 0.86 of their width and 0.82 of their height. Each is repeated
  sideways, every other copy mirrored, about five times over 274 pixels; the four fill the screen's upper half, from x
  23 and y 22 down to its middle, and the same four, upside down, the lower half. Every page is drawn over it with an x
  offset of its own, so a page turn is two pages sliding by.
- **The Elements gauge** (`DrawElementGauge`): four layers, each a palette and two halves (`gGaugePalettes`,
  `gGaugeTextures`). From the back: a blue disc (`gGaugeBackPalette`, `gGaugeBackLeft`, `gGaugeBackRight`), its shading
  at half strength (`gGaugeShadeLeft` and its neighbours), a pale ball (`gGaugeFillLeft`) and a gold ring
  (`gGaugeRingLeft`). The ball is what fills the gauge: only its lower rows are drawn, one for every two percent. The
  halves are 25 x 50, the ring's 28 x 56.
- **The message window**: `gBoxPalette` and five pictures that `DrawBoxTexture` draws by number (`gBoxTextureImages`
  lists them, `gBoxTextures` has their sizes and wrap modes):

  | | picture | size | what it is |
  |---|---|---|---|
  | 0 | `gBoxFillTexture` | 16 x 16 | the paper that fills a window, repeated over it |
  | 1 | `gNameLabelTexture` | 40 x 13 | the word "Name" in script lettering, which stands before the speaker's name (`DrawMessageText`) |
  | 2 | `gQuillTexture` | 12 x 12 | the quill that waits at a full page (`DrawMoreTextQuill`) |
  | 3 | `gBoxEdgeTexture` | 16 x 1 | a window's dark edge and its shadow: only the first texel is used, stretched along each side |
  | 4 | `gChoiceCursorTexture` | 12 x 12 | the quill that points at the chosen line of a question (`DrawDialogueBox`) |

- **The HUD's art** (the bank):
  - the HUD sheet (CI8 176 x 74 on `gNumberPalette`): the compass, the HP and MP frame, the item box, the gems;
  - the digit sheet (RGBA16 128 x 10);
  - the info window (CI8 216 x 80 on `gInfoWindowPalette`): the element select, the monster card;
  - the HUD font (CI4 144 x 45, four 16-colour palettes in `gHudFontPalettes`);
  - the status symbols (CI8 128 x 64 on `gStatusSymbolsPalette`): the stat arrows, Miss!, Escape!;
  - four markers (talk 64 x 29, object 16 x 30, spirit 24 x 30, enemy 24 x 42), each with its own palette.

Code loads them through `HudImage` records (image, CI4 flag, width, height: `LoadHUDTexture`), the markers through the
bank's display lists. What nothing refers to is kept raw: four runs, and two 16-byte records in `HudImage`'s shape. From
the font on, the art, the records and the lists are one unit (`assets/interface/hud/hud_data.records.inc.c`; every image
from the font's first palette on lies 8 bytes past a 16-byte boundary, so the records can start no unit of their own).
It also holds the font's fourth palette, which only `gHudFontPalettes[3]` names (no caller of `DrawHUDText` passes
colour 3), and two I8 textures of labels (the lighting's Time, Amb, D1, D2, Fog, FogD; the camera's X, Y, Z, Dist, Cofs,
Tofs, Crx, Cry, Angle) that only two lists nothing calls draw: a debug display the original never shows. The item menu's
lists are named by what they draw: `gItemMenuSetupGfx`, `gItemCursorGfx` (the quill), `gItemLabelGfx` and
`gItemNameLabelGfx` (the two boxes' labels), `gItemIconGreyGfx` (the icons' grey palette, `&gInventoryPalette[256]`).

## The Start menu

`StartMenu` runs each frame while the game mode is the menu: it sets `gMenuRenderDL`, draws the background, then the
save pages (`MENU_SAVE`), a page turn (`MENU_TURNING_PAGE`, `TurnMenuPage`) or the page in `gMenuState & 3`:

| Page | Function | |
|---|---|---|
| 0 | `DrawStatusPage` | Brian's status |
| 1 | `DrawMapPage` | the map |
| 2 | `DrawElementsPage` | the elements and their gauge |
| 3 | `DrawEnvironmentPage` | the message speed and music volume sliders (`gMessageSpeedStops`, `gMusicVolumeStops`, knob sprites `gSliderKinds` 40, 39, 38) |

**What stands on a page** (`DrawMenuSprite(kind, x, y, w, h)` for the sheet's pictures, `DrawMenuNumber` for the
numbers; x, y of the top left, of 320 x 240). The Map page is described below.

| Part | Status | Elements | Options (`DrawEnvironmentPage`) |
|---|---|---|---|
| the panel, from 40, 30 | 240 x 152 | 240 x 159 | 240 x 108 |
| its title, over its upper edge | ステータス 119, 25 | エレメント 117, 25 | オプション 117, 24 |

- **The panel** is one 16 x 16 tile repeated (sprite 0), with a black line round it, a dark brown edge inside at its top
  and left, a light one, hardly visible, at its right and bottom, and a black shadow, three rows below it and two
  columns to its right. Its upper edge carries the title between two arrows (54, 26 and 251, 26) that move up to three
  pixels outward and back, each with a dot on its inner side (69, 28 and 243, 28).
- **The strip behind the labels** (status, options): 21 wide, as high as the panel, from 58, 30: a dark grey at half
  opacity.
- **Status:** four rows, 33 pixels apart: HP, MP, defence, agility. Their labels stand at 56, 52; 55, 84; 53, 120 and
  53, 153. The rest of the first row: the value at 100, 53, a slash, the maximum at 128, 53 (defence and agility have
  one number, at 128); a bar of 60 x 7 at 99, 64, whose filling starts at x 100 and is value / maximum of 50 pixels long
  (defence and agility: value / 255); "exp" at 195, 60, and at 218, 59 how much of the experience for the next point is
  gathered, with the percent sign at 246. A line of 167 pixels at 93, 75 closes each of the first three rows.
- **Elements:** in the middle the gauge, two halves of 25 x 50 from 135, 82 in a gold ring of 56 x 56, which fills from
  below by one row for every two percent of the experience for the next spirit; the percentage under it at 145, 146.
  Round it the elements stand as they lie on the C buttons, each with its gem, its spirits of 50 and a bar of 53 x 6:

  | | gem | number | bar |
  |---|---|---|---|
  | fire, above | 154, 61 | 120, 52 | 165, 53 |
  | earth, left | 103, 111 | 57, 107 | 49, 120 |
  | wind, right | 204, 111 | 226, 107 | 217, 120 |
  | water, below | 154, 161 | 120, 173 | 165, 174 |
- **Options:** two sliders of 84 x 7, メッセージ (the message speed, おそい to はやい) at 141, 62 and サウンド (the music's volume, 小さい
  to 大きい) at 141, 108, their labels at 49, 59 and 53, 104. The knob, 8 x 11, stands at one of five places, x 138, 159,
  179, 199 and 219, in the rows 57 and 103; a second one always marks the middle place. The end words stand at x 108 and
  233, y 60 and 107. While the sliders are being set a quill at x 30 marks the row (y 58 or 101).
- **A number** is set to the right in its field of three digits (two on the elements page), 7 pixels a digit: 99 of 500
  begins at x 107, not 100.
- **A page turn** takes 32 frames. The new page comes in from the side, 0.3125 n² pixels from its place with n counting
  from 31 to 0, so it slows to its stop; the old one goes out 320 pixels ahead of it. The backdrop stays.

The stick right or R turns to the next page, the stick left or Z to the previous one (on the environment page, until A
starts setting a slider; on the map page, not while its free cursor is on). B or Start closes the menu (clears
`MENU_OPEN`) unless a page is turning, the save pages are open or a page holds them (`MENU_PAGE_MODE`). The game then
returns to play. From the save pages it depends on the save mode: a load returns to play when a save was loaded
(`gSaveMenuState & 0x80`), else to the title; a delete to the title; a save to play.

| `gMenuState` (`src/interface/start_menu.h`) | |
|---|---|
| `MENU_PAGE` (bits 0-1) | the page: `MENU_PAGE_STATUS`, `_MAP`, `_ELEMENTS`, `_ENVIRONMENT` |
| `SAVE_MODE_MASK` 0x000C (bits 2-3; `src/interface/save_format.h`) | with `MENU_SAVE`: the save mode (`SAVE_MODE_LOAD` 0, `SAVE_MODE_SAVE` 4, `SAVE_MODE_DELETE` 8) |
| `MENU_SHEET_TLUT` 0x0010 | the sprite sheet's palette is the loaded TLUT (cleared each frame and where another palette is loaded) |
| `MENU_PAGE_MODE` 0x0020 | a page's own mode holds B and Start: the map's free cursor (A toggles it), the sliders |
| `MENU_ROW_VOLUME` 0x0100 | the environment page's row: clear the message speed, set the music volume |
| `MENU_KNOB_MOVING` 0x0200 | the knob moves to its new stop |
| `MENU_STICK_HANDLED` 0x0400 | the environment page took the stick's push: no other until it returns |
| `MENU_SLIDERS` 0x0800 | the sliders are being set (A) |
| `MENU_TURN_BACK` 0x1000 | with `MENU_TURNING_PAGE`: the turn goes to the previous page |
| `MENU_TURNING_PAGE` 0x2000 | a page turns |
| `MENU_SAVE` 0x4000 | the save pages, with the save mode (`SAVE_MODE_`) |
| `MENU_OPEN` 0x8000 | the menu stays open |

## The Map page

`DrawMapPage` shows one of ten files: a region map (`map_image_0` to `map_image_5`, 244 x 185 pixels) or a word card,
the name of a place no region map shows (`map_card_jp_6` to `map_card_jp_9`: アクア島, レノス湖, シェルウッド, 浮かぶ精霊院).
`MapCursorToWorld` picks it whenever a map loads: it walks `gMapLocationTable`'s (map, submap) pairs,
`LOCATION_NEXT_PICTURE` starting the next file and `LOCATION_NEXT_MARK` the file's next marker, to the pair of the map
and room Brian is in, and sets `gMapPageImageId` and `gMapPageMarker`; a place the table does not list gets the last
file, card 9. On a region map a blinking mark shows Brian's place: a town's marker (`gMapPageMarkers`), or his own
position (through `gMapPageScale` and `gMapPageOrigin`) where the table gives him none. There a cursor is drawn too: A
takes it up to move freely (`gMapFreeCursor`), and the compass points at it (`gCompassTargetX`, `gCompassTargetZ`).

Each file is a 256-colour RGBA16 palette and then its CI8 pixels, built from typed sources: a folder in
`assets/interface/map_page/`, with a `pal.tlut.rgba16.png` and an `image.ci8.png` ([ASSETS.md](ASSETS.md)). DrawMapPage
loads the file it shows whole, by DMA, to the RAM its `gMapPageImages` row holds, and loads it again only when another
file is shown: it keeps the number of the file it loaded (`sLoadedMapImage`, a static nothing else reads or resets).

The ending and then the staff credits load their data over the same buffer (`event_blob_b` last). So in a game started
after the staff credits, a Map page that shows the file shown last before the ending trusts the number, and draws the
staff credits' data left there until another file is shown. This is the original game's behaviour. It was reproduced in
ares on the original ROM, where the new game's first Map page showed region map 0, as the last one before the ending had
(Memory hazards, below).

The row holds the file's link address (`map_image_0_VRAM` ...), and the tables name the file's pieces
(`gMapPageImage<n>Palette`, `gMapPageImage<n>Pixels`, `gMapPageCard<n>Palette`, `gMapPageCard<n>Pixels`;
`src/interface/start_menu.h`), so a file is loaded and drawn where it is linked.

| | A region map | A word card |
|---|---|---|
| its palette | `gMapPagePalettes[n]` | `gMapCardPalettes[n - 6]` |
| its pixels | 24 strips of 8 rows (`gMapPageStrips[n]`, `MAP_PAGE_IMAGE_STRIPS`), the last the 185th row alone: one strip is one texture load, and 8 rows of 244 pixels (each padded to 248 bytes) are 1,984 bytes of TMEM, inside the 2 KB a CI8 load has beside its palette | two halves, each one load (`gMapCardImages[n - 6][0]` and `[1]`), their sizes in `gMapCardSizes` (the width, the rows of each half) |
| its size | `MAP_PAGE_IMAGE_WIDTH` x `MAP_PAGE_IMAGE_HEIGHT`: constants of DrawMapPage's loads, shared by the six | data: 65 x 18, 65 x 19, 96 x 17, 99 x 18; no card uses its second half, and the game points `[1]` at the first |
| where | at 39, 29 | `gMapCardPositions` |

**The buffer.** The ten files share one buffer, linked at 0x801C0000 (`exclusive_ram_id: event_blob`), where the
ending's data (`gEventBlob`, [GAME_FLOW.md](GAME_FLOW.md)) loads at other times. The Start menu opens over a loaded map,
so the buffer must reach neither the map nor what is loaded above it. The linker asserts that each file lies at or above
`gEventBlob` (every map's RAM ceiling) and ends at or below `gFieldSharedBuffer`. That is field_shared's RAM, which maps
3, 5, 7 and 12 keep loaded; the region blocks and Brian's animation lie above it. Nothing else the game loads lies
between.

**Changing it:**
- **A file's pixels:** edit its `image.ci8.png` at the same size, with the palette's indices (the PNG's colours are a
  copy for viewing; the colours are the palette's, `pal.tlut.rgba16.png`), and keep it ([ASSETS.md](ASSETS.md)).
- **A card's size:** draw its PNG at the new size and set its row of `gMapCardSizes` (the width; the first half's rows,
  the second's), its second half's address in `gMapCardImages` (the pixels plus the width times the first half's rows)
  and its place in `gMapCardPositions` (`src/interface/start_menu.c`). Each half is one texture load: its rows, each
  padded to a multiple of 8 bytes, must fit 2,048 bytes; keep the second half's address 8-byte aligned (the width times
  the first half's rows a multiple of 8), as every image address the game sets is. Keep the PNG as an edited image
  ([ASSETS.md](ASSETS.md); a kept image may change size). The file grows in ROM, what follows it moves, and
  `gMapPageImages`' ROM words follow.
- **A region map's size:** the six share DrawMapPage's constants (`MAP_PAGE_IMAGE_WIDTH`, `MAP_PAGE_IMAGE_HEIGHT`,
  `MAP_PAGE_STRIP_ROWS`). A new size needs all six images and these changed together, and the page's frame with them
  (DrawMapPage's `DrawMenuSprite` calls). Another strip count needs `MAP_PAGE_IMAGE_STRIPS` too: a check in
  `src/interface/start_menu.c` stops the build while `MAP_PAGE_STRIPS` is not its 24. The cursor's limits (6 to 236, 6
  to 178) are numbers in DrawMapPage as well.
- **The buffer's address:** the ten files' `vram` in `eltail.jp.yaml`; every reference follows, and the asserts check
  the window and a 16-byte boundary for each file. The boundary matters: splat names each piece where the piece before
  it ends and then aligns the piece's bytes to 16, so a file linked at 0x801D0004 had its palette's name at 0x801D0004
  and its bytes at 0x801D0010 (the DMA and the texture loads also need 8-byte alignment).

**What was tested.** Two modified builds, each compared byte for byte with the original build (every changed byte
explained by the edit or by a reference that followed it) and run in the ares emulator. Card 6 resized to 81 x 26, the
word inside a frame, drawn in halves of 16 and 10 rows (its file grew by 0x3A0 bytes and the cards after it moved in
ROM): the Map page at map 12 shows the larger card, and every other screen is the original's. The ten files linked at
0x801D0000: every reference followed, DrawMapPage loaded each of the ten there (each shown in turn), and the Map page's
screens were the original's pixel for pixel. A region map of another size was not built (above).

## Message windows

`OpenMessageWindow(type)` takes the lines `gMessageLines` holds (copying 0x18 bytes of each: see the hazards) and places
the window by its type (`MESSAGE_WINDOW_`): `gWindowPlacements[type]` (`MESSAGE_WINDOW_LOWER` and `_UPPER`, for the
dialogue and the ending's pages; entries 2 and 3 hold placements no caller passes, and 4 to 7 are zero, an inferred
length). `MESSAGE_WINDOW_CHOICE` is the choice box `gChoiceBoxSize`, which the choice code sizes from its lines (height
lines x 13 + 12, width the longest x 10 + 24).

`MESSAGE_WINDOW_SAVE_TEXT` and `_SAVE_CHOICE` are the save menu's (`MESSAGE_SAVE_MENU_CHOICE`): the first a text window
(`MESSAGE_CHOICE` cleared) whose question would open the second, a choice box whose answer would go to
`gSavePromptChoice`; the open skips the name, text, lines, type, position, size and typing delay, though it sets the
place. No call passes the first, and the second is passed only for a window that has the flag already, so the game never
opens one: the save pages draw their own Yes / No.

The window's character delay starts at `gTextSpeedFactors[0] + gMessageSpeed` (`gTextSpeedFactors` = -1, 0, 1, 2, 4, 8,
16, 30); the codes 0xE1 to 0xE8 in a text set it to `gTextSpeedFactors[c & 7]` times the message speed (no text of the
game holds one). `DrawDialogueBox` draws the window from the box textures and animates the "more text" quill
(`gQuillLift`, `gQuillWidth`, `gQuillShift`). An inn's Yes / No (npc_enemy.c, `NPC_TALK_INN`) points the two lines at
`gSaveChoiceYes` and `gSaveChoiceNo` and sets `GAME_STATE_INN_CHOICE`.

On screen a message is one window of 252 x 68 pixels, from x 34 and from y 20 (the upper place) or y 148 (the lower).
The box is opaque: one tile repeated over it, a dark line round it, and a shadow two pixels wide at its right and lower
sides. (`DrawMessageBox` sets an environment alpha of 204 for it, which its opaque mode ignores.) It opens with a short
animation at its place. When the message has a name, the "Name" label and the speaker's name stand at its top
(`gSpeakerName`, copied into the window), and the text starts lower. The text is typed in a character at a time, with a
typing sound.

The window shows its text a screenful at a time. `PageMessage` fills the window's `page` buffer with up to (height - 20)
/ 13 rows of up to (width - 20) / 10 + 1 characters, 3 rows of 24 at the dialogue's two places. A screenful ends at an
0xF0 that follows a character, or when its rows are full. A quill then moves at the window's lower right until A or Z is
pressed, and the window clears and the text goes on in it (in the frame of the press the window is empty and the quill
still there: seen). A or Z while a screenful is typing shows the rest of it at once (at message speed 0 each screenful
shows whole). After the text's end, A or Z closes the window with a short animation.

A text with the choice code (0xF2, `TEXT_CHOICE`, `\e` in the source text) asks a question. When the code is typed, a
choice box (`MESSAGE_WINDOW_CHOICE`), sized from the lines that `gMessageLines` holds, opens in front of the window. The
stick moves its quill, and A or Z keeps the answer in `gMessageChoice`. The asking window, the front one again, then
closes by itself at its end (the inns' Yes / No: `NPC_TALK_INN` points the two lines at `gSaveChoiceYes` and
`gSaveChoiceNo`). The code also tests the stick held (`IsStickHeld`), but only while `gControllerConnected` is nonzero,
and it never is: the boot entry's `.bss` clear zeroes it and the ROM's one store to it writes 0, so the stick never
closes a window.

The close happens in the frame's drawing: `DrawDialogueBox`, which `BuildFrame` calls while `GAME_STATE_MESSAGE` is set,
frees the window and counts `gMessageWindowsOpen` down. The field's logic waits for that count: a boss's battle starts,
and control comes back after a message or a pickup, only once it is 0 ([VIEW.md](VIEW.md), Higher frame rates). The
ending opens one window for each of its text records ([PRESENTATION.md](PRESENTATION.md#the-endings-scenes)).

### A window's state

Each window's word (`Message.flags`; `MESSAGE_` in `src/interface/interface_types.h`) holds its place and its state.
Only `src/interface/message.c` reads or writes the windows; other units open one (`OpenMessageWindow`), reset them all
(`ResetMessageWindows`, with `gMessageWindowsOpen = 0`: `src/system/main.c`, `src/cutscenes/ending_text.c`,
`src/cutscenes/staff_credits.c`), wait on `gMessageWindowsOpen`, and read `gMessageChoice` (`StartNPCTalk` sets it to -1
before an inn's question).
- **The place** (bits 0-2): 1 to 4, the draw order (not the place on screen), 4 the front, drawn last; 0 a free slot. An
  open puts the new window at 4 and moves every open one back a place (none past 1; each that moves loses
  `MESSAGE_FRONT`); a close moves every other placed window forward one, and the one that reaches 4 is the front window
  again. A window opened during another's closing frames is already at 4 and goes past it at that close, out of the
  drawing order for good; no flow in the game opens one then.
- **A window's life:** `MESSAGE_OPENING` (10 drawn frames), then `MESSAGE_OPEN`, `MESSAGE_FRONT` and
  `MESSAGE_TEXT_LEFT`: typing (`MESSAGE_SKIP` once A or Z is pressed), a full page waiting (`MESSAGE_PAGE_FULL`), then
  the last page (`MESSAGE_LAST_PAGE`, `MESSAGE_TEXT_LEFT` cleared). A or Z then sets `MESSAGE_CLOSING` (8 drawn frames),
  after which the word is 0, the slot free and `gMessageWindowsOpen` one less. A choice box (`MESSAGE_CHOICE`) has no
  pages: as the front window it takes the stick and A or Z. The asking window carries `MESSAGE_CLOSE_AFTER_CHOICE` until
  it closes.
- **Only the front window acts:** it types, pages and takes the buttons. Every step after the open runs in the frame's
  drawing (`DrawDialogueBox`, which `BuildFrame` calls while `GAME_STATE_MESSAGE` is set): a port that skips or repeats
  the drawing changes the windows' timing ([VIEW.md](VIEW.md)).
- **Control comes back two frames after a talk or a pick-up closes:** the close ends in frame N's drawing; in frame N+1
  Brian's field step still discards the stick (the bit is set), then clears `GAME_STATE_MESSAGE`, `gMessageWindowsOpen`
  being 0; he moves from frame N+2. After a sign, `BrianState_FaceAndMessage` adds a wait of 8 frames (2 with
  `SIGN_NO_POSE`).
- **Four windows at most:** an open with all four open moves each back a place (as above) and opens none (it returns
  -1). The game opens two at most, a question and its choice box.
- **An open takes the first slot whose window is not `MESSAGE_OPEN`,** a window still opening included. So a second open
  within the first's 10 opening frames takes its slot again, or a lower free one, which leaves two windows at place 4,
  one of them never animated. Either way `gMessageWindowsOpen` is counted twice: it never returns to 0, and control does
  not come back. The game opens one window per message (every caller is guarded: by `GAME_STATE_MESSAGE`, by the count,
  or by a state entered once per talk), and the choice box only once its question window is open.
- **The typing acts on 0xF0, 0xF2 and 0xFF only at the start of a step:** each step types one byte, and a code other
  than these three (a row select, palette, font, spacing, new line or speed code) carries its step on, typing every byte
  after it without its case up to the next glyph. A page starts typing at its second byte: the first page at the text's
  second, each later page at the second of the codes the page pass carries (the font code, in the original's texts), so
  a later page's first step always carries on to its first glyph. So an end (0xFF), page (0xF0) or question (0xF2) code
  is acted on only when a step starts at it: after a glyph, or after one of the three (the inns' questions end
  `0xF2 0xFF`), and not before a later page's first glyph. The skip (A or Z) stops at any of the three, whatever
  precedes it. What a passed-over code does:
  - an end: a page that is full there still ends (`PageMessage` sets the last page when the held byte is the end);
    otherwise the typing runs on past the text, unseen (a page is laid out only up to the buffer's first 0xFF), with the
    typing sound each step, until it types an end at a step's start; A or Z during that run starts the skip there, which
    can stop on a page code of the bytes that follow and show them as the next page;
  - a page code. Once a glyph is on the page, `PageMessage` still ends the page there, and the step has typed on past
    the code and the next glyph. The next page starts after them, so that glyph is lost, with any new line or speed code
    before it, unless the rows were full there: then the page breaks at the code itself. With no glyph on the page yet,
    `PageMessage` ignores the code;
  - a question: no choice box opens from the typing.

  Of the original's texts (every NPC record's, the signs, the opening speech, the boss scenes, the ending's pages and
  the pick-up messages), 11 page codes in 10 texts stand at a later page's start, passed over to no effect, and no
  question is passed over. One end runs on: the blank text of map 34 room 1's NPC (record 1: `0xA0 0xC0 0xFF`), in a
  room no play reaches (the one door into it lies within the last boss's scene radius, and the ending loads its own
  scenes). Measured in ares on the original ROM, with Brian put in that room: 95 frames of the typing sound after the
  blank window shows, and A six frames in, then A again, types a page of the next text in the bank. Two texts end on a
  new line at a full page, map 16 room 14's item NPC (record 11) and sign 13: measured, they end normally. A text's end,
  page and question codes therefore want a glyph (or one of the three) before them, and not a page's start
  ([TEXT.md](TEXT.md)).
- **A page's codes, partly carried over:** when A or Z passes a full page, the window scans back from the held byte for
  the last row select (0x80-0x9F), font or spacing (0xC0-0xDF) and palette code (0xA0-0xAF), writing each one it finds
  over the text's first bytes as it goes, then the rest of the text after them. The first code found, usually the row
  select, overwrites the text's first byte, where every original text keeps its palette code, before the scan reads it:
  the next page starts with the row and font codes, and with no palette code unless one comes later in the text. The
  original's texts show no difference: those that run past one page (the NPC records', the boss scenes', the ending's
  and the opening speech) show a name drawn before the page, and every name begins with palette 0's code, 0xA0; the
  windows with no name, the signs' and the pick-up messages', hold texts that fit one page [static]. A text over two
  pages in a window without a name, or in another palette, would change colour after its first page.
- **What the code has but the game never reaches:**
  - `DrawDialogueBox`'s own clear of `GAME_STATE_MESSAGE` (`open <= 0`): it counts the placed windows before the close,
    the closing one among them. The field code clears the bit.
  - Closing a second window together with a save-menu choice: the test reads the closing window's word after the close
    has set it to 0.
  - The save menu's choice (`MESSAGE_SAVE_MENU_CHOICE`, above), and `FindMessageWindow`, which no code calls.
    `Message.type` holds the window's type (0 to 3, or 0x80 for a choice box), which only that function reads.
  - The typing's own page break (`case TEXT_PAGE`): it needs a step typed earlier in the same frame by another window,
    and one window types; `PageMessage` breaks the page instead.
  - `MESSAGE_BEHIND`, set when a newer window opens in front and cleared back in front, which nothing reads.

## The save pages

The texts and their tables (the textrecords unit; every text named by what it says):

- `gSaveMessageTexts` and `gSaveMessageBoxes`, by `gSaveMessage`: the five progress messages (checking the Controller
  Pak, loading, saving, erasing, repairing).
- `gSaveModePromptTexts` (the save mode, after an inn's rest) and `gTitleModePromptTexts` (the title's load and erase
  modes), by `gSavePrompt`, with `gSavePromptBoxes`: entries 0 to 3 are the choice labels (Repair, Reconnect, Yes, No),
  drawn in every mode; 4 to 24 the prompts. The two tables differ only in prompts 6, 7 and 18, which point at separate
  copies of the same texts. Prompts 9 and 10 share one text; prompts 16 and 19 hold only the codes a text starts with.
  One text no table names (`gSavePromptNoEltaleDataUnused`) is prompt 9's with another last sentence.
- `gYesNoQuillPositions`: the quill's places, `[gSavePromptChoice]` in the Yes / No box and `[gSavePromptChoice + 2]` in
  the Repair / Reconnect box.
- `gSavePlaceNames`: the save list's 17 place names, by the place `DrawSaveList` derives from a save's map and room; the
  table's last two entries are NULL.

What a save holds, the list, loads and deletes: [SAVE.md](SAVE.md).

## The HUD

`DrawHUD` and its parts in `src/interface/hud_items.c`: the HP and MP gauge (`DrawHPMPGauge`), the spirit counters
(`DrawSpiritCounters`, `gSpiritGlowBits`), the compass (`DrawCompass`), the spell cross and banner (`DrawSpellCross`,
`DrawSpellBanner`, `gSpellCrossFlashPos`, `gElementColours`), the spirit gain window (`SpiritGainWindow`,
`gSpiritGainFlashPos`, `gSpiritMaxBits`; the window also adds the chosen spirit and ends itself, gameplay in the HUD's
drawing: [VIEW.md](VIEW.md), Higher frame rates), the markers (the talk and the enemy marker over their targets; the
spirit's, the object's and the sign's over Brian), the escape label, the monsters' status icons and effects
(`UpdateStatusVisuals`, `DrawMonsterStatusIcons`: `gStatusIconBits`, `gStatusFxBits`, the bank's `gStatusIcons`,
`gStatusFxModels`, `gStatusFxDefs`), the monster card, the MISS icon, the spell labels (`DrawSpellLabel`:
`gUnlearnedSpellName`, つかえません in the HUD font, for a spell not learned yet; `gSpellLabelColours` by availability), and
the HUD font (`DrawHUDText`, its palette `gHudFontPalettes[colour]`).

`ResetHUD` clears the freeze flags, the 2D offset and the clip rectangle (`gClipLeft`..`gClipBottom`, which
`DrawClippedTexRect` and `DrawTexturePart` keep to). The frame draws the HUD unless `GAME_STATE_UNSET_4000` is set,
which no code does, or once the last boss is beaten (`gFieldMode == FIELD_MODE_LAST_BOSS`, set by `OnBossDefeated`; the
field's countdown then leads to the ending).

**Where its parts stand, when they show and how they move.** `DrawHUD` runs after the message windows, and would lie
over them. It does not, because the gauges leave the screen while a message is open:

| Part | Where (its top left, of 320 x 240) | Shown | Movement |
|---|---|---|---|
| the HP and MP frame | 28, 24 | always, but for the save pages and a respawn | slides off to the left as a message opens: t² x 150 / 144 pixels, with t from 0 to 12, one a frame (`gItemBarSlide`); slides back when it closes |
| its two bars | in the frame | with it | 56 pixels when full; each frame a bar goes half of the way to its new length |
| the four spirits and their counts | 28, 198, each 22 further on | with the frame | slides with it, t² x 200 / 144 |
| the compass | 260, 24 | on towns', fields' and dungeons' maps; not in a battle, under a message, or in a room with `SUBMAP_NO_EXIT` | the dial turns by the camera's yaw, the arrow stands still. In the six fields that the region maps are drawn of (2.0, 3.0, 5.0, 7.0, 9.0, 11.2) a small gem on the rim points to the place marked by the Map page's cursor, when that is more than 10 units away |
| the monster's card: its name, and once `STATUS_REVEALED` is set its full HP, attack, defence, agility and element | 181, 26 | for 60 frames from the start of a monster's turn | comes in from the right in its first 10: t² x 1.2 pixels, with t from 10 down to 0 |
| the spell's name | 105, 50 | while Brian's spell is being chosen, with the elements chosen so far, and for 30 frames from the press that casts it | comes in with the cross |
| the spell cross | 34, 140; its arms from there at 71, 0 (up), 0, 24 (left), 71, 49 (down) and 145, 24 (right) | while Brian's spell is being chosen | at the first press its arms slide in and fade in over 8 frames |
| the item bar (`ItemMenu`) | two boxes: 70, 127, 178 x 22 for up to eight icons; 72, 68, 173 x 54 for the name and the description | while R has it open; the scene behind it is darkened in six steps, by black at 112 of 255 | its cursor, the quill, and the arrows bob |
| the spirit window | 129, 72 | while a gained spirit is being given to one of the four elements | slides and fades in over 8 frames |
| the status marks, the escape label, the talk and enemy markers | over whom they belong to (the talk marker up and to the right from a point 14 units above the person's feet) | | follow that actor on the screen ([VIEW.md](VIEW.md), `WorldToScreen`) |
| the markers for a spirit, an object and a sign | **over Brian**, not over the thing | when he can take, open or read it | bob up and down |

## Items, end to end

Each item, what it does and every place it comes from: [WORLD.md](WORLD.md#items-chests-and-spirits).

- **The inventory**: `gInventory`, `INVENTORY_SIZE` (150) slots, each an `ITEM_` id (`src/interface/item_ids.h`) or
  `ITEM_NONE` (0xFF) for an empty one. The array has one byte more, the 151st, which `Inventory_Init` clears and the
  save keeps with the slots. `Inventory_Init` also reads the icons' two palettes (colour for the cursor's item, grey for
  the others) into `gInventoryPalette` (a RAM buffer right after the resident bank) and empties the eight-slot icon
  cache (`gVisibleInvItemIDs`, `gItemIconCache`).
- **Getting one**: `AddItemToInventory`, from a pickup (a map object's `item`), a monster's drop (`itemDrop`, listed in
  [MONSTERS.md](MONSTERS.md); the roll is [BATTLE.md](BATTLE.md)'s) or an NPC with `NPC_TALK_ITEM` (its `talkParam`,
  given while Brian holds none, `CountItem`). The game's data gives all 26: items 20 to 23 are bosses' drops
  (`gBossBaseData`'s `itemDrop`: bosses 0, 1, 2 and 4; a boss battle always rolls), 24 and 25 NPCs' gifts.
- **The limits on getting one**: a pickup needs slot 149 empty (`InventoryHasRoom`); a drop is refused when Brian holds
  3 of that item or 141 items (`DROP_SAME_ITEM_LIMIT`, `DROP_INVENTORY_LIMIT`; `UpdateBrian`, as the battle is won); a
  gift checks only that he holds none of its item, so a gift alone could take the 151st byte ([PORTING.md](PORTING.md)).

  The game's data never gets there. The most items Brian can hold at once is 142, if every source were taken in the best
  order and none used: 3 each of the 14 item types that monsters drop (items 0 to 13); the 88 map objects (items 0 to
  13), each opened once (`gObjectsOpened`, which a save keeps); the 4 bosses' drops (items 20 to 23); and the 8 items
  that only a gift gives (14 to 19, 24 and 25). A gift of an item that monsters also drop adds nothing past the
  drops' 3.

  At a full inventory a gift's item would go to the 151st byte. The counts, the item bar's list and the door keys walk
  only the 150 slots, so the NPC would give it again. But the bar's right-arrow test reads that byte at the last scroll
  (`gInventory[gItemScroll + 8]`), so an arrow would point at nothing; and a save keeps the byte.
- **The records**: `gItemData`, 25 of them (item ids 0 to 24; `ITEM_RECORD_COUNT`), `ItemData` {`canBeUsed`:
  `ITEM_USE_FIELD` 1, `ITEM_USE_BATTLE` 2, `ITEM_NOT_BOSS` 8; items 20 to 24 also carry 4, which no code reads; `type`:
  `ITEM_TYPE_NONE` 0, `ITEM_TYPE_HEAL` 1 (`itemArg1` HP, `itemArg2` MP), `ITEM_TYPE_WINGS` 2 (`itemArg1` the
  destination), `ITEM_TYPE_SPELL` 3 (`itemArg1` the spell, a `SPELL_` id: [SPELLS.md](SPELLS.md)); two fields no code
  reads}. The names and descriptions (`gItemNamePtrs`, `gItemDescriptionPtrs`, 26 each: `ITEM_COUNT`, the dialogue's
  encoding) and the icons (`item_icon_00` to `item_icon_31`, 16 x 16 CI8, 26 used) are by item id too. Slots 26 to 31
  hold zeros, and no item id the game's data gives reaches them (every pickup, drop and gift is 0 to 25): room for six
  more items' icons. An id of 32 or more would read past the icon block, into the text palettes. The two counts are
  `src/interface/interface_data.h`'s, and the generated tables check their rows against them when they build: a table of
  another length stops the build. A new item: [ADDING_CONTENT.md](ADDING_CONTENT.md).
- **The item bar** (`ItemMenu`, R): the items from `gItemScroll`, the cursor `gItemCursor`; an icon not in the cache is
  read from the ROM (`item_icon_palettes_ROM_START + 0x400 + id * 0x100`). A or Z uses the cursor's item.
- **Use**: `CheckIfItemUsable(id)` tests the record's use bit for the state (battle or field), then the type's check
  handler (`gItemCheckHandlers`: `NoEffectItem` never, `CheckIfHealingNeeded`, `CheckIfTeleportPossible`,
  `CheckIfSpellItemUsable`); a usable item starts Brian's use (`StartBrianUseItem`), whose state calls `UseItem(id)`,
  the type's use handler (`gItemUseHandlers`: `UseNoEffectItem`, `UseHealingItem`, `UseWings`, `UseSpellItem`). The call
  passes four arguments; each handler reads the two its prototype names (the table's entries are cast).
- **The Wings**: `gWingData[itemArg1]`, six destinations (map, submap, Brian's x, z and yaw).
- **The item lights**: `gItemEffectModels` and `gBaseItemLightRingData` (models, colours, flags, sizes) for
  `UseHealingItem` and `UseWings`.

## Changing the interface

- **Texts**: edit `assets/interface/save_menu/save_menu.strings.txt` or `assets/interface/items/items.strings.txt` (each
  text under its `@NAME`, in the encoding [TEXT.md](TEXT.md) describes), keep the change with
  `python3 tools/asset_patches.py save <file>`, rebuild: `tools/text_build.py` encodes the file into
  `build/include/strings/<name>.h`, each text the initializer of its array. A text may change length: the arrays after
  it move and every pointer to one follows (shown on a lengthened Yes: both prompt tables' entry 2 read the new text,
  the 66 names after it moved, every table entry still starts a text). In the resident bank too: what follows in the
  bank moves, and `gInventoryPalette` follows its end (below).
- **Images**: edit the PNG (same size; a CI8 or CI4 image keeps its palette's indices, the PNG's colours are for
  viewing) and keep it the same way. The Map page's word cards can change size too ([The Map page](#the-map-page)).
- **Records**: edit the textrecords C file (an item's use bits, type, arguments; a box; a table entry) and keep it.
- **A new item**: a record, a name, a description and an icon by its id, and item 25's record first
  ([ADDING_CONTENT.md](ADDING_CONTENT.md)).
- **Tables in C** (`src/interface/hud_items.c`, `src/interface/message.c`, `src/interface/start_menu.c`, ...): ordinary
  source.

<a id="what-an-items-record-moves"></a>

### What an item's record affects

An item's number is its place in four tables, and the number is also what everything else keeps: the inventory, a save,
a chest, a person's gift, a monster's drop, a door's key. So giving a number another meaning changes what an old save
holds, and what every one of those gives or asks for.

| Field | What it decides | What follows from it, and what to mind |
|---|---|---|
| `canBeUsed` | where it can be used: `ITEM_USE_FIELD`, `ITEM_USE_BATTLE`; `ITEM_NOT_BOSS` | the last is asked only of items that cast a spell (`CheckIfSpellItemUsable`). All 25 have one of the first two. In battle an item takes Brian's turn |
| `type` | what using it does (`gItemCheckHandlers`, `gItemUseHandlers`) | `ITEM_TYPE_NONE` is never usable, and is all that keeps the key items from being used: given another type they are, in the field, at once. The two tables have four rows and nothing checks the number |
| `itemArg1`, `itemArg2` | for `ITEM_TYPE_HEAL`, the HP and the MP given, refused while what it gives is full; for `ITEM_TYPE_WINGS`, a row of `gWingData` (six, not checked); for `ITEM_TYPE_SPELL`, the spell, element x 0x100 + index | a spell from an item cannot miss and costs nothing, but its power comes from Brian's spirits like any other ([SPELLS.md](SPELLS.md)). A spell meant for the field needs `ITEM_USE_FIELD` here; its own record is not asked |

**Where it can come from is not in its record.** Each source has a rule of its own: a chest waits until the 150th place
is free (`InventoryHasRoom`); a drop is refused when Brian has three of the kind or 141 items in all (`UpdateBrian`); a
person's gift asks only whether he has none (`StartNPCTalk`). The key items 20 to 23 are drops of bosses, so the second
rule can lose one for a Brian who carries too much ([GAME_FLOW.md](GAME_FLOW.md)); 24 and 25 are gifts.

**More than 150 items.** `INVENTORY_SIZE` (`src/interface/interface_types.h`) sets the number of slots. The array, the
code that fills, counts and walks it, the item bar and the doors' keys all take it from there. Two things do not follow
it:
- **The drops' limits.** `DROP_INVENTORY_LIMIT`, 141, is a number of its own, beside it. The other one,
  `DROP_SAME_ITEM_LIMIT`, decides how full the inventory can get at all: with 3 of a kind from the monsters, the game's
  data gives 142 items at the most ("The limits on getting one", above). For more, raise it too, or add chests and
  gifts.
- **The save.** `SaveData.inventory` (`src/interface/save_format.h`) stays 0x97 bytes, 150 items and the end byte,
  because the story flags stand right behind it: if it grew, every old save would be read wrongly. So a save holds only
  the first 0x97 slots of a larger inventory until the rest has a place. [SAVE.md](SAVE.md), "To save more", gives it
  one, in an example with 200 items. With fewer than 150 slots the build stops (`tools/save_format.py`): loading copies
  0x97 bytes whatever the array's length, and would write past its end.

### Limits of the windows and menus

- **A window with more than four rows.** Typing fills as many rows as the window's height gives (`PageMessage`). A or Z,
  which shows the rest of a page at once, ends the page after four rows' worth of characters, whatever the height
  (`DrawDialogueBox`), and so does the fastest text speed (`gMessageSpeed` 0), which always shows pages whole. So the
  same text breaks at another place. A taller window needs that number changed with its height. The game's windows have
  three rows.
- **A fifth page of the Start menu.** The page number is two bits of `gMenuState` (`MENU_PAGE`), and the next two are
  the save pages' mode (`SAVE_MODE_MASK`), so a page 4 would be read as page 0 in another mode. It needs a bit
  elsewhere. `TurnMenuPage` also names each page's two neighbours.

## Original and modified builds

The original build stays byte-identical. A modified build moves what follows any change of size, and the code's
references follow: in a modified build every reference into main and every ROM offset must move with what it names. What
does not follow:

- **The resident bank** grows into the 34,720 bytes below framebuffer 0 ([MEMORY.md](MEMORY.md)): it is built whole from
  typed sources, so a text, record or image of another size moves what follows it, every pointer follows, and
  `gInventoryPalette` follows the bank's end (shown on an item description given a longer second line). An image of the
  HUD's art from the font on can change size the same way; what states its size (its `HudImage` record, its list's load)
  is changed with it.
- **Item 25** has no record (below): a build that adds an item gives it one first
  ([ADDING_CONTENT.md](ADDING_CONTENT.md)).
- **The Map page's region maps** keep one size, DrawMapPage's; its cards can change size and its files can move ([The
  Map page](#the-map-page)).

## Memory hazards

Each of these was verified in this source. [CREDITS.md](../CREDITS.md) says where a lead came from.

| Hazard | The original | A modder or a port |
|---|---|---|
| `OpenMessageWindow` copies 0x18 bytes of every line; the inn's two choice lines are texts of 6 and 7 bytes, 8 apart (`gSaveChoiceYes`, `gSaveChoiceNo`, `src/actors/npc_enemy.c`) | reads past each, into the next text and the enemy action handlers; nothing after a text's end mark is drawn | a port with bounds faults: copy to the end mark, or pad the two texts to 24 bytes |
| item 25 (闇の牢獄のカギ, given by `gMap34Npcs[0]`) has no `ItemData` record | `gItemData[25]` reads the first item name's bytes: `canBeUsed` 0xA0C0, the name's `{pal 0}{font 0}`, has no use bit, so the item is never usable and the handler tables are never indexed with its `type` (0x9119) | a first name opening with other codes can make it usable and call through `gItemCheckHandlers[0x9119]`. Give it a record: an all-zero one has no use bit, so the item stays unusable as in the original. A modified build has the room: the bank grows into the bytes below framebuffer 0 and what follows the records moves ([ADDING_CONTENT.md](ADDING_CONTENT.md) adds it, with a new item 26). Or keep the first name's opening codes |
| `gFontMetrics` has one entry; `{font N}` sets `gFont` to any N below 16 | every font code in the game is `{font 0}` | a text with another font code reads its glyph sizes from what follows the table (16 bytes a font): fonts 1 to 7 from `gMenuRenderDL`, 8 from its end and `D_800617E8`, 9 and 10 from `D_800617E8` and the unit's pad, 11 to 14 from controller.c's note templates, 15 from `gBoxPalette` |
| ten sprite kinds point at 8-byte blocks | no `DrawMenuSprite` call passes them, nor `DrawMenuNumber` and `DrawMenuNumberZeros` (kinds 10 to 19 and 72 to 81) | drawing one reads the following blocks as pixels |
| `DrawMapPage` keeps the number of the Map page file it loaded (`sLoadedMapImage`); the ending and then the staff credits load their data over the same buffer (`event_blob_b` last), and nothing resets the number | in a game started after the staff credits, a Map page showing the file shown last before the ending draws what the staff credits left in the buffer (noise where the map should be), until another file is shown | reset the number when the ending loads its data (or load the file each time the Map page opens), or give the Map page a buffer the ending does not use |
| the save parts are written 0x18 bytes past their variables | as [SAVE.md](SAVE.md) states; the loads never read the tails | write the tails as zeros |

## For a port

[PORTING.md](PORTING.md) collects what crosses systems: the two routes, what a runtime or a native port must supply, and
the findings a port must handle.

- The 2D layer is texture rectangles on a 320 x 240 screen with colour-indexed art: a renderer needs TLUT lookup (CI8
  with 256 colours, CI4 with 16), the RDP's rectangle sampling (the window frame and the menu background tile; the HUD
  sheet is read in sub-rectangles) and the two render setups (`gMenuRenderDL`, `gHudRenderSetup`).
- The typed images and palettes are PNGs and the texts strings files in this source: a port can load them from there.
- The hazards above (the inn's copy, item 25, the font table) must be kept harmless.

## Limits

- The save pages' and the title menu's windows are named here by their functions; their layouts are in the code.
- Whether the item code is a unit of its own (a cut at ROM 0x25B20, between the HUD and `Inventory_Init`) is not
  settled: hud_items.c's .bss has 14 bytes no code names exactly where a unit's padding to 16 would fall, which favours
  the cut; the .data and .rodata fit either reading
  ([ARCHITECTURE.md](ARCHITECTURE.md#how-the-rom-shows-where-a-file-ended), "How the ROM shows where a file ended").
- Whether main's texts and tables, and the bank's item tail, are one unit each is not settled either: one unit fits the
  bytes, and IDO's rules also allow a split at any text that starts on a 16-byte boundary (11 in main's, 12 in the
  bank's, and after `gWingData`). One unit each is kept, the simplest reading.
