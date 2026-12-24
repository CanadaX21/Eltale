/* The spells: whether one can be cast, its flight, what it touches and does, the statuses it leaves; and the one
 * function that every effect is made with. (docs/SPELLS.md, docs/BATTLE.md) */
#include "common.h"
BSS_ORDER_PAD(128)
#include "battle/spells.h"
#include "graphics/camera.h"
#include "world/collision.h"
#include "graphics/effects.h"
#include "interface/hud_items.h"
#include "graphics/lighting.h"
#include "system/math.h"
#include "graphics/screen_fade.h"
#include "audio/sound.h"
#include "battle/encounter.h"
#include "system/main.h"
#include "world/map.h"
#include "battle/spell_data.h"
#include "world/map_ids.h"
#include "battle/spell_ids.h"
/* local declaration: the variables this file uses from actors/npc_enemy.h and actors/player.h, which it does not include (RULE-EXCEPTION R25, the note below): declared here, as the functions are. */
extern s32 gEnemyCount;
extern EnemyAction gEnemies[];   /* enemy table, 6 x 0x130 (Quest D_8007C998) */
extern s32 gArrivalFlags;
extern PlayerState gPlayerState;
extern BrianData1 gBrianStats;   /* Brian's stats */

/* RULE-EXCEPTION R25: this file includes neither actors/player.h nor actors/npc_enemy.h. It calls DamageBrian, DamageEnemy and
 * GetEnemyIndex with no declaration in scope, as the original evidently did: SpellEffect_InstantKill passes
 * DamageBrian a fourth argument its prototype refuses, and with DamageEnemy's prototype (u16 parameters)
 * SpellEffect_Damage compiles differently. The other player and enemy functions it calls are declared
 * in this file. */
MonsterBattleData* SpellTouch_Near();   /* RULE-EXCEPTION R25: unprototyped; defined below with two parameters
                                         * (K&R), and SpellTouch_Landed calls it with none */
/* ---- spells.c's .bss (0x80085F90-0x800863F0): the spells' lighting, slots, queues and
   samples. Defined in their storage order, the order its header declares them in: IDO 5.3 lays the unit's
   .bss out by those declarations (include/bss_order.h), and it 8-aligns every variable of 8
   bytes or more. The D_ name marked unreferenced is space no code addresses (an unknown variable). ---- */
s32 gSpellLightState;
s32 gSpellLightTimer;
SpellSlot gSpellSlots[16];               /* the spell slots */
SpellQueue gSpellQueues[4];              /* ResetSpells clears 4 */
OddVector gSpellOffset;                  /* an offset the spells turn (x, y as a Coordinates2D) and an effect's
                                            size (x, y and scale: the spell visuals pass it to
                                            SpawnEffectObject) */
EnemyAction* gLastAutoHitEnemy;          /* last enemy hit by an auto-hit spell (Quest D_800871DC) */
CollisionPollingResult gGroundSample;    /* the spells' ground sample (Quest D_800871E0) */

/* ---- spells.c's .data (0x8004EC90-0x8004EE1C, ROM 0x4F890): the spell system's handler
   tables, each indexed by a field of the spell's SpellDef, the hit mask bits, the spells' motion tables, then the
   accuracy and status tables, in their storage order (the four zero bytes after gStatusDurationSelf are IDO's pad of
   the unit to 16). ---- */
SpellOriginHandler gSpellOriginHandlers[] = {   /* by SpellDef.originType: where the spell starts */
    SpellOrigin_Feet, SpellOrigin_Middle, SpellOrigin_Above, SpellOrigin_FrontMiddle, SpellOrigin_FrontAbove,
    SpellOrigin_BehindAbove, SpellOrigin_TargetFeet, SpellOrigin_RandomAbove, SpellOrigin_AheadRight, SpellOrigin_HighAhead,
};
SpellTargetHandler gSpellTargetHandlers[] = { SpellTarget_Facing, SpellTarget_FirstEnemy, SpellTarget_Self };   /* by SpellDef.target_type */
SpellMovementHandler gSpellMovementHandlers[] = { SpellMove_Flies, SpellMove_Stays, SpellMove_Stays };   /* by SpellDef.projectile_type */
SpellTouchHandler gSpellTouchHandlers[] = {   /* by SpellDef.touchMode; SpellTouch_Landed takes the spell alone */
    SpellTouch_Near, SpellTouch_Sure, (SpellTouchHandler) SpellTouch_Landed,
};
SpellEffectHandler gSpellEffectHandlers[] = {   /* by SpellDef.spell_type */
    SpellEffect_Damage, SpellEffect_Heal, SpellEffect_DrainMP, SpellEffect_Escape, SpellEffect_Return,
    SpellEffect_StatusOnly, SpellEffect_Exit, SpellEffect_InstantKill, SpellEffect_Cure, SpellEffect_DamageCure,
};
ApplyStatusHandler gApplyStatusHandlers[] = {   /* by status slot: each takes the slot's level from SpellDef.effects */
    ApplyStatus_Shrunk, ApplyStatus_Drain, ApplyStatus_AttackUp, ApplyStatus_Immobile, ApplyStatus_MoveScale, ApplyStatus_AgilityScale,
    ApplyStatus_Silence, ApplyStatus_Revealed, ApplyStatus_SpellBarrier, ApplyStatus_MpAbsorb, ApplyStatus_DefenceScale, ApplyStatus_Slot11,
};
u16 gHitMaskBits[] = {   /* by spell slot: the slot's bit in an actor's hitMask (TestSpellHitMask, SetSpellHitMask) */
    0x0001, 0x0002, 0x0004, 0x0008, 0x0010, 0x0020, 0x0040, 0x0080,
    0x0100, 0x0200, 0x0400, 0x0800, 0x1000, 0x2000, 0x4000, 0x8000,
};
SpellTable5 gSpellLaunchSpeeds = { { 2.0f, 3.0f, 4.0f, 6.0f, 7.0f } };   /* a flying spell's speed as it starts, by SpellDef.launchSpeed */
SpellTable5 gSpellHomingStrength = { { 0.0f, 1.0f, 2.0f, 10.0f, 10.0f } };   /* how hard it is steered, by SpellDef.homing */
SpellTable5 gSpellSpeeds = { { 0.4f, 0.5f, 0.7f, 1.0f, 1.2f } };   /* the push it gets each frame, by SpellDef.speed */
u16 gElementPowerOrder[] = {   /* CalcSpellPower reads three entries from the spell's element x 2: the opposite
                                  element (its spirit counts /16), then the other two (/8 each). The reads overlap:
                                  fire's start here, earth's two on, water's four, wind's six. No spell's element is 4,
                                  so no code reads the tenth entry */
    ELEMENT_WATER, ELEMENT_EARTH, ELEMENT_WIND, ELEMENT_WATER, ELEMENT_FIRE, ELEMENT_WIND, ELEMENT_EARTH, ELEMENT_FIRE, ELEMENT_WATER, 0,
};
u32 gAccuracyResults[] = { 1, 2, 0 };   /* RollSpellAccuracy's result, by its roll's outcome */
u8 gStatusChances[] = { 0x18, 0x18, 0x18, 0x10, 0x18, 0x18, 0x10, 0x18, 0x18, 0x18, 0x18, 0x18 };   /* by status slot: out of 32 for Brian (28 with wind at 50) or 64 for enemies (RollStatus) */
u32 gStatusDurationOther[] = { 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3 };   /* by status slot: turns on another target, rand(n) + 2 */
u32 gStatusDurationSelf[] = { 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5 };   /* on the caster itself, rand(n) + 3 */
void ShowEnemyMiss(MonsterBattleData* actor);
void StartBrianDodge();   /* RULE-EXCEPTION R25: unprototyped; this caller passes the caster, the definition in player.c takes nothing */

void ResetSpells(void) {
    s32 i;

    for (i = 0; i < 16; i++) {
        gSpellSlots[i].lifetime = 0;
    }
    for (i = 0; i < 4; i++) {
        gSpellQueues[i].shots_left = 0;
    }
    gSpellLightState = 0;
}

