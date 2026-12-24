/* The HUD: gauges, spirits, compass, the enemy's card, status marks, the MISS label. Then the items: the inventory, the
 * item bar, using one. (docs/INTERFACE.md) */
#include "common.h"
BSS_ORDER_PAD(0)
#include "interface/hud_items.h"
#include "system/dma.h"
#include "graphics/effects.h"
#include "system/math.h"
#include "actors/player.h"
#include "graphics/screen_fade.h"
#include "audio/sound.h"
#include "battle/spells.h"
#include "interface/text.h"
#include "graphics/camera.h"
#include "world/collision.h"
#include "system/controller.h"
#include "battle/encounter.h"
#include "actors/npc_enemy.h"
#include "system/main.h"
#include "world/map.h"
#include "interface/start_menu.h"
#include "battle/spell_data.h"
#include "segment_symbols.h"
#include "interface/item_ids.h"
#include "battle/spell_ids.h"
#include "interface/interface_data.h"
/* An unreferenced format string: the first item of this file's .rodata, which no code reads. */
const char D_8006F530[] = "%.4f";

/* ---- hud_items.c's .bss (0x8008C040-0x8008CA50): the HUD, the menus and the inventory.
   Defined in their storage order, the order its header declares them in: IDO 5.3 lays the unit's
   .bss out by those declarations (include/bss_order.h), and it 8-aligns every variable of 8 bytes or
   more. The D_ names marked unreferenced are space no code addresses (unknown variables). gInventory's last
   byte was the old row's last label; one byte of padding follows. ---- */
u16 gTalkMarkerBobPhase;                 /* the talk marker's bob phase */
u16 gSpiritGainFlags;
s32 gClipLeft;                           /* clip rectangle: left */
s32 gClipTop;                            /* top */
s32 gClipRight;                          /* right */
u16 gSpiritMarkerBobPhase;               /* the icon's bob phase */
s32 gClipBottom;                         /* bottom */
MissIcon gMISSData[8];
u32 gSpiritFlashTimer;                   /* unsigned: DrawSpiritCounters fades it with a divu */
u32 gSpiritGainElement;
OddVector gHudVector;                    /* (Quest D_8008C748) a scratch: the compass marker's rotated offset (x, y; DrawCompass)
                                   and a status visual's effect size (UpdateStatusVisuals) */
u16 gMarkerBobPhase;                     /* the object marker icon's bob phase */
u16 gSignMarkerBobPhase;                 /* the sign marker icon's bob phase */
u16 gEnemyMarkerBobPhase;                /* the enemy marker's bob phase */
u16 gItemBarSlide;                       /* the item bar's slide */
u16 gHudSlideState;                      /* HUD_SLIDE_ */
u16 gHudHpBarWidth;                      /* the HP bar width drawn last (eases toward the stat) */
u16 gHudMpBarWidth;                      /* the MP bar width drawn last */
u16 gSpellBannerFade;                    /* spell-name banner fade-in frames */
u16 gSpellCrossFlags;
u16 gSpellBannerTimer;
u16 gSpiritGainGlow;
u16 gMonsterCardTimer;                   /* the enemy info window's slide-in counter */
s32 D_8008C164;                         /* lighting.c sets it to 7 (ResetTimeOfDay); no code reads it */
s32 gFieldFreeze;
s32 gInputFreeze;
s32 gPendingSound;
s32 gScreenOffsetX;                      /* the 2D draw offset x */
s32 gScreenOffsetY;                      /* the 2D draw offset y */
s32 gMarkerScreenY;                      /* the marker's screen y (0xF0 = off screen) */
u16 gSpiritGlowAngle;
s32 D_8008C188[2];                       /* unreferenced (8 bytes: gItemLightRingSize, 8-aligned, starts after them) */
OddVector gItemLightRingSize;            /* the item lights' effect size (UseHealingItem, UseWings) */
s32 gItemScroll;
s32 gItemCursor;
s32 gItemStickTravel;                       /* how far the stick has pushed since the item bar last moved (ItemMenu) */
s32 D_8008C1A8[2];                       /* unreferenced (8 bytes: gVisibleInvItemIDs, 8-aligned, starts after them) */
u8 gVisibleInvItemIDs[8];
u8 gItemIconCache[0x800];                    /* the eight cached item icons, 16 x 16 CI8 (0x100 bytes each) */
u8 gInventory[INVENTORY_SIZE + 1];          /* the inventory: ITEM_ ids, ITEM_NONE = empty (Quest gInventory): the slots
                                            the item code walks, and the byte after them, which Inventory_Init
                                            clears and the save copies with them (SaveData.inventory) */

/* ---- hud_items.c's .data (0x8004F2C0-0x8004F4D0): the HUD's constants, then the item handler
   tables. Defined in their storage order: IDO 5.3 lays a unit's .data out in source order, every array and byte
   variable on a 4-byte boundary, and pads the unit to 16 (gItemMenuBobPhase is the last variable; the 14 zero bytes after it
   are that pad). The D_ names marked unreferenced are data no code builds an address in. ---- */
s32 D_8004F2C0 = 0;                      /* unreferenced (the unit's first word: encounter.c's data ends at 0x8004F2C0) */
u8 gUnlearnedSpellName[] = { 0x40, 0x41, 0x42, 0x43, 0x44, 0x45, 0xFF };   /* "つかえません" in the HUD font */
u8 gElementColours[] = {                 /* per element: red, green, blue, 0 (DrawSpellCross, DrawSpiritCounters) */
    0xFF, 0x00, 0x00, 0x00, 0xFF, 0xC8, 0x00, 0x00, 0x00, 0x00, 0xFF, 0x00, 0x00, 0xFF, 0x00, 0x00,
};
u16 gStatusIconBits[] = { 0x0004, 0x0001, 0x0400, 0x0020, 0x0010, 0x0080, 0x0040, 0x0000 };
u16 gStatusFxBits[] = { 0x0008, 0x0002, 0x0200, 0x0100 };
s32 gSpiritGlowBits[4] = { 0x1000, 0x2000, 0x4000, 0x8000 };
f32 gSpellCrossFlashPos[] = { 17.0f, 5.0f, 5.0f, 17.0f, 17.0f, 30.0f, 30.0f, 17.0f };
f32 gSpiritGainFlashPos[] = { 30.0f, 35.0f, 12.0f, 51.0f, 30.0f, 66.0f, 48.0f, 51.0f };
s32 gSpiritMaxBits[] = { 0x1000, 0x2000, 0x4000, 0x8000 };
/* unreferenced: 308 bytes no code builds an address in (how they divide into variables is unknown) */
s32 D_8004F354[77] = { 0, 0, 0, 0, 0, 0, 0, 0, 1, 3, 3, 3, 3, 2, 0, 0, 5 };
/* unreferenced: 13 bytes ending in 0xFF (the dialogue codec reads no sensible text in them) */
u8 D_8004F488[] = { 0xA1, 0xC0, 0x80, 0x1C, 0x81, 0x03, 0x09, 0xE0, 0xA0, 0x81, 0x0F, 0x01, 0xFF };
u8 gSpellLabelColours[] = { 0, 1, 2, 2, 2, 2, 2, 2 };
/* by ItemData.type: whether an item can be used now (CheckIfItemUsable), and its use (UseItem). UseItem calls a use
   handler with four arguments; each reads the ones its own prototype names. */
ItemCheckHandler gItemCheckHandlers[] = {
    NoEffectItem, CheckIfHealingNeeded, CheckIfTeleportPossible, CheckIfSpellItemUsable,
};
ItemUseHandler gItemUseHandlers[] = {
    (ItemUseHandler) UseNoEffectItem, (ItemUseHandler) UseHealingItem, (ItemUseHandler) UseWings,
    (ItemUseHandler) UseSpellItem,
};
u16 gItemMenuBobPhase = 0;                  /* the phase of ItemMenu's bobbing cursor and arrows (the unit's last variable) */

void ResetHUD(void) {
    gFieldFreeze = 0;
    gInputFreeze = 0;
    gPendingSound = -1;
    gScreenOffsetX = gScreenOffsetY = 0;
    gClipLeft = gClipTop = 0;
    gClipRight = 320;
    gClipBottom = 240;
    gMonsterCardTimer = 0;
    gSpellBannerTimer = 0;
    gSpellBannerFade = gSpellCrossFlags = 0;
    gSpiritFlashTimer = 0;
    gSpiritGainFlags = 0;
}

/* The HUD, over the finished picture: gauges, spirits and compass; in a fight the monster's card and the status
 * marks; the mark over what is in Brian's reach; the cross of a spell being entered; the window for a new spirit. */
