/* First the people: setting them up, talking, wandering. Then the enemies of a battle: where they stand, whose turn it
 * is, what they choose and do, damage to them; and the scripts of the bosses' effects. (docs/NPCS.md, docs/BATTLE.md) */
#include "common.h"
BSS_ORDER_PAD(128)
#include "actors/npc_enemy.h"
#include "actors/boss.h"
#include "graphics/camera.h"
#include "world/collision.h"
#include "system/dma.h"
#include "graphics/effects.h"
#include "battle/encounter.h"
#include "interface/hud_items.h"
#include "system/math.h"
#include "interface/message.h"
#include "actors/model.h"
#include "actors/player.h"
#include "graphics/screen_fade.h"
#include "graphics/shadow.h"
#include "audio/sound.h"
#include "actors/npc_enemy_tables.h"
#include "battle/spells.h"
#include "system/main.h"
#include "system/overlay.h"
#include "world/map.h"
#include "battle/spell_data.h"
#include "battle/spell_ids.h"
#include "segment_symbols.h"

/* ---- npc_enemy.c's .bss (0x8007AB70-0x8007C0B0), in address order. IDO 5.3 lays a unit's .bss
   out by its variables' block numbers, so a declaration added or removed before them, in a header too, can change
   their order; BSS_ORDER_PAD keeps the original order and `python3 tools/bss_order.py fix` recomputes it
   (docs/DECLARATIONS.md). The D_ names marked unreferenced are space no code addresses. ---- */
RomRange* gAreaNpcBlob;                   /* the current area's NPC blob (its gNpcBlobs entry) */
u16 gWalkingNpcCount;                         /* NPCs walking at once, at most 3 */
Coordinates2D gNpcStep;               /* a walking NPC's step */
s32 D_8007AB80[2];                      /* unreferenced */
CollisionPollingResult gActorMovePoll;
s32 gNpcCount;                          /* NPCs loaded (gNpcs) */
s32 gNpcsDrawn;                         /* NPCs drawn this frame (within 300 units of Brian) */
s32 D_8007ABAC;                         /* unreferenced */
ActorTransform* gNpcsDrawnList[NPC_MAX];        /* their transforms */
Npc gNpcs[NPC_MAX];           /* the submap's NPCs, 0x84 each */
u8 gTextBuffer[MESSAGE_TEXT_SIZE];       /* one message's text: npc_enemy.c, ending_text.c and boss.c fill it */
u8 gSpeakerName[SPEAKER_NAME_SIZE];      /* the next message's speaker name */
s32 gEnemyCount;                         /* enemies in battle */
EnemyAction gEnemies[6];              /* the enemies in battle, 0x130 each (Quest D_8007C998) */
EnemyAction* gCardEnemy;                /* the enemy on the info card: the one whose turn started last (EnemyIdle) */
s32 gEnemiesDrawn;                         /* enemies drawn this frame */
MonsterBattleData* gDrawnEnemies[6];       /* the enemies drawn this frame */
AnimEntry** gMonsterAnims;
u8** gEnemyNames;
u16 gTurnOrder[6];                      /* the enemies in turn order */
MonsterSet* gCurrentMonsterSet;
BossEffectScript gBossEffectScript;                   /* a boss's effect script player */
Coordinates2D gEnemyStep;
f32 D_8007C078;                         /* gEnemyStep's scale where SpawnEnemyLandingBurst uses it as an OddVector */
s32 D_8007C07C;                         /* unreferenced */
CollisionPollingResult gEnemyFloorPoll;      /* an enemy's spawn floor poll */
s32 D_8007C09C;                         /* unreferenced */
s32 D_8007C0A0[4];                      /* unreferenced */

/* ---- npc_enemy.c's .data (0x8004DD10-0x8004DD4C, ROM 0x4E910): the save prompt's two choices
   (StartNPCTalk), the enemy action handlers and the element masks, in their storage order. IDO 5.3 lays a unit's .data
   out in source order, every array and byte variable on a 4-byte boundary, and pads the unit to 16 (the four zero
   bytes after gElementMasks are that pad: DamageEnemy reads the five elements, ELEMENT_FIRE to ELEMENT_NONE). ---- */
u8 gSaveChoiceYes[] = { 0xA0, 0xC0, 0x83, 0x19, 0x01, 0xFF };   /* "{pal 0}{font 0}はい" (yes) in the dialogue font */
u8 gSaveChoiceNo[] = { 0xA0, 0xC0, 0x83, 0x01, 0x01, 0x03, 0xFF };   /* "{pal 0}{font 0}いいえ" (no) */
EnemyActionHandler gEnemyActionHandlers[] = {   /* by EnemyAction.actionID (UpdateEnemies) */
    EnemyIdle, SelectEnemyAction, EnemyKnockback, EnemyFaceBrian, EnemyMeleeAttack, EnemyCastAttack,
};
s32 gElementMasks[] = { 1, 2, 4, 8, 16 };   /* by element, one bit each: DamageEnemy's pair rule ORs two */

/* The people of the room just loaded: loads their file and puts them in their places; in a new game's first room
 * also starts the opening speech. */
void SetupNPCs(void) {
    sMapList* list;

    /* BUG: leaves gNpcsDrawn and gNpcsDrawnList as the last room's last frame set them. The new room's first logic
       frame runs before DrawNPCs rebuilds them, so PushBrianOutOfEnemies can push Brian, as a door walks him in, off
       an NPC of the room he has left (one whose gNpcs slot the new room does not reuse). Seen in ares at one door,
       where it moves him 4 units. By the map data, eight more doors allow it once an NPC that wanders has walked there
       (distances only, walls not considered: docs/VIEW.md, "For a port") */
    gNpcCount = 0;
    if (!(gSubmapFlags & SUBMAP_ENCOUNTERS)) {
        LoadNPCArea(gSubmapHeader->area);
        list = gMapHeader->npcList;
        if (list != NULL) {
            SpawnNPCs(list->list, list->count);
        }
        gWalkingNpcCount = 0;
        if (gFieldMode == FIELD_MODE_NEW_GAME) {
            StartNPCTextFromRAM(0, gOpeningSpeechText);
            OpenMessageWindow(MESSAGE_WINDOW_UPPER);
        }
    }
}
/* The people's frame: those who wander walk about, at most three at a time and never far from their place; one who
 * is spoken to turns to Brian, speaks, and turns back. */