s32 GetSpellFromPath(u16 presses, u8* path) {
    SpellDef* def;
    u8 element;
    u8 tmp;
    u32 i;
    u32 j;
    u8 sorted[3];

    element = path[0];
    for (i = 0; i < presses; i++) {
        sorted[i] = path[i];
    }
    if (presses >= 3) {
        if (sorted[2] < sorted[1]) {
            tmp = sorted[2];
            sorted[2] = sorted[1];
            sorted[1] = tmp;
        }
    }
    def = gSpellDefs[element];
    for (i = 15; i != 0; i--, def++) {
        if (presses == def->presses) {
            for (j = 0; j < def->presses; j++) {
                if (sorted[j] != def->path[j]) {
                    break;
                }
            }
            if (j == def->presses) {
                break;
            }
        }
    }
    if (i == 0) {
        i = 15;
    }
    return (element << 8) - i + 15;
}
s32 GetSpellAvailability(u32 spell, u16 mp) {
    s32 element;
    SpellDef* def;
    s32 result;

    result = 0;
    element = SPELL_ELEMENT(spell);
    spell &= 0xFF;                  /* RULE-EXCEPTION R30: spell becomes the index, as in DrawSpellLabel; a separate index local loses the match */
    def = &gSpellDefs[element][spell];
    if (gPlayerState.stats->spirits[element] < def->minSpirits) {
        result = SPELL_LOW_SPIRITS;
    }
    if (!(((gBattleState & BATTLE_ACTIVE) ? SPELL_IN_BATTLE : SPELL_IN_FIELD) & def->flags)) {
        result |= SPELL_NOT_HERE;
    }
    if (mp < gSpellMpCosts[def->presses - 1]) {
        result |= SPELL_LOW_MP;
    }
    return result;
}

void ClearHitMaskBit();   /* RULE-EXCEPTION R25: unprototyped; this caller passes four arguments (a0-a3), the definition takes one (four parameters add -g3 arg stores) */
void SpawnSpell(MonsterBattleData* caster, u32 spell, s32 shot, u16 flags) {
    SpellQueue* queue;
    SpellSlot* slot;
    s32 i;
    s32 element;
    SpellDef* def;
    s32 index;
    SpellTable5 launchSpeeds;
    SpellAnimDef* anim;

    launchSpeeds = gSpellLaunchSpeeds;
    if (shot == 0) {
        SetLightAnimLights(gMapLightAnim, 2, 8, gSpellCastLights);
        gSpellLightState |= SPELL_LIGHT_DARK;
        gSpellLightTimer = 8;
    }
    element = SPELL_ELEMENT(spell);
    index = SPELL_INDEX(spell);
    def = &gSpellDefs[element][index];
    anim = &gSpellAnimDefs[element][index];
    if ((shot == 0) && (def->shots >= 2)) {
        queue = gSpellQueues;
        i = 3;
        while (i != 0 && queue->shots_left != 0) {
            i--;
            queue++;
        }
        queue->shots_left = def->shots - 1;
        if (flags & SPELLSLOT_BOOSTED) {
            queue->shots_left *= 2;
        }
        queue->timer = def->shot_gap + 1;
        queue->shot = 0;
        queue->spell = spell;
        queue->flags = flags;
        queue->def = def;
        queue->caster = caster;
    }
    slot = gSpellSlots;
    i = 15;
    while (i != 0 && slot->lifetime != 0) {
        i--;
        slot++;
    }
    slot->school = element;
    slot->index = index;
    slot->caster = caster;
    slot->target = NULL;
    slot->def = def;
    slot->anim = anim;
    slot->lifetime = def->lifetime;
    slot->delay = def->delay;
    slot->trail_timer = 100;
    slot->flags = flags;
    ClearHitMaskBit(15 - i, index, def, element);
    switch (def->projectile_type) {
        case SPELL_MOVE_FLIES:
            gSpellOffset.x = gSpellLaunchDirections[(def->launchDirection + shot) & 7].x * launchSpeeds.v[def->launchSpeed];
            gSpellOffset.y = gSpellLaunchDirections[(def->launchDirection + shot) & 7].z * launchSpeeds.v[def->launchSpeed];
            rotateCoordinatesByAngle(caster->transform.yrot, (Coordinates2D*)&gSpellOffset);
            slot->vx = gSpellOffset.x;
            slot->vz = gSpellOffset.y;
            if (def->gravity & SPELL_STARTS_LEVEL) {
                slot->vy = 0.0f;
            } else {
                slot->vy = gSpellLaunchDirections[(def->launchDirection + shot) & 7].y * launchSpeeds.v[def->launchSpeed];
            }
            if (flags & SPELLSLOT_BOOSTED) {
                slot->lifetime += slot->lifetime >> 1;
            }
            break;
        case SPELL_MOVE_STAYS:
        case SPELL_MOVE_STAYS_2:
            slot->vz = 0.0f;
            slot->vy = 0.0f;
            slot->vx = 0.0f;
            break;
    }
    gSpellTargetHandlers[def->target_type](slot);
    if (slot->target != NULL) {
        gSpellOriginHandlers[def->originType](slot, caster);
        if (def->groundMode == SPELL_GROUND_FOLLOWS) {
            PollWorldCollision(slot->x, slot->y, slot->z, POLL_MASK_OBJECTS, &gGroundSample);
            slot->y = gGroundSample.y;
        }
        StartSpellVisual(slot, slot->caster);
        return;
    }
    slot->lifetime = 0;
}
void SpellOrigin_Feet(SpellSlot* spell, MonsterBattleData* monster) {

    spell->x = monster->transform.pos.x;
    spell->z = monster->transform.pos.z;
    if (monster->transform.base.monster->monsterType == BODY_FLYING) {
        spell->y = monster->stats->flyY - (monster->transform.base.monster->radius * monster->transform.scale);
        return;
    }
    spell->y = monster->transform.pos.y;
}
void SpellOrigin_Middle(SpellSlot* spell, MonsterBattleData* monster) {
    
    spell->x = monster->transform.pos.x;
    spell->z = monster->transform.pos.z;
    if (monster->transform.base.monster->monsterType == BODY_FLYING) {
        spell->y = monster->stats->flyY;
        return;
    }
    spell->y = monster->transform.pos.y + monster->transform.base.monster->height * 0.5 * monster->transform.scale;
}
void SpellOrigin_Above(SpellSlot* spell, MonsterBattleData* monster) {

    spell->x = monster->transform.pos.x;
    spell->z = monster->transform.pos.z;
    if (monster->transform.base.monster->monsterType == BODY_FLYING) {
        spell->y = (monster->stats->flyY + (monster->transform.base.monster->radius * monster->transform.scale) + spell->def->radius);
        return;
    }
    spell->y = (monster->transform.pos.y + (2.0 * monster->transform.base.monster->height * monster->transform.scale) + spell->def->radius);
}
void SpellOrigin_FrontMiddle(SpellSlot* spell, MonsterBattleData* monster) {

    gSpellOffset.x = 0.0f;
    gSpellOffset.y = (monster->transform.base.monster->radius * monster->transform.scale) + spell->def->radius;
    rotateCoordinatesByAngle(monster->transform.yrot, (Coordinates2D*)&gSpellOffset);
    spell->x = monster->transform.pos.x + gSpellOffset.x;
    spell->z = monster->transform.pos.z + gSpellOffset.y;
    if (monster->transform.base.monster->monsterType == BODY_FLYING) {
        spell->y =  monster->stats->flyY;
        return;
    }
    spell->y =  ( monster->transform.pos.y + ( monster->transform.base.monster->height * 0.5 *  monster->transform.scale));
}
void SpellOrigin_FrontAbove(SpellSlot* spell, MonsterBattleData* monster) {

    gSpellOffset.x = 0.0f;
    gSpellOffset.y = (monster->transform.base.monster->radius * monster->transform.scale) + spell->def->radius;
    rotateCoordinatesByAngle(monster->transform.yrot, (Coordinates2D*)&gSpellOffset);
    spell->x = monster->transform.pos.x + gSpellOffset.x;
    spell->z = monster->transform.pos.z + gSpellOffset.y;
    if (monster->transform.base.monster->monsterType == BODY_FLYING) {
        spell->y = monster->stats->flyY + (monster->transform.base.monster->radius * monster->transform.scale) + spell->def->radius;
        return;
    }
    spell->y =  ( monster->transform.pos.y+ (2.0 *  monster->transform.base.monster->height *  monster->transform.scale) +  spell->def->radius);
}
void SpellOrigin_BehindAbove(SpellSlot* spell, MonsterBattleData* monster) {

    gSpellOffset.x = 0.0f;
    gSpellOffset.y = (-monster->transform.base.monster->radius * monster->transform.scale) + spell->def->radius;
    rotateCoordinatesByAngle(monster->transform.yrot, (Coordinates2D*)&gSpellOffset);
    spell->x = monster->transform.pos.x + gSpellOffset.x;
    spell->z = monster->transform.pos.z + gSpellOffset.y;
    if (monster->transform.base.monster->monsterType == BODY_FLYING) {
        spell->y = monster->stats->flyY + (monster->transform.base.monster->radius * monster->transform.scale) + spell->def->radius;
        return;
    }
    spell->y =  (monster->transform.pos.y + (2.0 *  monster->transform.base.monster->height *  monster->transform.scale) +  spell->def->radius);
}
void SpellOrigin_TargetFeet(SpellSlot* spell, MonsterBattleData* monster) {

    if (spell->target != NULL) {
        monster = spell->target;
    }
    spell->x = monster->transform.pos.x;
    spell->z = monster->transform.pos.z;
    if (monster->transform.base.monster->monsterType == BODY_FLYING) {
        spell->y = monster->stats->flyY - (monster->transform.base.monster->radius * monster->transform.scale);
        return;
    }
    if (monster->transform.base.monster->monsterType == BODY_LAST_BOSS) {
        spell->y = monster->transform.pos.y + (100.0f * monster->transform.scale);
        return;
    }
    spell->y = monster->transform.pos.y;
}
void SpellOrigin_RandomAbove(SpellSlot* spell, MonsterBattleData* monster) {

    gSpellOffset.x = 0.0f;
    gSpellOffset.y = (f32) getRandomNumber(20) + 20.0;
    rotateCoordinatesByAngle((f32) getRandomNumber(16) * M_PI / 8 - M_PI, (Coordinates2D*)&gSpellOffset);
    spell->x = monster->transform.pos.x + gSpellOffset.x;
    spell->z = monster->transform.pos.z + gSpellOffset.y;
    if (monster->transform.base.monster->monsterType == BODY_FLYING) {
        spell->y = monster->stats->flyY + (monster->transform.base.monster->radius * monster->transform.scale) + spell->def->radius;
        return;
    }
    spell->y = monster->transform.pos.y + (2.0 * monster->transform.base.monster->height * monster->transform.scale) + spell->def->radius;
}
/* Starts the spell at the caster's feet (a flying caster's flyY minus its radius), ahead of the caster and 1.5 times as
 * far to its right. "Ahead" is the distance to the target for an enemy, and ten times his collision radius for Brian. */
