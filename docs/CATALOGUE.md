# The asset catalogue and the index

[Documentation](README.md) · Data and tools

The build can generate a catalogue of the game's images, palettes and records, `build/eltail.jp.catalogue.json`. Tools
can use it to locate, convert or replace the game's art, or to read its records, without maintaining their own copy of
the definitions. Examples are an image editor, the asset extraction of a port, or a script for a mod. [Eltale Asset
Explorer](https://github.com/CanadaX21/Eltale-Asset-Explorer) uses it to display the game's models, textures and rooms.
It covers:
- every image and palette piece the project's definitions type;
- the images and palettes the project's own references find inside other pieces.

The few it does not reach are named under "Limits". For each asset it gives:
- an identity that does not change;
- where the original ROM had it;
- the source that defines it;
- where this build put it;
- every display list, function and table that uses it.

It also holds the records that a tool needs to find and read the game's data in the ROM a build wrote ("Records",
below):
- the layouts of the record types, from the project's C headers and checked by the compiler;
- every block (a segment of the configuration), with where the original ROM had it and where this build put it;
- the RAM layout's regions as this build placed them;
- the root tables that the game's code reads, with every word in them that holds an address and what it names.

And it holds an index of the game's content ([below](#the-index)):
- every file that `./configure` extracts, with what it uses and what uses it;
- the game's things (its monsters, bosses, people, maps, spells, items, songs and sounds, and Brian), each with its
  names, its files, its records and its relations to the others.

To look something up, search the index by name:

    .venv/bin/python3 tools/asset_index.py find were hare
    .venv/bin/python3 tools/asset_index.py uses assets/actors/people/shared/held_objects/tex_01.i4.png

The catalogue is generated from the project's definitions and the build, and is not edited by hand. It contains offsets,
sizes, formats, names and SHA-1 hashes, but no game data. A tool that uses it reads the data from the user's own ROM.

It also checks the definitions against the game's own loads, which the byte-identical build cannot do: a texture typed
in the wrong format still builds the original ROM, because the bytes are the same.

