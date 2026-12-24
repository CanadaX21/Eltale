# The documentation

These pages document the content of Eltale Monsters, the implementation of each of its systems, and how to modify,
extend or port the game. The [project README](../README.md) introduces the project and its reconstruction status.

Eltale Monsters is a role-playing game. Brian, a young spirit tamer, collects spirits of four elements to learn spells.
Battles are turn-based and take place where Brian encounters an enemy. On each turn he can walk a short distance, then
attack with his staff, cast a spell or use an item. Unless he is fighting a boss, he can also escape by walking out of
the battle circle. The world is nearly the same as in *Quest 64*. [What differs from Quest
64](WORLD.md#what-differs-from-quest-64) lists the differences found in the two games' data.

<a id="ways-in"></a>

## Where to start

| Goal | Recommended reading |
|---|---|
| Learn the code | [`src/README.md`](../src/README.md) lists the systems and starting points for common changes. [Architecture](ARCHITECTURE.md) describes every file, and [game flow](GAME_FLOW.md) follows the game from power-on to the staff credits. Then choose one system and read its page alongside the source. [Saves](SAVE.md) is small and self-contained; [Battles](BATTLE.md) is the most extensive |
| Look up game content | [Monsters and bosses](MONSTERS.md), [spells](SPELLS.md), [the world](WORLD.md) and [its index](WORLD_INDEX.md) list the game's content with names, values and source records. The [asset index](CATALOGUE.md#the-index) finds the files of any of these, and everything that uses a file |
| Change something | [The game's data](ASSETS.md) explains how to edit a file and preserve the change. The "Changing ..." section of each system's page then describes the consequences. [Modifying models](MODELS.md) shows how to change a monster's colours and mesh |
| Add something | [Adding content](ADDING_CONTENT.md) for an NPC, an item or dialogue; [adding files](NEW_FILES.md) for code and images |
| Port the game | [Porting](PORTING.md) compares the two routes, recompiling the machine code and compiling the source, and what each must provide. [The platform](PLATFORM.md) lists the N64 services that the game uses. Each system's page has a section "For a port" |
| Read the data with a program | The [asset catalogue](CATALOGUE.md) for images and records, and its [index](CATALOGUE.md#the-index) for the relationships between files and game content; "The data, for tools" in [Monsters](MONSTERS.md), [Spells](SPELLS.md) and [the world](WORLD.md); `tools/save_format.json` for the save |
| Assess the evidence for a statement | [Methodology](METHODOLOGY.md#how-the-statements-in-these-pages-are-known) defines "read from the code", "counted", "measured" and "inferred". [Observing the original game](OBSERVING.md) repeats many of the measurements on your own copy |

## The pages

**Project overview**
- [Architecture](ARCHITECTURE.md): how the game runs, the contents of each source file, the files of each system, and a
  glossary
- [The game's flow](GAME_FLOW.md): its modes, its changes of place, the story's progress
- [Building the ROM](BUILDING.md): each step, building a modified game, updating to a newer version, and how to see that
  the ROM comes from this source
- [What is in the repository](REPOSITORY.md): the folders and files, and the purpose of each tool

**World and combat data**
- [The world](WORLD.md): the places and how they join, what opens the way and in which order, the people, the items, the
  chests and the spirits, and what differs from *Quest 64*
- [The world's index](WORLD_INDEX.md): every room of the 36 maps, and every character by name
- [Monsters and bosses](MONSTERS.md): the 67 monsters and 8 bosses, their moves, how they choose them and from where
  each can reach
- [Spells](SPELLS.md): the 77 spells, what each takes and does, how it flies and how far

**Gameplay**
- [Battles](BATTLE.md): turns, hits, damage, statuses, growth, the enemies' decisions
- [Movement and collision](MOVEMENT.md): floors, walls and doors, and Brian's step, frame by frame
- [Brian's model and animations](PLAYER.md): his files, and which state plays which animation
- [Maps](MAPS.md): what a map's data is, record by record, and how the game loads it
- [People](NPCS.md): the characters' files, what places a person, and what happens when one is spoken to

**Rendering and presentation**
- [The view](VIEW.md): the frame, the camera, the lights, the fog and the sky
- [Effects](EFFECTS.md): particles, flames, shadows, the marks of a battle
- [The interface](INTERFACE.md): the menus, the message windows, the HUD, the items from end to end
- [Text](TEXT.md): the two fonts, their encodings, the names in the game's Japanese
- [Sound and music](AUDIO.md): the driver, the songs, the sound effects and their scripts, the samples
- [The intro, the title, the ending and the credits](PRESENTATION.md): what the game shows outside play

**Storage and memory**
- [Saves and the Controller Pak](SAVE.md): what a save holds, how it is written, found and loaded
- [Memory](MEMORY.md): the RAM layout, when each region is in use, and how far it can grow
- [The ROM, block by block](ROM_MAP.md): the contents of each part of the ROM, and what loads it

**Data and tools**
- [The game's data](ASSETS.md): what the build writes from the ROM, how to change it and keep the change, what else a
  change affects
- [Modifying models](MODELS.md): how a model is stored and drawn, how to change its colours and its shape, and how to
  change a monster's size, collision radius and attack range
- [Adding content](ADDING_CONTENT.md): a new NPC who gives a new item, followed through every system
- [Adding files of your own](NEW_FILES.md): a C file, a picture, a block of the ROM; what a new map would need
- [The asset catalogue and the index](CATALOGUE.md): every file, picture and record with an identity that lasts, what
  belongs to which monster, person, map or spell, and who uses what

**Porting**
- [Porting](PORTING.md): recompiling the machine code, or compiling this source for another machine; the defects and
  assumptions a port meets
- [The platform](PLATFORM.md): which of the N64's services the game uses, and from where

**Verification**
- [Methodology](METHODOLOGY.md): what counts as a match, the exceptions, what the figures cover
- [Declarations, headers and the order of variables](DECLARATIONS.md): where each declaration lives, and why the order
  matters to the original compiler
- [Observing the original game](OBSERVING.md): an optional kit that runs it in an emulator and checks what these pages
  say

## How a page is laid out

Every page begins by describing its subject in the game. Where they apply, these sections follow:

- **Where to find the rest:** links to related subjects.
- **How it is known:** the evidence for the page's statements. Unless noted otherwise, a statement is read from the
  code.
- **Where it lives:** the functions, the data and the files.
- **Changing ...:** what to edit, and what else has to change with it.
- **For a port:** what has to be kept, and what may be replaced.
- **Limits:** what the page does not cover, and what is not known.
- **How this was checked:** where the game was run to test the page, and what it showed.
- **The data, for tools:** how to obtain the page's data as JSON, or which file a program should read.

A name in `code marks` is a name in the source: search the repository for it, or look it up in `symbol_addrs.txt`, which
has its address. Offsets are in hex. "The original" is the Japanese ROM as released. "The original build" is the output
of plain `./configure` and `ninja`, which is identical to that ROM. A build with changes is called a changed or modified
build.
