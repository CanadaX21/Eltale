#ifndef ACTORS_NPC_ENEMY_TABLES_H
#define ACTORS_NPC_ENEMY_TABLES_H

/* The enemies' and the people's tables: the monster sets, the bosses' effect scripts, the people's files, the opening
 * speech. (docs/BATTLE.md, docs/NPCS.md)
 * What src/actors/npc_enemy_tables.c gives the others, declared once for every file that uses it. */

#include "common.h"
#include "raw_data.h"

extern MonsterSet gMonsterSets[6];
extern BossFxEntry* gBossEffectScripts[20];   /* the boss effect scripts, by a boss action's low tag byte */
extern SpellAnimStage gEnemySpellEffects[22];   /* the enemies' effect stages: the boss scripts count them flat; SpawnEnemyLandingBurst takes 18-21 for a SpellAnimDef and reads its landing stage, 20 */
extern RomRange gNpcBlobs[7];   /* each area's NPC blob in ROM: its NPCs' models and names (LoadNPCArea loads it to gNpcFileBuffer) */

/* The file includes this text in its data (assets/text/opening_speech.textrecords.inc.c). The records writer reads this
   header too, so the generated file defines it with this type. */
extern u8 gOpeningSpeechText[];   /* the opening speech (SetupNPCs): opening_speech.textrecords.inc.c */
/* after npc_enemy_tables.c's opening speech (opening_speech.textrecords.inc.c), the compiler's pad to 4, then: */
extern RawByte gOpeningSpeechPad[];

#endif