void DrawHUD(mkst* dyn) {
    s32 n;
    EnemyAction* enemy;

    gSPMatrix(gDisplayListHead++, &gSegment2OrthoMtx, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_PROJECTION);
    guTranslate(&dyn->drawMtx[gMatrixHead], -160.0f, -120.0f, 0.0f);
    gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_MUL | G_MTX_PROJECTION);
    gMatrixHead++;
    gClipRight = 320;
    gClipBottom = 240;
    gSPDisplayList(gDisplayListHead++, gHudRenderSetup);
    if ((gGameState & GAME_STATE_MESSAGE) && gHudSlideState != HUD_SLIDE_OUT) {
        gHudSlideState = HUD_SLIDE_OUT;
    } else if (!(gGameState & GAME_STATE_MESSAGE) && gHudSlideState == HUD_SLIDE_OUT) {
        gHudSlideState = HUD_SLIDE_BACK;
    }
    if (!(gGameState & (GAME_STATE_SAVE_MENU | GAME_STATE_RESPAWN))) {
        DrawHPMPGauge(&gPlayerState.brian.transform);
        DrawSpiritCounters(dyn, gPlayerState.stats);
        if (gHudSlideState == HUD_SLIDE_OUT) {
            if (++gItemBarSlide > 12) {
                gItemBarSlide = 12;
            }
        } else if (gHudSlideState == HUD_SLIDE_BACK) {
            if (--gItemBarSlide == 0) {
                gHudSlideState = HUD_SLIDE_NONE;
            }
        }
    }
    if ((gMapFlags & (MAP_IS_TOWN | MAP_IS_FIELD | MAP_IS_DUNGEON)) && !(gBattleState & BATTLE_ACTIVE) && !(gSubmapHeader->flags & SUBMAP_NO_EXIT) && !(gGameState & GAME_STATE_MESSAGE)) {
        DrawCompass(dyn);
    }
    if ((gBattleState & BATTLE_ACTIVE) && gMonsterCardTimer != 0) {
        DrawMonsterCard();
        gMonsterCardTimer--;
    }
    gScreenOffsetX = gScreenOffsetY = 0;
    if (gBattleState & BATTLE_ACTIVE) {
        Draw_MISS_Icon();
        if (!(gBattleState & BATTLE_ENEMY_TURN) && gPlayerState.staffTarget != 0 && !(gPlayerState.brian.transform.stateFlags & ACTOR_BUSY) && !(gSpellLightState & SPELL_LIGHT_DARK)) {
            DrawEnemyMarker(gPlayerState.staffTarget - 1);
        }
        if ((gPlayerState.flags & PLAYER_OUTSIDE_CIRCLE) && !(gGameState & GAME_STATE_RESPAWN)) {
            DrawEscapeLabel();
        }
        DrawMonsterStatusIcons(&gPlayerState.brian);
        n = gEnemyCount;
        enemy = gEnemies;
        while (n != 0) {
            if (enemy->battleData.transform.modelID != -1) {
                DrawMonsterStatusIcons(&enemy->battleData);
                n--;
            }
            enemy++;
        }
    } else if (!(gGameState & (GAME_STATE_ITEM_MENU | GAME_STATE_MESSAGE | GAME_STATE_SPELL_INPUT | GAME_STATE_MAP_CHANGE)) && !(gPlayerState.brian.transform.stateFlags & ACTOR_BUSY)) {
        if (gTalkTarget != 0) {
            UpdateTalkMarker();
        } else if (gSpiritTarget != 0 && !(gGameState & GAME_STATE_SPIRIT_WINDOW)) {
            DrawSpiritMarker();
        } else if (gObjectTarget != 0) {
            DrawObjectMarker();
        } else if (gSignTarget != 0) {
            DrawSignMarker();
        }
    }
    if (gGameState & GAME_STATE_SPELL_INPUT) {
        DrawSpellCross(dyn, &gPlayerState);
    } else if (gGameState & GAME_STATE_SPIRIT_WINDOW) {
        SpiritGainWindow(dyn, &gPlayerState);
    }
    if (gSpellBannerTimer != 0) {
        DrawSpellBanner(&gPlayerState);
        gSpellBannerTimer--;
    }
}
/* Brian's HP and MP. The numbers show the current values at once; the bars, 56 pixels at full, close half of the
 * remaining difference each frame. It divides by maxHP and maxMP, neither of which may be 0. */
void DrawHPMPGauge(ActorTransform* brian) {
    BrianData1* stats;
    s32 bar;
    s32 d;
    s32 sq;
    u16 w;

    gScreenOffsetX = 28;
    gScreenOffsetY = 24;
    if (gHudSlideState != HUD_SLIDE_NONE) {
        sq = gItemBarSlide * gItemBarSlide;
        gScreenOffsetX -= sq * 150 / 144;
    }
    stats = brian->base.player;
    DrawTexturePart(&gHudImage, 0, 1, 62, 17, 32, 39, 0x400, 0x400);
    DrawTexturePart(&gHudImage, 0, 18, 62, 18, 32, 56, 0x400, 0x400);
    bar = stats->currHP * 56 / stats->maxHP;
    d = bar - gHudHpBarWidth;
    if (d >= 2 || d < -1) {
        gHudHpBarWidth += d >> 1;
    } else {
        gHudHpBarWidth = bar;
    }
    w = gHudHpBarWidth;
    if (w) {
        DrawTexturePart(&gHudImage, 3, 11, w, 5, 94, 39, 0x400, 0x400);
    }
    bar = stats->currMP * 56 / stats->maxMP;
    d = bar - gHudMpBarWidth;
    if (d >= 2 || d < -1) {
        gHudMpBarWidth += d >> 1;
    } else {
        gHudMpBarWidth = bar;
    }
    w = gHudMpBarWidth;
    if (w) {
        DrawTexturePart(&gHudImage, 3, 21, w, 5, 94, 44, 0x400, 0x400);
    }
    LoadHUDTexture(&gHudImage, 32, 29, 128, 10);
    DrawNumber(NUMBER_BLANKS | NUMBER_5, 12, 0, stats->currHP);
    DrawNumber(NUMBER_BLANKS, 54, 0, stats->maxHP);
    DrawNumber(NUMBER_BLANKS | NUMBER_5, 12, 27, stats->currMP);
    DrawNumber(NUMBER_BLANKS, 54, 27, stats->maxMP);
    DrawClippedTexRect(47, 0, 8, 10, 112, 29, 0x400, 0x400);
    DrawClippedTexRect(47, 27, 8, 10, 112, 29, 0x400, 0x400);
}

void DrawSpiritCounters(mkst* dyn, BrianData1* stats) {
    s32 x;
    s32 i;
    u8* colour;
    f32 posX;
    f32 posY;

    gScreenOffsetX = 28;
    gScreenOffsetY = 198;
    if (gHudSlideState != HUD_SLIDE_NONE) {
        i = gItemBarSlide * gItemBarSlide;
        gScreenOffsetX -= i * 200 / 144;
    }
    DrawTexturePart(&gHudImage, 0, 0, 12, 12, 32, 16, 0x400, 0x400);
    DrawTexturePart(&gHudImage, 22, 0, 12, 12, 44, 16, 0x400, 0x400);
    DrawTexturePart(&gHudImage, 44, 0, 12, 12, 56, 16, 0x400, 0x400);
    DrawTexturePart(&gHudImage, 66, 0, 12, 12, 68, 16, 0x400, 0x400);
    LoadHUDTexture(&gHudImage, 32, 29, 128, 10);
    x = 6;
    for (i = 0; i < 4; i++) {
        DrawNumber(NUMBER_BLANKS, x, 6, stats->spirits[i]);
        x += 22;
    }
    for (i = 0; i < 4; i++) {
        if (gSpiritGlowBits[i] & gPlayerState.flags) {
            /* QUIRK: steps one byte per element, not one RGBA entry (the flash below uses * 4): fire (255,0,0) and
               water (0,0,255) come out right, earth reads 0,0,0 and wind 0,255,200 */
            colour = &gElementColours[i];
            posX = i * 22.0f + 5.0 + (f32)gScreenOffsetX;
            posY = gScreenOffsetY + 5.0f;
            guTranslate(&dyn->drawMtx[gMatrixHead], posX, posY, 0.0f);
            gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
            gMatrixHead++;
            gDPPipeSync(gDisplayListHead++);
            gDPSetEnvColor(gDisplayListHead++, colour[0], colour[1], colour[2], (sins(gSpiritGlowAngle) >> 10) + 0x88);
            gSPDisplayList(gDisplayListHead++, gSpiritGlowGfx);
        }
    }
    gSpiritGlowAngle += 0x444;
    if (gSpiritFlashTimer != 0) {
        colour = &gElementColours[gSpiritGainElement * 4];
        posX = gSpiritGainElement * 22.0f + 5.0 + (f32)gScreenOffsetX;
        posY = gScreenOffsetY + 5.0f;
        guTranslate(&dyn->drawMtx[gMatrixHead], posX, posY, 0.0f);
        gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
        gMatrixHead++;
        gDPPipeSync(gDisplayListHead++);
        gDPSetEnvColor(gDisplayListHead++, colour[0], colour[1], colour[2], gSpiritFlashTimer * 255 / 30);
        gSPDisplayList(gDisplayListHead++, gSpiritFlashGfx);
        gSpiritFlashTimer--;
    }
}
/* The compass, turned by the camera's yaw. Its pointer shows the direction to gCompassTargetX and Z
 * (MapCursorToWorld), only in a room of one of the six area maps that has no mark of its own there (gMapPageMarker), not
 * while the map changes, and not within 10 units of the target. */
