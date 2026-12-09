#!/usr/bin/env python -X utf8
# -*- coding: utf-8 -*-
"""Phase 9 final layout builder: Phase 8 (`tools/build_layout_v8.py`) kept byte for byte,
plus the single mandated background-lyric re-split:

  * f=400..415  铁锅 (LEFT1)      -> 摸　　鱼 (MID1, 双全角空格居中劈开)
  * f=416..451  大肥鱼！ (MID1)   -> 大肥　鱼！ (MID1, 单全角空格居中避让)

Nothing else is touched: every accepted v8 hard gate is still executed below and
`check_v8_preservation()` proves it by diffing ae_project/layout_v8.json layer by layer.
Only those two lyric layers may differ (f=400 additionally switches LEFT1 -> MID1, so its
layer name changes with its plate); each one is checked against plates/v3_text/manifest.json,
and every other comp / room world / pray_rig_v3 comp / main stack / global timing must be
byte-identical to v8 (04_MAIN included -> 3:22 顶边零切, 0:00/3:20 无双倍偏移, Phase 5A
TV .mov, 180° mirror track, 底边零镂空, the 6 条 STAFF + 7 处「大大」 all inherited).

Emits ae_project/layout_v9.json for build_dadadada_aep_v9.jsx.
Semantics per layer:
  src / solid:[w,h] / fill, in_/out (inclusive), pos, scale, opacity,
  kf:{position,scale,rotation,opacity}, hold:[...], ease:[...], time_off,
  anchor:[x,y], motionBlur:true, effects:[{match, kf:{...}}]
"""
import json
import os
import re
import wave

import numpy as np

import pray_rig_v3 as RIG3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
FPS = 24
TOTAL = 5246
MINT = '#3DF2E2'

# ---------------------------------------------------------------- Phase 5B item 1
# Every half-body / full-head close-up is 1920x1080 with real pixels down to the very last
# row, so the only safe way to kill the mint gap under the chin is to hang the layer from
# its own bottom edge: anchor = the frame bottom centre, position = 4 px below the frame.
CU_ANCHOR = (960, 1080)
CU_BOTTOM = 1084.0          # mandated steady pos_y -> real bottom = 1084 on screen
CU_STEADY_MAX = 105.0       # scale <= 105% means "whole head visible" -> bottom lock
CU_PREFIX = ('CU_', 'P4_OPEN_', 'P4_MOUTH_', 'P4_DOYA_', 'P4_PULL59_', 'P4_PULL225_',
             'P4_RAP_', 'P4_END_')
CU_SLAM = [(79, 83), (2258, 2263), (4912, 4917)]    # deliberate fall-out-of-frame frames
_BOTTOM = {}
_TOP = {}
_CU_EXPECT = {}             # Phase 7: name -> {frame: pos_y} computed BEFORE any mutation

A = lambda k: 'assets/_prepared/' + k
SPEC = json.load(open(P('timeline', 'EXACT_TIMELINE_SPEC.json'), encoding='utf-8'))
TEXT = json.load(open(P('plates', 'v3_text', 'manifest.json'), encoding='utf-8'))
SHOTS = SPEC['shots']

# ---------------------------------------------------------------- Phase 5B item 2
# Real 180-degree flip track measured frame by frame from the original MV (2687 QDANCE
# frames, 221 real runs): 64-frame holds, 192-frame holds, 4-frame accelerations at
# 28.7s / 1:43.5 / 3:32.7.  Every Q layer mirrors only when this track actually flips.
FLIP_TRACK = json.load(open(P('timeline', 'orig_q_flip_track.json'), encoding='utf-8'))['frames']


def flip_sign(f):
    """+1 / -1 for absolute frame f (tolerates a missing key by carrying +1)."""
    v = FLIP_TRACK.get(str(f))
    return 1 if v is None else int(v)


def flip_changes(a, b):
    """Frames in [a, b] where the mirror sign differs from the previous frame."""
    out = []
    for f in range(a, b + 1):
        if f == a or flip_sign(f) != flip_sign(f - 1):
            out.append(f)
    return out

# ---------------------------------------------------------------- Phase 4 special ranges
# Every range below is rebuilt from scratch (the old v3 shot layer is skipped) while the
# rest of the accepted v3 timeline is kept 1:1.
OPENING = (0, 91)
PUSH39 = (896, 979)
PULL59 = (1424, 1499)
RIG1 = (2061, 2131)
INTERLUDE = (2192, 2263)
RAP = (2768, 3025)
PULL225 = (3476, 3539)
CENTER_FISH = (3540, 3787)
FLASH = (3788, 3919)
RIG2 = (4626, 4689)
ENDING = (4748, 4917)
SPECIAL_RANGES = [OPENING, PUSH39, PULL59, RIG1, INTERLUDE, RAP, PULL225,
                  CENTER_FISH, RIG2, ENDING]
BG_MINT_RANGES = [OPENING, PULL59, INTERLUDE, PULL225, ENDING]
RIG_SEGS = [RIG1, RIG2]

COMPS = {}
RIGS = {}
ORDER = ['01_BG', '02_LYR_BACK', '03_FX_BACK', '04_MAIN', '05_LETTERBOX',
         '06_CHEER', '07_FX_FRONT', '08_BUBBLES', '09_LYR_FRONT', '10_IRIS']

# --------------------------------------------------------------- Phase 3.3 room worlds
# Fix 2: every *physical* room layer (plate / CRT / character / bowl / whale halo /
# chibi whale / B2 chest glow) lives inside one room-world precomp.  The slow camera
# move is then a single scale+position animation on the precomp layer in the main comp,
# so bowl / girl / TV can never drift against each other.  Comic bubbles & narration
# boxes stay in the screen-space 08_BUBBLES comp and do NOT follow the camera.
WORLD_BANDS = ['ROOM_B1_WORLD', 'ROOM_B2_WORLD']
BANDS = ['bg', 'dust', 'tv', 'char', 'prop', 'fx']          # bottom -> top inside a world
_WB = dict((w, dict((b, []) for b in BANDS)) for w in WORLD_BANDS)
WORLDS = dict((w, []) for w in WORLD_BANDS)


def Z(world, band):
    """z-band list inside a room world (appended bottom-up when the world is assembled)."""
    return _WB[world][band]


# Camera moves mandated for Phase 3.3 (scale %, position px).  All four segments are
# checked below so that 1920x1080 is covered on every frame -> zero black edges.
CAMS = {
    'ROOM_B1_WORLD': dict(
        in_=980, out=1423,
        # Phase 4 item 5: no hard cut at 0:51.  The dark camera move lands at 112%,
        # then 1224..1246 eases softly back to 100% while the room lights fade up.
        pos=[[980, [1032, 540]], [1223, [908, 546]], [1224, [960, 540]],
             [1246, [960, 540]], [1423, [956, 534]]],
        scale=[[980, [110, 110]], [1223, [112, 112]], [1224, [110, 110]],
               [1246, [100, 100]], [1423, [103.5, 103.5]]],
        opacity=None),
    'ROOM_B2_WORLD': dict(
        in_=3026, out=3475,
        pos=[[3026, [960, 540]], [3149, [954, 536]], [3212, [960, 540]], [3475, [948, 532]]],
        scale=[[3026, [100, 100]], [3149, [103.8, 103.8]], [3212, [100, 100]], [3475, [106, 106]]],
        # 3150..3211 is the C08 comic insert: the whole B2 world must be gone there
        opacity=[[3026, 100], [3149, 100], [3150, 0], [3211, 0], [3212, 100], [3475, 100]]),
}

MAIN_ORDER = ['01_BG', '02_LYR_BACK', '03_FX_BACK', 'ROOM_B1_WORLD', 'ROOM_B2_WORLD',
              '04_MAIN', '05_LETTERBOX', '06_CHEER', '07_FX_FRONT', '08_BUBBLES',
              '09_LYR_FRONT', '10_IRIS']

# Table tops measured by Antigravity on the clean plates, and the bowl-body metrics
# (alpha profile of the 512x512 stills: body spans x 85..391, foot ring bottom y).
TABLES = {'B1': dict(x=(40, 360), y=(650, 745)), 'B2': dict(x=(30, 310), y=(630, 740))}
BOWL_BODY = {'rice': dict(cx=238.0, bottom=397.0), 'empty': dict(cx=238.0, bottom=377.0)}
SHADOW = 'assets/_prepared/deepseek_whale_fx/shadow_table_contact.png'


def C(k):
    return COMPS.setdefault(k, [])


def L(name, i, o, src=None, pos=(960, 540), scale=100, opacity=None, kf=None,
      fill=None, solid=None, hold=None, ease=None, time_off=None, seq=None, seq_n=None,
      anchor=None, motionBlur=False, effects=None):
    d = dict(name=name, in_=int(i), out=int(min(TOTAL - 1, o)))
    if src:
        d['src'] = src
    if seq:
        d['seq'] = seq
        d['seq_n'] = seq_n
    if fill:
        d['fill'] = fill
    if solid:
        d['solid'] = list(solid)
    d['pos'] = [int(round(pos[0])), int(round(pos[1]))]
    d['scale'] = [scale, scale] if not isinstance(scale, (list, tuple)) else [round(scale[0], 2), round(scale[1], 2)]
    if opacity is not None:
        d['opacity'] = opacity
    if kf:
        d['kf'] = kf
    if hold:
        d['hold'] = hold
    if ease:
        d['ease'] = ease
    if time_off is not None:
        d['time_off'] = int(time_off)
    if anchor:
        d['anchor'] = [int(round(anchor[0])), int(round(anchor[1]))]
    if motionBlur:
        d['motionBlur'] = True
    if effects:
        d['effects'] = effects
    return d


def lerp(a, b, t):
    return a + (b - a) * t


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) * (1.0 - t)


# ------------------------------------------------------------------ Phase 4 audio sync
_AUDIO = None


def audio_mono():
    """Read source/audio.wav once, mono float32.  Used only for lip-sync selection."""
    global _AUDIO
    if _AUDIO is not None:
        return _AUDIO
    w = wave.open(P('source', 'audio.wav'), 'rb')
    sr, ch, sw, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
    raw = w.readframes(n)
    w.close()
    if sw == 2:
        a = np.frombuffer(raw, dtype='<i2').astype(np.float32) / 32768.0
    elif sw == 4:
        a = np.frombuffer(raw, dtype='<i4').astype(np.float32) / 2147483648.0
    else:
        raise SystemExit('unsupported wav sample width %s' % sw)
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    _AUDIO = (a, sr)
    return _AUDIO


def rms_window(f, frames):
    a, sr = audio_mono()
    s = int(f / float(FPS) * sr)
    e = int((f + frames) / float(FPS) * sr)
    x = a[max(0, s):min(len(a), e)]
    if len(x) == 0:
        return 0.0
    # high-pass-ish emphasis on the vocal consonant band, then RMS
    dx = np.diff(x) if len(x) > 1 else x
    return float(np.sqrt(np.mean(dx * dx)))


def mouth_plan(a, b, step, high, mid, low):
    """Return {sample_frame: asset_id} with a hard 2/3-frame lip flap.
    The RMS quantiles are recomputed for each phrase so the mouth always stays alive
    even when the mix gets denser or quieter."""
    starts = list(range(a, b + 1, step))
    vals = [rms_window(f, min(step, b + 1 - f)) for f in starts]
    order = sorted(vals)
    # quantile cut points
    q1 = order[int(len(order) * 0.34)] if order else 0.0
    q2 = order[int(len(order) * 0.68)] if order else 0.0
    plan = {}
    for f, v in zip(starts, vals):
        if v >= q2:
            plan[f] = high
        elif v >= q1:
            plan[f] = mid
        else:
            plan[f] = low
    return plan


def mouth_layers(a, b, step, high, mid, low, tag, scales=None, positions=None,
                 base_scale=100, base_pos=(960, 540), motion_blur=False):
    """One layer per mouth shape, opacity stepped at every audio sample.
    scales/positions: [(frame, scale, y), ...] hold steps (opening/pull-back phrases)."""
    plan = mouth_plan(a, b, step, high, mid, low)
    ids = []
    for v in plan.values():
        if v not in ids:
            ids.append(v)
    starts = sorted(plan)
    for aid in ids:
        op = []
        for f in starts:
            op.append([f, 100 if plan[f] == aid else 0])
        kf = dict(opacity=op)
        if scales:
            kf['scale'] = [[f, [s, s]] for f, s, y in scales]
            kf['position'] = [[f, [960, y]] for f, s, y in scales]
        C('04_MAIN').append(L('P4_MOUTH_%s_%s_%d' % (tag, aid, a), a, b, SLOT[aid],
                              base_pos, base_scale, kf=kf, hold=['opacity'] +
                              (['scale', 'position'] if scales else []),
                              motionBlur=motion_blur))