void UpdateNPCs(void) {
    s32 n;
    Npc* obj;
    f32 dx;
    f32 dz;
    ActorTransform* xform;

    n = gNpcCount;
    obj = gNpcs;
    for (; n != 0; n--, obj++) {
        xform = &obj->transform;
        switch (obj->state) {
            case NPC_STATE_STAND:
                if (obj->record->kind == NPC_KIND_WANDERS) {
                    obj->timer--;
                    if (obj->timer == 0) {
                        if (gWalkingNpcCount < 3) {
                            obj->state = NPC_STATE_WALK;
                            obj->timer = (getRandomNumber(2) + 1) * (obj->record->anims + 1)->frames;
                            SetAnimation(xform, 1, 1, 1, 1, 1);
                            dx = obj->spawnX - xform->pos.x;
                            dz = obj->spawnZ - xform->pos.z;
                            if (sqrtf(dx * dx + dz * dz) > 50.0) {
                                xform->yrot = Atan2(dx, dz);
                            } else {
                                xform->yrot = (f32)getRandomNumber(16) * 0.39269908169872414 - 1.5707963267948966;
                            }
                            gWalkingNpcCount++;
                        } else {
                            obj->timer = (getRandomNumber(2) + 1) * obj->record->anims->frames;
                        }
                    }
                }
                break;
            case NPC_STATE_WALK:
                gNpcStep.x = 0.0f;
                gNpcStep.y = 0.4f;
                rotateCoordinatesByAngle(xform->yrot, &gNpcStep);
                MoveActorWithCollision(gNpcStep.x, gNpcStep.y, xform);
                obj->timer--;
                if (obj->timer == 0) {
                    obj->state = NPC_STATE_STAND;
                    obj->timer = obj->record->anims->frames;
                    SetAnimation(xform, 0, 1, 0, 1, 1);
                    gWalkingNpcCount--;
                }
                break;
            case NPC_STATE_TALK:
                if (obj->timer != 0) {
                    obj->timer--;
                    xform->yrot += obj->turnLeft / 15.0f;
                    if (obj->timer == 0) {
                        SetAnimation(xform, obj->record->talkAnim, 1, obj->record->talkAnim, 1, 1);
                    }
                }
                break;
            case NPC_STATE_TURN_BACK:
                obj->timer--;
                xform->yrot -= obj->turnLeft / 15.0f;
                if (obj->timer == 0) {
                    obj->state = NPC_STATE_STAND;
                    obj->timer = obj->record->anims->frames;
                    xform->yrot = obj->spawnYaw;
                    SetAnimation(xform, 0, 1, 0, 1, 1);
                }
                break;
        }
    }
}
/* Draws the people within 300 units of Brian. */
void DrawNPCs(Mtx* mtx) {
    Npc* obj;
    ActorTransform** list;
    ActorTransform* t;
    AnimEntry* anims;
    s32 i;
    s32 filter;
    f32 dx;
    f32 dz;
    f32 dist;

    gNpcsDrawn = 0;
    obj = gNpcs;
    list = gNpcsDrawnList;
    for (i = gNpcCount; i != 0; i--, obj++) {
        t = &obj->transform;
        dx = obj->transform.pos.x - gPlayerState.brian.transform.pos.x;
        dz = obj->transform.pos.z - gPlayerState.brian.transform.pos.z;
        dist = (dx * dx) + (dz * dz);
        if (dist < 90000.0f) {
            filter = (dist < 20000.0f) ? G_TF_BILERP : G_TF_POINT;
            gDPSetTextureFilter(gDisplayListHead++, filter);
            anims = obj->record->anims;
            DrawModel(0, t, &anims[t->animID], mtx);
            AdvanceAnimation(t->animFramerate, t, &anims[t->animID]);
            AddShadow(t->pos.x, t->pos.y, t->pos.z, t->floorNormalX, t->floorNormalY, t->floorNormalZ, 5.0f);
            *list++ = t;
            gNpcsDrawn++;
        }
    }
}
/* Loads the files of an area's people: the things they hold, Shannon's block, and the area's own. */
void LoadNPCArea(s32 area) {
    u8* start;
    u8* end;

    gAreaNpcBlob = &gNpcBlobs[area];
    dma_write(npc_held_objects_ROM_START, gOverlaySlot, npc_held_objects_ROM_END - npc_held_objects_ROM_START);
    dma_write(shannon_actor_ROM_START, gShannonActorData, shannon_actor_ROM_END - shannon_actor_ROM_START);
    start = gAreaNpcBlob->start;
    end = gAreaNpcBlob->end;
    dma_write(start, gNpcFileBuffer, end - start);
}
/* Puts down the people of a list whose record names this room, each on the floor at its place. */
void SpawnNPCs(NpcRecord* rec, s32 count) {
    Npc* obj = gNpcs;
    CollisionPollingResult floor;

    for (; count != 0; count--, rec++) {
        if (gCurrentSubmap == rec->submap) {
            obj->state = NPC_STATE_STAND;
            obj->timer = 1;
            obj->record = rec;
            obj->transform.pos.x = rec->x;
            obj->transform.pos.z = rec->z;
            obj->transform.yrot = rec->yrot;
            obj->transform.xrot = 0.0f;
            obj->transform.zrot = 0.0f;
            obj->transform.scale = rec->scale;
            obj->transform.collisionScale = 50.0f;
            PollWorldCollision(obj->transform.pos.x, obj->transform.pos.y, obj->transform.pos.z, POLL_MASK_OBJECTS, &floor);
            obj->transform.pos.y = floor.y;
            obj->transform.floorNormalX = floor.sn_x;
            obj->transform.floorNormalY = floor.sn_y;
            obj->transform.floorNormalZ = floor.sn_z;
            SetAnimation(&obj->transform, 0, 1, 0, 1, 1);
            obj->spawnX = rec->x;
            obj->spawnZ = rec->z;
            obj->spawnYaw = rec->yrot;
            if (rec->flags & NPC_REC_WIDE_TALK) {
                obj->transform.stateFlags = NPC_WIDE_TALK;
            } else {
                obj->transform.stateFlags = 0;
            }
            obj++;
            gNpcCount++;
        }
    }
}
void MoveActorWithCollision(f32 dx, f32 dz, ActorTransform* actor) {
    PushNPCOutOfBrian(&dx, &dz, actor);
    actor->xspeed = dx;
    actor->zspeed = dz;
    actor->pos.x += dx;
    actor->pos.z += dz;
    gActorMovePoll.x = 4.0f;
    PollWorldCollision(actor->pos.x, actor->pos.y, actor->pos.z, POLL_MASK_MOVE, &gActorMovePoll);
    actor->pos.x = gActorMovePoll.x;
    actor->pos.y = gActorMovePoll.y;
    actor->pos.z = gActorMovePoll.z;
    actor->floorNormalX = gActorMovePoll.sn_x;
    actor->floorNormalY = gActorMovePoll.sn_y;
    actor->floorNormalZ = gActorMovePoll.sn_z;
}
void PushNPCOutOfBrian(f32* dx, f32* dz, ActorTransform* actor) {
    f32 x;
    f32 z;
    f32 ox;
    f32 oz;
    f32 r;
    f32 dist;
    f32 f;
    f32 radius;
    s32 hit;
    s32 n;
    ActorTransform** list;
    ActorTransform* other;
    ModelTransform** props;
    ModelTransform* prop;
    ActorTransform* brian;

    brian = &gPlayerState.brian.transform;
    x = *dx + actor->pos.x;
    z = *dz + actor->pos.z;
    radius = actor->collisionScale * actor->scale;
    hit = 0;
    ox = x - brian->pos.x;
    oz = z - brian->pos.z;
    r = brian->collisionScale * brian->scale + radius;
    if (ox < r && -r < ox && oz < r && -r < oz) {
        dist = sqrtf(ox * ox + oz * oz);
        if (dist < r) {
            f = r / dist;
            hit = 1;
            ox *= f;
            oz *= f;
            *dx = brian->pos.x + ox - actor->pos.x;
            *dz = brian->pos.z + oz - actor->pos.z;
        }
    }
    n = gNpcsDrawn;
    if (n != 0) {
        list = gNpcsDrawnList;
        while (!hit && n != 0) {
            other = *list++;
            if (other != actor) {
                ox = x - other->pos.x;
                oz = z - other->pos.z;
                r = other->collisionScale * other->scale + radius;
                if (ox < r && -r < ox && oz < r && -r < oz) {
                    dist = sqrtf(ox * ox + oz * oz);
                    if (dist < r) {
                        f = r / dist;
                        hit = 1;
                        ox *= f;
                        oz *= f;
                        *dx = other->pos.x + ox - actor->pos.x;
                        *dz = other->pos.z + oz - actor->pos.z;
                    }
                }
            }
            n--;
        }
    }
    n = gPropsNearCount;
    if (n != 0) {
        props = gPropsNear;
        while (!hit && n != 0) {
            prop = *props++;
            ox = x - prop->x;
            oz = z - prop->z;
            r = radius + 2.0 * prop->model_scale;
            if (ox < r && -r < ox && oz < r && -r < oz) {
                dist = sqrtf(ox * ox + oz * oz);
                if (dist < r) {
                    f = r / dist;
                    hit = 1;
                    ox *= f;
                    oz *= f;
                    *dx = prop->x + ox - actor->pos.x;
                    *dz = prop->z + oz - actor->pos.z;
                }
            }
            n--;
        }
    }
}
/* Brian speaks to a person, who turns to him unless the record says not to: the kind of talk in the record
 * (NPC_TALK_) picks the words and what comes of them, an item, a night's rest or other words once a boss is beaten. */