void DrawCompass(mkst* dyn) {
    f32 dx;
    f32 dz;
    f32 angle;
    f32 dist;
    MtxF mtx;

    gScreenOffsetX = 260;
    gScreenOffsetY = 24;
    BuildRotationMatrix(&mtx, 0.0f, 0.0f, gCamera.yaw);
    mtx.mf[3][0] = gScreenOffsetX + 17;
    mtx.mf[3][1] = gScreenOffsetY + 17;
    mtx.mf[3][2] = 0.0f;
    guMtxF2L(mtx.mf, &dyn->drawMtx[gMatrixHead]);
    gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
    gMatrixHead++;
    gSPDisplayList(gDisplayListHead++, gCompassDialGfx);
    DrawTexturePart(&gHudImage, 13, 10, 11, 14, 147, 0, 0x400, 0x400);
    if (gMapPageImageId < 6 && gMapPageMarker < 0 && !(gGameState & GAME_STATE_MAP_CHANGE)) {
        dx = gCompassTargetX - gPlayerState.brian.transform.pos.x;
        dz = gCompassTargetZ - gPlayerState.brian.transform.pos.z;
        dist = sqrtf(dx * dx + dz * dz);
        if (dist > 10.0) {
            angle = Atan2(dx, dz) - gCamera.yaw;
            if (angle < -3.141592653589793) {
                angle += 6.283185307179586;
            } else if (angle > 3.141592653589793) {
                angle -= 6.283185307179586;
            }
            gHudVector.x = 0.0f;
            gHudVector.y = 18.0f;
            rotateCoordinatesByAngle(angle, (Coordinates2D*)&gHudVector);
            DrawTexturePart(&gHudImage, gHudVector.x + 14.0f, gHudVector.y + 13.0f, 8, 8, 0, 50, 0x400, 0x400);
        }
    }
}
void DrawSpellCross(mkst* dyn, PlayerState* player) {
    s32 i;
    s32 upX;
    s32 leftX;
    s32 downX;
    s32 rightX;
    u8* colour;
    s32 upY;
    s32 leftY;
    s32 downY;
    s32 rightY;
    s32 winY;
    f32 x;
    f32 y;
    u8 path[12];

    gScreenOffsetX = 34;
    gScreenOffsetY = 140;
    upX = 71;
    upY = 0;
    leftX = 0;
    leftY = 24;
    downX = 71;
    downY = 49;
    rightX = 145;
    rightY = 24;
    winY = 0;
    gDPPipeSync(gDisplayListHead++);
    gDPSetTextureFilter(gDisplayListHead++, G_TF_POINT);
    gDPLoadTLUT_pal256(gDisplayListHead++, gInfoWindowPalette);
    if (gSpellBannerFade && (gSpellCrossFlags & SPELL_CROSS_SLIDES_IN)) {
        i = gSpellBannerFade * gSpellBannerFade;
        upX -= i * 20 / 64;
        upY -= i * 10 / 64;
        leftX -= i * 10 / 64;
        leftY += i * 20 / 64;
        downX += i * 20 / 64;
        downY += i * 10 / 64;
        rightX += i * 10 / 64;
        rightY -= i * 20 / 64;
        gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
        gDPSetCombineLERP(gDisplayListHead++, 0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0, 0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0);
        gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, 255 - i * 255 / 64);
    }
    if (player->spellPresses < 3) {
        DrawTexturePart(&gInfoWindowImage, upX, upY, 110, 14, 100, 0, 0x400, 0x400);
        DrawTexturePart(&gInfoWindowImage, leftX, leftY, 110, 14, 100, 0, 0x400, 0x400);
        DrawTexturePart(&gInfoWindowImage, downX, downY, 110, 14, 100, 0, 0x400, 0x400);
        DrawTexturePart(&gInfoWindowImage, rightX, rightY, 110, 14, 100, 0, 0x400, 0x400);
        for (i = 0; i < player->spellPresses; i++) {
            path[i] = player->path[i];
        }
        path[i] = 0;
        DrawSpellLabel(upX, upY + 3, path, i + 1, player->stats->currMP);
        path[i] = 1;
        DrawSpellLabel(leftX, leftY + 3, path, i + 1, player->stats->currMP);
        path[i] = 2;
        DrawSpellLabel(downX, downY + 3, path, i + 1, player->stats->currMP);
        path[i] = 3;
        DrawSpellLabel(rightX, rightY + 3, path, i + 1, player->stats->currMP);
    }
    gScreenOffsetX = 105;
    gScreenOffsetY = 50;
    if (gSpellBannerFade && (gSpellCrossFlags & SPELL_CROSS_SLIDES_IN)) {
        i = gSpellBannerFade * gSpellBannerFade;
        winY = i * 40 / 64;
        gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
        gDPSetCombineLERP(gDisplayListHead++, 0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0, 0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0);
        gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, 255 - i * 255 / 64);
    }
    gDPPipeSync(gDisplayListHead++);
    gDPLoadTLUT_pal256(gDisplayListHead++, gInfoWindowPalette);
    DrawTexturePart(&gInfoWindowImage, 0, winY, 110, 14, 100, 14, 0x400, 0x400);
    upX = 55 - player->spellPresses * 6;
    for (i = 0; i < player->spellPresses; i++) {
        upY = player->path[i];
        DrawTexturePart(&gInfoWindowImage, upX, winY + 13, 11, 11, 64, upY * 11 + 36, 0x400, 0x400);
        upX += 12;
    }
    DrawSpellLabel(0, winY + 3, player->path, player->spellPresses, player->stats->currMP);
    gScreenOffsetX = 34;
    gScreenOffsetY = 140;
    if (player->spellPresses != 3) {
        gDPPipeSync(gDisplayListHead++);
        gDPSetRenderMode(gDisplayListHead++, G_RM_OPA_SURF, G_RM_OPA_SURF2);
        gDPSetCombineMode(gDisplayListHead++, G_CC_DECALRGBA, G_CC_DECALRGBA);
        gDPLoadTLUT_pal256(gDisplayListHead++, gInfoWindowPalette);
        DrawTexturePart(&gInfoWindowImage, 109, 13, 36, 36, 64, 0, 0x400, 0x400);
    }
    if (gSpellBannerFade && (gSpellCrossFlags & SPELL_CROSS_FLASHES)) {
        colour = &gElementColours[player->path[player->spellPresses - 1] * 4];
        x = gSpellCrossFlashPos[player->path[player->spellPresses - 1] * 2] + 109.0f + gScreenOffsetX;
        y = gSpellCrossFlashPos[player->path[player->spellPresses - 1] * 2 + 1] + 13.0f + gScreenOffsetY;
        guTranslate(&dyn->drawMtx[gMatrixHead], x, y, 0.0f);
        gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
        gMatrixHead++;
        gDPPipeSync(gDisplayListHead++);
        gDPSetEnvColor(gDisplayListHead++, colour[0], colour[1], colour[2], gSpellBannerFade * 255 / 8);
        gSPDisplayList(gDisplayListHead++, gSpiritFlashGfx);
    }
    if (gSpellBannerFade) {
        gSpellBannerFade--;
    }
}

void DrawSpellBanner(PlayerState* state) {
    s32 element;
    s32 index;
    s32 x;
    s32 t;
    s32 yoff;
    u8* name;

    gScreenOffsetX = 105;
    gScreenOffsetY = 50;
    element = SPELL_ELEMENT(state->spellId);
    index = SPELL_INDEX(state->spellId);
    name = gSpellNames[element][index];
    gDPPipeSync(gDisplayListHead++);
    gDPSetTextureFilter(gDisplayListHead++, G_TF_POINT);
    gDPLoadTLUT_pal256(gDisplayListHead++, gInfoWindowPalette);
    yoff = 0;
    if (gSpellBannerFade && (gSpellCrossFlags & SPELL_CROSS_SLIDES_IN)) {
        t = gSpellBannerFade * gSpellBannerFade;
        yoff = t * 40 / 64;
        gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
        gDPSetCombineLERP(gDisplayListHead++, 0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0, 0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0);
        gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, 255 - t * 255 / 64);
        gSpellBannerFade--;
    }
    DrawTexturePart(&gInfoWindowImage, 0, yoff, 110, 14, 100, 14, 0x400, 0x400);
    x = 55 - GetHUDTextWidth(name) / 2;
    DrawHUDText(x, yoff + 3, 0, name);
    gDPPipeSync(gDisplayListHead++);
    gDPSetRenderMode(gDisplayListHead++, G_RM_OPA_SURF, G_RM_OPA_SURF2);
    gDPSetCombineMode(gDisplayListHead++, G_CC_DECALRGBA, G_CC_DECALRGBA);
}