void SpellOrigin_AheadRight(SpellSlot *spell, MonsterBattleData *monster)
{
    f32 d;
    f32 dx;
    f32 dist;

    if (monster->transform.actorFlags & ACTOR_IS_ENEMY)
    {
        d = spell->target->transform.pos.x - monster->transform.pos.x;
        dx = d;
        d = spell->target->transform.pos.z - monster->transform.pos.z;
        dist = sqrtf((dx * dx) + (d * d));
    }
    else
    {
        dist = monster->transform.base.monster->radius * 10.0 * monster->transform.scale;
    }
    gSpellOffset.y = dist;
    gSpellOffset.x = dist * 1.5;
    rotateCoordinatesByAngle(monster->transform.yrot, (Coordinates2D*)&gSpellOffset);
    spell->x = monster->transform.pos.x + gSpellOffset.x;
    spell->z = monster->transform.pos.z + gSpellOffset.y;
    if (monster->transform.base.monster->monsterType == BODY_FLYING)
    {
        spell->y = monster->stats->flyY - (monster->transform.base.monster->radius * monster->transform.scale);
        return;
    }
    spell->y = monster->transform.pos.y;
}
void SpellOrigin_HighAhead(SpellSlot* spell, MonsterBattleData* monster) {
    gSpellOffset.x = 0.0f;
    gSpellOffset.y = 380.0f;
    rotateCoordinatesByAngle(monster->transform.yrot, (Coordinates2D*)&gSpellOffset);
    spell->x = monster->transform.pos.x + (gSpellOffset.x * monster->transform.scale);
    spell->y = monster->transform.pos.y + (380.0f * monster->transform.scale);
    spell->z = monster->transform.pos.z + (gSpellOffset.y * monster->transform.scale);
}
/* All the spells in the air, once a frame: sends off the queued shots that are due, then moves each, tests what it
 * touches and lets it take effect. */
