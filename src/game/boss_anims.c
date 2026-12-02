#include "common.h"
#include "game/boss_anims.h"
#include "boss_files.h"

/* Part of the cutscene bank (resident at 0x8039ADB0 from boot), after gBossBaseData: the boss models' animation
 * tables (twice), the bosses' names (with a second copy of their table), then the scene texts it includes. */


/* The same 8 animation tables as gBossAnimTables; no code reference to this copy was found. */
AnimEntry* D_803AB9E0[8] = {
    gSolvaringAnims,   /* Solvaring */
    gZelseAnims,   /* Zelse */
    gNeptyAnims,   /* Nepty */
    gShilfAnims,   /* Shilf */
    gFargoAnims,   /* Fargo */
    gGuiltyAnims,   /* Guilty */
    gBeigisAnims,   /* Beigis */
    gMammonAnims,   /* Mammon */
};

/* The bosses' names, which gBossNames points at: strings in the HUD font's encoding (text/hud_font.json), each
 * ended by 0xFF, the zero bytes after one padding to the next; in the bosses' order, as gBossAnimTables below.
 * gBossNames (in the texts' file this unit includes) names them. */
u8 D_803ABA00[8] = { 0x0E, 0x2A, 0x1A, 0x80, 0x29, 0x2E, 0xFF, 0x00 };   /* ソルバリン (Solvaring) */
u8 D_803ABA08[8] = { 0x0D, 0x80, 0x2A, 0x0C, 0xFF, 0x00, 0x00, 0x00 };   /* ゼルス (Zelse) */
u8 D_803ABA10[8] = { 0x18, 0x1C, 0x81, 0x13, 0x31, 0x39, 0xFF, 0x00 };   /* ネプティー (Nepty) */
u8 D_803ABA18[4] = { 0x0B, 0x2A, 0x1C, 0xFF };   /* シルフ (Shilf) */
u8 D_803ABA1C[8] = { 0x1C, 0x30, 0x39, 0x09, 0x80, 0xFF, 0x00, 0x00 };   /* ファーゴ (Fargo) */
u8 D_803ABA24[8] = { 0x06, 0x80, 0x2A, 0x13, 0x31, 0x39, 0xFF, 0x00 };   /* ギルティー (Guilty) */
u8 D_803ABA2C[8] = { 0x06, 0x80, 0x39, 0x0C, 0xFF, 0x00, 0x00, 0x00 };   /* ギース (Beigis) */
u8 D_803ABA34[4] = { 0x20, 0x24, 0x2E, 0xFF };   /* マモン (Mammon) */

/* The same 8 pointers as gBossNames; no code reference to this copy was found. */
u8* D_803ABA38[8] = { D_803ABA00, D_803ABA08, D_803ABA10, D_803ABA18, D_803ABA1C, D_803ABA24, D_803ABA2C, D_803ABA34 };

/* The boss models' animation tables by model ID (DrawBoss; gMonsterAnims during a boss battle). */
AnimEntry* gBossAnimTables[8] = {
    gSolvaringAnims,   /* Solvaring */
    gZelseAnims,   /* Zelse */
    gNeptyAnims,   /* Nepty */
    gShilfAnims,   /* Shilf */
    gFargoAnims,   /* Fargo */
    gGuiltyAnims,   /* Guilty */
    gBeigisAnims,   /* Beigis */
    gMammonAnims,   /* Mammon */
};

/* The bosses' scene names and texts, the last boss's defeat text and the three tables that name them
 * (assets/boss_texts.textrecords.inc.c, written from the ROM; its texts in assets/boss_texts.strings.txt):
 * part of this unit's .data, after the data above. */
#include "assets/boss_texts.textrecords.inc.c"