void SpiritGainWindow(mkst* dyn, PlayerState* player) {
    s32 n;
    s32 slide;
    u16 alpha;
    s32 sq;
    f32 posX;
    u8* colour;
    f32 posY;

    gScreenOffsetX = 129;
    gScreenOffsetY = 72;
    slide = 0;
    if (gSpiritGainGlow != 0) {
        if (gSpiritGainFlags & SPIRIT_GAIN_GIVEN) {
            alpha = gSpiritGainGlow * 255 / 8;
        } else {
            n = gSpiritGainGlow;
            sq = n * n;
            slide = sq * 20 / 64;
            alpha = 255 - sq * 255 / 64;
        }
        gDPSetRenderMode(gDisplayListHead++, G_RM_XLU_SURF, G_RM_XLU_SURF2);
        gDPSetCombineLERP(gDisplayListHead++, 0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0, 0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0);
        gDPSetEnvColor(gDisplayListHead++, 0, 0, 0, alpha);
    }
    gDPPipeSync(gDisplayListHead++);
    gDPLoadTLUT_pal256(gDisplayListHead++, gInfoWindowPalette);
    DrawTexturePart(&gInfoWindowImage, 0, slide, 64, 20, 0, 0, 0x400, 0x400);
    DrawTexturePart(&gInfoWindowImage, 0, slide + 20, 64, 20, 0, 20, 0x400, 0x400);
    DrawTexturePart(&gInfoWindowImage, 0, slide + 40, 64, 20, 0, 40, 0x400, 0x400);
    DrawTexturePart(&gInfoWindowImage, 0, slide + 60, 64, 20, 0, 60, 0x400, 0x400);
    LoadHUDTexture(&gHudImage, 32, 29, 128, 10);
    gDPLoadTLUT_pal256(gDisplayListHead++, gNumberPalette);
    DrawNumber(NUMBER_BLANKS | NUMBER_2, 28, slide + 36, gBrianStats.spirits[0]);
    DrawNumber(NUMBER_BLANKS | NUMBER_2, 10, slide + 52, gBrianStats.spirits[1]);
    DrawNumber(NUMBER_BLANKS | NUMBER_2, 28, slide + 67, gBrianStats.spirits[2]);
    DrawNumber(NUMBER_BLANKS | NUMBER_2, 46, slide + 52, gBrianStats.spirits[3]);
    if (gSpiritGainGlow != 0 && (gSpiritGainFlags & SPIRIT_GAIN_GIVEN)) {
        colour = &gElementColours[gSpiritGainElement * 4];
        posX = gSpiritGainFlashPos[gSpiritGainElement * 2] + gScreenOffsetX;
        posY = gSpiritGainFlashPos[gSpiritGainElement * 2 + 1] + gScreenOffsetY;
        guTranslate(&dyn->drawMtx[gMatrixHead], posX, posY, 0.0f);
        gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
        gMatrixHead++;
        gDPPipeSync(gDisplayListHead++);
        gDPSetEnvColor(gDisplayListHead++, colour[0], colour[1], colour[2], gSpiritGainGlow * 255 / 8);
        gSPDisplayList(gDisplayListHead++, gSpiritFlashGfx);
    }
    if (gSpiritGainGlow == 0) {
        if (gButtonsPressed & (U_CBUTTONS | D_CBUTTONS | L_CBUTTONS | R_CBUTTONS)) {
            if (gButtonsPressed & U_CBUTTONS) {
                gSpiritGainElement = ELEMENT_FIRE;
            } else if (gButtonsPressed & L_CBUTTONS) {
                gSpiritGainElement = ELEMENT_EARTH;
            } else if (gButtonsPressed & D_CBUTTONS) {
                gSpiritGainElement = ELEMENT_WATER;
            } else {
                gSpiritGainElement = ELEMENT_WIND;
            }
            if (player->stats->spirits[gSpiritGainElement] < 50) {
                player->stats->spirits[gSpiritGainElement]++;
                if (player->stats->spirits[gSpiritGainElement] == 50) {
                    player->flags |= gSpiritMaxBits[gSpiritGainElement];
                    if ((player->flags & PLAYER_AT_50_BITS) == PLAYER_AT_50_BITS) {
                        player->flags |= PLAYER_ALL_AT_50;
                    }
                }
                PlaySound(0, SFX_SPIRIT_GAIN, 0xFF);
                gSpiritFlashTimer = 30;
                gSpiritGainGlow = 8;
                gSpiritGainFlags |= SPIRIT_GAIN_GIVEN;
            }
        }
    } else {
        gSpiritGainGlow -= 1;
        if ((gSpiritGainFlags & SPIRIT_GAIN_GIVEN) && gSpiritGainGlow == 0) {
            gGameState &= ~GAME_STATE_SPIRIT_WINDOW;
            gSpiritGainFlags ^= SPIRIT_GAIN_GIVEN;
        }
    }
}

void UpdateTalkMarker(void) {
    s32 screenX;
    u16* phase;
    s32 bob;
    ActorTransform* obj;

    phase = &gTalkMarkerBobPhase;
    obj = &gNpcs[gTalkTarget - 1].transform;
    if (WorldToScreen(obj->pos.x, obj->pos.y + 14.0, obj->pos.z, &screenX, &gMarkerScreenY) != 0) {
        bob = sins(*phase) >> 13;
        if (bob < 0) {
            bob = -bob;
        }
        *phase += 0x600;
        gSPDisplayList(gDisplayListHead++, gTalkMarkerIcon);
        DrawClippedTexRect(screenX, gMarkerScreenY - bob - 30, 64, 29, 0, 0, 0x400, 0x400);
    } else {
        gMarkerScreenY = 0xF0;
    }
}
void DrawSpiritMarker(void) {
    s32 x;
    s32 y;
    u16* phase;
    s32 bob;

    phase = &gSpiritMarkerBobPhase;
    if (WorldToScreen(gPlayerState.brian.transform.pos.x, gPlayerState.brian.transform.pos.y + 11.0, gPlayerState.brian.transform.pos.z, &x, &y) != 0) {
        bob = sins(*phase) >> 13;
        if (bob < 0) {
            bob = -bob;
        }
        *phase += 0x600;
        gSPDisplayList(gDisplayListHead++, gSpiritMarkerIcon);
        DrawClippedTexRect(x, y - bob - 30, 24, 30, 0, 0, 0x400, 0x400);
    }
}
void DrawObjectMarker(void) {
    s32 x;
    s32 y;
    u16* phase;
    s32 bob;

    phase = &gMarkerBobPhase;
    if (WorldToScreen(gPlayerState.brian.transform.pos.x, gPlayerState.brian.transform.pos.y + 11.0, gPlayerState.brian.transform.pos.z, &x, &y) != 0) {
        bob = sins(*phase) >> 13;
        if (bob < 0) {
            bob = -bob;
        }
        *phase += 0x600;
        gSPDisplayList(gDisplayListHead++, gObjectMarkerIcon);
        DrawClippedTexRect(x, y - bob - 30, 16, 30, 0, 0, 0x400, 0x400);
    }
}
void DrawSignMarker(void) {
    s32 x;
    s32 y;
    u16* phase;
    s32 bob;

    phase = &gSignMarkerBobPhase;
    if (WorldToScreen(gPlayerState.brian.transform.pos.x, gPlayerState.brian.transform.pos.y + 11.0, gPlayerState.brian.transform.pos.z, &x, &y) != 0) {
        bob = sins(*phase) >> 13;
        if (bob < 0) {
            bob = -bob;
        }
        *phase += 0x800;
        gSPDisplayList(gDisplayListHead++, gTalkMarkerIcon);
        DrawClippedTexRect(x, y - bob - 30, 64, 29, 0, 0, 0x400, 0x400);
    }
}
void DrawEnemyMarker(u16 enemy) {
    s32 screenX;
    s32 screenY;
    u16* phase;
    MonsterBattleData* m;
    f32 y;
    s32 bob;

    phase = &gEnemyMarkerBobPhase;
    m = &gEnemies[enemy].battleData;
    if (m->transform.base.monster->monsterType == BODY_FLYING) {
        y = m->stats->flyY;
    } else if (m->transform.base.monster->monsterType == BODY_LAST_BOSS) {
        y = m->transform.pos.y + 350.0 * m->transform.scale;
    } else {
        y = m->transform.pos.y + m->transform.base.monster->height * m->transform.scale;
    }
    if (WorldToScreen(m->transform.pos.x, y, m->transform.pos.z, &screenX, &screenY) != 0) {
        bob = sins(*phase) >> 13;
        if (bob < 0) {
            bob = -bob;
        }
        *phase += 0x800;
        gSPDisplayList(gDisplayListHead++, gEnemyMarkerIcon);
        DrawClippedTexRect(screenX - 4, screenY - bob - 42, 24, 42, 0, 0, 0x400, 0x400);
    }
}
void DrawEscapeLabel(void) {
    s32 sx;
    s32 sy;
    f32 y;
    f32 height = gPlayerState.brian.transform.scale * gPlayerState.brian.transform.base.player->height;

    y = gPlayerState.brian.transform.pos.y + height;
    if (WorldToScreen(gPlayerState.brian.transform.pos.x, y, gPlayerState.brian.transform.pos.z, &sx, &sy) != 0) {
        gDPPipeSync(gDisplayListHead++);
        gDPLoadTLUT_pal256(gDisplayListHead++, gStatusSymbolsPalette);

        DrawTexturePart(&gStatusSymbolsImage, sx - 0x17, sy - 0xF, 0x2E, 0xF, 0x51, 0x31, 0x400, 0x400);
    }
}
void UpdateStatusVisuals(MonsterBattleData* actor, u16 statusBits, u16 kind, s16 duration) {
    u32 i = 0;
    ActorStats* data = actor->stats;

    for (i = 0; i < 7; i++) {
        if (gStatusIconBits[i] & statusBits) {
            data->status[i] = kind;
            data->statusTimer[i] = duration;
            break;
        }
    }
    for (i = 0; i < 4; i++) {
        f32 effectY;
        EffectSpawnDef* model;
#ifdef MATCHING_HACK_IDO
        u16 pad; /* unused: the -g3 stack slot that puts the effect slot address spill where the original has it */
#endif

        if ((gStatusFxBits[i] & statusBits) && (data->statusFx[i] == 0)) {
            data->statusFxTimer[i] = duration;
            gHudVector.x = gStatusFxDefs[kind].sizeX;
            gHudVector.y = gStatusFxDefs[kind].sizeY;
            gHudVector.scale = 1.0f;
            model = &gStatusFxModels[gStatusFxDefs[kind].model];
            if (actor->transform.base.monster->monsterType == BODY_FLYING) {
                effectY = (gStatusFxDefs[kind].flags & EFFECT_AT_MIDDLE) ? actor->stats->flyY : actor->stats->flyY - (actor->transform.base.monster->radius * actor->transform.scale);
            } else {
                effectY = (gStatusFxDefs[kind].flags & EFFECT_AT_MIDDLE) ? (f32) (actor->transform.pos.y + (actor->transform.base.monster->height * 0.5 * actor->transform.scale)) : actor->transform.pos.y;
            }
            data->statusFx[i] = (StatusFxObject*) SpawnEffectObject(gStatusFxDefs[kind].color, gStatusFxDefs[kind].flags, actor->transform.pos.x, effectY,
                                                                actor->transform.pos.z, 0.0f, model, &gHudVector, &actor->transform);
            return;
        }
    }
}
/* Draws the status icons over an actor, and also keeps them: it counts statusTimer and statusFxTimer down, removes an
 * icon or an effect whose status has ended, and moves the effects with the actor. Those times therefore pass only in
 * frames in which this runs. An effect that loops is given 8 more frames to end. */