void StartNPCTalk(s32 index) {
    f32 turn;
    s32 taken;
    s32 text;
    f32 dx;
    f32 dz;
    ActorTransform* brian;

    brian = &gPlayerState.brian.transform;
    /* BUG: a walk this interrupts never counts gWalkingNpcCount down (only a walk's end does, UpdateNPCs):
       after three, no NPC of the submap sets off again until the next field start (SetupNPCs) */
    gNpcs[index].state = NPC_STATE_TALK;
    if (gNpcs[index].record->flags & NPC_REC_NO_TURN) {
        gNpcs[index].timer = 0;
    } else {
        gNpcs[index].timer = 0xF;
        dx = brian->pos.x - gNpcs[index].transform.pos.x;
        dz = brian->pos.z - gNpcs[index].transform.pos.z;
        turn = Atan2(dx, dz) - gNpcs[index].transform.yrot;
        if (turn < -3.141592653589793) {
            turn += 6.283185307179586;
        }
        if (turn > 3.141592653589793) {
            turn -= 6.283185307179586;
        }
        gNpcs[index].turnLeft = turn;
        gNpcs[index].timer = 0xF;
        SetAnimation(&gNpcs[index].transform, 1, 1, 1, 1, 1);
    }
    switch (gNpcs[index].record->talkType) {
        case NPC_TALK_ITEM:
            if (CountItem((u8)gNpcs[index].record->talkParam) == 0) {
                taken = 0;
                text = gNpcs[index].record->message;
            } else {
                taken = 1;
                text = gNpcs[index].record->altMessage;
            }
            StartNPCText(&gNpcs[index], text);
            if (taken == 0) {
                AddItemToInventory((u8)gNpcs[index].record->talkParam);
                gPlayerState.flags |= PLAYER_ITEM_GIVEN;
            }
            break;
        case NPC_TALK_BOSS_FLAG:
            if (IsStoryFlagSet(gNpcs[index].record->talkParam) == 0) {
                text = gNpcs[index].record->message;
            } else {
                text = gNpcs[index].record->altMessage;
                if (gNpcs[index].record->talkParam == LAST_BOSS) {
                    gGameState |= GAME_STATE_MAP_CHANGE | GAME_STATE_RESTART;
                    gModeCountdown = 0x16;
                }
            }
            StartNPCText(&gNpcs[index], text);
            break;
        case NPC_TALK_INN:
            StartNPCText(&gNpcs[index], gNpcs[index].record->message);
            gMessageLines.lineCount = 2;
            gMessageLines.lines[0] = gSaveChoiceYes;
            gMessageLines.lines[1] = gSaveChoiceNo;
            gMessageChoice = -1;
            gGameState |= GAME_STATE_INN_CHOICE;
            break;
        default:
            StartNPCText(&gNpcs[index], gNpcs[index].record->message);
            break;
    }
}
void ResumeNpcAfterTalk(s32 index) {
    NpcRecord* rec;

    rec = gNpcs[index].record;
    if (rec->kind == NPC_KIND_WANDERS) {
        gNpcs[index].state = NPC_STATE_STAND;
        gNpcs[index].timer = getRandomNumber(30) + 30;
        return;
    }
    if (rec->flags & NPC_REC_NO_TURN) {
        gNpcs[index].state = NPC_STATE_STAND;
        gNpcs[index].timer = rec->anims->frames;
        return;
    }
    gNpcs[index].state = NPC_STATE_TURN_BACK;
    gNpcs[index].timer = 0xF;
    SetAnimation(&gNpcs[index].transform, 1, 1, 1, 1, 1);
}
void StartNPCText(Npc* npc, s32 textOffset) {
    s32 i;

    dma_write(textOffset + dialogue_bank_ROM_START, gTextBuffer, MESSAGE_TEXT_SIZE);
    if (npc->record->name != 0) {
        for (i = 0; i != SPEAKER_NAME_SIZE; i++) {
            gSpeakerName[i] = (npc->record->name)[i];
        }
    } else {
        gSpeakerName[0] = 0xFF;
    }
}
/* A person's words from a string in RAM instead of the dialogue bank: the opening speech. */
void StartNPCTextFromRAM(s32 index, u8* text) {
    s32 i;
    u8* dst;
    Npc* npc;

    dst = gTextBuffer;

    for (i = MESSAGE_TEXT_SIZE; i != 0; i--) {
        *dst++ = *text++;
    }

    npc = &gNpcs[index];

    if (npc->record->name != 0) {
        for (i = 0; i != SPEAKER_NAME_SIZE; i++) {
            gSpeakerName[i] = (npc->record->name)[i];
        }
    } else {
        gSpeakerName[0] = 0xFF;
    }
}
void ResetEnemies(void) {
    EnemyAction* enemy;
    s32 i;

    gEnemyCount = 0;
    gEnemiesDrawn = 0;
    enemy = gEnemies;
    i = 0;
    while (i < 6) {
        enemy->battleData.transform.modelID = -1;
        enemy++;
        i++;
    }
    if (gSubmapFlags & SUBMAP_ENCOUNTERS) {
        LoadMonsterSet();
    }
}
void UpdateEnemies(void) {
    EnemyAction* enemy;
    MonsterBattleData* actor;
    s32 n;

    n = gEnemyCount;
    if (n != 0) {
        for (enemy = gEnemies; n != 0; enemy++) {
            actor = &enemy->battleData;
            if (enemy->battleData.transform.modelID != -1) {
                gEnemyActionHandlers[enemy->actionID](actor, enemy, gMonsterAnims[actor->transform.modelID]);
                n--;
            }
        }
    }

    if (gBattleState & BATTLE_BOSS) {
        UpdateBossEffectScript();
    }
}
/* Draws the battle's enemies, and only then advances each one's animation. */
void DrawEnemies(Mtx* mtx) {
    EnemyAction* e;
    MonsterBattleData* m;
    MonsterBattleData** list;
    AnimEntry* anims;
    s32 n;
    f32 y;
    f32 lift;

    gEnemiesDrawn = 0;
    list = gDrawnEnemies;
    gDPSetTextureFilter(gDisplayListHead++, G_TF_BILERP);
    n = gEnemyCount;
    for (e = gEnemies; n != 0; e++) {
        m = &e->battleData;
        if (e->battleData.transform.modelID != -1) {
            y = m->transform.pos.y;
            anims = gMonsterAnims[m->transform.modelID];
            if (m->transform.base.monster->monsterType == BODY_FLYING) {
                lift = m->transform.base.monster->height * m->transform.scale;
                if (y < gPlayerState.brian.transform.pos.y) {
                    m->transform.pos.y = gPlayerState.brian.transform.pos.y;
                }
                m->transform.pos.y += lift;
                m->stats->flyY = m->transform.pos.y;
            }
            DrawModel(DRAW_WITHOUT_ROOT_XZ, &m->transform, &anims[m->transform.animID], mtx);
            AdvanceAnimation(m->transform.animFramerate, &m->transform, &anims[m->transform.animID]);
            m->transform.pos.y = y;
            if (m->transform.base.monster->monsterType != BODY_LAST_BOSS && !(m->transform.floorFlags & POLL_NO_FLOOR)) {
                AddShadow(m->transform.pos.x, m->transform.pos.y, m->transform.pos.z, m->transform.floorNormalX, m->transform.floorNormalY, m->transform.floorNormalZ,
                              m->transform.collisionScale * m->transform.scale);
            }
            *list++ = m;
            n--;
            gEnemiesDrawn++;
        }
    }
}
/* Loads the monsters of the room's area. */
void LoadMonsterSet(void) {
    u8* start;
    u8* end;
    s32 size;
    MonsterSet* areaMonsterData;

    areaMonsterData = (gCurrentMonsterSet = &gMonsterSets[gSubmapHeader->area]);
    gMonsterAnims = areaMonsterData->anims;
    gEnemyNames = areaMonsterData->namePtr;
    start = areaMonsterData->fileStart;
    end = areaMonsterData->fileEnd;
    size = end - start;
    dma_write(start, gMonsterFileBuffer, size);
}
void ClearEnemies(void) {
    EnemyAction* enemy;
    s32 remaining;
    MonsterBattleData* actor;

    enemy = gEnemies;
    remaining = 6;
    do {
        actor = &enemy->battleData;
        if (actor->transform.modelID != -1) {
            ClearStatusEffects(actor);
            actor->transform.modelID = -1;
        }
        remaining--;
        enemy++;
    } while (remaining != 0);
    gEnemyCount = 0;
}
/* Makes one enemy of a battle from its monster's record, and puts it in its place. */
void SpawnEnemy(s32 id, f32 x, f32 z, f32 yrot, MonsterBattleData* m, EnemyAction* e) {
    u16 mask;
    MonsterBaseData* base;

    base = &gCurrentMonsterSet->baseStats[id];
    m->transform.modelID = base->monsterID;
    SetAnimation(&m->transform, 0, 1, 0, 1, 1);
    m->transform.animFrame = getRandomNumber(0x10);
    m->transform.scale = base->modelScale;
    m->transform.collisionScale = base->radius;
    m->stats = &e->battleData.statsBuf;
    m->transform.base.monster = base;
    e->monBaseData = base;
    e->currHP = base->maxHP;
    e->currMP = base->maxHP;   /* from maxHP: maxMP is 0 in every record */
    e->actionID = ENEMY_ACTION_IDLE;
    e->flags = 0;
    e->movementBoundSize = (f32)(u32)base->agi * 0.2857 + 17.0;
    e->pushZ = 0.0;
    e->pushX = 0.0;
    gEnemyFloorPoll.x = m->transform.base.monster->radius * m->transform.base.monster->modelScale;
    mask = POLL_MASK_MOVE;
    PollWorldCollision(x, 0.0f, z, mask, &gEnemyFloorPoll);
    if (gEnemyFloorPoll.flags & POLL_NO_FLOOR) {
        if (m->transform.base.monster->monsterType == BODY_ON_GROUND) {
            PollWorldCollision(x + 0.5, 0.0f, z + 0.5, mask, &gEnemyFloorPoll);
            if (gEnemyFloorPoll.flags & POLL_NO_FLOOR) {
                gEnemyFloorPoll.y = gPlayerState.brian.transform.pos.y;
            }
        } else {
            gEnemyFloorPoll.y = gPlayerState.brian.transform.pos.y;
        }
    }
    m->transform.pos.x = gEnemyFloorPoll.x;
    m->transform.pos.y = gEnemyFloorPoll.y;
    m->transform.pos.z = gEnemyFloorPoll.z;
    m->transform.yrot = yrot;
    m->transform.floorNormalX = gEnemyFloorPoll.sn_x;
    m->transform.floorNormalY = gEnemyFloorPoll.sn_y;
    m->transform.floorNormalZ = gEnemyFloorPoll.sn_z;
    m->transform.floorFlags = gEnemyFloorPoll.flags;
    m->transform.actorFlags = ACTOR_IS_ENEMY;
    m->transform.stateFlags = 0;
    e->battleData.statsBuf.statusFlags = 0;
    e->battleData.statsBuf.hitMask = 0;
    e->battleData.statsBuf.atk = e->monBaseData->atk;
    e->battleData.statsBuf.atkScale = 0x10;
    e->battleData.statsBuf.agi = m->transform.base.monster->agi;
    e->battleData.statsBuf.def = m->transform.base.monster->def;
    e->battleData.statsBuf.moveScale = 1.0f;
    e->battleData.statsBuf.flyY = m->transform.pos.y;
}
void SortTurnOrder(void) {
    u32 i;
    s32 swaps;
    u16 tmp;
    u16 agi[6];

    for (i = 0; i < gEnemyCount; i++) {
        gTurnOrder[i] = i;
        agi[i] = gEnemies[i].monBaseData->agi;
    }
    do {
        swaps = 0;
        for (i = 0; i < gEnemyCount - 1; i++) {
            if (agi[i] < agi[i + 1]) {
                tmp = agi[i];
                agi[i] = agi[i + 1];
                agi[i + 1] = tmp;
                swaps++;
                tmp = gTurnOrder[i];
                gTurnOrder[i] = gTurnOrder[i + 1];
                gTurnOrder[i + 1] = tmp;
            }
        }
    } while (swaps != 0);
}
void FlagTurnEnemy(void) {
    gEnemies[gTurnOrder[gTurnIndex]].flags |= ENEMY_FLAG_TURN;
}
/* ENEMY_ACTION_IDLE: the enemy stands. When its turn comes it shows its card, then chooses a move or sets out to get
 * nearer. */
