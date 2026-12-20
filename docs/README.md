# The documentation

These pages describe Eltale Monsters as this source has it: what is in the game, how each part of it works, and what to
do to change it, add to it or run it somewhere else. [The front page](../README.md) says what the project is and how
complete it is.

## Ways in

| You want to | Go this way |
|---|---|
| get to know the code | [`src/README.md`](../src/README.md) names the systems and where common changes begin. [Architecture](ARCHITECTURE.md) maps every file, and [the game's flow](GAME_FLOW.md) follows it from power-on to the staff credits. Then take one system and read its page with its source beside it: [Saves](SAVE.md) is a small, complete one to begin with, [Battles](BATTLE.md) has the most in it |
| look something up | [Monsters and bosses](MONSTERS.md), [Spells](SPELLS.md), [the world](WORLD.md) and [its index](WORLD_INDEX.md): each thing the game has, with its name, its numbers and its place in the data. [The index](CATALOGUE.md#the-index) names the files of any of them, and what else uses a file |
| change something | [The game's data](ASSETS.md) says how a file is edited and the change kept. Then the section "Changing ..." on the page of the thing itself says what else moves with it |
| add something | [Adding across the systems](ADDING_CONTENT.md) for a person, an item or a line; [Adding files of your own](NEW_FILES.md) for code and pictures |
| run the game somewhere else | [Porting](PORTING.md) has the two routes and what each must supply, [the platform](PLATFORM.md) what the game asks of the N64; each system's page has a section "For a port" |
| read the data with a program | [The asset catalogue](CATALOGUE.md) for pictures and records, and its [index](CATALOGUE.md#the-index) for what belongs to what; "The data, for tools" in [Monsters](MONSTERS.md), [Spells](SPELLS.md) and [the world](WORLD.md); `tools/save_format.json` for the save |
| know whether to believe a statement | [Methodology](METHODOLOGY.md#how-the-statements-in-these-pages-are-known) says what the pages mean by "read from the code", "counted", "measured" and "inferred"; [Observing the original game](OBSERVING.md) runs many of the measurements on your own copy |

## The pages

**Project overview**
- [Architecture](ARCHITECTURE.md): how the game runs, what each source file holds, where each system lives, the words
  the source uses
- [The game's flow](GAME_FLOW.md): its modes, its changes of place, the story's progress
- [Building the ROM](BUILDING.md): each step, what to do when one fails, how to see that the ROM comes from this source
- [What is in the repository](REPOSITORY.md): the folders, the files, and what each tool is for

**World and combat data**
- [The world](WORLD.md): the places and how they join, what opens the way and in which order, the people, the items, the
  chests and the spirits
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
- [Memory](MEMORY.md): what is in RAM, where and when, and how far each region can grow
- [The ROM, block by block](ROM_MAP.md): where everything lies, and what loads it

**Data and tools**
- [The game's data](ASSETS.md): what the build writes from the ROM, how to change it and keep the change, what else a
  change affects
- [Adding across the systems](ADDING_CONTENT.md): a new person who gives a new item, followed through every system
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

Every page begins with what its subject is in the game. After that come, where the page has them:

- **Where to find the rest:** the neighbouring subjects, each with its page.
- **How it is known:** what the statements rest on. Where nothing is said, a statement is read from the code.
- **Where it lives:** the functions, the data and the files.
- **Changing ...:** what to edit, and what else has to change with it.
- **For a port:** what has to be kept, and what may be replaced.
- **Limits:** what the page does not cover, and what is not known.
- **How this was checked:** where the game was run to test the page, and what it showed.
- **The data, for tools:** the same as JSON, or the file a program should read.

A name in `code marks` is a name in the source: search the repository for it, or look it up in `symbol_addrs.txt`, which
has its address. Offsets are in hex. "The original" is the Japanese ROM as it was sold. "The original build" is what
plain `./configure` and `ninja` make of this source: that same ROM, byte for byte. A build with changes is called a
changed or modified build.