void UpdateSpells(void) {
    SpellQueue* context;
    SpellSlot* spell_obj;
    s32 active;
    s32 j;
    s32 effects_applied;
    s32 effects_attempted;
    MonsterBattleData* caster;
    MonsterBattleData* actor_hit;
    SpellAnimDef* spell_anims;
    s32 i;

    context = gSpellQueues;
    for (i = 4; i != 0; i--, context++) {
        if (context->shots_left == 0) {
            continue;
        }
        context->timer--;
        if (!context->timer) {
            context->shots_left--;
            context->shot++;
            SpawnSpell(context->caster, context->spell, context->shot, context->flags);
            context->timer = (u16)(context->def->shot_gap + 1);
        }
    }

    spell_obj = gSpellSlots;
    active = 0;
    for (i = 0; i < 16; i++, spell_obj++) {
        if (spell_obj->lifetime != 0) {
            active++;
            if (spell_obj->delay != 0) {
                spell_obj->delay--;
            } else {
                spell_obj->lifetime--;

                gSpellMovementHandlers[spell_obj->def->projectile_type](spell_obj);

                actor_hit = gSpellTouchHandlers[spell_obj->def->touchMode](spell_obj, i);
                if (actor_hit != NULL) {
                    SetSpellHitMask(i, actor_hit);
                    if (!(actor_hit->stats->statusFlags & STATUS_SPELL_BARRIER) || (spell_obj->def->target_type == SPELL_TARGET_SELF)) {
                        if (RollSpellAccuracy(spell_obj, actor_hit) != 0) {
                            caster = spell_obj->caster;
                            if (actor_hit == caster) {
                                Setup_MISS_Icon(caster);
                            } else if (actor_hit->transform.actorFlags & ACTOR_IS_ENEMY) {
                                ShowEnemyMiss(actor_hit);
                            } else {
                                StartBrianDodge(caster);
                            }
                        } else {
                            gSpellEffectHandlers[spell_obj->def->spell_type](spell_obj, actor_hit);
                            effects_applied = 0;
                            effects_attempted = 0;
                            for (j = 0; j < STATUS_SLOT_COUNT; j++) {
                                if (spell_obj->def->effects[j] != 0) {
                                    effects_attempted++;
                                    if (RollStatus(spell_obj, spell_obj->caster, j) != 0) {
                                        RollStatusDuration(spell_obj, actor_hit, j);
                                        gApplyStatusHandlers[j](spell_obj->def->effects[j], actor_hit);
                                        effects_applied++;
                                    }
                                }
                            }

                            if ((spell_obj->def->spell_type == SPELL_EFFECT_STATUS_ONLY) && (effects_attempted != 0) && (effects_applied == 0)) {
                                Setup_MISS_Icon(actor_hit);
                            }
                        }
                    }
                    StartSpellHitVisual(spell_obj, actor_hit);
                    if (!(spell_obj->def->flags & SPELL_PIERCES)) {
                        spell_obj->lifetime = 0;
                        if ((spell_obj->fx != NULL) && (spell_obj->fx->flags & EFFECT_LOOPS)) {
                            spell_obj->fx->timer = 7;
                            spell_obj->fx->flags &= ~EFFECT_LOOPS;
                        }
                    } else {
                        spell_obj->flags |= SPELLSLOT_HIT;
                    }
                }
            }

            if (spell_obj->fx != NULL) {
                spell_obj->fx->x = spell_obj->x;
                spell_obj->fx->y = spell_obj->y;
                spell_obj->fx->z = spell_obj->z;
                spell_obj->fx->vx = spell_obj->vx;
                spell_obj->fx->vy = spell_obj->vy;
                spell_obj->fx->vz = spell_obj->vz;

                if (spell_obj->lifetime == 0) {
                    if (spell_obj->fx->flags & EFFECT_LOOPS) {
                        spell_obj->fx->timer = 7;
                        spell_obj->fx->flags &= ~EFFECT_LOOPS;
                    }
                }
            }
            spell_anims = spell_obj->anim;
            if (spell_anims->trail_model >= 0) {
                j = spell_anims->trail_rate;
                if ((u32)spell_obj->trail_timer >= j >> 8) {
                    SpawnSpellTrail(spell_obj, spell_obj->target);
                    spell_obj->trail_timer = 0;
                } else {
                    spell_obj->trail_timer++;
                }
            }
        }
    }
    if ((gSpellLightState & SPELL_LIGHT_DARK) && (active == 0)) {
        gSpellLightState = SPELL_LIGHT_RETURNS;
        gSpellLightTimer = 0x1E;
        return;
    }
    if (gSpellLightState & SPELL_LIGHT_RETURNS) {
        if (--gSpellLightTimer == 0) {
            gSpellLightState = 0;
            SetLightAnimLights(gMapLightAnim, 2, 8, gSpellEndLights);
        }
    }
}
s32 AnySpellActive(void) {
    SpellSlot* slot;
    s32 active;

    active = 16;
    slot = gSpellSlots;
    while (active != 0 && slot->lifetime == 0) {
        active--;
        slot++;
    }
    return active;
}
void SpellMove_Flies(SpellSlot* spell) {
    f32 len;
    f32 dx;
    f32 dy;
    f32 dz;
    f32 dist;
    f32 vx;
    f32 vy;
    f32 vz;
    f32 s;
    f32 k;
    MonsterBattleData* target;
    SpellTable5 steer;
    SpellTable5 speed;

    steer = gSpellHomingStrength;
    speed = gSpellSpeeds;
    target = spell->target;
    if (!(spell->flags & SPELLSLOT_LANDED)) {
        if (target != NULL) {
            if ((spell->flags & SPELLSLOT_HIT) || (target->transform.modelID == -1)) {
                dz = 0.0f;
                dy = 0.0f;
                dx = 0.0f;
            } else {
                dx = target->transform.pos.x - spell->x;
                if (target->transform.base.monster->monsterType == BODY_FLYING) {
                    dy = target->stats->flyY - spell->y;
                } else {
                    dy = (target->transform.pos.y + (target->transform.base.monster->height * target->transform.scale) * 0.5) - spell->y;
                }
                dz = target->transform.pos.z - spell->z;
                dist = sqrtf((dx * dx) + (dy * dy) + (dz * dz));
                k = steer.v[spell->def->homing];
                dx = (k * dx) / dist;
                dy = (k * dy) / dist;
                dz = (k * dz) / dist;
            }
            vx = spell->vx;
            vy = spell->vy;
            vz = spell->vz;
            len = sqrtf((vx * vx) + (vy * vy) + (vz * vz));
            if (len != 0.0f) {
                vx = vx / (f64) len;
                vy = vy / (f64) len;
                vz = vz / (f64) len;
                dx += vx;
                dy += vy;
                dz += vz;
            }
            dist = sqrtf((dx * dx) + (dy * dy) + (dz * dz));
            s = speed.v[spell->def->speed];
            dx = (s * dx) / dist;
            dy = (s * dy) / dist;
            dz = (s * dz) / dist;
            spell->vx = (spell->vx * 0.9) + dx;
            spell->vy = (spell->vy * 0.9) + dy;
            spell->vz = (spell->vz * 0.9) + dz;
        }
        if (spell->def->gravity & SPELL_FALLS) {
            spell->vy = spell->vy - 0.3;
        }
        spell->x += spell->vx;
        spell->y += spell->vy;
        spell->z += spell->vz;
        if (spell->def->groundMode != SPELL_GROUND_NONE) {
            PollWorldCollision(spell->x, spell->y, spell->z, POLL_MASK_OBJECTS, &gGroundSample);
            switch (spell->def->groundMode) {
                case SPELL_GROUND_LANDS:
                    if (spell->y < gGroundSample.y) {
                        spell->flags |= SPELLSLOT_LANDED;
                        spell->lifetime = 8;
                        spell->vz = 0.0f;
                        spell->vy = 0.0f;
                        spell->vx = 0.0f;
                        if (spell->fx != NULL) {
                            spell->fx->timer = 0xF;
                            spell->fx->flags &= ~EFFECT_LOOPS;
                        }
                        StartCameraShake(CAMERA_SHAKE_IMPACT);
                        if (spell->anim->land_model >= 0) {
                            StartSpellLandVisual(spell, spell->target);
                        }
                    }
                    break;
                case SPELL_GROUND_FOLLOWS:
                    spell->y = gGroundSample.y;
                    break;
            }
        }
    }
}
void SpellMove_Stays(SpellSlot* spell) {
    MonsterBattleData* proj_target;
    SpellFx* fx;

    if (!(spell->flags & SPELLSLOT_LANDED)) {
        if (spell->def->gravity & SPELL_FALLS) {
            spell->vy = spell->vy - 0.3;
        }

        spell->y = spell->y + spell->vy;

        if (spell->def->groundMode == SPELL_GROUND_LANDS) {
            PollWorldCollision(spell->x, spell->y, spell->z, POLL_MASK_OBJECTS, &gGroundSample);

            if (spell->y < gGroundSample.y) {
                fx = spell->fx;

                spell->y = gGroundSample.y;
                spell->flags |= SPELLSLOT_LANDED;
                spell->lifetime = 8;

                spell->vz = 0.0f;
                spell->vy = 0.0f;
                spell->vx = 0.0f;

                if (fx != NULL) {
                    fx->timer = 0xF;
                    fx = spell->fx;
                    fx->flags &= ~EFFECT_LOOPS;
                }

                StartCameraShake(CAMERA_SHAKE_IMPACT);
                StartSpellLandVisual(spell, spell->target);
            }
        }
        if (spell->def->target_type == SPELL_TARGET_FACING) {
            proj_target = spell->target;
            if (!(proj_target->transform.stateFlags & ACTOR_BUSY)) {
                spell->x = proj_target->transform.pos.x;
                spell->z = proj_target->transform.pos.z;
            }
        }
    }
}
MonsterBattleData* SpellTouch_Near(spell, arg1)
    SpellSlot* spell;
    s32 arg1;
{
    MonsterBattleData* enemy;
    EnemyAction* iter;
    s32 count;
    f32 dx;
    f32 dy;
    MonsterBattleData* hit;
    f32 dz;

    if (spell->target != NULL) {
        if (!(((u16) spell->target->transform.actorFlags) & ACTOR_IS_ENEMY)) {
            hit = &gPlayerState.brian;
            if (TestSpellHitMask(arg1, spell->target) != 0) {
                hit = NULL;
            } else {
                dx = hit->transform.pos.x - spell->x;
                dz = hit->transform.pos.z - spell->z;
                dy = ((hit->transform.pos.y + (hit->transform.base.player->height * hit->transform.scale) * 0.5) - spell->y) * 0.5;
                if ((spell->def->radius + (hit->transform.base.player->radius * hit->transform.scale)) < sqrtf((dx * dx) + (dy * dy) + (dz * dz))) {
                    hit = NULL;
                }
            }
        } else {
            count = gEnemyCount;
            iter = gEnemies;
            while (count != 0) {
                enemy = &iter->battleData;
                if (enemy->transform.modelID != -1) {
                    hit = enemy;
                    if (TestSpellHitMask(arg1, enemy) == 0) {
                        dx = enemy->transform.pos.x - spell->x;
                        dz = enemy->transform.pos.z - spell->z;
                        switch (enemy->transform.base.monster->monsterType) {
                            default:
                                dy = 0.0f;
                                break;
                            case BODY_ON_GROUND:
                                dy = ((enemy->transform.pos.y + (enemy->transform.base.monster->height * enemy->transform.scale) * 0.5) - spell->y) * 0.5;
                                break;
                            case BODY_FLYING:
                                dy = (enemy->stats->flyY - spell->y) * 0.5;
                                break;
                        }
                        if (sqrtf((dx * dx) + (dy * dy) + (dz * dz)) < (spell->def->radius + (enemy->transform.base.monster->radius * enemy->transform.scale))) {
                            break;
                        }
                    }
                    count--;
                }
                iter++;
            }
            if (count == 0) {
                hit = NULL;
            } else {
                gLastAutoHitEnemy = iter;
            }
        }
    } else {
        hit = NULL;
    }
    return hit;
}