void DrawMonsterStatusIcons(MonsterBattleData* actor) {
    ActorStats* data;
    f32 y;
    s32 onScreen;
    s32 sx;
    s32 sy;
    s32 dx;
    s32 dy;
    s32 i;
    IconRect* icon;
    s32 s;
    s32 t;
    s32 w;
    s32 h;
    StatusFxObject* fx;

    data = actor->stats;
    if (!(gGameState & GAME_STATE_RESPAWN)) {
        if (actor->transform.base.monster->monsterType == BODY_FLYING) {
            y = actor->stats->flyY;
        } else {
            y = actor->transform.pos.y + actor->transform.base.monster->height * actor->transform.scale;
        }
        onScreen = WorldToScreen(actor->transform.pos.x, y, actor->transform.pos.z, &sx, &sy);
        gDPPipeSync(gDisplayListHead++);
        gDPLoadTLUT_pal256(gDisplayListHead++, gStatusSymbolsPalette);
        dy = 0;
        dx = 0;
        for (i = 0; i < 7; i++) {
            if (data->status[i] != 0) {
                icon = &gStatusIcons[data->status[i]];
                s = icon->s;
                t = icon->t;
                w = icon->w;
                h = icon->h;
                if (onScreen) {
                    DrawTexturePart(&gStatusSymbolsImage, sx + dx - (w >> 1), sy + dy - (h >> 1), w, h, s, t, 0x400, 0x400);
                }
                if (!(gStatusIconBits[i] & data->statusFlags)) {
                    data->status[i] = 0;
                } else if (data->statusTimer[i] > 0) {
                    data->statusTimer[i]--;
                    if (data->statusTimer[i] == 0) {
                        data->status[i] = 0;
                    }
                }
                dx += w >> 1;
                dy -= h >> 1;
            }
        }
    }
    for (i = 0; i < 4; i++) {
        if (data->statusFx[i] != NULL) {
            fx = actor->stats->statusFx[i];
            fx->x = actor->transform.pos.x;
            fx->z = actor->transform.pos.z;
            if (actor->transform.base.monster->monsterType == BODY_FLYING) {
                if (fx->flags & EFFECT_AT_MIDDLE) {
                    fx->y = actor->stats->flyY;
                } else {
                    fx->y = actor->stats->flyY - actor->transform.base.monster->radius * actor->transform.scale;
                }
            } else if (fx->flags & EFFECT_AT_MIDDLE) {
                fx->y = actor->transform.pos.y + actor->transform.base.monster->height * 0.5 * actor->transform.scale;
            } else {
                fx->y = actor->transform.pos.y;
            }
            if (!(gStatusFxBits[i] & data->statusFlags)) {
                data->statusFx[i] = NULL;
                if (fx->flags & EFFECT_LOOPS) {
                    fx->flags &= ~EFFECT_LOOPS;
                    fx->timer = 8;
                }
            } else if (data->statusFxTimer[i] > 0) {
                data->statusFxTimer[i]--;
                if (data->statusFxTimer[i] == 0) {
                    data->statusFx[i] = NULL;
                    if (fx->flags & EFFECT_LOOPS) {
                        fx->flags &= ~EFFECT_LOOPS;
                        fx->timer = 8;
                    }
                }
            }
        }
    }
}
void ClearStatusEffects(MonsterBattleData* actor) {
    u32 i;
    ActorStats* data;
    StatusFxObject* effect;

    data = actor->stats;

    for (i = 0; i < 7; i++) {
        if (data->status[i] != 0) {
            data->status[i] = 0;
        }
    }

    for (i = 0; i < 4; i++) {
        if (data->statusFx[i] != NULL) {
            effect = data->statusFx[i];
            effect->timer = 8;
            effect->flags &= ~EFFECT_LOOPS;
            data->statusFx[i] = NULL;
        }
    }
}
void func_80023DEC(void) {   /* empty in the original; nothing in the ROM calls it */
}
void func_80023DF4(void) {   /* empty in the original; nothing in the ROM calls it */
}
void func_80023DFC(void) {   /* empty in the original; nothing in the ROM calls it */
}
void func_80023E04(void) {   /* empty in the original; nothing in the ROM calls it */
}
void func_80023E0C(void) {   /* empty in the original; nothing in the ROM calls it */
}

/* The card of the enemy whose turn it is: its name, and with STATUS_REVEALED its numbers and element. The numbers are
 * the monster record's (MonsterBaseData), not the HP it has left or its strength under a status. The card slides in
 * during the first frames of gMonsterCardTimer. */