**On this page:** [Making it](#making-it) · [What an asset is](#what-an-asset-is) · [The five layers](#the-five-layers)
· [Identity](#identity) · [References](#references) · [Evidence and coverage](#evidence-and-coverage) ·
[Constraints](#constraints) · [Records](#records) · [The index](#the-index) · [The file](#the-file) · [Reading it from a
tool or a port](#reading-it-from-a-tool-or-a-port) · [Limits](#limits)

## Making it

    ./configure
    ninja -f catalogue.ninja build/eltail.jp.catalogue.json

`configure.py` writes `catalogue.ninja`, which includes `build.ninja`. Running it links the ELF if it must, then runs
`tools/asset_catalogue.py build` and, to add the index, `tools/asset_index.py build`.
- Plain `ninja` does not run it.
- Name the catalogue as the target, as above. `catalogue.ninja` includes `build.ninja`, so ninja would also build any
  default that `build.ninja` declares; where that default is the ROM's check, its SHA-1 step would run too and stop a
  modified build. With the target named, that step is not on its path, so it works on a modified build as well.
- It prints a summary and exits 1 when one of its own checks fails; the catalogue is written either way, with the
  problems listed in it. It comes after the build's own checks of what it describes: the layouts' compiler check
  (`build/catalogue_layouts.o`) and the RAM layout's (`build/memory_layout.ok`). A build that fails one of those gets no
  catalogue.

`.venv/bin/python3 tools/test_asset_catalogue.py` (after a build of the original ROM; the catalogue's tools read the
splat configuration with PyYAML, which the build's `.venv` holds) injects a fault for each check, in memory, and
requires the problem that names it:
- a definition the loads contradict, through a list load or a code load;
- each breach of the registry's and the accepted constraints' rules, and the choice of the version a registry is held
  to;
- an inconsistency in what the build wrote.

It also checks two regressions: a list that loads a texture's palette after its tile size, and a code word naming a
fixed address where a family is linked at a nominal one.

The records have their own. Before the catalogue, `catalogue.ninja` compiles the layouts' check
(`build/catalogue_layouts.c`, "Records"). And `.venv/bin/python3 tools/test_record_catalogue.py` injects a fault for
each of the records' checks and requires the problem that names it:
- the registry's rules;
- a block without an identity;
- a table that joins no symbol, or whose declared size is not the registry's;
- a table whose declared size is not its symbol's in the build (the compiled definition's own size: it sees a length
  that the count gets wrong even where the registry agrees);
- an address the build does not relocate;
- a parallel table not in the build;
- a member's offset the compiler does not give.

And the index has its own, `.venv/bin/python3 tools/test_asset_index.py`: answers known from the headers and the pages,
the index against itself and against the disk, and a fault for each rule of the identities and for each kind of load
that does not fit its picture.

## What an asset is

- **A typed asset** is an image or palette piece of `eltail.jp.yaml`: `rgba16`, `ci4tex`, `ci8tex`, `i4`, `i8` or `ia4`.
  A palette is an `rgba16` piece named `*.tlut.*`. The project extracts it as a picture into `assets/`. Or a PNG-backed
  array of a records unit (type `pngarray`; the unit's `images`, [ASSETS.md](ASSETS.md)): an array inside its unit's
  object (a C file's .data where the unit is included in it), found by its own name and checked to fit the room the
  build gives it; its picture is in `assets/` beside the records file. The Controller Pak manager's 54 are the case: the
  CPU draws them; the 35 its sprite records draw are checked by those records' sizes (`PakSprite`, a record rule), and
  their references are the sprite records' fields and the drawing code.
- **A located asset** is bytes the game loads as an image or palette inside a piece that is not one: a record file
  (`in-record`), a C unit's data (`in-code-data`) or a raw piece (`in-raw`). The catalogue finds them only through the
  project's own references, and never types them: they stay what the configuration says they are. Two kinds of reference
  locate one:
  - a load in one of its display lists;
  - a colour-indexed piece's palette field.

  Once one is found, the table and code words that name it are its references too, through a name the build defines with
  its bytes. A fixed address (an absolute name, as `undefined_syms_auto.txt` and `undefined_syms.jp.txt` define them)
  names what is there at run time. Where a family is linked at a nominal address, that is a buffer: `gInventoryPalette`
  sits at the day palettes' link address. So a word through a fixed address is no reference of a located asset, and
  neither is a display list's load through one: the HUD's `gItemIconGreyGfx` loads the inventory palette's second half,
  a run-time buffer.
- **One stored asset, several uses.** Where lists load a window of an image, draw it in another format or with another
  palette, those are references of the one asset, not further assets.

## The five layers

| Layer | In the catalogue | Changes when |
|---|---|---|
| Identity | `id`, such as `asset-02385` | never |
| Original-ROM provenance | `original`: its first byte and length in the original ROM, the SHA-1 of those bytes, and a typed texture's width and height (a palette's colours) as its piece defines them | never |
| Source | `source`: the segment, the piece, its type and file, its `symbol` and other `aliases`; for a located asset, its `offset` in its piece | the source is renamed or reorganised, a modified build's edit included: a located asset's `offset` moves when data grows inside its piece |
| Build location | `build`: its ROM offset in the ROM this build wrote, the address the build links it at (`vram`), its size and SHA-1, whether it `moved` and whether it `changed` | every modified build |
| Display name | `display_name`: null for now | (no naming scheme is chosen yet) |

**`vram` is a link address.** For most assets it is where the game reads them. Some files are copied by code before they
are drawn, and are linked at a fixed or nominal address that nothing links to:
- each sky file: LoadMap copies its palettes to gSkyPalettes and its textures to gSkyTexture;
- `day_palettes`, the maps' three day palettes: LoadMap copies them to gMapDayPalettes, which FadeMapPalette fades
  between; and `rotating_palette`, which it copies to gRotatingPalette;
- the font sheet and the text palettes;
- the item icons and their two palettes (the palettes go to gInventoryPalette).

Their `vram` is where the build links them, not where the game reads them. In the original layout, the sky files'
textures happen to be linked where they are copied, at gSkyTexture; a modified build that moves main's `.bss` separates
the two. The sky lists read the buffers, which `other_loads` names; code draws the font, the text palettes and the
icons.

## Identity

An identity is a name, not a place: `asset-` and five digits, given once and frozen in `tools/asset_ids.tsv`. It does
not encode an offset, an address, a symbol, a name or a path, so none of those can change it.

**Every extracted file has one,** and so has every located image. The kinds are `texture`, `palette`, `display-list`,
`vertices`, `records`, `text`, `table`, `sound`, `song` and `raw` (a binary piece). The catalogue's `assets` are the
images and palettes, with all that is said of them on this page; its `files` are all of them ([The index](#the-index)).
Your kept changes go by these identities too ([ASSETS.md](ASSETS.md#after-an-update-of-this-repository)).

**The join.** The registry's row joins an identity to its asset by the asset's first byte in the original ROM and its
kind. The row also states the asset's length there and the SHA-1 of those bytes.
- **A typed asset:** that first byte is the start of its piece in `eltail.jp.yaml`, which every build keeps.
- **A located asset:** it is the original address `symbol_addrs.txt` declares for the name the build gives its first
  byte. The name moves with the bytes in any build. `source.joined_by` says `symbol`. While the piece holding it still
  holds the original ROM's bytes, the declared address must be where the original layout puts the name, or the check
  reports it. Once the piece changed (data grown inside it), the name is what the join follows.
- **No name declared there:** the join falls back to the asset's offset in its piece (`joined_by: offset`). A modified
  build that changes the piece before it then breaks the join, and the check reports it.

**What every catalogue checks:**
- The identities are well formed, each given once, and run from `asset-00001` in order.
  - A row deleted, inserted, moved or renumbered stops the check.
- The rows end at the highest identity ever given, which the line `# highest identity given:` records.
  - A row removed from the end stops it.
  - `mint` gives new identities above that line only. The file alone cannot show a last row removed together with a
    lowered line: against git's history (below) that shows, and without it `mint` could give that identity again.
- Each row's bytes are the original ROM's (`baserom.jp.z64`), in any build.
- Every catalogued asset has exactly one active row, and no two active rows join one asset.
- An active row whose asset is gone stops the check.
- Where the repository's history is at hand (git), the registry is compared with the version it replaced. While a change
  is not committed, that is the last commit's. Once it is, it is the version before the commit that last changed the
  registry. So a change committed without a catalogue run is still checked by the next run, but only until the registry
  changes again: a later change, committed or not, moves the comparison on, and the earlier one is then the commits' own
  record. The comparison:
  - every row of that version must still be there;
  - its kind is unchanged;
  - a retired row stays retired;
  - its first byte, size and hash change only if its note names the old ones ("was 0x<first byte>, 0x<size> bytes");
  - the highest identity given does not go down.

  Without git, as in a copy, that comparison is skipped and the run says so. It compares with that one version: the
  changes before it are the commits' own record.

**To give new identities:** `.venv/bin/python3 tools/asset_files.py mint` appends a row for each extracted file without
one, after the highest identity given, and touches no other row; `.venv/bin/python3 tools/asset_catalogue.py mint` does
it for the images and palettes, located ones included. Neither gives one while a row is missing or out of its order.
`./configure` stops on a file without an identity, on an identity whose file is gone, on a row whose bytes are not the
original ROM's and on one that has another length than its file, and says what to write in the row
(`.venv/bin/python3 tools/asset_files.py check` says the same). Whether a located image is still where its row says,
only the catalogue can tell.

**What a change does to identities:**
- **Renaming** a symbol, a file or a piece, or putting the file into another folder: nothing.
- **Moving or resizing** an asset in a modified build (a kept change to its image, data that grows before it): nothing.
  `build` changes; `original` does not. A located asset joined through its symbol follows its bytes, and its
  `source.offset` follows them when data grows inside its piece. Its extent stays the one its identity was given: a load
  that now reads further stops the check ("a load now reaches …"), because it is a new use of the bytes after it.
- **Typing a located asset** (a piece of the configuration made at its first byte, of its kind): the join is the same,
  so it keeps its identity. If the piece's length differs from the extent the loads gave it, edit the row's `size` and
  `sha1` with "was 0x…, 0x… bytes" in its note.
- **Splitting a piece:** the part that keeps the first byte keeps the identity. Edit its row's `size` and `sha1`, noted
  the same way; `mint` gives the new part one.
- **Merging two pieces:** the absorbed piece's row is set to `retired`, its note naming the identity that survives. The
  survivor's row is edited as for a split.
- **Moving a piece's start** (a re-split that changes where the asset begins): if it is the same asset, edit the row's
  `rom`, `size` and `sha1` with "was 0x…, 0x… bytes" in its note. Otherwise retire it and mint.

**Names.** `source.symbol` is chosen in this order:
- for a typed asset:
  - the name `symbol_addrs.txt` declares at it, where the build defines that name at the piece;
  - otherwise a name `undefined_syms.jp.txt` gives it;
  - otherwise its piece's linker symbol;
- for a located asset, the name its join uses.

`source.aliases` holds the other names. No display names are assigned yet. Renaming never touches an identity: a tool
that keys its files by identity keeps them through any rename.

## References

Each reference names the asset it reads (`asset`), what uses it (`by`) and where (`in`, an object: the source `file` and
the `symbol` that holds the use, and for a display list the `command`, below).

### `list`

A display list the build holds. The lists are:
- the typed display lists (`*.gfx.inc.c`);
- the `Gfx` arrays of the record files and of the game's C;
- the record files' `RawGfx` arrays, lists the project keeps as raw words because nothing known draws them
  (`"raw": true`).

What a list reference gives:
- `command`: the index of the load's G_SETTIMG in its list.
- `offset` and `size`: the window the load reads.
- `load`: `block`, `tile` or `tlut`.
- `row_bytes`: a tile load's row.
- `drawn`: the format, depth and size its render tile draws.
- `palette`, for a colour-indexed draw: the palette that TMEM, the console's 4 KB of texture memory, holds at the first
  draw after the load (a triangle, a texture rectangle, a call to another list, or the list's end). Lists often load it
  after the texture's tile size and before the triangles, and it stays in TMEM for later textures of the same list. It
  is given as one of:
  - an asset and offset (`"alternate": true` when it is not the piece's own palette);
  - `{"inherited": true}`: nothing loaded it in this list, so the caller set it;
  - `{"unresolved": NAME}`: it came from a runtime buffer, NAME (the map palette `FadeMapPalette` writes).

Each list is read on its own: its tiles and palette entries are its own, and the lists it calls are not followed into.

### `code`

A function whose code names the asset (its relocation). `loads` gives:
- the texture-load macros of that function that name the asset, with their literal arguments (format, depth, width,
  height, the tile's rectangle, a palette's colours) and `null` for those it computes;
- or `"assembly"`, for a function the C still keeps as assembly;
- or `"no load macro"`, where the function uses the asset another way: a copy, a pointer it keeps, a load through a
  variable.

### `table`

A record or a data table whose word names the asset (a pointer field). A word in static data its object gives no symbol
is named `(unnamed .data at +0x…)` in its object, one name for each word. A unit's statics are symbols of its object
only where asm-processor post-processes the unit: a unit with a `GLOBAL_ASM` block, or one `configure.py` names in
`KEEP_STATICS`: `src/world/map_tables.c`, whose static display lists load assets, and `src/world/spirits.c`, whose
static particle template names its texture. A static list without a symbol is seen as a table.

**A parallel table.** Where the code draws a pointer table's entry k at the size another table's entry k gives, each
reference of the pointer table gives `entry` (k), `drawn` (the format, depth, width and height the code draws it at) and
`reaches` (the identities of the assets whose bytes that window covers).

Two such pairs of tables are known. `gMenuDigitTextures` and `gMenuSpriteSizes` are read at one index by the menu sprite
drawing (`src/interface/start_menu.c`), which draws CI 8-bit. The window frame's `gBoxTextureImages.tex` and
`gBoxTextures.e` are array members of two structs that `DrawBoxTexture` (`src/interface/message.c`) copies to the stack
and indexes there, drawn as CI 8-bit tiles. (`tools/record_catalogue.py`, `PARALLEL_TABLES`, names each pair and its
code, a struct's array member as `symbol.member`; the build checks that both tables are there.) An entry that starts in
no asset is a reference with `asset` null and `start`: the symbol, `rom` and `vram` where it begins.

Ten of the menu sheet's kinds start in no asset: each keeps 8 bytes of its own, a raw piece (`gMenuSprite02`, 03, 08,
09, 31, 52, 53, 62, 64, 65), and is drawn on past it: into the next kinds' pixels, where `reaches` names them (entry
65's 4 x 4 reaches none: its other 8 bytes are a raw piece too). No asset of their own owns those pixels: the view is
the window and the assets it reaches. The window frame's entry 3 (`gBoxEdgeTexture`) is an asset of 16 x 1 texels, of
which the code draws the first alone (1 x 1, stretched along the frame's edges); no load reads the 15 after it.

**The bytes a window reads that no asset holds** (`unheld`). A reference whose drawn window takes in bytes no asset
holds lists them: each span's `rom`, `size` and `sha1` in the build, in address order, so a tool can check a window
whole, as it checks an asset by its hash. Every view has some: kind 2's 16 x 16 window, its own 8 bytes, the end-command
word after them, kind 3's 8 bytes and the word after those (0x20), then the words after the two images it reaches (0x30
in all); material 33's, 0x108 (the 0x100-byte piece and the word after it). In the original no list load and no other
table entry reads bytes no asset holds.

**A record's selected texture.** Where the code loads a record's texture pointer in a shape that the same record's
fields give, each reference from those records gives `entry` (the record's index in its variable), `drawn` and
`reaches`, as a parallel table's does. A record whose texture starts in no asset is a reference with `asset` null and
`start`. (`tools/record_catalogue.py`, `SELECTED_TEXTURES`, names each variable, its type, the member, the rule and its
code.) Thirteen such variables are recorded:

- **The projectile materials,** `gProjModelDefs` (`SetProjectileTexture`, `src/graphics/effects.c`): I 8-bit with
  `PROJ_TEX_GREY`, else CI 8-bit; 16 x 16 with `PROJ_TEX_16`, else 32 x 32; frame 0. Material 33 starts in no asset: its
  texture, `gSpellBankRaw_15AB0`, is a raw piece of 0x100 bytes; its 32 x 32 CI 8-bit load reaches on past an end
  command into the texture after it (`gProjTex37`), and no effect model names material 33.
- **Seven dust templates,** whose `texFmt`, `texWidth` and `texHeight` `DrawDust` passes to `LoadDustTexture`
  (`src/graphics/dust.c`), whose switch gives the format: `gBurstTemplate` and `gBurstDustTemplate` (naming
  `gBurstTexture`), `gRunDustTemplate`, `gFadingPuffTemplate`, `gSparkleTemplate` (`SpawnSparkle`'s, which no code
  calls), `gDustEmitterTemplate`, and `gMapDustTemplate`, whose own texture is the map dust's first frame
  (`UpdateDustEmitter`, `src/world/map.c`, moves it on 0x400 bytes a frame). Three of them are function statics in
  `src/graphics/effects.c`, which the build's symbols keep because `configure.py` lists that file in `KEEP_STATICS`.
- **The Controller Pak menu's five sprite lists** (`gPakMenuScreenSprites`, `gPakMenuDialogWindow`,
  `gPakMenuDialogChoices`, `gPakMenuArrowUp`, `gPakMenuArrowDown`): `PakMenu_DrawSprites` draws each record with
  `PakMenu_DrawImage`'s mode 2 (`src/interface/pak_menu/pak_menu.c`), on the CPU into the menu's frame buffer: 4-bit
  pixels, two a byte, `w` x `h`, colour 0 left out. The up arrow's record draws 16 x 22 from a 16 x 15 image, so its
  last 7 rows are the down arrow image's first 7, its dot (a read past the end, accepted).

A record's format may differ from its asset's: materials 12 and 32 name the same texture, `gProjTex32`, the first
drawing it I 8-bit and the second CI 8-bit (its type, on palette 1); each reference says how it is drawn. Some record
draws each asset in its own type (`records()` checks it: an asset the records only ever draw otherwise is a wrong rule
or a wrong type).

### `alpha`: how a list's draws use a texture's alpha

A list's texture reference says how the draws that follow its load use the texture's alpha, from the RDP state the list
itself sets before them (the draws up to the list's next texture load). `alpha` lists the distinct uses, `render_modes`
the other modes' low words (the render mode), `combiners` the combiner commands, each `caller` where the list sets none:
- `blended`: FORCE_BL, and a blender cycle mixes the colour with the frame by A_IN, the combiner's alpha, which takes a
  texel's alpha (`G_RM_AA_ZB_XLU_SURF2`, `G_RM_AA_ZB_XLU_DECAL2`): a texel of alpha 0 shows what is behind it;
- `coverage`: CVG_X_ALPHA, the coverage multiplied by that alpha (`G_RM_AA_ZB_TEX_EDGE2`): a texel of alpha 0 is not
  drawn;
- `compare`: alpha compare on;
- `ignored`: none of these, or the combiner's alpha takes no texel: the texel's alpha changes nothing drawn;
- `caller`: the list leaves what decides it (the alpha compare, mostly) to the code or list that calls it;
- `elsewhere`: another list it calls draws with the texture, or no draw follows (a setup list);
- `undecided`: the rule does not settle it: a copy or fill cycle; one cycle whose two combiner cycles disagree about the
  texel; a render mode whose two blender cycles match, the cycle type left to the caller, read one way as one cycle and
  another as two; CVG_X_ALPHA without AA_EN; a blend by A_IN without IM_RD; alpha compare with ALPHA_CVG_SEL. None
  occurs in the original.

`blended` needs FORCE_BL, IM_RD and ALPHA_CVG_SEL clear (with it set, A_IN is the coverage, not the combiner's alpha);
`coverage` needs AA_EN. The rule reads the bits as the SDK's `gbi.h` defines them.

Two cycles where the list sets `G_CYC_2CYCLE`, or where its render mode's two blender cycles differ (`G_RM_FOG_SHADE_A`
before an `...2` mode); then the output alpha is cycle 1's, COMBINED being cycle 0's.

**What the callers set** (the code's, not the catalogue's): `BuildFrame` (`src/system/main.c`) starts each frame with
`gFrameSetupDL`, which sets alpha compare off (`G_AC_NONE`), then sets two-cycle mode. The sky, the map, Brian, the
NPCs, the map objects and the translucent models, the enemies and the boss draw before any list that turns alpha compare
on. Those lists are all drawn after them: `gMenuRenderDL` for the text and the menu sprites; the HUD's
`gHudRenderSetup`, `gSpiritFlashGfx` and `gSpiritGlowGfx`; the item menu's `gItemMenuSetupGfx` and `gItemTextSetupDL`;
the damage digits' `gDigitRenderSetup`. So for the world's lists, `caller` over an opaque render mode means `ignored`.
Of the 7,584 texture loads in lists, 284 are drawn with `coverage` and 64 `blended` (a few of them otherwise too; map
13's decals among the blended), 49 `elsewhere`, and nearly all the rest `caller` over opaque render modes of the world's
lists.

### `other_loads`

List loads that read no asset: a runtime buffer, or a fixed address.

## Evidence and coverage

`evidence` says what, in the build, reaches the asset:
- `list`, `raw list`, `code`, `table`: as above.
- `segment`: nothing names the asset itself, but code names the ROM address of its segment and copies the segment into
  RAM. Most such assets are drawn from that copy (the skies, the day palettes, the font); for the intro's
  `gIntroHolyMagicCenturyText` and its palette it means only that they are in the overlay the game loads, and nothing is
  known to draw them.
- `none`: nothing the build names reaches it. The item icons are the case today: the code computes their ROM addresses
  from the palettes' segment start and the item's number.

`not_known_drawn`, beside `evidence` on the assets that have it, says that nothing is known to draw the asset in the
original game, and why. Evidence is what the build names. So an asset can be named, or lie in a segment the game loads,
and still be drawn by nothing:
- a copy no code loads (the flames' palette copies after each kind's first);
- a texture only unused records name (five spell-bank textures only unused projectile materials name);
- art whose props no map places (the map dust's and the second dust's);
- art only an uncalled function draws (the framed-puff sparkle's four frames: nothing calls SpawnSparkle);
- a texture only display lists nothing plays load (40 in the NPC files, only the lists of animations the code never
  plays or of meshes no table names; 3 in the shared blocks, only meshes no table names);
- an image nothing names (the intro's `gIntroHolyMagicCenturyText` and its palette).

The list is `tools/asset_undrawn.tsv`, kept by hand with each row's reason; the check fails on a row that names no asset
of the build or gives no reason. A reason that begins "never drawn" goes further: every path that could draw the asset
was enumerated and none does (the 40 in the NPC files: [NPCS.md](NPCS.md), "Limits"). An asset without the field is
drawn, or not known either way.

`checked` says whether any load checks the definition: a list's load, a code load with literal arguments, or a table
entry a parallel table or a record draws at a size (the records are read before the constraints). A definition no load
checks (the summary counts them) is only as good as the reading that typed it.

`coverage` is `typed`, or where a located asset sits (`in-record`, `in-code-data`, `in-raw`).

## Constraints

A constraint is a use the definition does not describe:
- `reads-past-end`: a load reads past the asset's end;
- `drawn-as`: a load draws it in another format or depth;
- `row-width`: it is read with another row width: a tile load's image width; a block load's render line, or, where the
  typed row is under 8 bytes (one TMEM word holds it whatever its width), the render tile's width;
- `tlut-from-texture`: a palette is loaded from a texture;
- `tlut-past-end`: a palette load reads past a palette's end;
- `texture-from-palette`: a texture is loaded from a palette.

The game's own data has some; they are not errors once someone has looked.

**Accepting them.** `tools/asset_constraints.tsv` lists the accepted ones, each with its count and a note saying what it
is. The build's check fails on:
- a constraint that is not listed;
- a count that differs;
- a listed one it no longer finds.

`.venv/bin/python3 tools/asset_catalogue.py accept` rewrites the file from the build, keeping the notes of the rows it
keeps, so accepting is a reviewed edit.

**What it catches.** A definition error shows: a texture typed I4 that every list draws as CI4 would be `drawn-as CI4`
on every use, and a 32x64 texture typed 64x32 would show its row.

**Reads past an asset's end.** Such a load draws the bytes after the asset, so the check also requires those bytes to be
the original ROM's. An edit to the asset that follows, or a modified build that moves something else there, is reported:
that load would draw something else. For example, two people's lists read past the end of
`assets/actors/people/shared/held_objects/tex_01.i4.png` into `tex_02.i4.png`, so whoever recolours the second changes
them as well. The index names them (`read_past_by`, below).

**What it reports of a changed game** is for you to look at, not a fault of the catalogue: it is written all the same,
the index works, and the command's exit status is 1. This includes any edit to the bytes that one of the original's own
loads reads past the end of a picture. Look at the place that the message names. If what it shows there is what you
want, nothing needs doing. If it is a new use of an image that its definition does not describe, `accept` (above)
records it.

**A table entry drawn at a size** (a parallel table's or a record's) is checked as a list's load is: a format other than
its asset's type is `drawn-as`, a window past its end `reads-past-end`, and a width other than its picture's `row-width`
(not of a single row, where the width shows nothing).

**Pictures are held to their loads in every build.** The catalogue is made on request, but plain `ninja` runs the same
comparison before it writes the ROM (`tools/check_images.py`), and stops where a load does not fit its picture and is
not accepted here. [ASSETS.md](ASSETS.md#a-picture-of-another-size) says how to change a picture's size.

## Records

Beside the images and palettes, the catalogue holds the game's records as this build holds them. Each part is generated,
by `tools/record_catalogue.py` (asset_catalogue.py's `build` calls it):
- the layouts from the project's C headers (`tools/c_layout.py`, which lays them out as the game's compiler does),
  checked by that compiler;
- the addresses from the ELF and the link map;
- what an address word names from the build's relocations (the objects': the linked ELF keeps none);
- the regions from the RAM layout's definition (`tools/memory_layout.tsv`, [MEMORY.md](MEMORY.md)).

The blocks and the root tables get identities in `tools/record_ids.tsv`.

### `layouts`

One for each record type the root tables reach: their element types, and every type a member names, through pointers and
arrays. Also one for the element type of each of main's arrays declared without a length
(`extern SignObject gSigns[];`), whose count in `symbols` is the build's size over that element's: the types the
project's headers define, not the SDK's or a function pointer's typedef.
- `name`, `kind` (`struct` or `union`), `size`, `align` and `members`.
- Each member has `name`, `offset`, `size` and `kind`:
  - `scalar`, with `type`, `signed` and `float`;
  - `pointer`, with `to`: the pointed-to type as the C writes it;
  - `array`, with `count` and `of`;
  - `struct` or `union`, with `type`, or its own `members` when it has no name.
- `c` where C names the type by its tag (`struct EncounterSet`).
- `opaque`, with why, for a type the project's headers do not define (`Gfx`, the SDK's). A type the headers define that
  the layout reader cannot read (a bit field, an enum declared in place) is a problem, not opaque.

**The compiler's check.** `record_catalogue.py check-src` writes `build/catalogue_layouts.c`, and `catalogue.ninja`
compiles it as the game's units are compiled, before every catalogue.
- It holds one `switch (0) { case 0: case (fact): ; }` for each fact: each layout's size, each member's offset (the
  members of an unnamed member too: `Vec3f`'s `x`, `y`, `z`), each table's length.
- A fact the build's C contradicts makes the second label 0, a duplicate, and the compile stops.
- A negative array bound would be no such check: IDO 5.3 compiles it with a warning.

**Names.** A layout is keyed by its C type's name, as the source writes it, and its members by theirs. Names change when
the source changes them; no naming policy is chosen yet. A reader looks up the names it uses and stops when one is
missing, rather than guessing.

### `regions`

The RAM layout's regions ([MEMORY.md](MEMORY.md)) where this build's link put them:
- `name`, `start`, `end` (its largest occupant's end) and `bound`;
- `occupants`: the segments that share it, one at a time;
- `symbols`: the code's names for its start;
- `managed`, `live` (the game modes in which it holds what the game uses) and `loader`.

### `blocks`

Every top-level segment of `eltail.jp.yaml`:
- `id` and `segment`;
- `original`: its `rom`, `size` and `sha1` in the original ROM;
- `build`:
  - `rom` and `size` in the ROM this build wrote;
  - `vram` and `vram_end`, its link address;
  - `sha1`, `moved` and `changed`;
- `region`: the RAM layout's region it occupies, or null.

A block's link address is where the code reads it, except where the code copies it somewhere else first ("The five
layers", `vram`).

### `tables`

The root tables, which the game's code reads to reach a family's records. `tools/record_ids.tsv` lists them, each with
its family: `maps`, `npcs`, `monsters`, `bosses`, `skies` or `player`. For each:
- `id`, `family`, `symbol` and `what`;
- `header`: the header that declares it;
- `type` and `count`, from that declaration, and `element_size`. `count` is the elements of `type` the table holds: for
  an array of arrays the product of its bounds (none of the tables is one now). So `count` times `element_size` is the
  table's extent, the bytes `original` and `build` hash (the `count` of `symbols`, below, is a declaration's first
  bound);
- `original`, and `build` (`rom`, `vram`, `block`, `sha1`);
- `links`: every word of it the build relocates, in order:
  - `offset` in the table, `element`, and `member`: the member's path in the element's layout;
  - `target`: a block's edge (`block`, and `edge`: `rom_start`, `rom_end`, `vram` or `vram_end`), or a place (`block`,
    `offset` from its link address, `symbol`). Blocks share link addresses (every map links at one, the monster sets,
    NPC files and mode overlays at two, the boss files at one), so an address alone names no block: a place's block is
    the one whose output section defines the target, and the build checks that the block's ROM plus the offset is where
    the link put it;
  - the word's `value` in this build.

A pointer member whose word is not zero and that the build does not relocate is a problem: an address held as a number
does not follow a modified build. So is a nonzero word the build does not relocate in a member it relocates in the
table's other elements: an address held as a number in an integer member (`bossFile`'s ROM bounds are `s32`). The words
that are not addresses (counts, flags, sizes) are read through the layout, from the bytes at `build.rom`.

### `symbols`

The variables of main that a project header declares (main's data, read-only data and .bss), where this build put them:
`name`, `vram`, `rom` (null for .bss), `type` (the declared element type, a function pointer's included; an array of
arrays gives its innermost type) and `count` from the declaration (its first bound; an array declared without a length
takes the build's size over its element's), `size` (every bound's product times the element's size:
`u8 gFadeRamp[256][4]` is 0x400; a bound is a literal, a `#define` or a constant expression of them, as
`[6][MAP_PAGE_STRIPS]`; null where a bound is none of these, or the type is not laid out here), `header`, `bss`.

The catalogue's checks report two problems with them: a size that is not the build's own (the ELF symbol's), and an
array declared without a length whose element type the project's headers define but the catalogue did not lay out
(main's arrays are found through `symbol_addrs.txt`).

The buffers a loader copies the game's data into are among them: LoadMap's sky palettes, sky texture and day palettes
(`gSkyPalettes`, `gSkyTexture`, `gMapDayPalettes`), the palettes the map and sky lists load (`gMapPalette`,
`gFadingPalette`), `gRotatingPalette`.

### Identity

Blocks and tables have identities: `record-` and five digits, in `tools/record_ids.tsv`. The asset registry's rules
(above) hold for them:
- an identity is joined by its first byte in the original ROM and its kind (`block` or `table`);
- the registry is append-only;
- it is checked against the original ROM and against the version it replaced.

Two commands write it:
- `.venv/bin/python3 tools/record_catalogue.py mint` gives every block without one its row;
- `record_catalogue.py add-table SYMBOL FAMILY "WHAT"` adds a root table.

The registry's table rows are the inventory of the root tables.

## The index

The rest of the catalogue describes bytes: where an asset lies and what loads it. The index says what it is *for*. It
answers three questions without reading the source: what belongs to this thing, what does this file belong to, and who
else is affected if I change it.

**Asking it.** Each command is `.venv/bin/python3 tools/asset_index.py` with one of these, and first has ninja bring the
catalogue up to date.

| Ask | Answer |
|---|---|
| `find WORDS` | a thing or a file by its English or Japanese name, its constant or part of its path |
| `uses WHAT` | for a file, a record's name, the label of a text (`DLG_NPC_0C98`) or an identity: whose it is, what uses it, what it uses, the code that names it, the code that loads its block, and who reads on into it from the picture before |
| `show ID` | everything the index has on an identity, as JSON |

```
$ .venv/bin/python3 tools/asset_index.py find "dragon's potion"
Dragon's Potion (魔法の火酒): an item
  identity   entity-00333; in the C, ITEM_DRAGONS_POTION
  files      assets/interface/items/icons/ (1 of its own)
  record     assets/interface/items/items.textrecords.inc.c: gItemData, row ITEM_DRAGONS_POTION
  name       assets/interface/items/items.strings.txt: gItemName04
  found      23.25 a house; 24.2 Shamwood; 25.4 the pirate ship, inner cabin; 29.0 Boil Hole; 30.1, 30.15 Brannoch Castle; from Were Cat
  more       docs/INTERFACE.md, docs/WORLD.md
```

### `files`

One object for each extracted file:
- `id`, `path`, `kind`, `block` (the segment of the configuration it is in);
- `original` and `build`: its first byte and size in the original ROM and in this build's;
- `records`: the names in the C of what it holds;
- `uses`, `used_by`: the files it refers to and the files that refer to it, by identity. These follow every reference in
  the data, including references from raw records that belong to animations the game never plays;
- `code`: the game's C that names something in it;
- `loaded_by`: the code that names its whole block to load it, as a sky's or an icon's is;
- `belongs_to`: the entities it is part of. These follow only what an entity's own played records use, so a file can
  have a `used_by` from an entity's animation file without belonging to that entity. A scrolling texture belongs to the
  maps whose models scroll it, although the code selects it through a table (`sTextures` in `DrawMapTranslucent`) and no
  map's display list names it;
- `read_past_by`: the few loads of the original that read past the end of the picture before it and into this file: the
  list's file, its `symbol`, how many `bytes` of this file, and the picture that it means to load (`past_the_end_of`).
  `raw` is true for a list that nothing is known to draw;
- `kept_as`: how `tools/asset_patches.py` keeps a change to it: `patch` (its changed lines), `whole`, or null for a
  binary piece or a song, which it does not keep.

### `entities`

One object for each thing. `kind` is `player`, `monster`, `boss`, `person`, `map`, `spell`, `item`, `song` or `sound`.
All have:
- `id`, and `told_by`: the record that tells it from all others;
- `name`: `ja` as the game spells it, `en`, and `en_source` (whether that is Quest 64's official name, this project's,
  or made from the constant or the place);
- `files`: what is its own, `shared_files`: what others use too, both by identity, and `folder`;
- `described_in`: the pages that explain it.

Each kind adds what it has:

| Field | Of | What it says |
|---|---|---|
| `game` | all but people and Brian | its constant in the C and its number, with its set where it has one |
| `records` | most | an object for each record: what it `holds` (`stats`, `moves`, `name`, ...), its `symbol` and its `file`, and for a row of a table the `row`, counted from 0, and the `row_name` where the row has one |
| `models` | those with a body | the table of its animations, and for each animation its number, parts, frames, file and, where the code says it, its role: standing, walking, hit, a move |
| `moves`, `met_in` | monsters; bosses have `met_in` | the spells and blows it has; the rooms where it can be met |
| `placed`, `says`, `gives` | people | an object for each place: the `room`, the spot, and the record that puts them there (`symbol`, `file`, `row`); the labels of their texts; the items they give |
| `places`, `rooms` | maps | the places it is, and its rooms |
| `found` | items | where it lies, who gives it or leaves it |
| `shows` | spells | the pictures that its stages draw |

### Where it comes from

Nothing of the index is written by hand but the identities. What leads to what is read from the linked program: every
address in every object file names its target. What belongs to a thing is what its own records reach, and what another
thing reaches too is shared. The names come from the game's strings, the headers' constants and `tools/world_names.tsv`,
the places from `tools/world.py`. So the index of a build that you changed tells of your game: a person whom you added
is in it, with the files you gave them.

### The identities of things

`tools/entity_ids.tsv` gives each thing `entity-` and five digits. The rules are those of the assets: rows are appended,
never renumbered, deleted or given to another thing, and every catalogue checks that. A row is joined to the thing by
the first byte, in the original ROM, of the record that tells it from all others: the record of its name or, where it
has none of its own there, another record that only it has (a boss's table of animations, a map's vertex run, a song, a
sound, the row of a boss's spell).

That join is the reason why the identity holds where a number would not. A monster's place in its set, an item's in its
table or a file's name may change; the record of its name is still that record. Its English name stays with it as well:
the row keeps the number that the thing had in the original, under which `tools/world_names.tsv` has the name. A thing
that you add has no such record in the original ROM, and its `id` is null: key it by `told_by`, the name of its own.

### What it does not say

- **What a file is used for where only a number says it.** A frame that the code finds by counting from another, or a
  palette that a setting picks, has no address that names it. Such a file shows the code that loads its block.
- **Whether something is seen.** `used_by` means that something leads there, not that a shipped room shows it. A file
  with no user is not proven unused either.
- **Which song plays where.** The maps' songs are in [AUDIO.md](AUDIO.md).

## The file

```
{
"catalogue": "...", "schema": 3, "original_rom_sha1": "4161b5c1...",
"summary": {...},
"assets": [ {"id", "kind", "coverage", "evidence", "checked", "original", "source", "build", "display_name",
             "format"}, ... ],
"references": [ {"asset", "by", "in", "offset", ...}, ... ],
"other_loads": [ [kind, file, list, command, what it reads], ... ],
"constraints": [ {"id", "constraint", "value", "count", "accepted", "note"}, ... ],
"layouts": [ {"name", "kind", "size", "align", "members"}, ... ],
"regions": [ {"name", "start", "end", "bound", "occupants", "symbols", "managed", "live", "loader"}, ... ],
"blocks": [ {"id", "segment", "original", "build", "region"}, ... ],
"tables": [ {"id", "family", "symbol", "header", "type", "count", "element_size", "original", "build", "what",
             "links"}, ... ],
"symbols": [ {"name", "vram", "rom", "type", "count", "size", "header", "bss"}, ... ],
"files": [ {"id", "path", "kind", "block", "original", "build", "records", "uses", "used_by", ...}, ... ],
"entities": [ {"id", "kind", "name", "told_by", "files", "shared_files", ...}, ... ],
"problems": [ ... ]
}
```

- **Value types.** Offsets, addresses and sizes are hexadecimal strings (`"0xAC78C8"`). Widths, heights, depths and
  counts are numbers. `null` where a value does not apply.
- **`format`** describes the asset as this build holds it: `fmt` (`RGBA`, `CI`, `IA`, `I`) and `bits`.
  - A typed texture adds its `width`, `height`, `row_bytes` and, if colour-indexed, its default `palette` by identity.
  - A palette adds its `colours`.
  - A located texture gives `fmt` and `bits` only (the depth its loads draw it with most): no definition gives it a
    width.
  - In a modified build that resized an asset, `format` is the new image. The original bytes' dimensions are in
    `original`.
- **Order.** Assets are in identity order, references by asset, then source. There is one object a line, so two
  catalogues compare line by line: an original build's and a modified one's differ only where something moved or
  changed.
- **`schema`** (3) changes when a field is renamed or changes meaning. It promises no more than that: the catalogue is
  the project's own, its form follows the project's needs and a field may be added at any time. A reader checks the
  schema it was written for.

## Reading it from a tool or a port

- **Check the ROM first.** The original ROM's SHA-1 is `original_rom_sha1`. Each asset's bytes in it are at
  `original.rom`, `original.size` long, with `original.sha1`, and a typed texture is `original.width` x
  `original.height` there. For the ROM a build wrote, use `build`.
- **Decode** by `format`. Find a colour-indexed texture's palette by its identity, and the alternates by its references.
- **Key** whatever you store by `id`, never by an offset, a symbol or a path: those change, the identity does not.
- **To show a user the game's content,** start at `entities` and follow `files` and `records`. To warn before a change,
  look at the file's `belongs_to` and `used_by`.
- **Respect the constraints** when you replace an asset: a load that reads past an asset's end reads the next one too.
- **Check a window whole.** A reference's `unheld` spans are the bytes its window reads that no asset holds, each with
  its hash in the build: a view's own bytes, the end-command words between the images it reaches.
- **Find a family's records from its root table.**
  - The table's `build.rom` and `type` give its bytes and their layout.
  - Its `links` say which words are addresses and what they name.
  - Map a link address to the ROM through the block the link names (`target.block`: where blocks share link addresses,
    the address alone does not say which): `rom = block.build.rom + (address - block.build.vram)`.
  - The layouts give no lengths: how many records stand at an address is told by a count beside it or by a rule of the
    data. For the maps [MAPS.md](MAPS.md#the-map-file) lists them all.
  - Follow the layouts' pointer members from there: an address in the link range of the block you are reading is in that
    block (a loaded file's pointers name its own records); another is in the block the game has there then (the regions'
    `occupants` and `live`).
- **A modified build has its own catalogue**, the one its build wrote. Read the tables, blocks and layouts from that
  catalogue, never from another build's: the addresses are the build's.

## Limits

- **Families.** Images, palettes, and the records of the root tables' families (maps, NPC files, monster sets, boss
  files, the resident bank's boss tables, the skies, and Brian's animation tables): their layouts, their blocks and the
  tables' address words. Display lists, vertex runs, audio and text are in the index as files, with their identities and
  their uses, but their formats are not described here: a list's and a run's are the SDK's, a sound's and a text's are
  on their pages. A record no root table leads to directly is reached by following the layouts' pointers from one that
  does.
- **Code facts are not in it.** Which maps also load `field_shared`, and what a loader copies where (LoadMap's sky
  palettes and textures), are the code's. A tool reads them from the code, or keeps them citing it.
- **Assets it does not reach.** A located asset is found only where the project's own references reach it. The images
  this leaves out are named:
  - The images code draws from addresses it computes:
    - a projectile material's frames after the first (`PROJ_TEX_FRAMES` and `_FRAMES_REPEAT`): frame k at its texture +
      k x size x size. The second holds frameMask + 1 frames, the first as many as the slot's age reaches, a count no
      record states;
    - the dust frames the code re-points: the framed-puff sparkle's `gFramedPuffTextures`, which `UpdateFramedPuff`
      points `gSparkleTemplate`'s dust at; the spirit sparkle's `gSparkleFrames` in `src/world/spirits.c`'s template;
      the map dust's frames after its first;
    - the windows a draw cuts out of an image by offsets (DrawTexturePart).
- **Join through an offset.** A located asset joined through its offset (no declared name at it) breaks its join when a
  modified build changes the piece before it. The check then reports it, rather than following it.
- **Static evidence.** Evidence is what the build names, not what a frame draws. A list's render state is recorded where
  the list sets it (`alpha`); what its caller sets is the code's.
