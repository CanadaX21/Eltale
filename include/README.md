# Shared headers

What no single module owns. A module's own header stands beside its C file in [`src/`](../src/README.md).

| Header | What it declares |
|---|---|
| `common.h` | what every C file has first: it brings in the SDK and the headers of the next three rows, and adds a few macros (`ARRAY_COUNT`) |
| `game_types.h`, `structs.h` | the types and constants the whole game shares, by subject; a spell's record (`SpellDef`) is in `structs.h` |
| `variables.h` | storage that no C file defines: fixed addresses, and data kept in assembly |
| `bss_order.h` | `BSS_ORDER_PAD`, which keeps the original's order of variables ([Declarations](../docs/DECLARATIONS.md)) |
| `ids.h` | the names of numbers: `MAP_DONDORAN`, `ITEM_FRESH_BREAD`, `SPELL_FIRE_BALL_1`, the monsters, the bosses. The songs and sounds are in `src/audio/sound_ids.h` |
| `save_format.h` | what a save on the Controller Pak holds, byte for byte ([Saves](../docs/SAVE.md)) |
| `map_format.h`, `scene2d.h`, `proj_material.h`, `spell_burst.h` | the formats of extracted data |
| `maps.h`, `npcs.h`, `monster_sets.h`, `boss_files.h`, `spell_bank.h`, `brian.h`, `dialogue.h`, `interface_data.h`, `title_data.h`, `epilogue_data.h`, `ending_data.h`, `staff_credits_data.h` | the records in the files that `./configure` writes to `assets/` from your ROM ([The game's data](../docs/ASSETS.md)) |
| `segment_symbols.h` | where each block of the ROM begins and ends, as the linker defines it |
| `raw_data.h`, `included_data.h`, `audiobank.h`, `macro.inc` | for the generated data and the assembly |
| `2.0I/` | the Nintendo 64 SDK's headers, unmodified |