void EnemyIdle(MonsterBattleData* actor, EnemyAction* enemy, AnimEntry* anims) {
    EnemyAIOption* option;

    GetRootMotionOffset(actor, &gEnemyStep);
    MoveEnemy(0, gEnemyStep.x, gEnemyStep.y, actor, enemy);
    if (enemy->flags & ENEMY_FLAG_TURN) {
        gCardEnemy = enemy;
        gMonsterCardTimer = 0x3C;
        enemy->flags &= ~(ENEMY_FLAG_TURN | ENEMY_FLAG_AT_LEASH);
        if (enemy->battleData.statsBuf.statusFlags & STATUS_IMMOBILE) {
            EndBattleTurn(actor);
            return;
        }
        option = PickEnemyAIOption(enemy, actor);
        if (option != NULL) {
            if (!(enemy->flags & ENEMY_FLAG_OUT_OF_RANGE)) {
                CommitEnemyAIOption(enemy, actor, option);
                return;
            }
            enemy->actionID = ENEMY_ACTION_APPROACH;
            enemy->tries = 4;
            if (gBattleState & BATTLE_BOSS) {
                enemy->actionTimer = anims[1].frames;
                SetAnimation(&actor->transform, 1, 1, 1, 1, 1);
                return;
            }
            enemy->actionTimer = anims[1].frames / 10;
            SetAnimation(&actor->transform, 1, 10, 1, 10, 1);
            return;
        }
        enemy->actionID = ENEMY_ACTION_APPROACH;
        enemy->tries = 4;
        if (gBattleState & BATTLE_BOSS) {
            enemy->actionTimer = anims[1].frames;
            SetAnimation(&actor->transform, 1, 1, 1, 1, 1);
            return;
        }
        enemy->actionTimer = anims[1].frames / 10;
        SetAnimation(&actor->transform, 1, 10, 1, 10, 1);
    }
}
/* ENEMY_ACTION_APPROACH: the enemy walks toward Brian. As each cycle of its walk ends, it begins the move it has chosen
 * if he is within that move's range, and picks one if it has none. After the fourth, or at the edge of its ring, it begins
 * the chosen move in any case, or ends its turn without one. */