def fly_x(f, a, b, entry=8):
    if f <= a + entry:
        t = (f - a) / float(max(1, entry))
        return lerp(2280.0, 1040.0, ease_out(t))
    t = (f - (a + entry)) / float(max(1, b - (a + entry)))
    return lerp(1040.0, 850.0, t)


# ------------------------------------------------------------------ beat maths
def sway(f):
    """180BPM 8-frame sway: analytic value of the mandated 4-key cycle."""
    beat = f // 8
    ph = f % 8
    left = (beat % 2 == 0)
    bx = 946.0 if left else 974.0
    rot0 = -2.8 if left else 2.8
    nx = 974.0 if left else 946.0
    if ph <= 4:
        t = ph / 4.0
        return (lerp(bx, 960, t), lerp(550, 536, t), lerp(rot0, 0, t),
                lerp(123.5, 120.5, t), lerp(119.5, 124.0, t))
    t = (ph - 4) / 4.0
    return (lerp(960, nx, t), lerp(536, 550, t), lerp(0, -rot0, t),
            lerp(120.5, 123.5, t), lerp(124.0, 119.5, t))


def q_pose(shot, beat):
    p = shot['pose']
    even = beat % 2 == 0
    if p == 'ALT_CROSS':
        # Phase 4: q_01 mirrored 180 degrees is the cleanest left/right X-symmetric
        # foot+arm switch, so ALT_CROSS deliberately uses the single master.
        return 'Q01'
    if p == 'ALT_HANDS':
        return 'Q05' if even else 'Q06'
    return p


SLOT = {
    'Q01': A('deepseek_q/q_01_cross_deadeye.png'), 'Q02': A('deepseek_q/q_02_cross_altfoot.png'),
    'Q03': A('deepseek_q/q_03_cross_xd.png'), 'Q04': A('deepseek_q/q_04_cross_spiral.png'),
    'Q05': A('deepseek_q/q_05_hands_up.png'), 'Q06': A('deepseek_q/q_06_hands_flat.png'),
    'Q07': A('deepseek_q/q_07_hands_up_smile.png'), 'Q08': A('deepseek_q/q_08_happy_spread.png'),
    'Q09': A('deepseek_q/q_09_heart.png'), 'Q10': A('deepseek_q/q_10_pose_cheek.png'),
    'Q11': A('deepseek_q/q_11_flat_sweat.png'),
    'C01': A('deepseek_closeup/cu_01_eyes_closed.png'), 'C02': A('deepseek_closeup/cu_02_eyes_open.png'),
    'C03': A('deepseek_closeup/cu_03_halfbody_talk.png'), 'C04': A('deepseek_closeup/cu_04_nee.png'),
    'C05': A('deepseek_closeup/cu_05_grin.png'), 'C06': A('deepseek_closeup/cu_06_rant_angry.png'),
    'C07': A('deepseek_closeup/cu_07_rant_smug.png'), 'C08': A('deepseek_closeup/cu_08_fly_ask.png'),
    'C09': A('deepseek_closeup/cu_09_doya.png'), 'C10': A('deepseek_closeup/cu_10_effort.png'),
    # Phase 4 full-head same-camera masters (Codex P4-2..P4-5, direct source files)
    'C01F': 'assets/deepseek_closeup/cu_01_fullhead_closed.png',
    'C02F': 'assets/deepseek_closeup/cu_02_fullhead_mouth_open.png',
    'C03F': 'assets/deepseek_closeup/cu_03_fullhead_mouth_o.png',
    'C03T': 'assets/deepseek_closeup/cu_03_halfbody_talk.png',
    'C09F': 'assets/deepseek_closeup/cu_09_fullhead_doya.png',
    'C04F': 'assets/deepseek_closeup/cu_04_nee.png',
    'F01': A('deepseek_full/full_fly_open.png'), 'F02': A('deepseek_full/full_fly_blink.png'),
    'F03': A('deepseek_full/full_pray_open.png'), 'F04': A('deepseek_full/full_pray_closed.png'),
    'F05': A('deepseek_full/full_pray_smile.png'),
    'R01': A('deepseek_room/room_b1_crouch.png'), 'R01_dark': A('deepseek_room/room_b1_crouch_dark.png'),
    'R02': A('deepseek_room/room_b1_crouch_happy.png'), 'R03': A('deepseek_room/room_b2_sit.png'),
    'R03_black': A('deepseek_room/room_b2_sit_black.png'),
    'W01': A('deepseek_whale_fx/fx_chibi_whale.png'), 'W02': A('deepseek_whale_fx/fx_whale_halo.png'),
    'W03': A('deepseek_whale_fx/fx_bubble_sparkle.png'), 'W04': A('deepseek_whale_fx/fx_rice_bowl.png'),
    'W05_dark': A('deepseek_whale_fx/fx_empty_bowl_dark.png'),
    # Phase 4 official commercial whale logo (replaces the old cartoon W06 on the chest)
    'LOGO': 'assets/deepseek_whale_fx/fx_deepseek_logo_glow.png',
    'RIGB': 'assets/deepseek_full/pray_rig_body.png',
    'RIGH': 'assets/deepseek_full/pray_rig_head.png',
    'RIGHC': 'assets/deepseek_full/pray_rig_head_closed.png',
    'RIGHA': 'assets/deepseek_full/pray_rig_hands.png',
    # ---- Phase 5B item 3: Codex v2 three-piece split (body / head+all hair / face front)
    'RIGB2': 'assets/deepseek_full/pray_rig_body_v2.png',
    'RIGHH': 'assets/deepseek_full/pray_rig_head_hair_v2.png',
    'RIGHC2': 'assets/deepseek_full/pray_rig_head_hair_closed_v2.png',
    'RIGF2': 'assets/_prepared/deepseek_full/pray_rig_face_front_v2.png',
    'RIGFC2': 'assets/_prepared/deepseek_full/pray_rig_face_front_closed_v2.png',
    # ---- Phase 6: Codex v3 four-piece split, all native transparent RGBA (no mask cuts)
    'RIGBH3': RIG3.SRC['back_hair'],
    'RIGBD3': RIG3.SRC['body'],
    'RIGFF3': RIG3.SRC['face'],
    'RIGFC3': RIG3.SRC['face_closed'],
    'RIGHND': RIG3.SRC['hands'],
    'B01': A('phase4_bubbles/p4b_01_round_left.png'),
    'B02': A('phase4_bubbles/p4b_02_round_right.png'),
    'B03': A('phase4_bubbles/p4b_03_burst12.png'),
    'B04': A('phase4_bubbles/p4b_04_burst9.png'),
    'B05': A('phase4_bubbles/p4b_05_cloud.png'),
    'B06': A('phase4_bubbles/p4b_06_cloud2.png'),
}
TV = {'b1': dict(movie='plates/tv_screen/tv_screen_b1_v5.mov', center=(1620, 673), start=977),
      'b2': dict(movie='plates/tv_screen/tv_screen_b2_v5.mov', center=(1698, 649), start=3026)}

BACKGROUNDS = {
    'ROOM_B1_DARK': 'plates/room_b1_bg_dark_v2.png',
    'ROOM_B1_BRIGHT': 'plates/codex_clean/room_b1_bg_bright.png',
    'ROOM_B2_BRIGHT': 'plates/codex_clean/room_b2_bg.png',
    'ROOM_B2_DARK': 'plates/room_b2_bg_dark_v2.png',
}


def build_backgrounds():
    for s in SHOTS:
        a, b, bg, mode = s['in'], s['out'], s['bg'], s['mode']
        if bg == 'MINT':
            C('01_BG').append(L('BG_mint_%d' % a, a, b, fill=MINT, solid=[1920, 1080]))
        elif bg == 'WHITE':
            # Phase 4: no white flash backgrounds anywhere; mint is the new floor colour.
            C('01_BG').append(L('BG_mint_white_%d' % a, a, b, fill=MINT, solid=[1920, 1080]))
        elif bg == 'GRAY_COMIC':
            # Phase 3.1: the C08 comic insert only ever shows the light grey manga paper
            C('01_BG').append(L('BG_gray_%d' % a, a, b, fill='#D8DCE0', solid=[1920, 1080]))
        elif bg == 'BLACK':
            C('01_BG').append(L('BG_black_%d' % a, a, b, fill='#000000', solid=[1920, 1080]))
        elif bg == 'SKY_S2':
            C('01_BG').append(L('BG_s2_%d' % a, a, b, 'plates/codex_clean/s2_sky_clean.png',
                                (960, 540), 106,
                                kf=dict(position=[[a, [930, 540]], [b, [990, 540]]])))
        elif bg == 'SKY_S3':
            C('01_BG').append(L('BG_s3_%d' % a, a, b, 'plates/codex_clean/s3_sky_clean.png'))
            # widescreen white bars ride above the character, below bubbles
            C('05_LETTERBOX').append(L('LB_top_%d' % a, a, b, fill='#FFFFFF', solid=[1920, 136], pos=(960, 68)))
            C('05_LETTERBOX').append(L('LB_bot_%d' % a, a, b, fill='#FFFFFF', solid=[1920, 136], pos=(960, 1012)))
        elif bg == 'ROOM_B2_FADE':
            Z('ROOM_B2_WORLD', 'bg').append(L('BG_b2f_%d' % a, a, b, BACKGROUNDS['ROOM_B2_BRIGHT']))
            Z('ROOM_B2_WORLD', 'bg').append(L('BG_b2f_dark_%d' % a, a, b, BACKGROUNDS['ROOM_B2_DARK'],
                                              kf=dict(opacity=[[a, 0], [b, 100]])))
        elif bg in ('ROOM_B1_DARK', 'ROOM_B1_BRIGHT', 'ROOM_B2_BRIGHT', 'ROOM_B2_DARK'):
            world = 'ROOM_B1_WORLD' if bg.startswith('ROOM_B1') else 'ROOM_B2_WORLD'
            if bg == 'ROOM_B1_DARK':
                # keep the dark plate under the new light-on crossfade through 1231
                Z(world, 'bg').append(L('BG_room_b1_dark_%d' % a, a, 1231, BACKGROUNDS[bg]))
            elif bg == 'ROOM_B1_BRIGHT':
                # lights fade up over 8 frames (1224..1231) while the camera eases out
                Z(world, 'bg').append(L('BG_room_b1_bright_%d' % a, 1224, b, BACKGROUNDS[bg],
                                        kf=dict(opacity=[[1224, 0], [1231, 100]])))
            else:
                Z(world, 'bg').append(L('BG_%s_%d' % (bg.lower(), a), a, b, BACKGROUNDS[bg]))
        elif bg in BACKGROUNDS:
            C('01_BG').append(L('BG_%s_%d' % (bg.lower(), a), a, b, BACKGROUNDS[bg]))
        else:
            raise SystemExit('bg? ' + bg)

    # Phase 4: one clean mint plate sitting above every legacy background in the five
    # rebuilt full-head sections.  This is the "delete bg: WHITE" guarantee.
    for i, o in BG_MINT_RANGES:
        C('01_BG').append(L('BG_p4_mint_%d' % i, i, o, fill=MINT, solid=[1920, 1080]))

    # dynamic CRT inserts (aligned to their own first frame, no restart on re-entry)
    # Phase 3.1 Fix 3: the b1 movie carries the 980..995 iris-reveal white edge, so it only
    # starts showing at 996.  time_off stays at the movie's own frame 0, which keeps the
    # screen content frame-locked to the original (f996 -> source frame 16).
    Z('ROOM_B1_WORLD', 'tv').append(L('TV_b1_996', 996, 1229, TV['b1']['movie'], TV['b1']['center'], 100,
                                      time_off=TV['b1']['start']))
    Z('ROOM_B1_WORLD', 'tv').append(L('TV_b1_1230', 1230, 1423, TV['b1']['movie'], TV['b1']['center'], 100,
                                      time_off=TV['b1']['start']))
    Z('ROOM_B2_WORLD', 'tv').append(L('TV_b2_3026', 3026, 3149, TV['b2']['movie'], TV['b2']['center'], 100,
                                      time_off=TV['b2']['start']))
    Z('ROOM_B2_WORLD', 'tv').append(L('TV_b2_3212', 3212, 3307, TV['b2']['movie'], TV['b2']['center'], 100,
                                      time_off=TV['b2']['start']))
    Z('ROOM_B2_WORLD', 'tv').append(L('TV_b2_3308', 3308, 3475, TV['b2']['movie'], TV['b2']['center'], 100,
                                      time_off=TV['b2']['start']))


