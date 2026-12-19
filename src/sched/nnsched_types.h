#ifndef SCHED_NNSCHED_TYPES_H
#define SCHED_NNSCHED_TYPES_H

/* The scheduler's types: Nintendo's sample scheduler, as this game has it. (docs/PLATFORM.md) */

#include "game_types.h"

/* ==== The scheduler ==== */
#define NN_SC_SWAPBUFFER   0x0040
#define NN_SC_RETRACE_MSG  1
#define NN_SC_DONE_MSG     2
#define NN_SC_PRE_NMI_MSG  3
#define NN_SC_GTASKEND_MSG 4
#define NN_SC_MAX_MESGS    8
#define NN_SC_STACKSIZE    0x1000  /* each scheduler thread's stack (Quest 64's nnsched.h has 0x2000) */
#define OS_SC_SWAPBUFFER   0x0040  /* as in the SDK sched.h */
#define NN_SC_PRI          120
#define NN_SC_AUDIO_PRI    110
#define NN_SC_GRAPHICS_PRI 100
#define VIDEO_MSG       666
#define RSP_DONE_MSG    667
#define RDP_DONE_MSG    668
#define PRE_NMI_MSG     669
#define NN_SC_PERF
#define NN_SC_PERF_NUM    4
#define NN_SC_GTASK_NUM   8
#define NN_SC_AUTASK_NUM   4
typedef short NNScMsg;
typedef struct SCClient_s {
    struct SCClient_s   *next;
    OSMesgQueue         *msgQ;
} NNScClient;

typedef struct SCTask_s {
    struct SCTask_s     *next;
    u32                 state;
    u32			flags;
    void		*framebuffer;
    OSTask              list;
    OSMesgQueue         *msgQ;
    OSMesg              msg;
} NNScTask;

typedef struct {

  NNScMsg   retraceMsg;
  NNScMsg   prenmiMsg;

  OSMesgQueue audioRequestMQ;
  OSMesg      audioRequestBuf[NN_SC_MAX_MESGS];
  OSMesgQueue graphicsRequestMQ;
  OSMesg      graphicsRequestBuf[NN_SC_MAX_MESGS];

  OSMesgQueue retraceMQ;
  OSMesg      retraceMsgBuf[NN_SC_MAX_MESGS];
  OSMesgQueue rspMQ;
  OSMesg      rspMsgBuf[NN_SC_MAX_MESGS];
  OSMesgQueue rdpMQ;
  OSMesg      rdpMsgBuf[NN_SC_MAX_MESGS];

  OSMesgQueue waitMQ;
  OSMesg      waitMsgBuf[NN_SC_MAX_MESGS];

  OSThread    schedulerThread;
  OSThread    audioThread;
  OSThread    graphicsThread;

  NNScClient  *clientList;

  NNScTask    *curGraphicsTask;
  NNScTask    *curAudioTask;
  NNScTask    *graphicsTaskSuspended;

  u32         firstTime;
} NNSched;

typedef struct OSScTask_s {
    struct OSScTask_s   *next;
    u32                 state;
    u32			flags;
    void		*framebuffer;

    OSTask              list;
    OSMesgQueue         *msgQ;
    OSMesg              msg;
#ifndef _FINALROM
    OSTime              startTime;
    OSTime              totalTime;
#endif
} OSScTask;

#endif