void SelectEnemyAction(MonsterBattleData* actor, EnemyAction* enemy, AnimEntry* anims) {
    f32 dx;
    f32 dz;
    EnemyAIOption* randomized_option;
    f32 dist_to_player;

    TurnActorToward(actor, gPlayerState.brian.transform.pos.x, gPlayerState.brian.transform.pos.z);

    if (gBattleState & BATTLE_BOSS) {
        gEnemyStep.x = 0.0f;
        gEnemyStep.y = 0.4f;
        rotateCoordinatesByAngle(actor->transform.yrot, &gEnemyStep);
    } else {
        GetRootMotionOffset(actor, &gEnemyStep);
    }

    MoveEnemy(1, gEnemyStep.x, gEnemyStep.y, actor, enemy);

    enemy->actionTimer--;
    if (enemy->actionTimer == 0) {
        enemy->tries--;
        if (enemy->defaultOption != NULL) {
            dx = gPlayerState.brian.transform.pos.x - actor->transform.pos.x;
            dz = gPlayerState.brian.transform.pos.z - actor->transform.pos.z;

            dist_to_player = sqrtf((dx * dx) + (dz * dz)) - (gPlayerState.brian.transform.base.monster->radius * gPlayerState.brian.transform.scale);
            if (dist_to_player < (enemy->defaultOption->max_range * actor->transform.scale)) {
                CommitEnemyAIOption(enemy, actor, enemy->defaultOption);
                return;
            }
            if ((enemy->tries == 0) || (enemy->flags & ENEMY_FLAG_AT_LEASH)) {
                CommitEnemyAIOption(enemy, actor, enemy->defaultOption);
                return;
            }
            if (gBattleState & BATTLE_BOSS) {
                enemy->actionTimer = anims[1].frames;
                return;
            }
            enemy->actionTimer = anims[1].frames / 10;
            return;
        }

        randomized_option = PickEnemyAIOption(enemy, actor);
        if (randomized_option != NULL) {   /* begun even if it is ENEMY_FLAG_OUT_OF_RANGE (docs/MONSTERS.md, "How an enemy picks its move") */
            CommitEnemyAIOption(enemy, actor, randomized_option);
            return;
        }
        if ((enemy->tries == 0) || (enemy->flags & ENEMY_FLAG_AT_LEASH)) {
            enemy->actionID = ENEMY_ACTION_IDLE;
            SetAnimation(&actor->transform, 0, 1, 0, 1, 1);
            EndBattleTurn(actor);
            return;
        }
        if (gBattleState & BATTLE_BOSS) {
            enemy->actionTimer = anims[1].frames;
            return;
        }
        enemy->actionTimer = anims[1].frames / 10;
    }
}
/* ENEMY_ACTION_HIT: the enemy reels from a hit. At the end it stands again, or, at 0 HP, is gone, and what it was
 * worth is added up. */
void EnemyKnockback(MonsterBattleData* actor, EnemyAction* enemy, AnimEntry* anims) {
    GetRootMotionOffset(actor, &gEnemyStep);
    MoveEnemy(0, gEnemyStep.x, gEnemyStep.y, actor, enemy);
    enemy->actionTimer--;
    if (enemy->actionTimer == 0) {
        if (enemy->currHP == 0) {
            ClearStatusEffects(actor);
            SpawnEnemyLandingBurst(actor);
            actor->transform.modelID = -1;
            actor->transform.stateFlags &= ~ACTOR_BUSY;
            gEnemyCount--;
            gBattleExp += actor->transform.base.monster->expValue;
            gBattleStone += actor->transform.base.monster->stone;
            PlaySound(0, SFX_ENEMY_KNOCKED_OUT, 0xFF);
            return;
        }
        enemy->actionID = ENEMY_ACTION_IDLE;
        actor->transform.stateFlags &= ~(ACTOR_BUSY | ACTOR_NO_MELEE_HIT);
    }
}
void EnemyFaceBrian(MonsterBattleData* actor, EnemyAction* enemy, AnimEntry* anims) {
    TurnActorToward(actor, gPlayerState.brian.transform.pos.x, gPlayerState.brian.transform.pos.z);
    GetRootMotionOffset(actor, &gEnemyStep);
    MoveEnemy(0, gEnemyStep.x, gEnemyStep.y, actor, enemy);
    enemy->actionTimer--;
    if (enemy->actionTimer == 0) {
        enemy->actionID = ENEMY_ACTION_IDLE;
        actor->transform.stateFlags &= ~ACTOR_BUSY;
        EndBattleTurn(actor);
    }
}
/* ENEMY_ACTION_MELEE: a blow in three phases: the wind-up, the frames in which it can hit, the recovery. The turn
 * ends with the second. */
void EnemyMeleeAttack(MonsterBattleData* actor, EnemyAction* enemy, AnimEntry* anims) {
    u16 damage;
    f32 dx;
    f32 dz;
    f32 dist;
    EnemyAIOption* option;
    u16 hitFlags;
    u16 moveFlags;

    switch (enemy->phase) {
        case 0:
            moveFlags = enemy->defaultOption->move_flags;
            if (moveFlags & MOVE_WITH_ANIM_WINDUP) {
                GetRootMotionOffset(actor, &gEnemyStep);
                MoveEnemy(0, gEnemyStep.x, gEnemyStep.y, actor, enemy);
            }
            enemy->actionTimer--;
            if (enemy->actionTimer == 0) {
                enemy->phase++;
                enemy->actionTimer = enemy->defaultOption->hold;
            }
            break;
        case 1:
            moveFlags = enemy->defaultOption->move_flags;
            if (moveFlags & (MOVE_WITH_ANIM_WINDUP | MOVE_WITH_ANIM_AFTER)) {
                GetRootMotionOffset(actor, &gEnemyStep);
                MoveEnemy(0, gEnemyStep.x, gEnemyStep.y, actor, enemy);
            }
            if (!(gPlayerState.brian.transform.stateFlags & ACTOR_NO_MELEE_HIT) && !(enemy->flags & ENEMY_FLAG_HIT_RESOLVED)) {
                dx = gPlayerState.brian.transform.pos.x - actor->transform.pos.x;
                dz = gPlayerState.brian.transform.pos.z - actor->transform.pos.z;
                dist = sqrtf(dx * dx + dz * dz) - gPlayerState.brian.transform.scale * gPlayerState.stats->radius;
                if (dist < enemy->defaultOption->hit_range * actor->transform.scale) {
                    if (EnemyAgilityCheck(actor) != 0) {
                        /* damage holds the attack's power first, then what Brian took */
                        damage = CalcEnemyMeleeDamage(enemy);
                        hitFlags = HIT_PHYSICAL | HIT_NO_MELEE;
                        if (enemy->flags & ENEMY_FLAG_CRITICAL) {
                            hitFlags = HIT_PHYSICAL | HIT_CRITICAL | HIT_NO_MELEE;
                        }
                        damage = DamageBrian(damage, hitFlags, actor);
                        gEnemyStep.x = 0.0f;
                        gEnemyStep.y = 2.0f * (actor->transform.base.monster->radius * actor->transform.scale);
                        rotateCoordinatesByAngle(actor->transform.yrot, &gEnemyStep);
                        SpawnStaffHitEffect(actor->transform.pos.x + gEnemyStep.x, actor->transform.pos.y + actor->transform.base.monster->height * actor->transform.scale * 0.7f,
                                      actor->transform.pos.z + gEnemyStep.y);
                        if (enemy->battleData.statsBuf.statusFlags & STATUS_DRAIN) {
                            /* draining: the enemy heals a quarter of the damage, plus one */
                            damage = ((damage + 3) >> 2) + 1;
                            enemy->currHP += damage;
                            if (enemy->currHP > actor->transform.base.monster->maxHP) {
                                enemy->currHP = actor->transform.base.monster->maxHP;
                            }
                            SpawnDamageNumber(actor, DIGITS_HP, damage);
                            UpdateStatusVisuals(actor, STATUS_DRAIN, 1, 30);
                        }
                    } else {
                        StartBrianDodge();
                        gPlayerState.stats->agiXP++;
                    }
                    enemy->flags |= ENEMY_FLAG_HIT_RESOLVED;
                }
            }
            enemy->actionTimer--;
            if (enemy->actionTimer == 0) {
                option = enemy->defaultOption;
                enemy->phase++;
                if (option->next_anim == -1) {
                    enemy->actionTimer = anims[option->anim].frames - option->cast_delay;
                } else {
                    enemy->actionTimer = anims[option->recover_anim].frames;
                    SetAnimation(&actor->transform, option->recover_anim, 1, 0, 1, 1);
                    GetRootMotionOffset(actor, &gEnemyStep);
                }
                if (enemy->actionTimer <= 0) {
                    enemy->actionTimer = 1;
                }
                EndBattleTurn(actor);
            }
            break;
        case 2:
            GetRootMotionOffset(actor, &gEnemyStep);
            MoveEnemy(0, gEnemyStep.x, gEnemyStep.y, actor, enemy);
            enemy->actionTimer--;
            if (enemy->actionTimer == 0) {
                enemy->actionID = ENEMY_ACTION_IDLE;
                actor->transform.stateFlags &= ~ACTOR_BUSY;
            }
            break;
    }
}
/* ENEMY_ACTION_CAST: a spell, from the wind-up to the recovery. The turn ends as the spell leaves, so Brian's begins
 * while it still flies. */
