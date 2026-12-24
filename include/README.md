# Headers for the whole source

The types, constants and data declarations of each system are in that system's folder ([`src/`](../src/README.md)). This
folder contains the headers that do not belong to a single system.

| Header | Contents |
|---|---|
| `common.h` | what every C file includes first: it brings in the SDK, `game_types.h`, the types of every system and `bss_order.h`, and adds a few macros (`ARRAY_COUNT`) |
| `game_types.h` | vectors, matrices, colours, a block of the ROM: the types every system uses |
| `bss_order.h` | `BSS_ORDER_PAD`, which keeps the original's order of variables ([Declarations](../docs/DECLARATIONS.md)) |
| `segment_symbols.h` | where each block of the ROM begins and ends, as the linker defines it |
| `raw_data.h` | the types of extracted data that nothing is known to read |
| `macro.inc` | macros for the assembly |
| `2.0I/` | the Nintendo 64 SDK's headers, unmodified |
