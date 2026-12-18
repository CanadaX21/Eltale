/* The SDK's library, built as C: osCreateMesgQueue. (docs/PLATFORM.md) */
#include "common.h"
/* A file of its own in the original: each IDO object pads its .rodata to 16, and the zero words before this file's first
   literal mark the boundary. */
extern s32 __osThreadTail;
extern void __osEnqueueThread(OSThread **, OSThread *);
extern OSThread *__osPopThread(OSThread **);
extern void __osDispatchThread(void);
extern void __osEnqueueAndYield(OSThread **);
void osCreateMesgQueue(OSMesgQueue *mq, OSMesg *msg, s32 msgCount)
{
    mq->mtqueue = (OSThread *)&__osThreadTail;
    mq->fullqueue = (OSThread *)&__osThreadTail;
    mq->validCount = 0;
    mq->first = 0;
    mq->msgCount = msgCount;
    mq->msg = msg;
}