void EnemyCastAttack(MonsterBattleData* actor, EnemyAction* enemy, AnimEntry* anims) {
    EnemyAIOption* option;

    switch (enemy->phase) {
        case 0:
            if (enemy->defaultOption->move_flags & MOVE_WITH_ANIM_WINDUP) {
                GetRootMotionOffset(actor, &gEnemyStep);
                MoveEnemy(0, gEnemyStep.x, gEnemyStep.y, actor, enemy);
            }
            enemy->actionTimer--;
            if (enemy->actionTimer == 0) {
                SpawnSpell(actor, enemy->defaultOption->action_tag & ~AI_ACTION_SPELL, 0, 0);
                option = enemy->defaultOption;
                enemy->phase++;
                if (option->next_anim == -1) {
                    enemy->actionTimer = anims[option->anim].frames - option->cast_delay;
                } else {
                    enemy->phase++;
                    enemy->actionTimer = option->hold;
                }
                if (enemy->actionTimer <= 0) {
                    enemy->actionTimer = 0xF;
                }
                EndBattleTurn(actor);
            }
            break;
        case 1:
            if (enemy->defaultOption->move_flags & (MOVE_WITH_ANIM_WINDUP | MOVE_WITH_ANIM_AFTER)) {
                GetRootMotionOffset(actor, &gEnemyStep);
                MoveEnemy(0, gEnemyStep.x, gEnemyStep.y, actor, enemy);
            }
            enemy->actionTimer--;
            if (enemy->actionTimer == 0) {
                enemy->actionID = ENEMY_ACTION_IDLE;
                actor->transform.stateFlags &= ~ACTOR_BUSY;
                enemy->pushX = 0.0f;
                enemy->pushZ = 0.0f;
            }
            break;
        case 2:
            if (enemy->defaultOption->move_flags & (MOVE_WITH_ANIM_WINDUP | MOVE_WITH_ANIM_AFTER)) {
                GetRootMotionOffset(actor, &gEnemyStep);
                MoveEnemy(0, gEnemyStep.x, gEnemyStep.y, actor, enemy);
            }
            enemy->actionTimer--;
            if (enemy->actionTimer == 0) {
                option = enemy->defaultOption;
                enemy->phase--;
                enemy->actionTimer = anims[option->recover_anim].frames;
                SetAnimation(&actor->transform, option->recover_anim, 1, 0, 1, 1);
            }
            if (enemy->actionTimer <= 0) {
                enemy->actionTimer = 0xF;
            }
            break;
    }
}
/* Chooses an enemy's next move by its distance from Brian, beginning with the shortest max_range: the first move whose
 * range he is in; if a shorter one's would do after a walk, the two are drawn by lot; failing all, the longest after a
 * walk. NULL where even that is too short. A move's range is not how far it reaches (docs/MONSTERS.md). A record with MONSTER_AI_RANDOM takes any of its moves
 * (docs/BATTLE.md, "What the enemies do"). */
EnemyAIOption* PickEnemyAIOption(EnemyAction* enemy, MonsterBattleData* actor) {
    f32 dx;
    f32 dz;
    ActorTransform* brian;
    f32 dist;
    f32 range;
    f32 sum;
    s32 flag;
    u32 count;
    EnemyAIOption* option;
    EnemyAIOption* other;
    EnemyAIOption* sorted[5];
    u32 i;

    brian = &gPlayerState.brian.transform;
    enemy->flags &= ~ENEMY_FLAG_OUT_OF_RANGE;
    dx = gPlayerState.brian.transform.pos.x - actor->transform.pos.x;
    dz = gPlayerState.brian.transform.pos.z - actor->transform.pos.z;
    dist = sqrtf((dx * dx) + (dz * dz)) - (brian->base.monster->radius * brian->scale);
    option = enemy->monBaseData->aiOptions;
    for (i = 0; i < enemy->monBaseData->aiOptionCount; i++) {
        sorted[i] = option;
        option++;
    }
    do {
        flag = 0;
        for (i = 0; i < enemy->monBaseData->aiOptionCount - 1; i++) {
            other = sorted[i];
            if (sorted[i + 1]->max_range < other->max_range) {
                sorted[i] = sorted[i + 1];
                sorted[i + 1] = other;
                flag++;
            }
        }
    } while (flag != 0);
    flag = 0;
    for (i = 0; i < enemy->monBaseData->aiOptionCount; i++) {
        option = sorted[i];
        if (i < enemy->monBaseData->aiOptionCount - 1) {
            range = option->max_range * actor->transform.scale;
            sum = (enemy->movementBoundSize * enemy->battleData.statsBuf.moveScale) + range;
            if (dist < range) {
                flag = 1;
                break;
            }
            if (dist < sum) {
                other = sorted[i + 1];
                range = other->max_range * actor->transform.scale;
                if (dist < range) {
                    if (getRandomNumber(2) == 0) {
                        option = other;
                    }
                    flag = 1;
                    if (option != other) {
                        enemy->flags |= ENEMY_FLAG_OUT_OF_RANGE;
                    }
                    break;
                }
            }
        } else {
            range = option->max_range * actor->transform.scale;
            sum = (enemy->movementBoundSize * enemy->battleData.statsBuf.moveScale) + range;
            if (dist < sum) {
                if (range < dist) {
                    enemy->flags |= ENEMY_FLAG_OUT_OF_RANGE;
                }
                flag = 1;
                break;
            }
        }
    }
    if (flag == 0) {
        option = NULL;
    }
    if (enemy->monBaseData->aiFlags & MONSTER_AI_RANDOM) {
        count = enemy->monBaseData->aiOptionCount;
        option = &enemy->monBaseData->aiOptions[getRandomNumber(count)];
    }
    enemy->defaultOption = option;
    return option;
}

/* The enemy turns to Brian and begins the move it has chosen. A spell under STATUS_SILENCE ends its turn instead. */
void CommitEnemyAIOption(EnemyAction* enemy, MonsterBattleData* actor, EnemyAIOption* option) {
    s32 isSpell;
    s32 nextAnim;

    isSpell = option->action_tag & AI_ACTION_SPELL;
    if ((isSpell != 0) && (enemy->battleData.statsBuf.statusFlags & STATUS_SILENCE)) {
        enemy->actionID = ENEMY_ACTION_IDLE;
        SetAnimation(&actor->transform, 0, 1, 0, 1, 1);
        EndBattleTurn(actor);
        return;
    }
    if (isSpell != 0) {
        enemy->actionID = ENEMY_ACTION_CAST;
    } else {
        enemy->actionID = ENEMY_ACTION_MELEE;
    }

    enemy->phase = 0;
    enemy->actionTimer = option->cast_delay;
    enemy->flags &= ~(ENEMY_FLAG_HIT_RESOLVED | ENEMY_FLAG_CRITICAL);

    actor->transform.stateFlags = ACTOR_BUSY;
    actor->transform.yrot = Atan2(gPlayerState.brian.transform.pos.x - actor->transform.pos.x, gPlayerState.brian.transform.pos.z - actor->transform.pos.z);

    if (option->next_anim == -1) {
        nextAnim = 0;
    } else {
        nextAnim = option->next_anim;
    }
    SetAnimation(&actor->transform, option->anim, 1, nextAnim, 1, 1);
    SnapSpellCamera(option->cast_delay + 0xF, actor);

    if (enemy->actionTimer == 0) {
        enemy->actionTimer = 1;
    }
    if (gBattleState & BATTLE_BOSS) {
        StartBossEffectScript(SPELL_INDEX(option->action_tag), enemy);
    }
}
void TurnActorToward(MonsterBattleData* actor, f32 targetX, f32 targetZ) {
    f32 diff;

    targetX -= actor->transform.pos.x;
    targetZ -= actor->transform.pos.z;
    diff = Atan2(targetX, targetZ) - actor->transform.yrot;
    if (diff > 3.141592653589793) {
        diff -= 6.283185307179586;
    } else if (diff < -3.141592653589793) {
        diff += 6.283185307179586;
    }
    actor->transform.yrot += diff * 0.05;
    if (actor->transform.yrot > 3.141592653589793) {
        actor->transform.yrot -= 6.283185307179586;
    } else if (actor->transform.yrot < -3.141592653589793) {
        actor->transform.yrot += 6.283185307179586;
    }
}
/* Makes an enemy's step: inside its ring (with leash set) and the battle's circle, kept out of whoever stands in the
 * way, then onto the floor. */
