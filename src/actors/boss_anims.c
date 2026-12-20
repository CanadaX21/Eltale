/* The bosses' animation tables, their names, and the texts of the scenes before their fights. (docs/BATTLE.md,
 * docs/TEXT.md)
 * Part of the resident bank (at 0x8039ADB0 from boot), after gBossBaseData: the animation tables (twice), the
 * names (with a second copy of their table), then the scene texts it includes. */
#include "common.h"
#include "actors/boss_anims.h"
#include "actors/boss_data.h"

/* The same 8 animation tables as gBossAnimTables; no code reference to this copy was found. */
AnimEntry* gBossAnimTablesCopy[8] = {
    gSolvaringAnims,   /* Solvaring */
    gZelseAnims,   /* Zelse */
    gNeptyAnims,   /* Nepty */
    gSylphAnims,   /* Sylph */
    gFargoAnims,   /* Fargo */
    gGuiltyAnims,   /* Guilty */
    gBeigisAnims,   /* Beigis */
    gMammonAnims,   /* Mammon */
};

/* The bosses' names, which gBossNames points at: strings in the HUD font's encoding (text/hud_font.json), each
 * ended by 0xFF, the zero bytes after one padding to the next; in the bosses' order, as gBossAnimTables below.
 * gBossNames (in the texts' file this unit includes) names them. */
u8 gSolvaringName[8] = { 0x0E, 0x2A, 0x1A, 0x80, 0x29, 0x2E, 0xFF, 0x00 };   /* ソルバリン (Solvaring) */
u8 gZelseName[8] = { 0x0D, 0x80, 0x2A, 0x0C, 0xFF, 0x00, 0x00, 0x00 };   /* ゼルス (Zelse) */
u8 gNeptyName[8] = { 0x18, 0x1C, 0x81, 0x13, 0x31, 0x39, 0xFF, 0x00 };   /* ネプティー (Nepty) */
u8 gSylphName[4] = { 0x0B, 0x2A, 0x1C, 0xFF };   /* シルフ (Sylph) */
u8 gFargoName[8] = { 0x1C, 0x30, 0x39, 0x09, 0x80, 0xFF, 0x00, 0x00 };   /* ファーゴ (Fargo) */
u8 gGuiltyName[8] = { 0x06, 0x80, 0x2A, 0x13, 0x31, 0x39, 0xFF, 0x00 };   /* ギルティー (Guilty) */
u8 gBeigisName[8] = { 0x06, 0x80, 0x39, 0x0C, 0xFF, 0x00, 0x00, 0x00 };   /* ギース (Beigis) */
u8 gMammonName[4] = { 0x20, 0x24, 0x2E, 0xFF };   /* マモン (Mammon) */

/* The same 8 pointers as gBossNames; no code reference to this copy was found. */
u8* gBossNamesCopy[8] = { gSolvaringName, gZelseName, gNeptyName, gSylphName, gFargoName, gGuiltyName, gBeigisName, gMammonName };

/* The boss models' animation tables by model ID (DrawBoss; gMonsterAnims during a boss battle). */
AnimEntry* gBossAnimTables[8] = {
    gSolvaringAnims,   /* Solvaring */
    gZelseAnims,   /* Zelse */
    gNeptyAnims,   /* Nepty */
    gSylphAnims,   /* Sylph */
    gFargoAnims,   /* Fargo */
    gGuiltyAnims,   /* Guilty */
    gBeigisAnims,   /* Beigis */
    gMammonAnims,   /* Mammon */
};

/* The bosses' scene names and texts, the last boss's defeat text and the three tables that name them
 * (assets/text/boss_texts.textrecords.inc.c, written from the ROM; its texts in assets/text/boss_texts.strings.txt):
 * part of this unit's .data, after the data above. */
#include "assets/text/boss_texts.textrecords.inc.c"