void DrawMonsterCard(void) {
    s32 slide;

    gScreenOffsetX = 181;
    gScreenOffsetY = 26;
    slide = gMonsterCardTimer - 50;
    if (slide > 0) {
        slide *= slide;
        gScreenOffsetX += slide * 120 / 100;
    }
    gDPPipeSync(gDisplayListHead++);
    gDPLoadTLUT_pal256(gDisplayListHead++, gInfoWindowPalette);
    if (gCardEnemy->battleData.statsBuf.statusFlags & STATUS_REVEALED) {
        DrawTexturePart(&gInfoWindowImage, 0, 0, 110, 16, 100, 28, 0x400, 0x400);
        DrawTexturePart(&gInfoWindowImage, 0, 16, 110, 16, 100, 44, 0x400, 0x400);
        DrawTexturePart(&gInfoWindowImage, 0, 32, 110, 16, 100, 60, 0x400, 0x400);
        DrawTexturePart(&gInfoWindowImage, 0, 48, 110, 4, 100, 76, 0x400, 0x400);
    } else {
        DrawTexturePart(&gInfoWindowImage, 0, 0, 110, 16, 100, 28, 0x400, 0x400);
        DrawTexturePart(&gInfoWindowImage, 0, 16, 110, 10, 100, 44, 0x400, 0x400);
        DrawTexturePart(&gInfoWindowImage, 0, 26, 110, 2, 100, 78, 0x400, 0x400);
    }
    DrawHUDText(4, 17, 0, gEnemyNames[gCardEnemy->monBaseData->monsterID]);
    LoadHUDTexture(&gHudImage, 32, 29, 128, 10);
    gDPLoadTLUT_pal256(gDisplayListHead++, gNumberPalette);
    if (gCardEnemy->battleData.statsBuf.statusFlags & STATUS_REVEALED) {
        DrawNumber(NUMBER_BLANKS | NUMBER_5, 16, 28, gCardEnemy->monBaseData->maxHP);
        DrawNumber(NUMBER_BLANKS | NUMBER_5, 16, 38, gCardEnemy->monBaseData->def);
        DrawNumber(NUMBER_BLANKS | NUMBER_5, 70, 28, gCardEnemy->monBaseData->atk);
        DrawNumber(NUMBER_BLANKS | NUMBER_5, 70, 38, gCardEnemy->monBaseData->agi);
        if (gCardEnemy->monBaseData->element != ELEMENT_NONE) {
            DrawTexturePart(&gHudImage, 91, 3, 12, 12, gCardEnemy->monBaseData->element * 12 + 32, 16, 0x400, 0x400);
        }
    }
}
void Init_MISS_Icon(void) {
    MissIcon* missIconData;
    s32 i;

    missIconData = gMISSData;
    i = 8;
    while (i > 0){
        
        missIconData->displayTimer = 0;
        missIconData++;
        i--;
    }
}
void Setup_MISS_Icon(MonsterBattleData* actor) {
    MonsterBaseData* monsterData;
    s32 i;
    MissIcon* missIconData;

    missIconData = gMISSData;
    for (i = 7; i != 0 && missIconData->displayTimer != 0; i--, missIconData++) {
        
    }
    missIconData->displayTimer = 0x2D;   /* how many frames "MISS" shows */
    missIconData->pos = &actor->transform.pos;   /* where: it follows the actor */
    missIconData->offsetZ = 0.0f;   /* straight above it */
    missIconData->offsetX = 0.0f;
    monsterData = actor->transform.base.monster;
    if (monsterData->monsterType == BODY_ON_GROUND) {
        missIconData->offsetY = monsterData->height * actor->transform.scale;
    } else if (monsterData->monsterType == BODY_FLYING) {
        missIconData->offsetY = actor->stats->flyY - actor->transform.pos.y;
    } else {
        missIconData->offsetY = actor->transform.scale * 600.0;
    }
    missIconData->texS = 0x23;   /* the word's place in the picture of the status marks */
    missIconData->texT = 0x31;
    missIconData->width = 0x29;
    missIconData->height = 0xE;
}
void Draw_MISS_Icon(void) {
    HudImage* image;
    f32 x;
    f32 y;
    f32 z;
    s32 sx;
    s32 sy;
    MissIcon* icon;
    s32 n;

    gDPPipeSync(gDisplayListHead++);
    gDPLoadTLUT_pal256(gDisplayListHead++, gStatusSymbolsPalette);
    image = &gStatusSymbolsImage;
    icon = gMISSData;
    n = 8;
    while (n != 0) {
        if (icon->displayTimer != 0) {
            x = icon->offsetX;
            y = icon->offsetY;
            z = icon->offsetZ;
            if (icon->pos != NULL) {
                x += icon->pos->x;
                y += icon->pos->y;
                z += icon->pos->z;
            }
            WorldToScreen(x, y, z, &sx, &sy);
            DrawTexturePart(image, sx - (icon->width >> 1), sy - icon->height, icon->width, icon->height,
                            icon->texS, icon->texT, 0x400, 0x400);
            icon->displayTimer--;
        }
        n--;
        icon++;
    }
}
void DrawSpellLabel(s32 x, s32 y, u8* path, s32 presses, u16 context) {
    u32 spell;
    s32 flags;
    u8 avail;
    u8* name;
    s32 element;

    spell = GetSpellFromPath(presses, path);
    flags = GetSpellAvailability(spell, context);
    avail = flags;
    element = SPELL_ELEMENT(spell);
    spell &= 0xFF;                  /* RULE-EXCEPTION R30: spell becomes the index; a separate index local loses the match */
    name = gSpellNames[element][spell];
    if (avail & SPELL_LOW_SPIRITS) {
        name = gUnlearnedSpellName;
    }
    x = x - GetHUDTextWidth(name) / 2 + 0x37;
    DrawHUDText(x, y, gSpellLabelColours[avail], name);
}
/* Draws a string in the HUD's font. */
void DrawHUDText(s32 x, s32 y, s32 colour, u8* text) {
    s32 row;
    s32 s;
    s32 t;                              /* the 0x80 and 0x81 glyphs reuse it from the last letter, unset before the first */

    row = 8;
    gDPPipeSync(gDisplayListHead++);
    gDPSetTextureImage(gDisplayListHead++, G_IM_FMT_RGBA, G_IM_SIZ_16b, 1, gHudFontPalettes[colour]);
    gDPTileSync(gDisplayListHead++);
    gDPSetTile(gDisplayListHead++, G_IM_FMT_RGBA, G_IM_SIZ_4b, 0, 0x0100, G_TX_LOADTILE, 0, G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMASK, G_TX_NOLOD, G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMASK, G_TX_NOLOD);
    gDPLoadSync(gDisplayListHead++);
    gDPLoadTLUTCmd(gDisplayListHead++, G_TX_LOADTILE, 15);
    gDPPipeSync(gDisplayListHead++);
    while (*text != 0xFF) {
        if (*text == 0x80) {
            DrawClippedTexRect(x - 2, y - 1, 8, 9, 0x78, t, 0x400, 0x400);
            x++;
        } else if (*text == 0x81) {
            DrawClippedTexRect(x - 2, y - 1, 8, 9, 0x80, t, 0x400, 0x400);
            x++;
        } else if (*text == 0x82) {
            x += 4;
        } else {
            s = *text & 0xF;
            t = *text & 0x70;
            s *= 8;
            t >>= 4;
            if (t != row) {
                LoadHUDTexture(&gHudFontImage, 0, t * 9, 0xA0, 9);
                row = t;
            }
            t *= 9;
            DrawClippedTexRect(x, y, 8, 9, s, t, 0x400, 0x400);
            x += 8;
        }
        text++;
    }
}

s32 GetHUDTextWidth(u8* text) {
    s32 width = 0;

    while (*text != 0xFF) {
        if (!(*text & 0x80)) {
            width += 8;
        } else if (*text == 0x80 || *text == 0x81) {
            width++;
        } else if (*text == 0x82) {
            width += 4;
        }
        text++;
    }
    return width;
}
void DrawNumber(u16 flags, s32 x, s32 y, s32 value)
{
    u8 *p;
    u8 digits[0xC];
    s32 n;


    p = digits;
    n = count_digits(value, digits, flags);
        for (;n != 0; n--, p++)
        {
            if (*p != ' ')
            {
                DrawClippedTexRect(x, y, 8, 0xA, (*p * 8) + 32, 0x1D, 0x400, 0x400);
                x += 7;
            } else
            if (flags & (NUMBER_5 | NUMBER_2))
            {
                x += 7;

            }
        }
}
void func_80024A4C(void) {   /* empty in the original; nothing in the ROM calls it */
}

void LoadHUDTexture(HudImage* tex, s32 s, s32 t, s32 width, s32 height) {
    if (tex->ci4 == 0) {
        /* lrs / lrt one texel past the rectangle (the CI4 path below subtracts 1): a shipped off-by-one, harmless */
        gDPLoadTextureTile(gDisplayListHead++, tex->image, G_IM_FMT_CI, G_IM_SIZ_8b, tex->width, 0, s, t, s + width,
                           t + height, 0, G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMASK, G_TX_NOMASK,
                           G_TX_NOLOD, G_TX_NOLOD);
    } else {
        gDPLoadTextureTile_4b(gDisplayListHead++, tex->image, G_IM_FMT_CI, tex->width, 0, s, t, s + width - 1,
                              t + height - 1, 0, G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMASK,
                              G_TX_NOMASK, G_TX_NOLOD, G_TX_NOLOD);
    }
}
/* Draws a texture rectangle inside the clip limits (gClipLeft and the rest). `lrx` and `lry` are the width and the
 * height, not a corner. What is cut off at the left or the top moves s and t by as many texels as pixels, which is
 * right only for a texture drawn at its own size. */