void MoveEnemy(s32 leash, f32 dx, f32 dz, MonsterBattleData* m, EnemyAction* e) {
    f32 dist;
    f32 ddx;
    f32 ddz;
    f32 reach;
    MonsterBaseData* base;
    u16 mask;

    if (e->pushX != 0.0f || e->pushZ != 0.0f) {
        dx += e->pushX;
        dz += e->pushZ;
        e->pushX *= 0.9f;
        e->pushZ *= 0.9f;
    }
    if (leash != 0) {
        ddx = (m->transform.pos.x + m->transform.xspeed) - gTurnCenterX;
        ddz = (m->transform.pos.z + m->transform.zspeed) - gTurnCenterZ;
        dist = sqrtf((ddx * ddx) + (ddz * ddz));
        reach = e->movementBoundSize * e->battleData.statsBuf.moveScale;
        if (reach < dist) {
            dx = ((reach * ddx) / dist - m->transform.pos.x) + gTurnCenterX;
            dz = ((reach * ddz) / dist - m->transform.pos.z) + gTurnCenterZ;
            e->flags |= ENEMY_FLAG_AT_LEASH;
        }
    }
    ddx = (m->transform.pos.x + m->transform.xspeed) - gBattleCenterX;
    ddz = (m->transform.pos.z + m->transform.zspeed) - gBattleCenterZ;
    dist = sqrtf((ddx * ddx) + (ddz * ddz));
    if (gBattleRadius < dist) {
        dx = (((gBattleRadius - 0.5) * ddx) / dist - m->transform.pos.x) + gBattleCenterX;
        dz = (((gBattleRadius - 0.5) * ddz) / dist - m->transform.pos.z) + gBattleCenterZ;
    }
    PushEnemyOut(&dx, &dz, m);
    base = m->transform.base.monster;
    m->transform.xspeed = dx;
    mask = POLL_MASK_OBJECTS;
    m->transform.zspeed = dz;
    m->transform.pos.x += dx;
    m->transform.pos.z += dz;
    if (base->monsterType == BODY_ON_GROUND && e->actionID != ENEMY_ACTION_IDLE) {
        mask = POLL_MASK_MOVE;
    }
    gEnemyFloorPoll.x = base->radius * base->modelScale;
    PollWorldCollision(m->transform.pos.x, m->transform.pos.y, m->transform.pos.z, mask, &gEnemyFloorPoll);
    m->transform.pos.x = gEnemyFloorPoll.x;
    m->transform.pos.y = gEnemyFloorPoll.y;
    m->transform.pos.z = gEnemyFloorPoll.z;
    if (e->flags & ENEMY_FLAG_SUNK) {
        m->transform.pos.y -= 30.0;
    }
    m->transform.floorNormalX = gEnemyFloorPoll.sn_x;
    m->transform.floorNormalY = gEnemyFloorPoll.sn_y;
    m->transform.floorNormalZ = gEnemyFloorPoll.sn_z;
    m->transform.floorFlags = gEnemyFloorPoll.flags;
}
/* How far an actor's animation has carried it since this was last asked, turned to the way it faces. */
void GetRootMotionOffset(MonsterBattleData* actor, Coordinates2D* offset) {
    AnimEntry* anims = gMonsterAnims[actor->transform.modelID];

    ApplyRootMotion(&actor->transform, &anims[actor->transform.animID], actor->transform.scale);
    offset->x = -actor->transform.rootMoveX;
    offset->y = actor->transform.rootMoveZ;
    rotateCoordinatesByAngle(actor->transform.yrot, offset);
}
/* Keeps an enemy's step out of Brian, the other enemies and the props. */
void PushEnemyOut(f32* dx, f32* dz, MonsterBattleData* m) {
    f32 x;
    f32 z;
    f32 ox;
    f32 oz;
    f32 r;
    f32 dist;
    f32 f;
    f32 radius;
    s32 hit;
    s32 n;
    MonsterBattleData** list;
    MonsterBattleData* other;
    ModelTransform** props;
    ModelTransform* prop;
    ActorTransform* brian;

    brian = &gPlayerState.brian.transform;
    x = *dx + m->transform.pos.x;
    z = *dz + m->transform.pos.z;
    radius = m->transform.collisionScale * m->transform.scale;
    hit = 0;
    ox = x - brian->pos.x;
    oz = z - brian->pos.z;
    r = brian->collisionScale * brian->scale + radius;
    if (ox < r && -r < ox && oz < r && -r < oz) {
        dist = sqrtf(ox * ox + oz * oz);
        if (dist < r) {
            f = r / dist;
            hit = 1;
            ox *= f;
            oz *= f;
            *dx = brian->pos.x + ox - m->transform.pos.x;
            *dz = brian->pos.z + oz - m->transform.pos.z;
        }
    }
    n = gEnemiesDrawn;
    if (n != 0) {
        list = gDrawnEnemies;
        while (!hit && n != 0) {
            other = *list++;
            if (other != m) {
                ox = x - other->transform.pos.x;
                oz = z - other->transform.pos.z;
                r = other->transform.collisionScale * other->transform.scale + radius;
                if (ox < r && -r < ox && oz < r && -r < oz) {
                    dist = sqrtf(ox * ox + oz * oz);
                    if (dist != 0.0f && dist < r) {
                        f = r / dist;
                        hit++;
                        ox *= f;
                        oz *= f;
                        *dx = other->transform.pos.x + ox - m->transform.pos.x;
                        *dz = other->transform.pos.z + oz - m->transform.pos.z;
                    }
                }
            }
            n--;
        }
    }
    n = gPropsNearCount;
    if (n != 0) {
        props = gPropsNear;
        while (!hit && n != 0) {
            prop = *props++;
            ox = x - prop->x;
            oz = z - prop->z;
            r = radius + 2.0 * prop->model_scale;
            if (ox < r && -r < ox && oz < r && -r < oz) {
                dist = sqrtf(ox * ox + oz * oz);
                if (dist < r) {
                    f = r / dist;
                    hit++;
                    ox *= f;
                    oz *= f;
                    *dx = prop->x + ox - m->transform.pos.x;
                    *dz = prop->z + oz - m->transform.pos.z;
                }
            }
            n--;
        }
    }
}
/* Whether an enemy's blow hits Brian: a roll on the agility of the two. */
s32 EnemyAgilityCheck(MonsterBattleData *actor)
{
    s16 chance;
    s32 agi;
    agi = actor->stats->agi;
    chance = (agi * 100) / (agi + ((gPlayerState.brian.stats->agi + 7) >> 3));
    return getRandomNumber(100) < chance;
}
u16 CalcEnemyMeleeDamage(EnemyAction* enemy) {
    u16 damage = enemy->battleData.statsBuf.atk;

    damage = (damage * enemy->battleData.statsBuf.atkScale) >> 4;
    if (getRandomNumber(0x20) == 0) {
        damage += damage >> 1;
        StartScreenFade(4, 0, gCritFade);
        enemy->flags |= ENEMY_FLAG_CRITICAL;
    }
    if (enemy->battleData.statsBuf.statusFlags & STATUS_SHRUNK) {
        damage >>= 1;
    }
    return damage;
}
/* An enemy is hit: works out what the spell or the staff takes off it (the pair of elements, or half as much again
 * from behind for a blow, its defence, a little chance), takes it, and makes it reel. Returns the damage; for an
 * enemy already at 0 HP what came in, with nothing taken. */
