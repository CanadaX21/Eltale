#ifndef _COMMON_H_
#define _COMMON_H_

/* What every C file includes first: the SDK, the types of every system, the slots that keep each unit's variables in the
 * original's order, and a few macros. Variables and functions are in the modules' own headers. */
#include "ultra64.h"
#include "game_types.h"
#include "actors/actor_types.h"
#include "battle/battle_types.h"
#include "graphics/graphics_types.h"
#include "world/world_types.h"
#include "interface/interface_types.h"
#include "sched/nnsched_types.h"
#include "system/system_types.h"
#include "bss_order.h"

/* The number of elements of an array. */
#define ARRAY_COUNT(arr) (s32)(sizeof(arr) / sizeof((arr)[0]))
/* The top of a stack array: a thread's stack grows down from its end. */
#define STACK_TOP(stack) ((stack) + ARRAY_COUNT(stack))

/* Matching hacks: a pad (an unused local that only fills a -g3 stack slot) is a last resort and sits inside
 * #ifdef MATCHING_HACK_IDO. Build with -DNO_MATCHING_HACKS to leave the pads out. */
#ifndef NO_MATCHING_HACKS
#define MATCHING_HACK_IDO
#endif

#endif