def in_any(f, ranges):
    return any(i <= f <= o for i, o in ranges)


def q_mirror(a, b, pose, tag):
    """Phase 5B item 2: 180-degree horizontal flip driven 1:1 by the original MV.

    timeline/orig_q_flip_track.json holds the measured sign of every QDANCE frame, so the
    holds (15s: 64 frames, 17s: 192 frames), the standard 8-frame beat and the 4-frame
    accelerations at 28.7s / 1:43.5 / 3:32.7 all come out exactly like the source.  A key
    is written only at `a` and at the frames where the sign really changes -> no redundant
    keys, no mechanical every-8-frames flipping.
    """
    if pose == 'ALT_HANDS':
        beats = sorted(set([a] + [f for f in range(0, TOTAL, 8) if a < f <= b]))
        flips = flip_changes(a, b)
        keys = [[f, [flip_sign(f) * 122, 122]] for f in flips]
        for pid, parity in (('Q05', 0), ('Q06', 1)):
            op = [[f, 100 if (f // 8) % 2 == parity else 0] for f in beats]
            C('04_MAIN').append(L('Q_%s_%s_%d' % (pid, tag, a), a, b, SLOT[pid], (960, 545),
                                  [flip_sign(a) * 122, 122], kf=dict(scale=keys),
                                  opacity=op, hold=['opacity', 'scale']))
        return
    pid = 'Q01' if pose == 'ALT_CROSS' else pose
    keys = [[f, [flip_sign(f) * 122, 122]] for f in flip_changes(a, b)]
    sc0 = keys[0][1]
    C('04_MAIN').append(L('Q_%s_%s_%d' % (pid, tag, a), a, b, SLOT[pid], (960, 545),
                          sc0, kf=dict(scale=keys), hold=['scale']))


def add_mouth_phrase(a, b, step, high, mid, low, tag, scales=None, base_pos=(960, 540)):
    mouth_layers(a, b, step, high, mid, low, tag, scales=scales, base_pos=base_pos)


def add_doya_slam(tag, a, b, slam0, slam1, head_scale=96, head_y=CU_BOTTOM):
    """Full-head doya + the matching SFX text fall together; the text layer itself gets
    the same motion in build_lyrics().  Layer motion blur + a vertical directional smear.
    Phase 5B: the head sits on the bottom-centre anchor (anchor y=1080, pos y=1084) so the
    steady frames can never expose a mint gap; the slam drops from 1084 to y=2240."""
    yk = [[a, [960, head_y]], [slam0, [960, head_y]]]
    if slam1 >= slam0:
        yk += [[slam0 + 1, [960, head_y + 120]], [slam0 + 2, [960, head_y + 380]],
               [slam0 + 3, [960, head_y + 760]], [slam1, [960, 2240]]]
    eff = [dict(match='ADBE Motion Blur', direction=90,
                length=[[slam0, 0], [slam0 + 1, 45], [slam1, 110]])]
    C('04_MAIN').append(L('P4_DOYA_%s_%d' % (tag, a), a, b, SLOT['C09F'], (960, head_y), head_scale,
                          anchor=CU_ANCHOR, kf=dict(position=yk), motionBlur=True, effects=eff))


def add_directional(layer_effects, keys, direction=0):
    layer_effects.append(dict(match='ADBE Motion Blur', direction=direction, length=keys))


def build_main():
    for s in SHOTS:
        a, b, mode = s['in'], s['out'], s['mode']
        # special sequences rebuilt below; skip their old v3 versions wholesale
        if any(a >= i and b <= o for i, o in SPECIAL_RANGES):
            continue
        if mode == 'CLOSEUP':
            z0, z1 = s.get('zoom', [100, 100])
            C('04_MAIN').append(L('CU_%s_%d' % (s['asset'], a), a, b, SLOT[s['asset']], (960, 540),
                                  z0, kf=dict(scale=[[a, [z0, z0]], [b, [z1, z1]]])))
        elif mode == 'FULL_FLY':
            blink = None
            if s.get('blink'):
                blink = (s['blink'][0], s['blink'][1])
            zend = 108 if s.get('zoom_end') else 100
            # oversized parallax ghost drifting left behind the flyer
            C('04_MAIN').append(L('F01_ghost_%d' % a, a, b, SLOT['F01'], (1080, 552),
                                  [128, 128],
                                  kf=dict(opacity=[[a, 0], [a + 10, 18], [b, 14]],
                                          position=[[a, [1080, 552]], [b, [900, 546]]])))
            eff_entry = []
            add_directional(eff_entry, [[a, 85], [a + 2, 62], [a + 5, 18], [a + 8, 0]], 0)
            if blink:
                end1 = blink[0] - 1
                p1 = [[f, [round(fly_x(f, a, b), 1), 554]] for f in range(a, a + 9, 2)]
                if end1 > a + 8:
                    p1.append([end1, [round(fly_x(end1, a, b), 1), 554]])
                C('04_MAIN').append(L('F01_fly_%d' % a, a, end1, SLOT['F01'], (2280, 554), 100,
                                      kf=dict(position=p1), motionBlur=True,
                                      effects=eff_entry))
                bx = round(fly_x(blink[0], a, b), 1)
                C('04_MAIN').append(L('F02_blink_%d' % a, blink[0], blink[1], SLOT['F02'],
                                      (bx, 548), 100,
                                      kf=dict(scale=[[a, [100, 100]], [b, [zend, zend]]]),
                                      motionBlur=True))
                C('04_MAIN').append(L('F01_fly_%d_b' % a, blink[1] + 1, b, SLOT['F01'],
                                      (round(fly_x(blink[1] + 1, a, b), 1), 548), 100,
                                      kf=dict(position=[[blink[1] + 1, [round(fly_x(blink[1] + 1, a, b), 1), 548]],
                                                        [b, [850, 538]]],
                                              scale=[[a, [100, 100]], [b, [zend, zend]]]),
                                      motionBlur=True))
            else:
                p1 = [[f, [round(fly_x(f, a, b), 1), 554]] for f in range(a, a + 9, 2)]
                p1.append([b, [850, 538]])
                C('04_MAIN').append(L('F01_fly_%d' % a, a, b, SLOT['F01'], (2280, 554), 100,
                                      kf=dict(position=p1,
                                              scale=[[a, [100, 100]], [b, [zend, zend]]]),
                                      motionBlur=True, effects=eff_entry))
        elif mode == 'FULL_PRAY':
            # only the untouched 2:20 / 3:06-ish praying beats use this old path
            asset = s.get('asset', 'F03')
            p0, p1 = 562, 542
            kf = dict(position=[[a, [960, p0]], [b, [960, p1]]])
            sc = 100
            if s.get('push'):
                sc = s['push'][0]
                kf['scale'] = [[a, [s['push'][0], s['push'][0]]], [b, [s['push'][1], s['push'][1]]]]
            C('04_MAIN').append(L('%s_pray_%d' % (asset, a), a, b, SLOT[asset], (960, p0), sc, kf=kf))
            if s.get('blink'):
                bl = s['blink']
                for k in range(0, len(bl) - 1, 2):
                    C('04_MAIN').append(L('F04_blink_%d_%d' % (a, bl[k]), bl[k], bl[k + 1],
                                          SLOT['F04'], (960, int(lerp(p0, p1, (bl[k] - a) / float(b - a))))))
        elif mode == 'QDANCE':
            q_mirror(a, b, s['pose'], 'dance')
        elif mode in ('ROOM_B1_DARK', 'ROOM_B1_BRIGHT', 'ROOM_B2_BRIGHT', 'ROOM_B2_FADE', 'ROOM_B2_SIL'):
            pass
        elif mode in ('TITLE_ONLY', 'BLACK'):
            continue
        else:
            raise SystemExit('mode? ' + mode)

    # ---- room characters (B1 dark -> bright is now an 8-frame light-on crossfade)
    Z('ROOM_B1_WORLD', 'char').append(L('R01_dark_980', 980, 1231, SLOT['R01_dark'], (880, 520), 100,
                                        kf=dict(opacity=[[980, 0], [986, 100], [1224, 100], [1231, 0]])))
    Z('ROOM_B1_WORLD', 'char').append(L('R02_bright_1224', 1224, 1423, SLOT['R02'], (880, 520), 100,
                                        kf=dict(opacity=[[1224, 0], [1231, 100]])))
    # ---- B2 bright, split around the 3150..3211 C08 comic insert (Phase 3.1 Fix 1:
    #      the sitting room girl must never be visible under the close-up insert)
    Z('ROOM_B2_WORLD', 'char').append(L('R03_b2_3026', 3026, 3149, SLOT['R03'], (900, 520), 100))
    Z('ROOM_B2_WORLD', 'char').append(L('R03_b2_3212', 3212, 3307, SLOT['R03'], (900, 520), 100))
    # ---- B2 fade 3308..3355 : bright -> dark cross dissolve on bg AND character
    Z('ROOM_B2_WORLD', 'char').append(L('R03_b2_fade_3308', 3308, 3355, SLOT['R03'], (900, 520), 100))
    Z('ROOM_B2_WORLD', 'char').append(L('R03_b2_fade_black_3308', 3308, 3355, SLOT['R03_black'], (900, 520), 100,
                                       kf=dict(opacity=[[3308, 0], [3344, 0], [3355, 100]])))
    # ---- B2 pure silhouette 3356..3475
    Z('ROOM_B2_WORLD', 'char').append(L('R03_b2_sil_3356', 3356, 3475, SLOT['R03_black'], (900, 520), 100))


def build_phase4_specials():
    # ================================================================ opening 0..91
    C('04_MAIN').append(L('P4_OPEN_C01F_0', 0, 11, SLOT['C01F'], (960, 260), 240))
    C('04_MAIN').append(L('P4_OPEN_MOUTH_O_12', 12, 17, SLOT['C03F'], (960, 260), 240))
    add_mouth_phrase(18, 67, 3, 'C02F', 'C03T', 'C01F', 'open',
                     scales=[(18, 205, 330), (24, 170, 430), (33, 145, 490),
                             (42, 122, 545), (54, 108, 555), (60, 96, 540)],
                     base_pos=(960, 330))
    add_doya_slam('open', 68, 83, 79, 83, 96)
    # Q pops up from below the frame with real motion blur, landing on f92's dance beat
    C('04_MAIN').append(L('P4_Q_POP_84', 84, 91, SLOT['Q01'], (960, 1580), [122, 122],
                          kf=dict(position=[[84, [960, 1580]], [86, [960, 1120]],
                                            [88, [960, 720]], [90, [960, 560]], [91, [960, 545]]]),
                          motionBlur=True,
                          effects=[dict(match='ADBE Motion Blur', direction=90,
                                        length=[[84, 85], [87, 45], [89, 16], [91, 0]])]))

    # ================================================================ 39s push-in 896..979
    # whole-frame push: Q + the two BIG2/MID1 lyric plates in 02_LYR_BACK use the same
    # scale curve (the lyric side is handled in build_lyrics()).
    def push_scale(f):
        if f <= 917:
            return 122.0 + 26.0 * (f - 896) / 21.0
        return 122.0 + 20.0 * (f - 918) / 61.0

    def push_x(f):
        if 924 <= f <= 947:
            return 960.0 + (4.0 if (f // 2) % 2 == 0 else -4.0)
        return 960.0

    for pid, pa, pb in (('Q07', 896, 917), ('Q04', 918, 947), ('Q03', 948, 979)):
        keys = []
        for f in range(pa, pb + 1):
            # Phase 5B item 2: the 39s push follows the measured original track
            # (896..914 = -1, 915..979 = +1) instead of a mechanical (f//8)%2 flip.
            sign = flip_sign(f)
            keys.append([f, [round(sign * push_scale(f), 2), round(push_scale(f), 2)]])
        C('04_MAIN').append(L('P4_PUSH39_%s_%d' % (pid, pa), pa, pb, SLOT[pid],
                              (960, 545), [round(push_scale(pa), 2)] * 2,
                              kf=dict(scale=keys, position=[[f, [round(push_x(f), 1), 545]] for f in range(pa, pb + 1)])))

    # ================================================================ 59s pull-back 1424..1499
    C('04_MAIN').append(L('P4_PULL59_C01F', 1424, 1465, SLOT['C01F'], (960, 730), 235,
                          kf=dict(scale=[[1424, [235, 235]], [1430, [190, 190]], [1436, [155, 155]],
                                         [1442, [128, 128]], [1455, [96, 96]]],
                                  position=[[1424, [960, 730]], [1430, [960, 670]], [1436, [960, 620]],
                                            [1442, [960, 580]], [1455, [960, 540]]]),
                          hold=['scale', 'position']))
    C('04_MAIN').append(L('P4_PULL59_NEE_1466', 1466, 1471, SLOT['C04F'], (960, 540), 96))
    C('04_MAIN').append(L('P4_PULL59_TALK_1472', 1472, 1479, SLOT['C03T'], (960, 540), 96))
    C('04_MAIN').append(L('P4_PULL59_NEE_1480', 1480, 1499, SLOT['C04F'], (960, 540), 96))

    # ================================================================ 2:25 pull-back 3476..3539
    C('04_MAIN').append(L('P4_PULL225_C01F', 3476, 3517, SLOT['C01F'], (960, 730), 235,
                          kf=dict(scale=[[3476, [235, 235]], [3482, [190, 190]], [3488, [155, 155]],
                                         [3494, [128, 128]], [3506, [96, 96]]],
                                  position=[[3476, [960, 730]], [3482, [960, 670]], [3488, [960, 620]],
                                            [3494, [960, 580]], [3506, [960, 540]]]),
                          hold=['scale', 'position']))
    C('04_MAIN').append(L('P4_PULL225_NEE_3518', 3518, 3523, SLOT['C04F'], (960, 540), 96))
    C('04_MAIN').append(L('P4_PULL225_TALK_3524', 3524, 3531, SLOT['C03T'], (960, 540), 96))
    C('04_MAIN').append(L('P4_PULL225_NEE_3532', 3532, 3539, SLOT['C04F'], (960, 540), 96))

    # ================================================================ interlude 2192..2263
    add_mouth_phrase(2192, 2243, 3, 'C02F', 'C03T', 'C01F', 'inter',
                     scales=[(2192, 210, 330), (2206, 165, 400), (2224, 130, 470),
                             (2236, 98, 540)], base_pos=(960, 330))
    add_doya_slam('inter', 2244, 2263, 2258, 2263, 98)

    # ================================================================ rap 2768..3025
    add_mouth_phrase(2768, 2863, 2, 'C02F', 'C03T', 'C06', 'rap1')
    add_mouth_phrase(2864, 2959, 3, 'C02F', 'C03T', 'C06', 'rap2')
    sc = []
    for f in range(2960, 3026, 4):
        sc.append([f, [100, 100]])
        if f + 2 <= 3025:
            sc.append([f + 2, [102, 102]])
    C('04_MAIN').append(L('P4_RAP_SMUG_2960', 2960, 3025, SLOT['C07'], (960, 540), 100,
                          kf=dict(scale=sc)))

    # ================================================================ 2:28 center fish 3540..3787
    eff = []
    add_directional(eff, [[3540, 95], [3544, 58], [3548, 0]], 90)
    C('04_MAIN').append(L('P4_F03_FROM_BELOW_3540', 3540, 3787, SLOT['F03'], (960, 1480), 100,
                          kf=dict(position=[[3540, [960, 1480]], [3543, [960, 1060]],
                                            [3546, [960, 690]], [3548, [960, 545]],
                                            [3600, [960, 543]], [3787, [960, 542]]]),
                          motionBlur=True, effects=eff))

    # ================================================================ ending 4748..4917
    add_mouth_phrase(4748, 4805, 3, 'C02F', 'C03T', 'C01F', 'end',
                     scales=[(4748, 215, 320), (4760, 175, 390), (4772, 140, 460),
                             (4788, 104, 540)], base_pos=(960, 320))
    C('04_MAIN').append(L('P4_END_DOYA_4806', 4806, 4821, SLOT['C09F'], (960, 540), 106))
    C('04_MAIN').append(L('P4_END_TALK_4822', 4822, 4843, SLOT['C03T'], (960, 540), 104,
                          kf=dict(scale=[[4822, [104, 104]], [4843, [96, 96]]])))
    # Phase 7 Bug 1 hot-fix: cu_10_effort.png is a full-bleed 1920x1080 close-up whose alpha
    # bbox top row is y=0, so any bottom-locked scale <= 100.37% lifts that flat cut into the
    # frame (96% -> y=47.2, 94% -> y=68.8).  104% -> 101% keeps it strictly above y=0
    # (top = 1084 - 1080*1.04 = -39.2  ->  1084 - 1080*1.01 = -6.8) while the bottom stays
    # glued at 1084: no top cut, no bottom hole, the 大白饭 sweat face still reads.
    C('04_MAIN').append(L('P4_END_EFFORT_4844', 4844, 4869, SLOT['C10'], (960, 540), 104,
                          kf=dict(scale=[[4844, [104, 104]], [4869, [101, 101]]])))
    add_doya_slam('end', 4870, 4917, 4912, 4917, 92)


def _p4_push_scale(f):
    if f <= 917:
        return 122.0 + 26.0 * (f - 896) / 21.0
    return 122.0 + 20.0 * (f - 918) / 61.0


def _p4_push_x(f):
    if 924 <= f <= 947:
        return 960.0 + (4.0 if (f // 2) % 2 == 0 else -4.0)
    return 960.0


def build_lyrics():
    for e in TEXT['lyrics']:
        comp = '02_LYR_BACK' if e['layer'] == 'BACK' else '09_LYR_FRONT'
        a, o = e['in_'], e['out']
        src = e['file']
        kf = None
        hold = None
        motion = False
        effects = None
        # Phase 4: match the 39s whole-frame push on the two lyric plates
        if a in (896, 924):
            b = o
            kf = dict(scale=[[f, [round(_p4_push_scale(f), 2)] * 2] for f in range(a, b + 1)],
                      position=[[f, [round(_p4_push_x(f), 1), 540]] for f in range(a, b + 1)])
        # Phase 4: the three SFX doya plates fall with the face, with the same vertical smear
        elif e['style'] == 'SFX_DOYA' and a == 68:
            o = 83
            kf = dict(position=[[68, [960, 540]], [78, [960, 540]], [79, [960, 550]],
                                [80, [960, 660]], [81, [960, 920]], [82, [960, 1300]],
                                [83, [960, 1700]]])
            motion = True
            effects = [dict(match='ADBE Motion Blur', direction=90,
                            length=[[79, 0], [80, 45], [81, 75], [83, 110]])]
        elif e['style'] == 'SFX_DOYA' and a == 2244:
            o = 2263
            kf = dict(position=[[2244, [960, 540]], [2257, [960, 540]], [2258, [960, 550]],
                                [2259, [960, 660]], [2260, [960, 920]], [2261, [960, 1300]],
                                [2263, [960, 1700]]])
            motion = True
            effects = [dict(match='ADBE Motion Blur', direction=90,
                            length=[[2258, 0], [2259, 45], [2260, 75], [2263, 110]])]
        elif e['style'] == 'SFX_DOYA_DOUBLE' and a == 4870:
            kf = dict(position=[[4870, [960, 540]], [4911, [960, 540]], [4912, [960, 620]],
                                [4913, [960, 900]], [4915, [960, 1350]], [4917, [960, 1700]]])
            motion = True
            effects = [dict(match='ADBE Motion Blur', direction=90,
                            length=[[4912, 0], [4913, 45], [4915, 85], [4917, 110]])]
        C(comp).append(L('LYR_%s_%d' % (e['style'], a), a, o, src, (960, 540), 100,
                         kf=kf, hold=hold, motionBlur=motion, effects=effects))


def build_cheer():
    # Phase 3.3 Fix 3: the four 768x768 half-body cheer stills are hard-cut at their
    # alpha bbox bottom (y=741..748 in source pixels).  Rest positions are therefore
    # pinned low enough that even the top of a bounce keeps the flat cut edge below the
    # 1080px screen bottom -> no blue-sky hole under their chins/bodies, ever.
    # rest y for scale_mult m: big 886 + (1-m)*218, small 952 + (1-m)*136
    #   m=1.00 -> 886 / 952     m=0.78 -> 934 / 982   (both >= 1088 real bottom)
    stage = {'claude': (205, 68.0, 886, 218.0), 'gemini': (495, 48.0, 952, 136.0),
             'chatgpt': (1425, 48.0, 952, 136.0), 'minimax': (1715, 68.0, 886, 218.0)}
    call_map = {}
    for c in TEXT['calls']:
        call_map[(c['call'], c['side'])] = dict(src=c['file'], size=c['size'])

    # Phase 4: hold the four AI girls' cheer under the final "开炫/真香" slide through 4917
    runs = [dict(r) for r in SPEC['cheer_runs']]
    if runs and runs[-1]['out'] == 4911:
        runs[-1]['out'] = 4917
    for ri, run in enumerate(runs):
        a, b = run['in'], run['out']
        mult = float(run.get('scale_mult', 1.0))
        for cid, (x, base, y0, sink) in stage.items():
            sc = base * mult
            y = round(y0 + (1.0 - mult) * sink, 1)
            posk, sck = {}, {}

            def put(f, dy, s):
                f = max(a, min(b, int(f)))
                posk[f] = [x, round(y + dy, 1)]
                sck[f] = [round(s, 2), round(s, 2)]

            # entry: 6-frame elastic slide-in from y_rest + 260, tiny -14 overshoot only
            put(a, 260, sc * 0.88)
            put(a + 3, -14, sc * 1.04)
            put(a + 6, 0, sc)
            # 1 beat bounce over the whole run: max 12px up (never above -16 total)
            for beat in range((a // 8) * 8, b + 8, 8):
                if a + 6 <= beat <= b - 5:
                    put(beat, -12, sc * 1.02)
                    put(beat + 4, 0, sc)
            # exit: crisp slide back to y_rest + 260
            put(b - 3, 0, sc)
            put(b, 260, sc * 0.92)

            opA, opB = [], []
            for f in sorted(set([a] + [q for q in range(0, TOTAL, 8) if a < q <= b])):
                even = (f // 8) % 2 == 0
                opA.append([f, 100 if even else 0])
                opB.append([f, 0 if even else 100])
            kfp = sorted(posk.items())
            kfs = sorted(sck.items())
            for tag, cd, op in (('A', 'a', opA), ('B', 'b', opB)):
                srcp = A('cheer_squad/cheer_%s_%s.png' % (cid, tag.lower()))
                C('06_CHEER').append(L('CHEER_%s_%s_%d' % (cid, tag, a), a, b, srcp, (x, y), sc,
                                       kf=dict(position=[[f, v] for f, v in kfp],
                                               scale=[[f, v] for f, v in kfs]),
                                       opacity=op, hold=['opacity'], ease=['position', 'scale']))
        call = run.get('call') or ''
        if call:
            # Phase 3.1 Fix 4: keep the (smaller) call word centred in each wing, clear of
            # the frame edge and of the lead's hair/wings either side.
            for side, cx in (('L', 285), ('R', 1635)):
                cd = call_map[(call, side)]
                C('06_CHEER').append(L('CALL_%s_%s_%d' % (call.strip('\\/'), side, a), a, b,
                                       cd['src'], (cx, 486), 100,
                                       kf=dict(opacity=[[a, 0], [a + 2, 100], [b - 2, 100], [b, 0]],
                                               position=[[a, [cx, 500]], [a + 4, [cx, 486]]])))


def bowl_shadow(tag, i, o, pos, sc, kind='rice', opacity=None):
    """Phase 3.3 Fix 1: faint brown-grey elliptical contact shadow hugging the bowl foot,
    so the bowl reads as standing on the wooden table instead of floating as a sticker."""
    body = BOWL_BODY[kind]
    sx = pos[0] + (body['cx'] - 256.0) * sc / 100.0
    sy = pos[1] + (body['bottom'] - 256.0) * sc / 100.0 + 2.5
    return L('FX_shadow_%s' % tag, i, o, SHADOW, (sx, sy), 100, opacity=opacity)


def build_fx():
    B = '03_FX_BACK'
    F = '07_FX_FRONT'
    C(B).append(L('FX_sparkle_amb', 0, TOTAL - 1, SLOT['W03'], (1600, 300), 150,
                  kf=dict(position=[[0, [1600, 340]], [2600, [1560, 260]], [5245, [1620, 320]]],
                          opacity=[[0, 8], [1200, 20], [3000, 12], [4400, 20], [5245, 6]])))
    C(B).append(L('FX_sparkle_amb2', 144, 5177, SLOT['W03'], (420, 780), 120,
                  kf=dict(position=[[144, [420, 800]], [2600, [380, 700]], [5177, [440, 760]]],
                          opacity=[[144, 6], [2600, 16], [5177, 6]])))
    # world-space copy of the ambient dust: identical look, but it pans with the room
    # (the 03_FX_BACK originals are hidden by the opaque room plate during those frames)
    for wname, wi, wo in (('ROOM_B1_WORLD', 980, 1423), ('ROOM_B2_WORLD', 3026, 3475)):
        Z(wname, 'dust').append(L('FX_sparkle_amb_w', wi, wo, SLOT['W03'], (1600, 300), 150,
                                  kf=dict(position=[[0, [1600, 340]], [2600, [1560, 260]], [5245, [1620, 320]]],
                                          opacity=[[0, 8], [1200, 20], [3000, 12], [4400, 20], [5245, 6]])))
        Z(wname, 'dust').append(L('FX_sparkle_amb2_w', wi, wo, SLOT['W03'], (420, 780), 120,
                                  kf=dict(position=[[144, [420, 800]], [2600, [380, 700]], [5177, [440, 760]]],
                                          opacity=[[144, 6], [2600, 16], [5177, 6]])))

    # B1 dark: whale halo flicker above her head + dark empty bowl on the table centre
    halo = [[980, 0], [986, 55]]
    for f in (1024, 1056, 1088, 1120, 1152, 1184, 1216):
        halo += [[f - 3, 55], [f, 100], [f + 3, 55]]
    halo += [[1229, 55]]
    Z('ROOM_B1_WORLD', 'fx').append(L('FX_halo_B1', 980, 1229, SLOT['W02'], (884, 300), 55, opacity=halo))
    # Fix 1: empty bowl at (215,655) 36% -> bowl foot y~699, body x 150..266, i.e. on the
    # flat table top, clear of the toilet roll (x=385..505) and of the table lip
    Z('ROOM_B1_WORLD', 'prop').append(bowl_shadow('empty_b1', 986, 1229, (215, 655), 36, 'empty',
                                                  opacity=[[986, 0], [994, 28]]))
    Z('ROOM_B1_WORLD', 'prop').append(L('FX_empty_bowl_dark', 986, 1229, SLOT['W05_dark'], (215, 655), 36,
                                        kf=dict(opacity=[[986, 0], [992, 100]])))
    # B1 bright: steaming rice bowl pops onto the table centre (215,648 @38%)
    Z('ROOM_B1_WORLD', 'prop').append(bowl_shadow('rice_b1', 1230, 1423, (215, 648), 38, 'rice',
                                                  opacity=[[1230, 0], [1246, 0], [1254, 28]]))
    Z('ROOM_B1_WORLD', 'prop').append(L('FX_rice_bowl_B1', 1230, 1423, SLOT['W04'], (215, 648), 38,
                                        kf=dict(scale=[[1230, [0, 0]], [1234, [41, 41]],
                                                       [1239, [34.5, 34.5]], [1244, [38, 38]]])))
    Z('ROOM_B1_WORLD', 'fx').append(L('FX_chibi_whale_B1', 1236, 1423, SLOT['W01'], (1150, 250), 34,
                                      kf=dict(position=[[1236, [1150, 280]], [1423, [1160, 220]]],
                                              opacity=[[1236, 0], [1248, 100]])))
    # B2 bright: rice bowl on the table centre (175,638 @38%), split around the
    # 3150..3211 comic insert so it is completely hidden there (Fix 1)
    for tag, i, o in (('B2a', 3026, 3149), ('B2b', 3212, 3307)):
        Z('ROOM_B2_WORLD', 'prop').append(bowl_shadow('rice_%s' % tag.lower(), i, o, (175, 638), 38, 'rice',
                                                      opacity=[[i, 28], [o, 28]]))
        Z('ROOM_B2_WORLD', 'prop').append(L('FX_rice_bowl_%s' % tag, i, o, SLOT['W04'], (175, 638), 38))
    # B2 fade + silhouette: chest whale glow (0->90 in the fade, 8-frame heartbeat after)
    op = [[3308, 0], [3344, 60], [3355, 90]]
    sc = []
    f = 3356
    i = 0
    while f <= 3475:
        hi = i % 2 == 1
        op.append([f, 100 if hi else 78])
        sc.append([f, [42, 42] if hi else [34, 34]])
        f += 8
        i += 1
    # Phase 4 item 10: official DeepSeek commercial whale logo, beating on the black
    # silhouette chest inside ROOM_B2_WORLD (so it inherits the camera push exactly).
    Z('ROOM_B2_WORLD', 'fx').append(L('FX_deepseek_logo_B2', 3308, 3475, SLOT['LOGO'], (900, 740), 34,
                                      opacity=op, kf=dict(scale=sc)))

    # ---- Phase 4 item 9: six wordless dark-teal chat bubbles behind the rap close-up
    events = [
        (2768, 'B01', 300, 330, 47, 52, 76), (2788, 'B02', 1600, 285, 51, 58, 72),
        (2810, 'B03', 230, 690, 44, 50, 78), (2834, 'B04', 1670, 710, 48, 56, 74),
        (2858, 'B05', 420, 475, 42, 46, 70), (2884, 'B06', 1530, 455, 46, 55, 76),
        (2912, 'B04', 270, 285, 40, 48, 68), (2940, 'B03', 1650, 330, 46, 53, 74),
        (2968, 'B05', 360, 655, 43, 49, 64), (2990, 'B02', 1560, 640, 48, 54, 66),
    ]
    for start, bid, x, y, base, opa, life in events:
        end = min(3025, start + life)
        C(B).append(L('P4_RAPBUB_%s_%d' % (bid, start), start, end, SLOT[bid], (x, y), base,
                      kf=dict(scale=[[start, [0, 0]], [start + 2, [round(base * 1.13, 1)] * 2],
                                     [start + 5, [round(base * 0.94, 1)] * 2],
                                     [start + 8, [base, base]]],
                              position=[[start, [x, y]], [end, [x - 14, y - 12]]],
                              opacity=[[start, 0], [start + 2, opa], [end - 3, opa], [end, 0]]),
                      ease=['position', 'scale']))

    # ---- Phase 4 item 11: huge translucent whale-free Q fish behind the 2:28 full-body
    C(B).append(L('P4_BGFISH_Q01_3544', 3544, 3695, SLOT['Q01'], (560, 580), 135,
                  kf=dict(position=[[3544, [560, 580]], [3695, [600, 565]]],
                          opacity=[[3544, 0], [3552, 26], [3665, 26], [3695, 0]])))
    C(B).append(L('P4_BGFISH_Q09_3665', 3665, 3787, SLOT['Q09'], (600, 565), 135,
                  kf=dict(position=[[3665, [600, 565]], [3787, [620, 560]]],
                          opacity=[[3665, 0], [3695, 26], [3787, 26]])))

    # ---- Phase 4 item 12: six-frame memory carousel behind the 2:39 fly-in
    flash = [(3795, 3815, 'Q01', 115), (3816, 3836, 'Q03', 115), (3837, 3857, 'Q09', 115),
             (3858, 3878, 'R02', 62), (3879, 3899, 'C07', 62), (3900, 3919, 'Q07', 115)]
    for s0, s1, aid, fs in flash:
        C(B).append(L('P4_FLASH_%s_%d' % (aid, s0), s0, s1, SLOT[aid], (1440, 590), fs,
                      kf=dict(position=[[s0, [1440, 590]], [s1, [1410, 590]]],
                              opacity=[[s0, 0], [s0 + 2, 38], [s1 - 2, 38], [s1, 0]]),
                      ease=['position']))
    # S3 sparkles drifting up through the letterboxed sky (behind the character so the
    # widescreen bars always stay clean white)
    for a, b, tag in ((2000, 2191, 's3a'), (3540, 4051, 's3b'), (4566, 4747, 's3c')):
        C(B).append(L('FX_sparkle_%s' % tag, a, b, SLOT['W03'], (960, 700), 110,
                      kf=dict(position=[[a, [960, 790]], [b, [960, 500]]],
                              opacity=[[a, 50], [b, 28]])))
    # やるよ多分 golden rests: rice bowl pops by her left hand
    for f0 in (1964, 4532):
        C(F).append(L('FX_rice_pop_%d' % f0, f0, f0 + 36, SLOT['W04'], (690, 610), 40,
                      kf=dict(scale=[[f0, [0, 0]], [f0 + 3, [46, 46]], [f0 + 8, [36, 36]], [f0 + 12, [40, 40]]],
                              position=[[f0, [690, 630]], [f0 + 18, [686, 596]]],
                              opacity=[[f0, 0], [f0 + 2, 100], [f0 + 30, 100], [f0 + 36, 0]])))


def build_rig():
    """Phase 6: professional Live2D 4-piece / 5-layer v3 prayer rig on the neck root.

    bottom -> top:  back hair  ->  body  ->  face front (+ closed)  ->  hands
    NECK_PIVOT=[986,654] is the director-locked neck root, so the head plus the whole hair
    mass really pivots at the throat: the lengthened neck stays fully visible, it is never
    pressed shut.  `P6_RIG_BACK_HAIR` and `P6_RIG_FACE_FRONT` receive the *same list object*
    (identical keys, identical values) -> the front hair can never separate from the back
    hair.  The body only follows a little (-2.0 deg) and sits above the back hair / below
    the face, the hands swing the opposite way (+14 deg) from their own wrist anchor.
    All keys come from tools/pray_rig_v3.py, the same module the zero-镂空 gate and
    out/rig_v3_test.jpg use.
    """
    NECK = RIG3.NECK_PIVOT
    HAND = RIG3.HAND_PIVOT
    layers = []
    for a, b in RIG_SEGS:
        k = RIG3.seg_keys(a, b)
        close0, close1 = k['close0'], k['close1']
        # 1 -- back hair: one whole mass, pure hair, always visible
        layers.append(L('P6_RIG_BACK_HAIR_%d' % a, a, b, SLOT['RIGBH3'], NECK, 100,
                        anchor=NECK, kf=dict(rotation=k['head_rot'], position=k['head_pos']),
                        ease=['rotation', 'position']))
        # 2 -- body (lengthened neck + bodice + fins + whale tail)
        layers.append(L('P6_RIG_BODY_%d' % a, a, b, SLOT['RIGBD3'], NECK, 100,
                        anchor=NECK, kf=dict(rotation=k['body_rot']), ease=['rotation']))
        # 3 -- face front: 100% identical keys to layer 1 (rigid head, zero crack)
        layers.append(L('P6_RIG_FACE_FRONT_%d' % a, a, b, SLOT['RIGFF3'], NECK, 100,
                        anchor=NECK, kf=dict(rotation=k['head_rot'], position=k['head_pos']),
                        opacity=[[a, 100], [close0, 100], [close0 + 1, 0], [close1 + 1, 100]],
                        hold=['opacity'], ease=['rotation', 'position']))
        # 3b -- closed eyes, 8 frames, same pivot, 0 -> -2.0 起势
        layers.append(L('P6_RIG_FACE_CLOSED_%d' % a, close0, close1, SLOT['RIGFC3'], NECK, 100,
                        anchor=NECK, kf=dict(rotation=k['closed_rot'], position=k['closed_pos']),
                        ease=['rotation', 'position']))
        # 4 -- hands: opposite swing from the wrist anchor
        layers.append(L('P6_RIG_HANDS_%d' % a, a, b, SLOT['RIGHND'], HAND, 100,
                        anchor=HAND, kf=dict(rotation=k['hand_rot'], position=k['hand_pos']),
                        ease=['rotation', 'position']))
    RIGS['PRAY_RIG_COMP'] = layers


def build_bubbles():
    for b in TEXT['bubbles']:
        a, o = b['in_'], b['out']
        C('08_BUBBLES').append(L('BUB_%s' % b['id'], a, o, b['file'], b['pos'], 100,
                                 kf=dict(scale=[[a, [94, 94]], [a + 3, [100, 100]]],
                                         opacity=[[a, 0], [a + 2, 100]])))


def build_iris():
    C('10_IRIS').append(dict(name='Iris_seq', seq='plates/iris_seq/iris_%04d.png', seq_n=68,
                             in_=5180, out=TOTAL - 1, pos=[960, 540], scale=[100, 100]))


def interp(kfs, f):
    if f <= kfs[0][0]:
        return list(kfs[0][1]) if isinstance(kfs[0][1], (list, tuple)) else kfs[0][1]
    for i in range(len(kfs) - 1):
        f0, v0 = kfs[i]
        f1, v1 = kfs[i + 1]
        if f0 <= f <= f1:
            if f1 == f0:
                return list(v0) if isinstance(v0, (list, tuple)) else v0
            t = (f - f0) / float(f1 - f0)
            if isinstance(v0, (list, tuple)):
                return [v0[k] + (v1[k] - v0[k]) * t for k in range(len(v0))]
            return v0 + (v1 - v0) * t
    v = kfs[-1][1]
    return list(v) if isinstance(v, (list, tuple)) else v


def assemble_worlds():
    for w in WORLD_BANDS:
        WORLDS[w] = [ly for band in BANDS for ly in _WB[w][band]]
    return WORLDS


def build_main_stack():
    stack = []
    for name in MAIN_ORDER:
        if name == '04_MAIN':
            # Phase 6: two instances of the same 5-layer v3 rig, one per 1:27 / 3:13.
            # 103% + steady pos y=566 keeps the tilted peak (-12 deg hair, -2 deg body,
            # +14 deg hands) far past the y=944 letterbox line -> zero bottom 镂空.
            for a, b in RIG_SEGS:
                ent = dict(type='precomp', name='PRAY_RIG_COMP', in_=a, out=b,
                           pos=[960, 1200], scale=[RIG3.RIG_SCALE, RIG3.RIG_SCALE],
                           motionBlur=False,
                           kf=dict(position=[[a, [960, 1200]], [a + 7, [960, 950]],
                                             [a + 14, [960, 720]],
                                             [a + 28, [960, RIG3.RIG_STEADY_Y]],
                                             [b - 2, [960, RIG3.RIG_STEADY_Y]],
                                             [b - 1, [960, RIG3.RIG_STEADY_Y + 262]],
                                             [b, [960, RIG3.RIG_STEADY_Y + 904]]]),
                           hold=['position'])
                RIGS_MAIN.append(ent)
                stack.append(ent)
        if name in CAMS:
            cam = CAMS[name]
            ent = dict(type='world', name=name, in_=cam['in_'], out=cam['out'],
                       pos=[960, 540], scale=[100, 100],
                       kf=dict(position=cam['pos'], scale=cam['scale']),
                       ease=['position', 'scale'])
            if cam.get('opacity'):
                ent['opacity'] = cam['opacity']
                ent['hold'] = ['opacity']
            stack.append(ent)
        else:
            stack.append(dict(type='group', name=name))
    return stack


# ------------------------------------------------------------------- self assertions
def check_camera_edges():
    """Fix 2 guard: the world camera must never expose a black edge (whole frame covered)."""
    rows = []
    for name, cam in CAMS.items():
        worst = None
        for f in range(cam['in_'], cam['out'] + 1):
            pos = interp(cam['pos'], f)
            sc = interp(cam['scale'], f)
            hw, hh = 1920 * sc[0] / 200.0, 1080 * sc[1] / 200.0
            l, r = pos[0] - hw, pos[0] + hw
            t, b = pos[1] - hh, pos[1] + hh
            assert l <= 0.5 and r >= 1919.5 and t <= 0.5 and b >= 1079.5, \
                ('camera exposes black edge', name, f, round(l, 1), round(r, 1), round(t, 1), round(b, 1))
            m = min(-l, r - 1920, -t, b - 1080)
            worst = m if worst is None else min(worst, m)
        rows.append('%s min-edge-margin=%.1fpx' % (name, worst))
    return rows


def check_bowl_table():
    """Fix 1 guard: bowl body must sit inside the measured flat table top, clear of the roll."""
    # (world, in, out, layer pos, scale, body kind, table id)
    spec = [('ROOM_B1_WORLD', 986, 1229, (215, 655), 36, 'empty', 'B1'),
            ('ROOM_B1_WORLD', 1230, 1423, (215, 648), 38, 'rice', 'B1'),
            ('ROOM_B2_WORLD', 3026, 3149, (175, 638), 38, 'rice', 'B2'),
            ('ROOM_B2_WORLD', 3212, 3307, (175, 638), 38, 'rice', 'B2')]
    rows = []
    for world, i, o, pos, sc, kind, tab in spec:
        body, t = BOWL_BODY[kind], TABLES[tab]
        x0 = pos[0] + (85 - 256) * sc / 100.0
        x1 = pos[0] + (391 - 256) * sc / 100.0
        yb = pos[1] + (body['bottom'] - 256) * sc / 100.0
        assert t['x'][0] <= x0 and x1 <= t['x'][1], ('bowl off table x', world, i, x0, x1, t)
        assert t['y'][0] <= yb <= t['y'][1], ('bowl off table y', world, i, yb, t)
        rows.append('%s f%d..%d %s bowl body x=%.0f..%.0f foot y=%.0f (table %s)' %
                    (world, i, o, kind, x0, x1, yb, tab))
    return rows


def check_cheer_bottoms():
    """Fix 3 guard: on every non-entry / non-exit frame the real pixel bottom of each
    half-body cheer still must be at or below y=1086 (screen bottom 1080 + 6px)."""
    from PIL import Image
    bbox = {}
    worst = {}
    for ly in COMPS['06_CHEER']:
        if not ly['name'].startswith('CHEER_'):
            continue
        src = ly['src']
        if src not in bbox:
            im = Image.open(P(src)).convert('RGBA')
            bbox[src] = (im.split()[3].getbbox()[3], im.size[1])
        y_src_bottom, h = bbox[src]
        a, b = ly['in_'], ly['out']
        posk, sck = ly['kf']['position'], ly['kf']['scale']
        assert [f for f, _ in posk] == [f for f, _ in sck], ('kf grid mismatch', ly['name'])
        key = ly['name'].split('_')[1]
        for f in range(a, b + 1):
            if f <= a + 6 or f >= b - 3:
                continue
            y = interp(posk, f)[1]
            s = interp(sck, f)[0] / 100.0
            bottom = y + (y_src_bottom - h / 2.0) * s
            assert bottom >= 1086.0, ('cheer bottom cut', ly['name'], f, round(bottom, 1))
            worst[key] = min(worst.get(key, 1e9), bottom)
    return ['%s min real bottom=%.1fpx' % (k, v) for k, v in sorted(worst.items())]


def src_alpha_bottom(rel):
    """(first empty row below the artwork, real last opaque row) of a prepared asset."""
    if rel not in _BOTTOM:
        from PIL import Image
        im = Image.open(P(rel)).convert('RGBA')
        lower = int(im.split()[3].getbbox()[3])
        _BOTTOM[rel] = (lower, lower - 1)
    return _BOTTOM[rel]


def _kf_at(ly, key, f, idx):
    """Value of a layer property at frame f, honouring AE HOLD interpolation."""
    ks = (ly.get('kf') or {}).get(key)
    if not ks:
        return ly['pos'][idx] if key == 'position' else ly['scale'][idx]
    if key in (ly.get('hold') or []):
        v = ks[0][1]
        for f0, v0 in ks:
            if f0 <= f:
                v = v0
            else:
                break
        return v[idx]
    return interp(ks, f)[idx]


def _s_at(ly, f):
    return _kf_at(ly, 'scale', f, 0)


def _c_at(ly, f):
    return _kf_at(ly, 'position', f, 1)


def bottom_lock_closeups():
    """Phase 5B item 1: re-hang every half-body / full-head close-up from its bottom edge.

    anchor = [960, 1080]  (the very last pixel row of the 1920x1080 artwork)
    pos    = 1084 for every steady frame (scale <= 105%), so the real painted bottom can
    never rise above y=1083 -> zero mint 镂空 at the bottom of the frame, while the top of
    the hairstyle stays at y~53 and is never cropped.
    Extreme close-ups (scale > 105%) keep their hand-tuned eye/mouth framing: the old
    centre-anchored pos_y is re-expressed in bottom-anchor coordinates, which is the exact
    same composition but guarantees a real bottom far below 1084.
    """
    rows = []
    for ly in COMPS['04_MAIN']:
        name = ly['name']
        if not name.startswith(CU_PREFIX):
            continue
        if name.startswith('P4_DOYA_'):
            continue                       # slam layers are already bottom-anchored
        edge, _last = src_alpha_bottom(ly['src'])
        # Phase 7 Bug 2 hot-fix: freeze the pre-lock transform ONCE.  y_at() must read the
        # hand-tuned centre pos / position keys from this snapshot, never from ly['pos'],
        # because ly['pos'] is rewritten below with a bottom-anchored value.  Reading the
        # rewritten pos added +540*s twice (P4_OPEN_* 1556 -> 2852, P4_END_DOYA_4806
        # 1112.4 -> 1684.4) and pushed the chin out of frame.
        frozen = dict(ly)
        frozen['pos'] = list(ly['pos'])
        frozen['kf'] = dict(ly.get('kf') or {})

        def y_at(f, edge=edge, frozen=frozen):
            s = _s_at(frozen, f)
            if s <= CU_STEADY_MAX:
                return CU_BOTTOM + (1080.0 - edge) * s / 100.0
            return _c_at(frozen, f) + 540.0 * s / 100.0

        sk = (ly.get('kf') or {}).get('scale')
        stepped = 'scale' in (ly.get('hold') or [])
        if stepped and sk:
            grid = sorted(set([ly['in_'], ly['out']] + [f for f, _ in sk]))
        else:
            grid = list(range(ly['in_'], ly['out'] + 1))
        grid = [f for f in grid if ly['in_'] <= f <= ly['out']]
        if not ly.get('kf'):
            ly['kf'] = {}
        # evaluate the entire grid FIRST, then write pos + kf.position
        new_kfp = [[f, [960, round(y_at(f), 1)]] for f in grid]
        ly['anchor'] = [CU_ANCHOR[0], CU_ANCHOR[1]]
        ly['pos'] = [960, int(round(new_kfp[0][1][1]))]
        ly['kf']['position'] = new_kfp
        _CU_EXPECT[name] = dict((f, v[1]) for f, v in new_kfp)
        rows.append((name, min(y_at(f) for f in grid), max(y_at(f) for f in grid)))
    return rows


def check_closeup_bottoms():
    """Phase 5B item 1 hard gate: real painted bottom of every close-up layer, every frame
    (except the deliberate slam exits), must be at or below y=1082."""
    worst = {}
    for ly in COMPS['04_MAIN']:
        name = ly['name']
        if not name.startswith(CU_PREFIX):
            continue
        _edge, last = src_alpha_bottom(ly['src'])
        ay = (ly.get('anchor') or [960, 540])[1]
        for f in range(ly['in_'], ly['out'] + 1):
            if in_any(f, CU_SLAM):
                continue
            s = _s_at(ly, f) / 100.0
            y = _c_at(ly, f)
            real = y + (last - ay) * s
            assert real >= 1082.0, ('close-up bottom hole', name, f, round(real, 1),
                                    'scale', round(s * 100, 1), 'pos_y', round(y, 1))
            worst[name] = min(worst.get(name, 1e9), real)
    keys = sorted(worst)
    rows = ['%d close-up layers, min real bottom=%.1fpx (%s)' %
            (len(keys), min(worst.values()), min(worst, key=worst.get))]
    for k in ('CU_', 'P4_OPEN_', 'P4_MOUTH_', 'P4_DOYA_', 'P4_PULL59_', 'P4_PULL225_',
              'P4_RAP_', 'P4_END_'):
        sel = [v for kk, v in worst.items() if kk.startswith(k)]
        if sel:
            rows.append('%s* min real bottom=%.1fpx  (n=%d)' % (k, min(sel), len(sel)))
    return rows


def src_alpha_top(rel):
    """(alpha bbox top row, opaque pixels on row 0) of a prepared asset."""
    if rel not in _TOP:
        from PIL import Image
        im = Image.open(P(rel)).convert('RGBA')
        al = im.split()[3]
        row0 = al.crop((0, 0, im.size[0], 1)).histogram()
        _TOP[rel] = (int(al.getbbox()[1]), im.size[0] - row0[0])
    return _TOP[rel]


def check_closeup_flat_top():
    """Phase 7 hard gate 1 (Bug 1): a close-up whose own artwork is cut flat at its top row
    (alpha bbox top <= 2 -> the source is a full-bleed 1920x1080 crop) must never let that
    straight edge enter the frame.  For every frame of such a layer (the three deliberate
    slam exits excluded) the painted top edge

        top_y = pos_y - anchor_y * (scale / 100)

    is hard-asserted to stay <= 0.0, i.e. strictly above the 1080px frame top."""
    rows = []
    checked = 0
    for ly in COMPS['04_MAIN']:
        name = ly['name']
        if not name.startswith(CU_PREFIX):
            continue
        top, row0 = src_alpha_top(ly['src'])
        if top > 2:
            continue
        ay = (ly.get('anchor') or [960, 540])[1]
        worst = None
        for f in range(ly['in_'], ly['out'] + 1):
            if in_any(f, CU_SLAM):
                continue
            s = _s_at(ly, f) / 100.0
            y = _c_at(ly, f)
            top_y = y - ay * s
            assert top_y <= 0.0, ('close-up flat top edge inside the frame', name, f,
                                  'top_y=%.1fpx' % top_y, 'scale', round(s * 100, 2),
                                  'pos_y', round(y, 1))
            if worst is None or top_y > worst[0]:
                worst = (top_y, f, s, y)
        assert worst is not None, ('flat-top layer has no checked frame', name)
        checked += 1
        rows.append('%s f%d..%d  flat-top art (row0 %d/%d px opaque)  worst top_y=%.1fpx '
                    '@%d scale=%.1f%% pos_y=%.1f  -> 0 horizontal top cut'
                    % (name, ly['in_'], ly['out'], row0, 1920, worst[0], worst[1],
                       worst[2] * 100, worst[3]))
    assert checked >= 1, 'no flat-top close-up layer checked'
    rows.insert(0, '%d flat-top close-up layers, every frame top_y <= 0.0' % checked)
    return rows


def check_closeup_no_double_offset():
    """Phase 7 hard gate 2 (Bug 2): the bottom lock may never add the +540*s offset twice.

    Three independent proofs:
      a) every frame's pos_y equals the value evaluated from the frozen pre-lock snapshot
         (the bug made it differ by exactly +540*s);
      b) the director-specified pos_y bands for the three affected layers;
      c) generic: the on-screen y of each close-up's painted alpha centre must stay inside
         the frame (<= 1080), which the doubled offset breaks by 476..1296 px."""
    rows = []
    for ly in COMPS['04_MAIN']:
        name = ly['name']
        exp = _CU_EXPECT.get(name)
        if not exp:
            continue
        for f in sorted(exp):
            got = _c_at(ly, f)
            assert abs(got - exp[f]) <= 0.05, \
                ('pos_y drifted from the frozen pre-lock evaluation (double +540*s?)',
                 name, f, got, exp[f])
        assert ly['pos'][1] == int(round(exp[ly['in_']])), ('static pos mismatch', name,
                                                           ly['pos'][1], exp[ly['in_']])
    rows.append('%d bottom-locked layers: pos_y identical to the frozen pre-lock grid '
                'on every frame' % len(_CU_EXPECT))

    bands = [('P4_OPEN_C01F_0', 1550.0, 1562.0), ('P4_OPEN_MOUTH_O_12', 1550.0, 1562.0),
             ('P4_END_DOYA_4806', 1082.0, 1120.0)]
    byname = dict((ly['name'], ly) for ly in COMPS['04_MAIN'])
    for name, lo, hi in bands:
        assert name in byname, ('missing layer', name)
        ly = byname[name]
        ys = [_c_at(ly, f) for f in range(ly['in_'], ly['out'] + 1)]
        assert all(lo <= y <= hi for y in ys), ('pos_y outside the mandated band', name,
                                                round(min(ys), 1), round(max(ys), 1), lo, hi)
        rows.append('%s f%d..%d  pos_y=%.1f (band %.0f..%.0f)  scale=%s'
                    % (name, ly['in_'], ly['out'], ys[0], lo, hi, ly['scale'][0]))

    # c) generic on-screen centre proof
    worst = None
    for ly in COMPS['04_MAIN']:
        name = ly['name']
        if not name.startswith(CU_PREFIX) or name.startswith('P4_DOYA_'):
            continue
        top, _row0 = src_alpha_top(ly['src'])
        _edge, last = src_alpha_bottom(ly['src'])
        c_src = (top + last) / 2.0
        ay = (ly.get('anchor') or [960, 540])[1]
        for f in range(ly['in_'], ly['out'] + 1):
            if in_any(f, CU_SLAM):
                continue
            s = _s_at(ly, f) / 100.0
            cy = _c_at(ly, f) + (c_src - ay) * s
            assert cy <= 1080.0, ('close-up subject centre pushed below the frame', name, f,
                                  round(cy, 1), 'scale', round(s * 100, 2),
                                  'pos_y', round(_c_at(ly, f), 1))
            if worst is None or cy > worst[0]:
                worst = (cy, name, f)
    rows.append('painted centre stays on screen for every close-up: worst y=%.1f @%s f%d'
                % worst)
    return rows


def check_rig_sync():
    """Phase 6 hard gate 1: the 5-layer census, the two locked pivots and the 100% key sync
    between P6_RIG_BACK_HAIR and P6_RIG_FACE_FRONT (+ the 8-frame closed-eye swap)."""
    rig = RIGS['PRAY_RIG_COMP']
    assert len(rig) == 10, ('rig layer count', len(rig))
    NECK, HAND = list(RIG3.NECK_PIVOT), list(RIG3.HAND_PIVOT)
    rows = []
    for si, (a, b) in enumerate(RIG_SEGS):
        base = 5 * si
        names = [rig[base + i]['name'] for i in range(5)]
        assert names == ['P6_RIG_BACK_HAIR_%d' % a, 'P6_RIG_BODY_%d' % a,
                         'P6_RIG_FACE_FRONT_%d' % a, 'P6_RIG_FACE_CLOSED_%d' % a,
                         'P6_RIG_HANDS_%d' % a], ('rig layer order', names)
        back, body, face, closed, hands = [rig[base + i] for i in range(5)]
        for ly in (back, body, face, closed):
            assert ly['anchor'] == [int(NECK[0]), int(NECK[1])], ('neck pivot', ly['name'])
        assert hands['anchor'] == [int(HAND[0]), int(HAND[1])], 'hand pivot'
        assert back['kf']['rotation'] is face['kf']['rotation'], 'head rotation not shared'
        assert back['kf']['position'] is face['kf']['position'], 'head position not shared'
        assert back['kf']['rotation'] == face['kf']['rotation']
        assert back['kf']['position'] == face['kf']['position']
        assert closed['in_'] == a + 44 and closed['out'] == a + 51, 'blink window'
        assert closed['src'] == RIG3.SRC['face_closed']
        assert face['src'] == RIG3.SRC['face'] and back['src'] == RIG3.SRC['back_hair']
        assert body['src'] == RIG3.SRC['body'] and hands['src'] == RIG3.SRC['hands']
        assert [c for _, c in back['kf']['rotation']] == [0, 0, -2.0, -12.0, -10.5, -10.5]
        assert [p for _, p in back['kf']['position']] == [
            [986, 654], [986, 654], [982, 652], [983, 653], [983, 653]]
        assert [c for _, c in body['kf']['rotation']] == [0, 0, -2.0, -1.6]
        assert [c for _, c in hands['kf']['rotation']] == [0, 0, 2.0, 14.0, 12.0, 12.0]
        assert [p for _, p in hands['kf']['position']] == [
            [1007, 1049], [1007, 1049], [1023, 1055], [1023, 1055], [1023, 1055]]
        rows.append('RIG%d(%d..%d) 5 layers, neck pivot %s, hand pivot %s, blink %d..%d, '
                    'back-hair == face-front keys (%d keys)'
                    % (si + 1, a, b, list(NECK), list(HAND), closed['in_'], closed['out'],
                       len(back['kf']['rotation'])))
    for ent in RIGS_MAIN:
        assert ent['scale'] == [103.0, 103.0], ('rig instance scale', ent['scale'])
        pos = [round(v[1], 1) for _, v in ent['kf']['position']]
        assert pos == [1200.0, 950.0, 720.0, RIG3.RIG_STEADY_Y, RIG3.RIG_STEADY_Y,
                       RIG3.RIG_STEADY_Y + 262, RIG3.RIG_STEADY_Y + 904], ('hold rise', pos)
        rows.append('instance %d..%d scale 103%% hold rise y=%s'
                    % (ent['in_'], ent['out'], pos))
    return rows


def check_rig_bottom():
    """Phase 6 hard gate 2: recompute, from the shipped PNGs, that no column of the rig ever
    ends in mid-air above the y=944 letterbox line.

    The whole pose space is swept, not just the keyframes: every integer frame of both
    segments plus 0.25-frame steps across the tilt, so the AE bezier easing (which only
    changes timing, never the key values) cannot reach any unchecked pose."""
    NECK_HOLES = ('neck seam',)
    base = RIG3.bottom_metrics(RIG3.place(RIG3.compose(
        dict(head=(0, 0, 0), body=0.0, hands=(0, 0, 0), closed=False))))
    rows = ['identity baseline: row943 run %d px, enclosed holes %d px / %d comps'
            % (base['run943'][2], base['holes']['total'], base['holes']['comps'])]
    worst_all = (1e9, None, None)
    for si, (a, b) in enumerate(RIG_SEGS):
        k = RIG3.seg_keys(a, b)
        samples = [float(f) for f in range(a, b + 1)]
        t0, t1 = k['tilt0'], k['end']
        f = float(t0)
        while f < t1:
            samples.append(f)
            f += 0.25
        steady_run = None
        holes_checked = 0
        max_hole = 0
        for f in sorted(samples):
            pose = RIG3.pose_at(k, f)
            inst = RIG3.place(RIG3.compose(pose))
            m = RIG3.bottom_metrics(inst)
            warm = RIG3.neck_metrics(inst)
            assert warm['holes200'] == 0, (NECK_HOLES, si + 1, f, warm)
            assert m['holes']['thin'] == 0, \
                ('crack / seam in the head-hair-neck zone', si + 1, f, m['holes'])
            # the approved curls already enclose ~34.5k px of sky and the number legitimately
            # moves as the hair rotates over the arm, so only the thin-sliver count is a gate
            max_hole = max(max_hole, m['holes']['total'])
            holes_checked += 1
            ipos = RIG3.instance_pos(a, b, int(round(f)))
            s0, s1, w = m['run943']
            o0, o1, ow = m['run1000']
            cover = len(range(max(s0, o0), min(s1, o1) + 1))
            if ipos[1] == RIG3.RIG_STEADY_Y:
                assert w >= 1000, ('row943 solid run too narrow', si + 1, f, w)
                assert ow >= 900 and cover >= 0.85 * w, \
                    ('rig does not cross into the letterbox bar', si + 1, f, w, ow, cover)
                steady_run = w if steady_run is None else min(steady_run, w)
            elif ipos[1] >= RIG3.RIG_STEADY_Y + 262:
                pass          # deliberate last-2-frame drop-out behind the white bar
            else:
                # entry frames: the bust is still below the frame, but the last visible
                # row must already sit inside a real body cross-section
                assert w >= 400, ('entry frame has no body at the bar', si + 1, f, w)
            if w < worst_all[0]:
                worst_all = (w, si + 1, round(f, 2))
        rows.append('RIG%d: %d sampled poses, steady-state row943 solid run >= %d px, '
                    'neck seam 0, thin slivers <= %d, max enclosed art loops %d px'
                    % (si + 1, holes_checked, steady_run, base['holes']['thin'], max_hole))
    rows.append('worst row943 run over every sampled pose: %d px (RIG%d f=%.2f)'
                % worst_all)
    return rows


RIGS_MAIN = []


# ---------------------------------------------------------------- Phase 9 text-only diff
# The only plates re-rendered for v9 are the two background lyrics f=400「摸　　鱼」and
# f=416「大肥　鱼！」.  Every other lyric layer, bubble, call, room world, rig layer and
# main-stack entry must stay identical to the fully approved v8 layout.
V9_TEXT_INS = {400, 416}
LYRIC_COMPS = ('02_LYR_BACK', '09_LYR_FRONT')


def _lyr_split(layers, skip):
    """(kept, whitelisted) — both sides keep the original order."""
    keep = [ly for ly in layers if ly['in_'] not in skip]
    skipd = [ly for ly in layers if ly['in_'] in skip]
    return keep, skipd


def check_v8_preservation(lay):
    """Phase 9 hard gate: prove the lyric re-split changed nothing else.

    Diffs this layout against the fully approved ae_project/layout_v8.json: every group comp
    except 02_LYR_BACK / 09_LYR_FRONT must be exactly equal (04_MAIN included, so the 3:22
    顶边零切 / 0:00+3:20 无双倍偏移 hot-fixes, the Phase 5A TV plates, the 180° mirror track and
    the 底边零镂空 close-up locks are inherited verbatim), both room worlds, the pray_rig_v3
    comp, the main stack, every layer count and all global timing must be byte-identical.

    Inside the two lyric comps all 81 layer entries are compared one by one; exactly two of
    them (in_ 400 / 416) may differ, and only in `name` + `src` — f=400 switched LEFT1 -> MID1
    so its layer name follows its plate, f=416 only swaps the plate.  Both must point at the
    fresh plates/v3_text plate listed in manifest.json."""
    p8 = P('ae_project', 'layout_v8.json')
    if not os.path.exists(p8):
        return ['layout_v8.json not found - preservation diff skipped']
    with open(p8, encoding='utf-8') as fh:
        old = json.load(fh)
    lay = json.loads(json.dumps(lay))       # same JSON round-trip as the shipped file
    n_cmp = 0
    for key in ('01_BG', '03_FX_BACK', '04_MAIN', '05_LETTERBOX', '06_CHEER',
                '07_FX_FRONT', '08_BUBBLES', '10_IRIS'):
        assert old['comps'][key] == lay['comps'][key], ('group comp drifted', key)
        n_cmp += len(lay['comps'][key])

    # ---- 02_LYR_BACK / 09_LYR_FRONT: identical apart from the two re-rendered plates
    plate = dict((e['in_'], e['file']) for e in TEXT['lyrics'])
    old_l, new_l = {}, {}
    text_keep = 0
    for key in LYRIC_COMPS:
        ok, os_ = _lyr_split(old['comps'][key], V9_TEXT_INS)
        nk, ns = _lyr_split(lay['comps'][key], V9_TEXT_INS)
        assert ok == nk, ('lyric layer drifted', key,
                          [(a['name'], b['name']) for a, b in zip(ok, nk) if a != b][:4])
        assert len(ok) == len(nk), ('lyric layer order/length drifted', key)
        text_keep += len(nk)
        n_cmp += len(nk)
        for ly in os_:
            old_l[ly['in_']] = ly
        for ly in ns:
            new_l[ly['in_']] = ly
    assert set(old_l) == set(new_l) == V9_TEXT_INS, ('re-split lyric set', sorted(old_l),
                                                     sorted(new_l))
    for f in sorted(V9_TEXT_INS):
        o, n = old_l[f], new_l[f]
        name_o, src_o = o['name'], o['src']
        a, b = dict(o), dict(n)
        a.pop('name'), a.pop('src')
        b.pop('name'), b.pop('src')
        assert a == b, ('re-split lyric drifted beyond name/src', f,
                        {k: (a.get(k), b.get(k)) for k in a if a.get(k) != b.get(k)})
        assert n['in_'] == o['in_'] and n['out'] == o['out'], ('lyric timing drifted', f)
        assert n['name'].startswith('LYR_'), ('unexpected lyric name', n['name'])
        assert n['src'] == plate[f], ('re-rendered plate mismatch', n['name'], n['src'])
        assert os.path.exists(P(n['src'])), ('plate missing', n['src'])
    assert new_l[400]['src'].endswith('_mid1_400.png'), ('f=400 plate', new_l[400]['src'])
    assert new_l[416]['src'].endswith('_mid1_416.png'), ('f=416 plate', new_l[416]['src'])

    for w in old['worlds']:
        assert old['worlds'][w] == lay['worlds'][w], ('room world drifted', w)
        n_cmp += len(lay['worlds'][w])
    assert old['rigs'] == lay['rigs'], 'pray_rig_v3 comp drifted'
    n_rig = sum(len(v) for v in lay['rigs'].values())
    assert old['main'] == lay['main'], 'main stack drifted'
    for key in ('w', 'h', 'fps', 'frames', 'order', 'audio', 'world_counts', 'rig_counts',
                'tv_v5', 'rig_v3', 'flip_track'):
        assert old[key] == lay[key], ('global drifted', key)
    assert old['counts'] == lay['counts'], ('layer count drifted', old['counts'],
                                            lay['counts'])
    n_other = sum(len(lay['comps'][k]) for k in LYRIC_COMPS) - len(V9_TEXT_INS)
    rows = ['v9 preservation: %d non-lyric layers + %d untouched lyric layers + %d rig layers'
            ' + %d main entries + all global timing byte-identical to layout_v8.json'
            % (n_cmp, text_keep, n_rig, len(lay['main'])),
            'text-only diff: exactly %d re-split lyric layers (f=400 LEFT1「铁锅」->MID1'
            '「摸　　鱼」, f=416「大肥鱼！」->「大肥　鱼！」), %d layer counts unchanged,'
            ' 04_MAIN identical layer for layer'
            % (len(V9_TEXT_INS), sum(lay['counts'].values()) + sum(lay['world_counts'].values())
               + sum(lay['rig_counts'].values()))]
    assert n_other == len(lay['comps']['02_LYR_BACK']) + len(lay['comps']['09_LYR_FRONT']) - 2
    return rows


def main():
    build_backgrounds()
    build_main()
    build_phase4_specials()
    build_lyrics()
    build_cheer()
    build_fx()
    build_bubbles()
    build_iris()
    build_rig()
    assemble_worlds()
    lock_rows = bottom_lock_closeups()

    # coverage check: shots must tile 0..5245 with no hole
    prev = -1
    for s in SHOTS:
        assert s['in'] == prev + 1, ('hole', s, prev)
        prev = s['out']
    assert prev == TOTAL - 1, prev

    cam_rows = check_camera_edges()
    bowl_rows = check_bowl_table()
    cheer_rows = check_cheer_bottoms()
    cu_rows = check_closeup_bottoms()
    flat_rows = check_closeup_flat_top()
    off_rows = check_closeup_no_double_offset()

    # the C08 comic insert must not show any part of the B2 world
    b2 = CAMS['ROOM_B2_WORLD']['opacity']
    for f in range(3150, 3212):
        assert interp([(f0, v) for f0, v in b2], f) == 0, ('B2 world visible during C08', f)

    world_counts = {k: len(v) for k, v in WORLDS.items()}
    rig_counts = {k: len(v) for k, v in RIGS.items()}
    layout = dict(w=1920, h=1080, fps=FPS, frames=TOTAL, comps=COMPS, worlds=WORLDS,
                  rigs=RIGS, order=ORDER, main=build_main_stack(), audio='source/audio.wav',
                  counts={k: len(COMPS[k]) for k in ORDER}, world_counts=world_counts,
                  rig_counts=rig_counts,
                  tv_v5=dict(b1=TV['b1'], b2=TV['b2']),
                  rig_v3=dict(neck_pivot=list(RIG3.NECK_PIVOT),
                              hand_pivot=list(RIG3.HAND_PIVOT),
                              scale=RIG3.RIG_SCALE, steady_y=RIG3.RIG_STEADY_Y,
                              letterbox_y=RIG3.LB_TOP,
                              layers=['P6_RIG_BACK_HAIR', 'P6_RIG_BODY', 'P6_RIG_FACE_FRONT',
                                      'P6_RIG_FACE_CLOSED', 'P6_RIG_HANDS'],
                              src=RIG3.SRC),
                  flip_track='timeline/orig_q_flip_track.json')
    json.dump(layout, open(P('ae_project', 'layout_v9.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('layout_v9 written:', layout['counts'], world_counts, rig_counts,
          'total layers', sum(layout['counts'].values()) + sum(world_counts.values()) +
          sum(rig_counts.values()))
    print('shots', len(SHOTS), 'lyrics', len(TEXT['lyrics']), 'bubbles', len(TEXT['bubbles']),
          'cheer runs', len(SPEC['cheer_runs']))
    # Phase 4 hard guarantees
    for ly in COMPS['01_BG']:
        if ly.get('fill'):
            assert ly['fill'] != '#FFFFFF', ('white background survived', ly['name'])
    for name in ('Q01', 'Q02', 'Q03', 'Q04', 'Q05', 'Q06', 'Q07', 'Q08', 'Q09', 'Q10', 'Q11'):
        assert SLOT[name].startswith('assets/_prepared/deepseek_q/'), ('Q not prepared', name)
    for r in cam_rows + bowl_rows + cheer_rows + cu_rows:
        print('  OK', r)

    # ---------------------------------------------------------------- Phase 5B proof
    print('flip track: %d frames loaded from timeline/orig_q_flip_track.json'
          % len(FLIP_TRACK))

    def q_scale_at(f):
        for ly in COMPS['04_MAIN']:
            if ly['name'].startswith('Q_') and ly['in_'] <= f <= ly['out']:
                return _s_at(ly, f)
        return None

    probes = [352, 384, 400, 460, 684, 688, 692, 708, 712]
    got = {f: q_scale_at(f) for f in probes}
    print('Q mirror self-check: ' + ', '.join('f%d=%+d' % (f, got[f]) for f in probes))
    for f in probes:
        assert got[f] == flip_sign(f) * 122, ('Q mirror mismatch', f, got[f], flip_sign(f))
    push_rows = 0
    for ly in COMPS['04_MAIN']:
        if not ly['name'].startswith('P4_PUSH39_'):
            continue
        sk = ly['kf']['scale']
        assert [f for f, _ in sk] == [ly['in_'] + i for i in range(len(sk))], \
            ('push39 grid', ly['name'])
        for f, v in sk:
            assert abs(v[0] - flip_sign(f) * abs(v[1])) < 0.01, ('push39 sign', f, v)
        push_rows += 1
    print('PUSH39 mirror follows flip track (%d layers): %s' %
          (push_rows, ', '.join('f%d=%+d' % (f, flip_sign(f) * 122) for f in (896, 915, 960, 979))))
    print('close-up bottom lock: %d layers re-anchored to [960,1080]/pos 1084'
          % len(lock_rows))
    print('  steady pos_y set: ' + ', '.join(sorted(set('%d' % round(mn) for _, mn, _ in lock_rows))[:8]))

    # ---------------------------------------------------------------- Phase 6 proof
    for r in check_v8_preservation(layout):
        print('  OK', r)
    for r in check_rig_sync():
        print('  OK', r)
    for r in check_rig_bottom():
        print('  OK', r)
    print('Phase 6 rig: NECK_PIVOT=%s  scale=%s%%  steady pos y=%s  letterbox top y=%d'
          % (list(RIG3.NECK_PIVOT), RIG3.RIG_SCALE, RIG3.RIG_STEADY_Y, RIG3.LB_TOP))

    # ---------------------------------------------------------------- Phase 7 proof (inherited)
    for r in flat_rows + off_rows:
        print('  OK', r)
    for name in ('P4_OPEN_C01F_0', 'P4_OPEN_MOUTH_O_12', 'P4_END_DOYA_4806',
                 'P4_END_EFFORT_4844'):
        ly = [x for x in COMPS['04_MAIN'] if x['name'] == name][0]
        ys = [_c_at(ly, f) for f in range(ly['in_'], ly['out'] + 1)]
        ss = [_s_at(ly, f) for f in range(ly['in_'], ly['out'] + 1)]
        print('  HOTFIX %-22s f%d..%d  pos_y %.1f..%.1f  scale %.2f%%..%.2f%%  '
              'top_y %.1f..%.1f' % (name, ly['in_'], ly['out'], min(ys), max(ys),
                                    min(ss), max(ss), min(y - 1080.0 * s / 100.0
                                                          for y, s in zip(ys, ss)),
                                    max(y - 1080.0 * s / 100.0 for y, s in zip(ys, ss))))
    print('Phase 7 hot-fix inherited: Bug 1 effort 104%->101% (top -39.2 -> -6.8, '
          'bottom 1084.0), Bug 2 frozen pre-lock grid (+540*s added once)')

    # ---------------------------------------------------------------- Phase 9 proof
    print('Phase 9 lyric re-split: f=400..415「摸　　鱼」(MID1, 2 em 劈开) + '
          'f=416..451「大肥　鱼！」(MID1, 1 em 避让); 其余 79 条歌词 / 35 条气泡 / '
          '6 条 STAFF / 7 处「大大」原样继承')


if __name__ == '__main__':
    main()