/* A touch without a distance test: it reports the spell's target, wherever it stands, until the spell has hit it once.
 * After that a spell on the enemies reports another enemy it has not hit, the last one in gEnemies first, and NULL
 * when all of them are hit. gLastAutoHitEnemy keeps that enemy. */
MonsterBattleData* SpellTouch_Sure(SpellSlot* spell, s32 slot) {
    MonsterBattleData* enemy_transform;
    MonsterBattleData* spell_target;
    EnemyAction* iter_enemy;
    MonsterBattleData* enemy_hit;
    s32 enemies_to_check;

    spell_target = spell->target;

    if (!(spell->target->transform.actorFlags & ACTOR_IS_ENEMY)) {
        enemy_hit = &gPlayerState.brian;
        if (TestSpellHitMask(slot, &gPlayerState.brian) != 0) {
            enemy_hit = NULL;
        }
    } else {
        enemy_hit = spell->target;
        if ((enemy_hit == NULL) || (TestSpellHitMask(slot, enemy_hit) != 0)) {
            enemies_to_check = gEnemyCount;
            enemy_hit = NULL;
            iter_enemy = &gEnemies[0];
            while (enemies_to_check != 0) {
                enemy_transform = &iter_enemy->battleData;
                if (enemy_transform->transform.modelID != -1) {
                    if (TestSpellHitMask(slot, enemy_transform) == 0) {
                        enemy_hit = enemy_transform;
                        gLastAutoHitEnemy = iter_enemy;
                    }
                    enemies_to_check--;
                }
                iter_enemy++;
            }
        }
    }
    return enemy_hit;
}
/* SPELL_TOUCH_LANDED: the touch of SpellTouch_Near, but only once the spell has landed. */
MonsterBattleData* SpellTouch_Landed(SpellSlot* spell) {
    MonsterBattleData* hit;

    hit = NULL;
    if ((spell->flags & SPELLSLOT_LANDED) != 0) {
        hit = SpellTouch_Near();
    }
    return hit;
}
void SpellEffect_Damage(SpellSlot* spell, MonsterBattleData* hit) {
    u16 power;
    u16 crit;

    crit = 0;
    power = CalcSpellPower(spell->def, spell->caster);
    if (spell->caster->stats->statusFlags & STATUS_SHRUNK) {
        power >>= 1;
    }
    if (hit->transform.actorFlags & ACTOR_IS_ENEMY) {
        if (gPlayerState.flags & PLAYER_AT_50(ELEMENT_FIRE)) {
            if (getRandomNumber((gPlayerState.flags & PLAYER_ALL_AT_50) ? 4 : 0x20) == 0) {
                power += (power + 1) >> 1;
                StartScreenFade(4, 0, gCritFade);
                crit = HIT_CRITICAL;
            }
        }
        if (DamageEnemy(GetEnemyIndex(hit), power & 0xFFFF, spell->def->path[0], (u16) (spell->def->flags | crit), spell->caster) != 0) {
            gPlayerState.stats->MPXP++;
        }
    } else {
        if (getRandomNumber(0x20) == 0) {
            power += (power + 1) >> 1;
            StartScreenFade(4, 0, gCritFade);
            crit = HIT_CRITICAL;
        }
        DamageBrian(power & 0xFFFF, (u16) (spell->def->flags | crit), spell->caster);
    }
}
void SpellEffect_Heal(SpellSlot* spell, MonsterBattleData* hit) {
    s32 index;
    u16 heal;

    if (hit->transform.actorFlags & ACTOR_IS_ENEMY) {
        index = GetEnemyIndex(hit);
        gLastAutoHitEnemy = &gEnemies[index];
        heal = (hit->transform.base.monster->maxHP * spell->def->power) / 100;
        heal += getRandomNumber(heal >> 2);
        gLastAutoHitEnemy->currHP += heal;
        if (hit->transform.base.monster->maxHP < gLastAutoHitEnemy->currHP) {
            gLastAutoHitEnemy->currHP = hit->transform.base.monster->maxHP;
        }
    } else {
        heal = (gPlayerState.stats->spirits[spell->def->path[0]] >> 1) + (hit->transform.base.monster->maxHP * spell->def->power) / 100;
        heal += getRandomNumber(heal >> 2);
        if (hit->transform.base.monster->currHP != hit->transform.base.monster->maxHP) {
            hit->transform.base.monster->currHP += heal;
            if (hit->transform.base.monster->maxHP < hit->transform.base.monster->currHP) {
                hit->transform.base.monster->currHP = hit->transform.base.monster->maxHP;
            }
            gPlayerState.stats->MPXP++;
        }
    }
    SpawnDamageNumber(hit, DIGITS_HP, heal);
}
void SpellEffect_DrainMP(SpellSlot* spell, MonsterBattleData* hit) {
    MonsterBattleData* brian = &gPlayerState.brian;
    u16 amount;

    if (hit->transform.actorFlags & ACTOR_IS_ENEMY) {
        gLastAutoHitEnemy = &gEnemies[GetEnemyIndex(hit)];
        amount = (gLastAutoHitEnemy->currMP * 11 + 63) >> 6;
        gLastAutoHitEnemy->currMP -= amount;
        if (gPlayerState.brian.transform.base.player->currMP != gPlayerState.brian.transform.base.player->maxMP) {
            brian->transform.base.player->currMP += amount;
            if (brian->transform.base.player->maxMP < brian->transform.base.player->currMP) {
                brian->transform.base.player->currMP = brian->transform.base.player->maxMP;
            }
            gPlayerState.stats->MPXP++;
        }
    } else {
        amount = (hit->transform.base.monster->currMP * 11 + 63) >> 6;
        hit->transform.base.monster->currMP -= amount;
        gLastAutoHitEnemy = &gEnemies[GetEnemyIndex(hit)];
        gLastAutoHitEnemy->currMP += amount;
        if (spell->caster->transform.base.monster->maxMP < gLastAutoHitEnemy->currMP) {
            gLastAutoHitEnemy->currMP = spell->caster->transform.base.monster->maxMP;
        }
    }
    SpawnDamageNumber(hit, DIGITS_HP, amount);
}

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
void SpellEffect_Return(SpellSlot* spell, MonsterBattleData* hit) {
    if ((gMapFlags == MAP_IS_FIELD) && (gReturnDest != -1) && !(gSubmapHeader->flags & SUBMAP_NO_RETURN)) {
        gPendingWarp.map = gReturnDest;
        gPendingWarp.submap = gReturnRoom;
        gPendingWarp.entrance = gReturnEntrance;
        gArrivalFlags = WARP_ARRIVAL;
        gPlayerState.animCue = 0;
        gPlayerState.stats->MPXP++;
        gGameState |= GAME_STATE_MAP_CHANGE;
        gModeCountdown = 0x1E;
    }
}
void SpellEffect_StatusOnly(SpellSlot* spell, MonsterBattleData* hit) {
    s32 enemy_index;

    if (spell->def->target_type == SPELL_TARGET_SELF) {
        return;
    }
    if (hit->transform.actorFlags & ACTOR_IS_ENEMY) {
        enemy_index = GetEnemyIndex(hit);
        DamageEnemy(enemy_index, 0, 0, HIT_NO_MELEE, spell->caster);
        gPlayerState.stats->MPXP++;
    } else {
        DamageBrian(0, HIT_NO_MELEE, spell->caster);
    }
}
void SpellEffect_Exit(SpellSlot* spell, MonsterBattleData* hit) {
    if ((gMapFlags & MAP_IS_DUNGEON) && (gExitDest != -1) && !(gSubmapHeader->flags & SUBMAP_NO_EXIT) && (gCurrentMap != MAP_BRANNOCH_CASTLE) && (gCurrentMap != MAP_WORLD_OF_MAMMON)) {
        gPendingWarp.map = gExitDest;
        gPendingWarp.submap = gExitRoom;
        gPendingWarp.entrance = gExitEntrance;
        gArrivalFlags = WARP_ARRIVAL;
        gPlayerState.animCue = 0;
        gPlayerState.stats->MPXP++;
        gGameState |= GAME_STATE_MAP_CHANGE;
        gModeCountdown = 0x1E;
    }
}
void SpellEffect_InstantKill(SpellSlot* spell, MonsterBattleData* hit) {
    if (hit->transform.actorFlags & ACTOR_IS_ENEMY) {
        if (!(gBattleState & BATTLE_BOSS)) {
            ClearStatusEffects(hit);
            hit->transform.modelID = -1;
            hit->transform.stateFlags &= ~ACTOR_BUSY;
            gEnemyCount--;
            gPlayerState.stats->MPXP++;
            return;
        }
        Setup_MISS_Icon(hit);
        return;
    }
    DamageBrian((hit->transform.base.monster->currHP * 4) & 0xFFFF, HIT_NO_MELEE, spell->caster, hit);
}
void SpellEffect_Cure(SpellSlot* spell, MonsterBattleData* hit) {
    ActorStats* data;

    data = hit->stats;
    if (data->statusFlags != 0) {
        data->statusFlags = 0;
        if (hit->transform.actorFlags & ACTOR_IS_ENEMY) {
            GetEnemyIndex(hit);
        }
        hit->stats->atkScale = 0x10;
        hit->stats->def = hit->transform.base.monster->def;
        hit->stats->agi = hit->transform.base.monster->agi;
        hit->stats->moveScale = 1.0f;

        if (!(hit->transform.actorFlags & ACTOR_IS_ENEMY)) {
            gPlayerState.stats->MPXP++;
        }
    }
}
void SpellEffect_DamageCure(SpellSlot* spell, MonsterBattleData* hit) {
    SpellEffect_Damage(spell, hit);
    SpellEffect_Cure(spell, hit);
}
/* Targets the enemy with the smallest angle from the caster's facing, or from the spell's own direction with
 * SPELL_AIM_ALONG. Neither distance nor a widest angle limits the choice, so an enemy behind Brian is targeted when no
 * other is nearer to his facing. An enemy's spell always targets Brian. */