void DrawClippedTexRect(s32 ulx, s32 uly, s32 lrx, s32 lry, s32 s, s32 t, s32 dsdx, s32 dtdy) {
    ulx += gScreenOffsetX;
    lrx += ulx;
    uly += gScreenOffsetY;
    if (lrx < gClipLeft) {
        return;
    }
    lry += uly;
    if (lry < gClipTop || gClipRight < ulx || gClipBottom < uly) {
        return;
    }
    if (gClipRight < lrx) {
        lrx = gClipRight;
    }
    if (gClipBottom < lry) {
        lry = gClipBottom;
    }
    if (ulx < gClipLeft) {
        s = s - ulx + gClipLeft;
        ulx = gClipLeft;
    }
    if (uly < gClipTop) {
        t = t - uly + gClipTop;
        uly = gClipTop;
    }
    gSPTextureRectangle(gDisplayListHead++, ulx << 2, uly << 2, lrx << 2, lry << 2, G_TX_RENDERTILE, s << 5, t << 5, dsdx,
                        dtdy);
}
void DrawTexturePart(HudImage* image, s32 ulx, s32 uly, s32 lrx, s32 lry, s32 s, s32 t, s32 dsdx, s32 dtdy) {
    LoadHUDTexture(image, s, t, lrx, lry);
    DrawClippedTexRect(ulx, uly, lrx, lry, s, t, dsdx, dtdy);
}
/* An empty inventory, and the two palettes of the item icons. */
void Inventory_Init(void) {
    s32 i;
    u8* slot;


    dma_write(item_icon_palettes_ROM_START, gInventoryPalette, 0x400);   /* the icons' two palettes, colour and grey */
    i = 8;
    slot = gVisibleInvItemIDs;
    do {
        i--;
        *slot++ = ITEM_NONE;
    } while (i != 0);
    
    slot = gInventory;
    
    i = INVENTORY_SIZE + 1;
     while (i != 0){
        i--;
        *slot++ = ITEM_NONE;
    }
    
    gItemScroll = 0;
    gItemCursor = 0;
    gItemStickTravel = 0;
}
s32 InventoryHasRoom(void) {
    s32 room;

    if (gInventory[INVENTORY_SIZE - 1] != ITEM_NONE) {
        room = 0;
    } else {
        room = 1;
    }
    return room;
}
u32 CountItem(u8 itemID) {
    s32 i;
    s32 count;
    u8* item;

    count = 0;
    i = INVENTORY_SIZE;
    for (item = gInventory; i != 0 && *item != ITEM_NONE; i--, item++) {
        if (*item == itemID) {
            count++;
        }
    }
    return count;
}
u32 CountInventory(void) {
    s32 i;
    s32 count;
    u8* item;

    count = 0;
    i = INVENTORY_SIZE;
    for (item = gInventory; i != 0 && *item != ITEM_NONE; i--, item++) count++;
    return count;
}
void AddItemToInventory(u8 itemID) {
    s32 i = 0;

    do {
        if (gInventory[i] == ITEM_NONE) {
            break;
        }
        i++;
    } while (i < INVENTORY_SIZE);

    /* BUG: with every slot taken, i is INVENTORY_SIZE: the item overwrites the ITEM_NONE after the last slot,
       which RemoveKeyItem's walk relies on to stop */
    gInventory[i] = itemID;
}
s32 CheckIfItemUsable(u8 itemIndex) {
    s32 can_use_item;
    ItemData* item_data;
    s32 in_combat;

    can_use_item = 0;
    in_combat = gBattleState & BATTLE_ACTIVE;

    if (in_combat && (gItemData[itemIndex].canBeUsed & ITEM_USE_BATTLE)) {
        can_use_item = 1;
    } else if (!in_combat && (gItemData[itemIndex].canBeUsed & ITEM_USE_FIELD)) {
        can_use_item = 1;
    }

    item_data = &gItemData[itemIndex];

    if (can_use_item) {
        can_use_item = gItemCheckHandlers[item_data->type](&gPlayerState.brian.transform, item_data);
    }

    if (can_use_item) {
        StartBrianUseItem(itemIndex);
    }

    return can_use_item;
}
/* Uses an item, by the handler of its type (gItemUseHandlers). */
void UseItem(u8 itemID, MonsterBattleData* brian) {
    gItemUseHandlers[gItemData[itemID].type](brian, &gItemData[itemID], itemID, brian);
}
/* Removes the first inventory item of type ITEM_TYPE_UNUSED_F whose itemArg1 is id. No item record has that type
   and no code calls this function, so what the type was for is unknown: the "key" in the name rests on an earlier
   reading, not on the code. */
s32 RemoveKeyItem(u16 id) {
    s32 found;
    u8* item;
    s32 i;
    ItemData* data;

    found = 0;
    item = gInventory;
    i = INVENTORY_SIZE;
    while (!found && *item != ITEM_NONE) {
        data = &gItemData[*item++];
        if (data->type == ITEM_TYPE_UNUSED_F) {
            found = id == data->itemArg1;
        }
        i--;
    }
    if (found) {
        item--;
        while (i != 0) {
            *item = item[1];
            i--;
            item++;
        }
        *item = ITEM_NONE;
    }
    return found;
}
/* The item bar (R): moves its cursor, draws it, and starts the use of the item chosen. */
void ItemMenu(void) {
    s32 i;                  /* a count down: the rows shown, the cache slots, the icons drawn, the items moved up */
    s32 k;                  /* a search's count down; then the icon's cache slot (RULE-EXCEPTION R30: one stack word for both; a separate slot local moves the frame and takes another register) */
    s32 shown;              /* the rows shown, at most 8 */
    u8 id;                  /* the row's item */
    s32 moved;              /* set when the stick moved the cursor or the list */
    s32 x;                  /* the stick's x past the dead zone; then the icons' x; then the cursor's x (RULE-EXCEPTION R30: one stack word for all three; a separate local moves the frame) */
    s32 lit;                /* the lit palette is loaded */
    u16* phase;             /* the cursor's and the arrows' bob phase */
    u8* item;               /* walks the inventory */
    u8* cache;              /* walks the cached item ids */
    u8* freeTop;            /* the top of the free slots */
    u8 free[8];             /* the cache slots no shown item uses */
    s32 bob;                /* the cursor's bobbing y; then the arrows' bob offset (RULE-EXCEPTION R30: one stack word for both; a separate local moves the frame) */

    phase = &gItemMenuBobPhase;
    gSPDisplayList(gDisplayListHead++, gItemMenuSetupGfx);
    DrawItemBox(70, 127, 178, 22);
    DrawItemBox(72, 68, 173, 54);
    gSPDisplayList(gDisplayListHead++, gItemLabelGfx);
    gSPDisplayList(gDisplayListHead++, gItemNameLabelGfx);
    x = gStickX;
    if (x > 5) {
        x -= 5;
    } else if (x < -5) {
        x += 5;
    } else {
        x = 0;
    }
    item = &gInventory[gItemScroll];
    for (i = 8; i != 0 && *item != ITEM_NONE; i--) {
        item++;
    }
    shown = 8 - i;
    if (shown != 0) {
        moved = 0;
        if (x != 0) {
            if (gItemStickTravel != 0 && (x ^ gItemStickTravel) < 0) {
                gItemStickTravel = 0;
            } else {
                gItemStickTravel += x;
                if (gItemStickTravel > 250) {
                    gItemStickTravel = 0;
                    moved++;
                    gItemCursor++;
                    if (gItemCursor >= shown) {
                        gItemCursor = shown - 1;
                        if (gItemScroll < INVENTORY_SIZE - shown) {
                            gItemScroll++;
                            if (gInventory[gItemScroll + shown - 1] == ITEM_NONE) {
                                gItemScroll--;
                                moved--;
                            }
                        }
                    }
                } else if (gItemStickTravel < -250) {
                    gItemStickTravel = 0;
                    moved++;
                    gItemCursor--;
                    if (gItemCursor < 0) {
                        gItemCursor = 0;
                        if (gItemScroll > 0) {
                            gItemScroll--;
                        } else {
                            moved--;
                        }
                    }
                }
                if (moved) {
                    PlaySound(0, SFX_TYPING, 0xFF);
                }
            }
        } else {
            gItemStickTravel = 0;
        }
        item = &gInventory[gItemScroll];
        freeTop = free;
        cache = gVisibleInvItemIDs;
        for (i = 8; i != 0; i--) {
            for (k = shown; k != 0 && *cache != *item; k--) {
                item++;
            }
            if (k == 0) {
                *freeTop++ = 8 - i;
            }
            cache++;
            item = &gInventory[gItemScroll];
        }
        x = 107 << 2;
        i = shown;
        gSPDisplayList(gDisplayListHead++, gItemIconGreyGfx);
        lit = FALSE;
        while (i != 0 && (id = *item) != ITEM_NONE) {
            k = 8;
            for (cache = gVisibleInvItemIDs; k != 0 && id != *cache; k--) {
                cache++;
            }
            if (k == 0) {
                k = *--freeTop;
                gVisibleInvItemIDs[k] = id;
                dma_write(item_icon_palettes_ROM_START + (*item << 8) + 0x400, &gItemIconCache[k << 8], 0x100);
            } else {
                k = 8 - k;
            }
            gDPLoadTextureBlock(gDisplayListHead++, &gItemIconCache[k << 8], G_IM_FMT_CI, G_IM_SIZ_8b, 16, 16, 0,
                                G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMASK, G_TX_NOMASK,
                                G_TX_NOLOD, G_TX_NOLOD);
            if (gItemCursor == (shown - i)) {
                gDPSetEnvColor(gDisplayListHead++, 255, 255, 255, 255);
                gDPLoadTLUT_pal256(gDisplayListHead++, gInventoryPalette);
                lit = TRUE;
            } else if (lit) {
                gDPSetEnvColor(gDisplayListHead++, 127, 127, 127, 255);
                gDPLoadTLUT_pal256(gDisplayListHead++, &gInventoryPalette[256]);
                lit = FALSE;
            }
            gSPTextureRectangle(gDisplayListHead++, x, 131 << 2, x + (16 << 2), 147 << 2, G_TX_RENDERTILE, 0, 0,
                                1 << 10, 1 << 10);
            x += 17 << 2;
            item++;
            i--;
        }
        x = gItemCursor * (17 << 2) + (117 << 2);
        bob = (124 << 2) - ((sins(*phase & 0x7FFF) >> 11) & ~3);
        gSPDisplayList(gDisplayListHead++, gItemCursorGfx);
        gSPTextureRectangle(gDisplayListHead++, x, bob, x + (12 << 2), bob + (12 << 2), G_TX_RENDERTILE, 78 << 5, 0,
                            1 << 10, 1 << 10);
        if (shown == 8) {
            bob = sins((*phase * 2) & 0x7FFF) >> 13;
            gDPLoadTextureTile(gDisplayListHead++, gHudTexture, G_IM_FMT_CI, G_IM_SIZ_8b, 176, 0, 90, 0, 146, 13, 0,
                               G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMIRROR | G_TX_WRAP, G_TX_NOMASK, G_TX_NOMASK,
                               G_TX_NOLOD, G_TX_NOLOD);
            if (gItemScroll != 0) {
                gSPTextureRectangle(gDisplayListHead++, 134 << 2, 148 << 2, 141 << 2, 155 << 2, G_TX_RENDERTILE,
                                    112 << 5, 0, 1 << 10, 1 << 10);
                gSPTextureRectangle(gDisplayListHead++, (119 - bob) << 2, 146 << 2,
                                    (133 - bob) << 2, 157 << 2, G_TX_RENDERTILE, 119 << 5, 0, 1 << 10, 1 << 10);
            }
            if (gInventory[gItemScroll + 8] != ITEM_NONE) {
                gSPTextureRectangle(gDisplayListHead++, 210 << 2, 148 << 2, 217 << 2, 155 << 2, G_TX_RENDERTILE,
                                    112 << 5, 0, 1 << 10, 1 << 10);
                gSPTextureRectangle(gDisplayListHead++, (bob + 218) << 2, 146 << 2,
                                    (bob + 232) << 2, 157 << 2, G_TX_RENDERTILE, 133 << 5, 0, 1 << 10, 1 << 10);
            }
        }
        gSPDisplayList(gDisplayListHead++, gItemTextSetupDL);
        DrawString(119, 72, gItemNamePtrs[gInventory[gItemScroll + gItemCursor]]);
        DrawString(78, 90, gItemDescriptionPtrs[gInventory[gItemScroll + gItemCursor]]);
        if ((gButtonsPressed & 0xA000) && CheckIfItemUsable(gInventory[gItemScroll + gItemCursor])) {
            item = &gInventory[gItemScroll + gItemCursor];
            i = INVENTORY_SIZE - 1 - gItemScroll - gItemCursor;
            while (i != 0) {
                *item = item[1];
                i--;
                item++;
            }
            *item = ITEM_NONE;
            gGameState &= ~GAME_STATE_ITEM_MENU;
            StartScreenFade(6, FADE_BRIGHTEN, &gFadeRampBlack16[5]);
            if (gInventory[gItemScroll + gItemCursor] == ITEM_NONE) {
                if (gItemScroll > 0) {
                    gItemScroll--;
                } else if (gItemCursor > 0) {
                    gItemCursor--;
                }
            } else if (gInventory[gItemScroll + 7] == ITEM_NONE && gItemScroll > 0) {
                gItemScroll--;
            }
        }
        *phase += 0x300;
    }
}

