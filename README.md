# Eltale Monsters

*Eltale Monsters* (エルテイルモンスターズ) is the 1999 Japanese release of *Quest 64* for the Nintendo 64.

This repository contains a [matching decompilation](docs/METHODOLOGY.md#what-counts-as-a-match) of the game, along with
extensive [documentation](docs/README.md) of its mechanics, game data, assets and underlying systems.

You can explore the [source](src/README.md) and documentation directly on GitHub to understand how the game works, how
its systems interact and what happens when you change them. With your own copy of the original Japanese ROM, you can
rebuild the game byte for byte or modify its code and assets.

| What you want to do | What you need | Where to start |
|---|---|---|
| Learn how the game works, read its source code, or look up a place, monster or spell | A web browser | [The documentation](docs/README.md) and [the source by system](src/README.md) |
| View models and maps, or replace textures and colours | A web browser and your own Japanese ROM | [Eltale Asset Explorer](https://github.com/CanadaX21/Eltale-Asset-Explorer), a separate application |
| Modify the game's code, data or models | Linux or WSL 2, and your own Japanese ROM | [Building the ROM](#building-the-rom), then [changing a file](docs/ASSETS.md#changing-a-file-and-keeping-the-change) |

The repository contains source code, documentation and tools. It contains no ROM and none of the game's extracted asset
files. It is not a playable download, an English translation or a PC port. To build the game, you need x86-64 Linux, or
WSL 2 on Windows, and your own legally obtained copy of the original Japanese ROM.

<a id="where-to-start"></a>

## What you can do

| I want to… | Start here |
|---|---|
| Find the code of a system: audio, battles, the inventory, saves | [The source, by system](src/README.md) |
| Follow the game from startup to the ending | [Source architecture](docs/ARCHITECTURE.md) and [game flow](docs/GAME_FLOW.md) |
| Find a character, item or room | [World and progression](docs/WORLD.md) and the [room and character index](docs/WORLD_INDEX.md) |
| Compare the game's world with that of *Quest 64* | [What differs from Quest 64](docs/WORLD.md#what-differs-from-quest-64) |
| Understand who acts first in battle | [How a battle starts](docs/BATTLE.md#starting-a-battle) and [turn order](docs/BATTLE.md#turns) |
| Make a monster stronger or change an attack | [Editing monsters](docs/MONSTERS.md#changing-a-monster) and [editing spells](docs/SPELLS.md#changing-a-spell) |
| Change a room, dialogue, texture or song | [Maps](docs/MAPS.md#changing-a-map), [NPCs](docs/NPCS.md#changing-an-npc), [asset editing](docs/ASSETS.md#changing-a-file-and-keeping-the-change) and [audio](docs/AUDIO.md#changing-the-audio) |
| Change the colours or the shape of a model | [Modifying models](docs/MODELS.md) |
| Add an NPC who gives Brian a new item | [Adding content to the game](docs/ADDING_CONTENT.md) |
| Add a C file and display a new image on the HUD | [Adding new files](docs/NEW_FILES.md) |
| Find the files of a monster, a person, a map or a spell, and what else uses them | [The index](docs/CATALOGUE.md#the-index): `.venv/bin/python3 tools/asset_index.py find NAME` |
| Write a tool that reads the game's data | [Asset catalogue](docs/CATALOGUE.md) and [save format](docs/SAVE.md) |
| Investigate a port | [Porting considerations](docs/PORTING.md) and [N64 platform dependencies](docs/PLATFORM.md) |

<a id="changing-the-game"></a>

### Editing the game

The build extracts the game data from your ROM. Maps, monsters, spells and items become editable records. You can also
edit dialogue, images, music and sound effects. The [asset guide](docs/ASSETS.md) walks through an edit, explains how to
keep it when you extract the data again, and shows how to undo it.

Before changing a record, check [what else the change affects](docs/ASSETS.md#what-else-a-change-affects). For example,
an enemy's AI decides when to cast a spell. The spell's speed, lifetime and movement rules determine how far it travels.
If you change its speed, check whether the enemy can still hit Brian from the distances at which it chooses that spell.
The [monster](docs/MONSTERS.md) and [spell](docs/SPELLS.md) references describe how the AI selects attacks and how far
each spell can reach.

Code and data can grow within the game's memory limits. The linker updates references that use symbols when it moves the
corresponding code or data. Some records refer to other records by number. If you renumber a room, for example, you need
to update doors that refer to it. The build checks that sections fit in their assigned memory ranges.

The documentation identifies which changes the project has tested in emulators. Modified builds have yet to be tested on
original hardware or a flash cartridge.

## Example from the source

Why does Escape fail in a boss battle? The spell handler in [`src/battle/spells.c`](src/battle/spells.c) checks the
target and the battle state.

```c
void SpellEffect_Escape(SpellSlot* spell, MonsterBattleData* hit) {
    if (hit->transform.actorFlags & ACTOR_IS_ENEMY) {
        hit->transform.modelID = -1;
        gEnemyCount--;
        return;
    }
    if (!(gBattleState & BATTLE_BOSS)) {
        gBattleState |= BATTLE_ESCAPED;
        gPlayerState.stats->MPXP++;
        return;
    }
    Setup_MISS_Icon(hit);
}
```

When Escape targets Brian in a regular battle, the handler sets `BATTLE_ESCAPED` and increments `MPXP`, which
contributes to his magic point growth. In a boss battle, it displays **MISS** instead and leaves both values unchanged.

The first branch handles an enemy target. It sets the enemy's model ID to `-1` and decrements the enemy count. No enemy
in the original game has Escape in its move list. See [Battles](docs/BATTLE.md) for the rules that govern a turn.

<a id="status"></a>

## Reconstruction status

The default build reproduces the original Japanese ROM byte for byte. **All 530 tracked C functions match**, covering
224,616 bytes of compiled code. The count includes the game's own main-program functions, the SDK's sample scheduler and
the functions in six files of the SDK's library. The project tracks overlays and the remaining assembly separately.

| Component | Status |
|---|---|
| Main program | [530 of 530 tracked C functions match](docs/METHODOLOGY.md#what-the-figures-cover). The 80-byte boot entry remains in assembly. |
| Overlays | The title, intro, epilogue and Controller Pak manager have 72 of 79 functions in matching C. The default build uses assembly from your ROM for the other seven. Each also has a tested C implementation for the non-matching build. |
| SDK library assembly | The build extracts 83,664 bytes from your ROM, accounting for 27.1% of the main program's executable code. |
| Game data | The extraction tools cover all 36 maps, characters, monsters, bosses, spells, items, dialogue, images, animations, music and sound effects. |
| Original ROM SHA-1 | `4161b5c100ec82b0241b20ca8f81366e23564ccb` |

A byte match establishes that the reconstruction produces the same machine code with the original compiler. The original
developers could have written different C that compiles to those same bytes. Names, comments and explanations come from
analysis of the code and data, supplemented by observations of the running game. [Methodology](docs/METHODOLOGY.md)
explains how to interpret the evidence and where uncertainty remains.

<a id="quick-start"></a><a id="building"></a>

## Building the ROM

You need x86-64 Linux or WSL 2 on Windows, the [required packages](docs/BUILDING.md), and your own legally obtained copy
of the original Japanese ROM in big-endian `.z64` format. Install the packages first, then replace
`/path/to/your/rom.z64` below with the path to your file.

```sh
git clone --recursive https://github.com/CanadaX21/Eltale.git
cd Eltale
cp /path/to/your/rom.z64 baserom.jp.z64
tools/setup.sh          # fetches the compiler and the Python packages
./configure             # takes the game's data out of your ROM
ninja                   # prints: build/eltail.jp.z64: OK
python3 tools/verify.py # checks the figures above from your build
```

The ROM header spells the name `Eltail`, which is why that spelling appears in filenames such as `build/eltail.jp.z64`.

After you change the game's code or data, `ninja` normally ends with an error that contains the line
`build/eltail.jp.z64: FAILED`. This is expected: the ROM has been built and contains your change, but it is no longer
identical to the original. [Building a modified game](docs/BUILDING.md#building-a-modified-game) explains the remaining
step, and how to recognize a build that really failed.

The [build guide](docs/BUILDING.md) explains each step and how to verify the output. To move an existing copy to a newer
version, follow [Updating](docs/BUILDING.md#updating).

<a id="documentation"></a>

## The documentation

The [documentation index](docs/README.md) describes each page. For a specific question, start with the relevant system
below.

- **Project overview** — [Source by system](src/README.md), [architecture](docs/ARCHITECTURE.md), [game
  flow](docs/GAME_FLOW.md), [building and updating](docs/BUILDING.md), [repository layout](docs/REPOSITORY.md)
- **World and combat data** — [World](docs/WORLD.md) and [what differs from *Quest
  64*](docs/WORLD.md#what-differs-from-quest-64), [room and character index](docs/WORLD_INDEX.md), [monsters and
  bosses](docs/MONSTERS.md), [spells](docs/SPELLS.md)
- **Gameplay** — [Battles](docs/BATTLE.md), [movement and collision](docs/MOVEMENT.md), [Brian's model and
  animations](docs/PLAYER.md), [maps](docs/MAPS.md), [NPCs](docs/NPCS.md)
- **Rendering and presentation** — [Camera and rendering](docs/VIEW.md), [effects](docs/EFFECTS.md),
  [interface](docs/INTERFACE.md), [text](docs/TEXT.md), [audio](docs/AUDIO.md), [intro, title, ending and
  credits](docs/PRESENTATION.md)
- **Storage and memory** — [Saves and Controller Pak](docs/SAVE.md), [memory layout](docs/MEMORY.md), [ROM
  map](docs/ROM_MAP.md)
- **Data and tools** — [Editing assets](docs/ASSETS.md), [modifying models](docs/MODELS.md), [adding
  content](docs/ADDING_CONTENT.md), [adding files](docs/NEW_FILES.md), [asset catalogue and index](docs/CATALOGUE.md)
- **Porting** — [Porting considerations](docs/PORTING.md), [platform dependencies](docs/PLATFORM.md)
- **Verification** — [Methodology](docs/METHODOLOGY.md), [declarations and variable order](docs/DECLARATIONS.md),
  [observing the original game](docs/OBSERVING.md)

The optional [observation kit](docs/OBSERVING.md) runs the original game in ares so you can check documented behaviour
yourself. The [changelog](CHANGELOG.md) lists the changes in each published snapshot.

## Related projects

These projects are separate from this repository.

- [Eltale Asset Explorer](https://github.com/CanadaX21/Eltale-Asset-Explorer) is a browser application for exploring and
  modifying the game's assets. It requires only your own ROM. It displays every model with its animations and every
  room, and exports images, animations, models and rooms as PNG, GIF, glTF and OBJ files. You can also replace textures,
  change the colours in which the game draws them, and build a modified ROM. The textures that it exports have the same
  formats and folders as this project's `assets/`, so you can copy an edited texture into a build from this source.
- [Eltale Monsters: English Translation](https://github.com/CanadaX21/Eltale-English) is a patch that translates the
  game into English and modernizes its controls, camera and menus. It is applied to the original ROM and is not built
  from this source. This repository reconstructs and documents only the original Japanese game.

## Corrections

If you spot an error in the source, documentation or credits, please [open an
issue](https://github.com/CanadaX21/Eltale/issues). Include the file or section, what you expected and the evidence for
the correction. A source reference, a record value or steps to reproduce the behaviour in the game can all help. Reports
of unclear instructions are welcome too.

## Credits

The reconstruction builds on several community projects.

- Mallos31's [EM](https://github.com/Mallos31/EM) provided the initial ROM layout, build system and first matching
  functions.
- [Mallos31/Quest](https://github.com/Mallos31/Quest),
  [Rainchus/Quest64-Decomp](https://github.com/Rainchus/Quest64-Decomp) and EltaleLibrarian's fork contributed matching
  C and names for code shared with *Quest 64*.

[CREDITS.md](CREDITS.md) lists everyone whose work is used here, and what came from it. Thanks to the Quest 64 and
Eltale communities for sharing their research. The people credited did not take part in this project. Credit
acknowledges the work used here and implies no endorsement.

This is an AI-assisted project: Anthropic's Claude did most of the function matching, naming, documentation and tools,
under human direction and review. [Methodology](docs/METHODOLOGY.md#how-it-was-made) explains the process, and what it
means for how far you can rely on each kind of statement.

<a id="legal"></a>

## Rights and third-party material

This project is independent of Nintendo and the game's rights holders. The repository includes neither a ROM image nor
the game's extracted asset files. [Methodology](docs/METHODOLOGY.md#what-the-repository-holds-of-the-game) describes the
game material present in the source.

The project grants no repository-wide licence. The original game, prior community work and third-party components retain
their respective rights and terms. See [CREDITS.md](CREDITS.md) and the following notices.

- The setup script downloads Silicon Graphics' proprietary IDO compiler separately.
- The build uses 19 unmodified Nintendo 64 SDK headers in `include/2.0I` so a separate SDK installation is unnecessary.
  The headers retain their Silicon Graphics copyright notices and remain subject to their owners' terms. This project
  grants no rights to those headers.
- ZeldaRET's audio codec in `tools/vadpcm/codec` is provided under CC0 1.0. See `tools/vadpcm/PROVENANCE.md`.