u16 DamageEnemy(s32 index, u16 damage, u16 element, u16 flags, MonsterBattleData* attacker) {
    EnemyAction* enemy;
    MonsterBattleData* actor;
    f32 angle;
    AnimEntry* anims;

    enemy = &gEnemies[index];
    anims = gMonsterAnims[enemy->battleData.transform.modelID];
    if (enemy->currHP != 0) {
        actor = &enemy->battleData;
        if (damage) {
            if (!(flags & HIT_PHYSICAL)) {
                switch (gElementMasks[enemy->monBaseData->element] | gElementMasks[element]) {
                    case 1:
                    case 2:
                    case 4:
                    case 8:
                        damage >>= 1;
                        break;
                    case 5:
                    case 10:
                        damage += damage >> 2;
                        break;
                }
            } else {
                angle = Atan2(attacker->transform.pos.x - actor->transform.pos.x,
                              attacker->transform.pos.z - actor->transform.pos.z) - actor->transform.yrot;
                if (angle > 3.141592653589793) {
                    angle -= 6.283185307179586;
                } else if (angle < -3.141592653589793) {
                    angle += 6.283185307179586;
                }
                if (angle < 0.0f) {
                    angle = -angle;
                }
                if (angle > 2.356194490192345) {
                    damage += damage >> 1;
                }
            }
            angle = attacker->stats->atk;
            angle /= attacker->stats->atk + enemy->battleData.statsBuf.def;
            damage = (u32)((f32)(u32)damage * angle);
            damage += getRandomNumber(sqrtf((f32)(u32)damage) * 0.75 + 1.0);
            if (!damage) {
                damage++;
            }
            if (enemy->currHP < damage) {
                enemy->currHP = 0;
            } else {
                enemy->currHP -= damage;
            }
            if (enemy->battleData.statsBuf.statusFlags & STATUS_MP_ABSORB) {
                enemy->currMP += damage;
                if (actor->transform.base.monster->maxMP < enemy->currMP) {
                    enemy->currMP = actor->transform.base.monster->maxMP;
                }
                UpdateStatusVisuals(actor, STATUS_MP_ABSORB, 2, 0x1E);
            }
            SpawnDamageNumber(actor, (flags & HIT_CRITICAL) ? DIGITS_LARGE | DIGITS_CRITICAL : DIGITS_DAMAGE, damage);
        }
        enemy->actionID = ENEMY_ACTION_HIT;
        actor->transform.stateFlags |= ACTOR_BUSY;
        if (flags & HIT_NO_MELEE) {
            actor->transform.stateFlags |= ACTOR_NO_MELEE_HIT;
        }
        if (gBattleState & BATTLE_BOSS) {
            enemy->actionTimer = anims[enemy->monBaseData->hitAnim].frames;
            SetAnimation(&actor->transform, enemy->monBaseData->hitAnim, 1, 0, 1, 1);
        } else {
            enemy->actionTimer = anims[enemy->monBaseData->hitAnim].frames / 10;
            SetAnimation(&actor->transform, enemy->monBaseData->hitAnim, 10, 0, 1, 1);
        }
    }
    if (flags & HIT_PHYSICAL) {
        PlaySound(0, SFX_HIT, 0xFF);
    }
    return damage;
}

void ShowEnemyMiss(MonsterBattleData* actor) {
    Setup_MISS_Icon(actor);
    PlaySound(0, SFX_SWISH, 0xFF);
}
s32 GetEnemyIndex(MonsterBattleData* battleData) {
    s32 i;

    for (i = 0; i < 6; i++) {
        if (battleData == &gEnemies[i].battleData) {
            break;
        }
    }
    return i;
}
void SpawnEnemyLandingBurst(MonsterBattleData* actor) {
    f32 y;
    EffectSpawnDef* model;
    SpellAnimDef* def;

    def = (SpellAnimDef*)&gEnemySpellEffects[18];
    ((OddVector*)&gEnemyStep)->x = def->land_size_x;
    ((OddVector*)&gEnemyStep)->y = def->land_size_y;
    ((OddVector*)&gEnemyStep)->scale = actor->transform.collisionScale;
    model = &gEffectModels[def->land_model];
    if (actor->transform.base.monster->monsterType == BODY_FLYING) {
        y = actor->stats->flyY;
    } else {
        y = actor->transform.pos.y + actor->transform.base.monster->height * 0.5 * actor->transform.scale;
    }
    SpawnEffectObject(def->land_color, def->land_flags, actor->transform.pos.x, y, actor->transform.pos.z, actor->transform.yrot, model, (OddVector*)&gEnemyStep, &actor->transform);
    QueueSparkleBurst(2, 0x1E, actor->transform.pos.x, actor->transform.base.monster->height * actor->transform.scale + y, actor->transform.pos.z,
                  actor->transform.base.monster->radius * actor->transform.scale * 3.6);
}
void StopBossEffectScript(void) {
    gBossEffectScript.entry = NULL;
}
void StartBossEffectScript(s32 id, EnemyAction* enemy) {
    gBossEffectScript.frame = 0;
    gBossEffectScript.entry = gBossEffectScripts[id];
    gBossEffectScript.enemy = enemy;
    gBossEffectScript.battleData = &gEnemies[0].battleData;
}
/* Runs the script of a boss's effects: the next step, once its frame has come. */
void UpdateBossEffectScript(void) {
    BossFxEntry* fx;
    EnemyAction* boss;
    f32 x;
    f32 y;
    f32 z;
    SpellDef* def;
    BossEffectScript* script;
    MonsterBattleData* actor;
    s32 element;
    s32 index;
    SpellAnimStage* stage;
    EffectSpawnDef* model;
    ActorTransform* brian;

    brian = &gPlayerState.brian.transform;
    script = &gBossEffectScript;
    if (script->entry != NULL) {
        script->frame++;
        fx = script->entry;
        if (fx->frame < script->frame) {
            actor = script->battleData;
            if (fx->flags & BOSS_FX_PUSH) {
                gEnemyStep.x = fx->x;
                gEnemyStep.y = fx->z;
                boss = gEnemies;
                rotateCoordinatesByAngle(actor->transform.yrot, &gEnemyStep);
                boss->pushX = gEnemyStep.x;
                boss->pushZ = gEnemyStep.y;
            } else {
                stage = &gEnemySpellEffects[fx->stage];
                model = &gEffectModels[stage->model];
                gEnemyStep.x = fx->x;
                gEnemyStep.y = fx->z;
                rotateCoordinatesByAngle(actor->transform.yrot + fx->angle, &gEnemyStep);
                if (fx->flags & BOSS_FX_AT_BRIAN) {
                    x = brian->pos.x;
                    y = brian->pos.y;
                    z = brian->pos.z;
                } else {
                    x = actor->transform.pos.x;
                    y = actor->transform.pos.y;
                    z = actor->transform.pos.z;
                }
                x += gEnemyStep.x * actor->transform.scale;
                y += fx->y * actor->transform.scale;
                z += gEnemyStep.y * actor->transform.scale;
                ((OddVector*)&gEnemyStep)->x = stage->size_x;
                ((OddVector*)&gEnemyStep)->y = stage->size_y;
                if (script->enemy->defaultOption->action_tag & AI_ACTION_SPELL) {
                    element = script->enemy->defaultOption->action_tag >> 8;
                    index = SPELL_INDEX(script->enemy->defaultOption->action_tag);
                    def = &gSpellDefs[element & 0xF][index];
                    ((OddVector*)&gEnemyStep)->scale = def->radius;
                } else {
                    ((OddVector*)&gEnemyStep)->scale = actor->transform.collisionScale;
                }
                SpawnEffectObject(stage->color, stage->flags, x, y, z, actor->transform.yrot + fx->angle, model, (OddVector*)&gEnemyStep,
                              &actor->transform);
            }
            if (fx->flags & BOSS_FX_SHAKE) {
                StartCameraShake(CAMERA_SHAKE_IMPACT);
            }
            if (fx->flags & BOSS_FX_LAST) {
                script->entry = NULL;
            } else {
                script->entry++;
            }
        }
    }
}