s32 NoEffectItem(ActorTransform* pos, ItemData* item) {
    return 0;
}
s32 CheckIfHealingNeeded(ActorTransform* brian, ItemData* item) {
    BrianData1* stats;
    s32 usable;

    usable = FALSE;
    stats = brian->base.player;
    /* BUG (as in Quest): only "not equal to the maximum" is tested, so a value above the maximum still heals */
    if ((item->itemArg1 != 0) && (stats->maxHP != stats->currHP)) {
        usable = TRUE;
    }
    if ((item->itemArg2 != 0) && (stats->maxMP != stats->currMP)) {
        usable = TRUE;
    }
    return usable;
}
s32 CheckIfTeleportPossible(ActorTransform* brian, ItemData* item) {
    s32 usable;

    if (((gMapFlags & (MAP_IS_INTERIOR | MAP_IS_DUNGEON)) != 0) || ((gSubmapHeader->flags & SUBMAP_NO_RETURN) != 0)) {
        usable = FALSE;
    } else {
        usable = TRUE;
    }
    return usable;
}
s32 CheckIfSpellItemUsable(ActorTransform* brian, ItemData* item) {
    s32 usable;

    usable = TRUE;
    if ((gBattleState & BATTLE_BOSS) && (item->canBeUsed & ITEM_NOT_BOSS)) {  /* 8: not in a boss battle */
        usable = FALSE;
    }
    return usable;
}
void UseNoEffectItem(MonsterBattleData* user, ItemData* item) {

}
void UseHealingItem(MonsterBattleData* BrianData, ItemData* item)
{
    u16 delta;
    BrianData1* status = BrianData->transform.base.player;
    EffectSpawnDef* temp;
    
    if (item->itemArg1 != 0) {
        delta = (status->maxHP - status->currHP);
        if (item->itemArg1 < delta) {
            delta = item->itemArg1;
        }
        
        status->currHP += delta;
        SpawnDamageNumber(BrianData, DIGITS_HP, delta);
    }
    if (item->itemArg2 != 0) {
        delta = (status->maxMP - status->currMP);
        if (item->itemArg2 < delta) {
            delta = item->itemArg2;
        }
        status->currMP += delta;
        SpawnDamageNumber(BrianData, DIGITS_MP, delta);
    }
    gItemLightRingSize.x = gBaseItemLightRingData.healItemLightWidth;
    gItemLightRingSize.y = gBaseItemLightRingData.healItemLightHeight;
    gItemLightRingSize.scale = 1.0f;
    temp = &gItemEffectModels[gBaseItemLightRingData.healLightModel];
    SpawnEffectObject(gBaseItemLightRingData.healLightColour, gBaseItemLightRingData.healLightFlags, BrianData->transform.pos.x, BrianData->transform.pos.y, BrianData->transform.pos.z, 0.0, temp, &gItemLightRingSize, &BrianData->transform);
    PlaySound(0, SFX_HEAL, 0xFF);
}
/* The Wings: takes Brian to their town (gWingData). */
void UseWings(ActorTransform* brian, ItemData* item) {
    EffectSpawnDef* ring;

    gGameState |= GAME_STATE_MAP_CHANGE;
    gModeCountdown = 0x16;
    gPendingWarp.map = (s32)gWingData[item->itemArg1].mapID;
    gPendingWarp.submap = (s32)gWingData[item->itemArg1].submapID;
    gPendingWarp.entrance = -1;
    gBrianSpawnX = gWingData[item->itemArg1].xpos;   /* the place itself: entrance -1 says that Brian arrives at none */
    gBrianSpawnZ = gWingData[item->itemArg1].zpos;
    gBrianSpawnYaw = gWingData[item->itemArg1].yrot;
    gArrivalFlags = WARP_ARRIVAL;
    gPlayerState.animCue = 0;
    gTransitionStyle = TRANSITION_WHITE;
    gItemLightRingSize.x = gBaseItemLightRingData.wingLightWidth;
    gItemLightRingSize.y = gBaseItemLightRingData.wingLightHeight;
    gItemLightRingSize.scale = 1.0f;
    ring = &gItemEffectModels[gBaseItemLightRingData.wingLightModel];
    SpawnEffectObject(gBaseItemLightRingData.wingLightColour, gBaseItemLightRingData.wingLightFlags, brian->pos.x, brian->pos.y, brian->pos.z, 0.0f, ring, &gItemLightRingSize, brian);
    PlaySound(0, SFX_ITEM_GET, 0xFF);
}
void UseSpellItem(MonsterBattleData* brian, ItemData* item) {
    SpawnSpell(brian, item->itemArg1, 0, SPELLSLOT_SURE);
}
void DrawItemBox(s32 ulx, s32 uly, s32 width, s32 height) {

    gDPPipeSync(gDisplayListHead++);
    
    gDPSetCycleType(gDisplayListHead++, G_CYC_FILL);
    
    gDPSetRenderMode(gDisplayListHead++, G_RM_NOOP, G_RM_NOOP2);
    
    gDPSetFillColor(gDisplayListHead++, 0x00010001);
    
    gDPFillRectangle(gDisplayListHead++,  ulx, uly, (ulx + width), uly);

    gDPFillRectangle(gDisplayListHead++, ulx, (uly + height), (ulx + width) , (uly + height));

    gDPFillRectangle(gDisplayListHead++, ulx , uly, ulx, (uly + height) );

    gDPFillRectangle(gDisplayListHead++, ulx + width, uly, (ulx + width), uly + height );

    gDPFillRectangle(gDisplayListHead++ , ((ulx + 3)), ((uly + height) + 1), ((ulx + width) + 2) , ((uly + height) + 2));

    gDPFillRectangle(gDisplayListHead++, ((ulx + width) + 1), (uly + 3) , ((ulx + width) + 2), ((uly + height) + 1));

    gSPDisplayList(gDisplayListHead++, gItemBoxGfx);

    /* two corners by a shift and two by a product: the values are the same, the compiled code is not */
    gSPTextureRectangle(gDisplayListHead++, ((ulx + 1) <<2) ,((uly+1)<<2), ((ulx + width) * 4), ((uly + height) * 4) , G_TX_RENDERTILE, 0, 0, qs510(1), qs510(1));

}