void SpellTarget_Facing(SpellSlot* spell) {
    MonsterBattleData* caster;
    EnemyAction* enemy;
    s32 count;
    f32 facing;
    f32 best;
    f32 angle;

    caster = spell->caster;
    if (caster->transform.actorFlags & ACTOR_IS_ENEMY) {
        spell->target = &gPlayerState.brian;
        return;
    }
    if ((spell->def->flags & SPELL_AIM_ALONG) && ((spell->vx != 0.0f) || (spell->vz != 0.0f))) {
        facing = Atan2(spell->vx, spell->vz);
    } else {
        facing = caster->transform.yrot;
    }
    caster = spell->caster;
    count = gEnemyCount;
    best = 9.424778f;
    enemy = gEnemies;
    while (count != 0) {
        if (enemy->battleData.transform.modelID != -1) {
            gSpellOffset.x = enemy->battleData.transform.pos.x - caster->transform.pos.x;
            gSpellOffset.y = enemy->battleData.transform.pos.z - caster->transform.pos.z;
            rotateCoordinatesByAngle(facing, (Coordinates2D*)&gSpellOffset);
            angle = Atan2(gSpellOffset.x, gSpellOffset.y);
            if (angle > M_PI) {
                angle -= 2 * M_PI;
            } else if (angle < -M_PI) {
                angle += 2 * M_PI;
            }
            if (angle < 0.0f) {
                angle = -angle;
            }
            if (angle < best) {
                best = angle;
                spell->target = &enemy->battleData;
            }
            count--;
        }
        enemy++;
    }
}
void SpellTarget_FirstEnemy(SpellSlot* spell) {
    EnemyAction* enemy;
    s32 i;

    if (spell->caster->transform.actorFlags & ACTOR_IS_ENEMY) {
        spell->target = &gPlayerState.brian;
        return;
    }
    enemy = gEnemies;
    i = 6;
    while (i != 0 && enemy->battleData.transform.modelID == -1) {
        i--;
        enemy++;
    }
    if (i != 0) {
        spell->target = &enemy->battleData;
        return;
    }
    spell->target = NULL;
}
void SpellTarget_Self(SpellSlot* spell) {
    spell->target = spell->caster;
}
void ApplyStatus_Shrunk(s32 level, MonsterBattleData* target) {
    ActorStats* data;

    if (!(gBattleState & BATTLE_BOSS)) {
        data = target->stats;
        data->statusFlags |= STATUS_SHRUNK;
        target->transform.scale = target->transform.base.monster->modelScale * 0.5;
        UpdateStatusVisuals(target, STATUS_SHRUNK, 4, -1);
        return;
    }
    Setup_MISS_Icon(target);
}
void ApplyStatus_Drain(s32 level, MonsterBattleData* target) {
    ActorStats* data;

    data = target->stats;
    data->statusFlags |= STATUS_DRAIN;
    UpdateStatusVisuals(target, STATUS_DRAIN, 2, -1);
}
void ApplyStatus_AttackUp(s32 level, MonsterBattleData* target) {
    ActorStats* data;

    data = target->stats;
    data->statusFlags |= STATUS_ATTACK_UP;
    switch (level) {
    case ATTACK_UP_X1_5:
        target->stats->atkScale = 0x18;
        break;
    case ATTACK_UP_X2:
        target->stats->atkScale = 0x20;
        break;
    }
    UpdateStatusVisuals(target, STATUS_ATTACK_UP, 3, -1);
}
void ApplyStatus_Immobile(s32 level, MonsterBattleData* target) {
    ActorStats* data;

    if (!(gBattleState & BATTLE_BOSS)) {
        data = target->stats;
        data->statusFlags |= STATUS_IMMOBILE;
        target->transform.stateFlags |= ACTOR_BUSY;
        UpdateStatusVisuals(target, STATUS_IMMOBILE, (u16) (level - 1), -1);
        return;
    }
    Setup_MISS_Icon(target);
}
void ApplyStatus_MoveScale(s32 level, MonsterBattleData* target) {
    target->stats->statusFlags |= STATUS_MOVE_SCALE;

    switch (level) {
    case MOVE_SCALE_X0_5:
        target->stats->moveScale = 0.5f;
        break;
    case MOVE_SCALE_X2:
        target->stats->moveScale = 2.0f;
        break;
    }

    UpdateStatusVisuals(target, STATUS_MOVE_SCALE, (u16) (target->stats->moveScale > 1.0 ? 8 : 9), -1);
}
void ApplyStatus_AgilityScale(s32 level, MonsterBattleData* target) {
    target->stats->statusFlags |= STATUS_AGILITY_SCALE;

    switch (level) {
    case AGILITY_SCALE_X2:
        target->stats->agi = target->transform.base.monster->agi * 2;
        UpdateStatusVisuals(target, STATUS_AGILITY_SCALE, 7, -1);
        return;
    case AGILITY_SCALE_X4:
        target->stats->agi = target->transform.base.monster->agi * 4;
        UpdateStatusVisuals(target, STATUS_AGILITY_SCALE, 7, -1);
        return;
    case AGILITY_SCALE_X0_5:
        target->stats->agi = target->transform.base.monster->agi >> 1;
        UpdateStatusVisuals(target, STATUS_AGILITY_SCALE, 0xC, -1);
        return;
    }
}
void ApplyStatus_Silence(s32 level, MonsterBattleData* target) {
    ActorStats* data;  

    if (!(gBattleState & BATTLE_BOSS)) {
        data = target->stats;
        data->statusFlags |= STATUS_SILENCE;
        UpdateStatusVisuals(target, STATUS_SILENCE, 0xB, -1);
        return;
    }
    Setup_MISS_Icon(target);
}
void ApplyStatus_Revealed(s32 level, MonsterBattleData* target) {
    ActorStats* data;

    data = target->stats;
    data->statusFlags |= STATUS_REVEALED;
    UpdateStatusVisuals(target, STATUS_REVEALED, 0xA, -1);
}
void ApplyStatus_SpellBarrier(s32 level, MonsterBattleData* target) {
    ActorStats* data;

    data = target->stats;
    data->statusFlags |= STATUS_SPELL_BARRIER;
    UpdateStatusVisuals(target, STATUS_SPELL_BARRIER, 4, -1);
}
void ApplyStatus_MpAbsorb(s32 level, MonsterBattleData* target) {
    ActorStats* data;

    data = target->stats;
    data->statusFlags |= STATUS_MP_ABSORB;
    UpdateStatusVisuals(target, STATUS_MP_ABSORB, 3, -1);
}
void ApplyStatus_DefenceScale(s32 level, MonsterBattleData* target) {
    target->stats->statusFlags |= STATUS_DEFENCE_SCALE;
    switch (level) {
    case DEFENCE_SCALE_X0_5:
        target->stats->def = target->transform.base.monster->def >> 1;
        break;
    case DEFENCE_SCALE_X0_75:
        target->stats->def = target->transform.base.monster->def - (target->transform.base.monster->def >> 2);
        break;
    case DEFENCE_SCALE_X1_5:
        target->stats->def = target->transform.base.monster->def + (target->transform.base.monster->def >> 1);
        break;
    case DEFENCE_SCALE_X2:
        target->stats->def = target->transform.base.monster->def * 2;
        break;
    }

    UpdateStatusVisuals(target, STATUS_DEFENCE_SCALE, (u16) (target->transform.base.monster->def < target->stats->def ? 5 : 6), -1);
}
void ApplyStatus_Slot11(s32 level, MonsterBattleData* target) {
    ActorStats* data;

    data = target->stats;
    data->statusFlags |= STATUS_SLOT11;
}
/* A spell's strength: its own, raised for each level of the caster. For an enemy the level is its attack, for Brian
 * his spirits, the spell's element first. */
u16 CalcSpellPower(SpellDef* def, MonsterBattleData* caster) {
    u16 level;
    u16* w;
    u8 el;
    s32 i;
    f32 power;
    f32 step;

    if (caster->transform.actorFlags & ACTOR_IS_ENEMY) {
        level = gEnemies[GetEnemyIndex(caster)].monBaseData->atk;
    } else {
        w = &gElementPowerOrder[def->path[0] * 2];
        el = def->path[0];
        level = gBrianStats.spirits[el];
        level += gBrianStats.spirits[*w++] >> 4;
        level += gBrianStats.spirits[*w++] >> 3;
        level += gBrianStats.spirits[*w] >> 3;
    }
    power = (u32) def->power * 0.02;
    step = power * 0.2;
    for (i = 0; i != level; i++) {
        power += step;
        step *= 1.03;
    }
    return (u32) power;
}

void* SpawnEffectObject(u16 colour, u16 flags, f32 x, f32 y, f32 z, f32 angle, EffectSpawnDef* model, OddVector* size, ActorTransform* actor) {
    f32 scaled_y;
    f32 scaled_x;

    /* Quest's scratch calls +0x18 "hitboxWidth"; MonsterBaseData names it radius */
    switch (model->sizeModeX) {
    case EFFECT_SIZE_BY_RADIUS:
        scaled_x = (actor->base.monster->radius * actor->scale) * size->x;
        break;
    case EFFECT_SIZE_BY_HEIGHT:
        scaled_x = (actor->base.monster->height * actor->scale) * size->x;
        break;
    case EFFECT_SIZE_BY_BASE:
        scaled_x = size->scale * size->x;
        break;
    default:
        scaled_x = size->x;
    }

    switch (model->sizeModeY) {
    case EFFECT_SIZE_BY_RADIUS:
        scaled_y = (actor->base.monster->radius * actor->scale) * size->y;
        break;
    case EFFECT_SIZE_BY_HEIGHT:
        scaled_y = (actor->base.monster->height * actor->scale) * size->y;
        break;
    case EFFECT_SIZE_BY_BASE:
        scaled_y = size->scale * size->y;
        break;
    default:
        scaled_y = size->y;
    }

    return AllocProjectileSlot(model->anim, model->gfx, model->texture, colour & 0xFF, flags,
                         x, y, z, angle, scaled_x, scaled_y, scaled_x);
}
void StartSpellVisual(SpellSlot* spell, MonsterBattleData* target) {
    MonsterBaseData* actor_base;
    SpellBurstDef* burst;
    SpellDef* def;
    f32 angle;
    SpellAnimDef* anim;
    EffectSpawnDef* model;
    f32 size;
    f32 topY;

    anim = spell->anim;
    def = spell->def;

    if (anim->model >= 0) {
        model = &gEffectModels[anim->model];
        gSpellOffset.x = anim->size_x;
        gSpellOffset.y = anim->size_y;
        gSpellOffset.scale = def->radius;

        if ((spell->vx != 0.0f) || (spell->vz != 0.0f)) {
            angle = Atan2(spell->vx, spell->vz);
        } else {
            angle = target->transform.yrot;
        }

        spell->fx = SpawnEffectObject(anim->color, anim->flags, spell->x, spell->y, spell->z, angle,
                                    model, &gSpellOffset, &target->transform);

        spell->fx->vx = spell->vx;
        spell->fx->vy = spell->vy;
        spell->fx->vz = spell->vz;
    } else {
        spell->fx = NULL;
    }

    burst = gSpellBurstDefs[spell->school] + spell->index;

    if (burst->kind != SPELL_BURST_NONE) {
        actor_base = target->transform.base.monster;
        size = 2.0 * actor_base->radius * target->transform.scale;
        topY = target->transform.pos.y + actor_base->height * target->transform.scale;
        switch (burst->kind) {
        case SPELL_BURST_STEADY:
            QueueSparkleBurst(burst->color, 0x1E, target->transform.pos.x, topY, target->transform.pos.z, size * 1.2);
            break;
        case SPELL_BURST_AT_ONCE:
            SpawnSparkleBurst(burst->color, target->transform.pos.x, topY, target->transform.pos.z, size * 0.2);
            break;
        }
    }

    if (anim->sound >= 0) {
        PlaySound(anim->delay, anim->sound, 0xFF);
    }
}
void SpawnSpellTrail(SpellSlot* spell, MonsterBattleData* target) {
    EffectSpawnDef* model;
    SpellDef* def;
    SpellAnimDef* anim;
    SpellFx* fx;
    f32 angle;

    anim = spell->anim;
    def = spell->def;
    model = &gEffectModels[anim->trail_model];
    gSpellOffset.x = anim->trail_size_x;
    gSpellOffset.y = anim->trail_size_y;
    gSpellOffset.scale = def->radius;
    if (anim->trail_flags & EFFECT_TURNS) {
        angle = (u32)spell->lifetime * 3.141592653589793 / 10.0;
    } else {
        angle = target->transform.yrot;
    }
    fx = SpawnEffectObject(anim->trail_rate, anim->trail_flags, spell->x, spell->y, spell->z, angle, model,
                       &gSpellOffset, &spell->caster->transform);
    fx->vx = spell->vx;
    fx->vy = spell->vy;
    fx->vz = spell->vz;
    if (anim->trail_sound >= 0) {
        PlaySound(anim->trail_delay, anim->trail_sound, 0xFF);
    }
}
void StartSpellHitVisual(SpellSlot* spell, MonsterBattleData* hit) {
    MonsterBaseData* actor_base;
    SpellBurstDef* burst;
    SpellDef* def;
    SpellAnimDef* anim;
    EffectSpawnDef* entry;
    u16 flags;
    f32 y;
    f32 size;

    anim = spell->anim;
    def = spell->def;

    if (anim->hit_model >= 0) {
        entry = &gEffectModels[anim->hit_model];
        gSpellOffset.x = anim->hit_size_x;
        gSpellOffset.y = anim->hit_size_y;
        gSpellOffset.scale = def->radius;
        flags = anim->hit_flags;
        if (anim->hit_flags & EFFECT_ON_CASTER) {
            hit = spell->caster;
        }
        if (hit->transform.base.monster->monsterType == BODY_FLYING) {
            if (flags & EFFECT_AT_MIDDLE) {
                y = hit->stats->flyY;
            } else {
                y = hit->transform.pos.y;
            }
        } else if (flags & EFFECT_AT_MIDDLE) {
            y = hit->transform.pos.y + hit->transform.base.monster->height * 0.5 * hit->transform.scale;
        } else {
            y = hit->transform.pos.y;
        }
        spell->hitFx = SpawnEffectObject(anim->hit_color, anim->hit_flags, hit->transform.pos.x, y, hit->transform.pos.z, hit->transform.yrot,
                                           entry, &gSpellOffset, &hit->transform);
        spell->hitFx->vx = spell->vx;
        spell->hitFx->vy = spell->vy;
        spell->hitFx->vz = spell->vz;
    } else {
        spell->hitFx = NULL;
    }

    burst = gSpellBurstDefs[spell->school] + spell->index;

    if (burst->hit_kind != SPELL_BURST_NONE) {
        actor_base = hit->transform.base.monster;
        size = 2.0 * actor_base->radius * actor_base->modelScale;
        y = hit->transform.pos.y + actor_base->height * actor_base->modelScale;
        switch (burst->hit_kind) {
        case SPELL_BURST_STEADY:
            QueueSparkleBurst(burst->hit_color, 0x1E, hit->transform.pos.x, y, hit->transform.pos.z, size * 1.2);
            break;
        case SPELL_BURST_AT_ONCE:
            SpawnSparkleBurst(burst->hit_color, hit->transform.pos.x, y, hit->transform.pos.z, size * 0.2);
            break;
        }
    }

    if (anim->hit_sound >= 0) {
        PlaySound(anim->hit_delay, anim->hit_sound, 0xFF);
    } else if (spell->caster != spell->target) {
        PlaySound(0, SFX_HIT, 0xFF);
    }
}
void StartSpellLandVisual(SpellSlot* spell, MonsterBattleData* target) {
    MonsterBaseData* actor_base;
    SpellBurstDef* burst;
    SpellDef* def;
    SpellAnimDef* anim;
    SpellFx* fx;
    EffectSpawnDef* entry;
    f32 size;
    f32 y;

    anim = spell->anim;
    def = spell->def;

    if (anim->land_model >= 0) {
        entry = &gEffectModels[anim->land_model];
        gSpellOffset.x = anim->land_size_x;
        gSpellOffset.y = anim->land_size_y;
        gSpellOffset.scale = def->radius;
        fx = SpawnEffectObject(anim->land_color, anim->land_flags, spell->x, spell->y, spell->z,
                           target->transform.yrot, entry, &gSpellOffset,
                           &spell->caster->transform);
        fx->vx = spell->vx;
        fx->vy = spell->vy;
        fx->vz = spell->vz;
    }

    burst = gSpellBurstDefs[spell->school] + spell->index;

    if (burst->land_kind != SPELL_BURST_NONE) {
        actor_base = target->transform.base.monster;
        size = 2.0 * actor_base->radius * target->transform.scale;
        y = target->transform.pos.y + actor_base->height * target->transform.scale;
        switch (burst->land_kind) {
        case SPELL_BURST_STEADY:
            QueueSparkleBurst(burst->land_color, 0x1E, target->transform.pos.x, y,
                          target->transform.pos.z, size * 1.2);
            break;
        case SPELL_BURST_AT_ONCE:
            SpawnSparkleBurst(burst->land_color, target->transform.pos.x, y, target->transform.pos.z,
                          size * 0.2);
            break;
        }
    }

    if (anim->land_sound >= 0) {
        PlaySound(anim->land_delay, anim->land_sound, 0xFF);
    }
}
/* An actor's turn ends: each of its statuses has one turn less, and one that has run out is taken back. */
void CountDownStatuses(MonsterBattleData* actor) {
    ActorStats* status;
    s32 bit;
    s32 i;

    status = actor->stats;
    bit = 1;
    i = 0;
    do {
        if (status->statusFlags & bit) {
            if (--status->statusTimers[i] == 0) {
                status->statusFlags ^= bit;
                if (bit & STATUS_SHRUNK) {
                    actor->transform.scale = actor->transform.base.monster->modelScale;
                } else if (bit & STATUS_ATTACK_UP) {
                    actor->stats->atkScale = 0x10;
                } else if (bit & STATUS_MOVE_SCALE) {
                    actor->stats->moveScale = 1.0f;
                } else if (bit & STATUS_AGILITY_SCALE) {
                    actor->stats->agi = actor->transform.base.monster->agi;
                } else if (bit & STATUS_DEFENCE_SCALE) {
                    actor->stats->def = actor->transform.base.monster->def;
                } else if (bit & STATUS_IMMOBILE) {
                    actor->transform.stateFlags &= ~ACTOR_BUSY;
                }
            }
        }
        i++;
        bit <<= 1;
    } while (i != STATUS_SLOT_COUNT);
}
s32 TestSpellHitMask(s32 slot, MonsterBattleData* hit) {
    return gHitMaskBits[slot] & hit->stats->hitMask;
}
void SetSpellHitMask(s32 slot, MonsterBattleData* hit) {
    hit->stats->hitMask |= gHitMaskBits[slot];
}
void ClearHitMasks(void) {
    s32 i;

    gPlayerState.brian.statsBuf.hitMask = 0;
    for (i = 0; i < 6; i++) {
        gEnemies[i].battleData.statsBuf.hitMask = 0;
    }
}
void ClearHitMaskBit(s32 slot) {
    s32 mask = ~gHitMaskBits[slot];
    s32 i;

    gPlayerState.brian.statsBuf.hitMask &= mask;
    for (i = 0; i < 6; i++) {
        gEnemies[i].battleData.statsBuf.hitMask &= mask;
    }
}
s32 RollStaffHit(s32 enemy, MonsterBattleData* caster);
s32 EnemyAgilityCheck(MonsterBattleData* attacker); /* the enemy-side agility check (Quest func_8000ABF4) */
s32 RollSpellAccuracy(SpellSlot* spell, MonsterBattleData* hit) {
    s32 result;
    MonsterBattleData* caster;

    if (spell->flags & SPELLSLOT_SURE) {
        result = 2;
    } else {
        result = getRandomNumber(100) < spell->def->hit_rate;
        if (result != 0) {
            caster = spell->caster;
            if (hit != caster) {
                if (hit->transform.actorFlags & ACTOR_IS_ENEMY) {
                    result = RollStaffHit(GetEnemyIndex(hit), spell->caster);
                } else {
                    result = EnemyAgilityCheck(caster);
                }
            }
            result++;
        }
    }
    return gAccuracyResults[result];
}
s32 RollStatus(SpellSlot* spell, MonsterBattleData* caster, s32 effect) {
    s32 result;
    SpellDef* def;

    if (spell->flags & SPELLSLOT_SURE) {
        result = 1;
    } else if (def = spell->def, def->target_type == SPELL_TARGET_SELF) {
        result = 1;
    } else if (caster->transform.actorFlags & ACTOR_IS_ENEMY) {
        result = getRandomNumber(0x40) < gStatusChances[effect];
    } else {
        result = getRandomNumber((gPlayerState.flags & PLAYER_AT_50(ELEMENT_WIND)) ? 0x1C : 0x20) < gStatusChances[effect];
    }
    return result;
}
void RollStatusDuration(SpellSlot* spell, MonsterBattleData* hit, s32 effect) {
    if (hit != spell->caster) {
        hit->stats->statusTimers[effect] = getRandomNumber(gStatusDurationOther[effect]) + 2;
        return;
    }
    hit->stats->statusTimers[effect] = getRandomNumber(gStatusDurationSelf[effect]) + 3;
}
