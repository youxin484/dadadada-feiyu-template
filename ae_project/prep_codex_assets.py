#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Refresh all 42 Codex RGBA assets into assets/_prepared + ae_project/asset_manifest.json.

Phase-2 rules
-------------
* Source PNGs are already clean native RGBA (verified alpha 0.6-1.2% semi-transparent
  antialiased edge).  They are copied **without any erosion / resize / despill** so the
  original antialiased edges and interior detail survive bit-exact (only a PNG re-encode).
* Only assets that arrive opaque (no real alpha) go through the green/magenta key.
* Q sprites are already anchored (feet y=951, centre x=512 on 1024x1024); they are kept
  at native resolution instead of being rescaled to 840px as in Phase 1.
* Dark-graded room/B1 variants are baked offline from the fitted B1 dark grade so AE does
  not have to stack colour effects on the character.
"""
import os, sys, json, hashlib
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from common import load_rgba, save_rgba, write_json, ROOT as R  # noqa

ASSETS = os.path.join(ROOT, 'assets')
PREP = os.path.join(ASSETS, '_prepared')
PH = os.path.join(ASSETS, '_placeholders')

Q = [(f'Q{i:02d}', f'deepseek_q/{n}') for i, n in enumerate([
    'q_01_cross_deadeye.png', 'q_02_cross_altfoot.png', 'q_03_cross_xd.png',
    'q_04_cross_spiral.png', 'q_05_hands_up.png', 'q_06_hands_flat.png',
    'q_07_hands_up_smile.png', 'q_08_happy_spread.png', 'q_09_heart.png',
    'q_10_pose_cheek.png', 'q_11_flat_sweat.png'], start=1)]
ROOM = [('R01', 'deepseek_room/room_b1_crouch.png'),
        ('R02', 'deepseek_room/room_b1_crouch_happy.png'),
        ('R03', 'deepseek_room/room_b2_sit.png')]
CU = [(f'C{i:02d}', f'deepseek_closeup/{n}') for i, n in enumerate([
    'cu_01_eyes_closed.png', 'cu_02_eyes_open.png', 'cu_03_halfbody_talk.png',
    'cu_04_nee.png', 'cu_05_grin.png', 'cu_06_rant_angry.png', 'cu_07_rant_smug.png',
    'cu_08_fly_ask.png', 'cu_09_doya.png', 'cu_10_effort.png'], start=1)]
FULL = [('F01', 'deepseek_full/full_fly_open.png'), ('F02', 'deepseek_full/full_fly_blink.png'),
        ('F03', 'deepseek_full/full_pray_open.png'), ('F04', 'deepseek_full/full_pray_closed.png'),
        ('F05', 'deepseek_full/full_pray_smile.png')]
CHEER = [('claude', 'cheer_squad/cheer_claude_a.png', 'cheer_squad/cheer_claude_b.png'),
         ('gemini', 'cheer_squad/cheer_gemini_a.png', 'cheer_squad/cheer_gemini_b.png'),
         ('chatgpt', 'cheer_squad/cheer_chatgpt_a.png', 'cheer_squad/cheer_chatgpt_b.png'),
         ('minimax', 'cheer_squad/cheer_minimax_a.png', 'cheer_squad/cheer_minimax_b.png')]
FX = [('W01', 'deepseek_whale_fx/fx_chibi_whale.png'),
      ('W02', 'deepseek_whale_fx/fx_whale_halo.png'),
      ('W03', 'deepseek_whale_fx/fx_bubble_sparkle.png'),
      ('W04', 'deepseek_whale_fx/fx_rice_bowl.png'),
      ('W05', 'deepseek_whale_fx/fx_empty_bowl.png')]

EXPECT = {'q': (1024, 1024), 'room': (1024, 1024), 'closeup': (1920, 1080),
          'full': (1920, 1080), 'cheer': (768, 768), 'fx': (512, 512)}


def has_alpha(im):
    a = np.array(im.convert('RGBA'))[..., 3]
    return a.min() < 250


def green_to_alpha(im):
    a = np.array(im.convert('RGBA')).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = (g > 150) & (g > r * 1.35) & (g > b * 1.35)
    magenta = (r > 150) & (b > 150) & (g < r * 0.65)
    if green.mean() < 0.02 and magenta.mean() < 0.02:
        return im.convert('RGBA')
    alpha = np.where(green | magenta, 0, 255).astype(np.uint8)
    a[..., 1] = np.where(green, np.minimum(a[..., 1], (a[..., 0] + a[..., 2]) / 2), a[..., 1])
    a[..., 0] = np.where(magenta, np.minimum(a[..., 0], (a[..., 1] + a[..., 2]) / 2), a[..., 0])
    a[..., 2] = np.where(magenta, np.minimum(a[..., 2], (a[..., 1] + a[..., 0]) / 2), a[..., 2])
    a[..., 3] = alpha
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()[:16]


def prep(slot, relpath, cat):
    src = os.path.join(ASSETS, relpath.replace('/', os.sep))
    dst_rel = 'assets/_prepared/' + relpath
    dst = os.path.join(ROOT, dst_rel.replace('/', os.sep))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(src):
        raise SystemExit('MISSING SOURCE ' + src)
    im = Image.open(src)
    native_rgba = im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info)
    if not (native_rgba and has_alpha(im)):
        im = green_to_alpha(im)
        keyed = True
    else:
        im = im.convert('RGBA')
        keyed = False
    w, h = im.size
    tw, th = EXPECT[cat]
    resized = False
    if (w, h) != (tw, th):
        # pad on transparent canvas instead of rescaling whenever possible
        if w <= tw and h <= th:
            canvas = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
            canvas.alpha_composite(im, ((tw - w) // 2, (th - h) // 2))
            im = canvas
        else:
            im = im.resize((tw, th), Image.LANCZOS)
            resized = True
    im.save(dst)
    a = np.array(im)[..., 3]
    ys, xs = np.where(a > 8)
    info = dict(slot=slot, src=relpath, out=dst_rel, size=list(im.size),
                native_rgba=native_rgba, color_keyed=keyed, resized=resized,
                alpha_bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                opaque_pct=round(float((a > 200).mean() * 100), 2),
                semi_pct=round(float(((a > 8) & (a < 200)).mean() * 100), 3),
                sha=sha(dst), bytes=os.path.getsize(dst))
    return dst_rel, info


def apply_grade(rgba, ab):
    out = rgba.astype(np.float32).copy()
    for c, (a, b) in enumerate(ab):
        out[..., c] = np.clip(a * out[..., c] + b, 0, 255)
    out[..., 3] = rgba[..., 3]
    return out.astype(np.uint8)


def main():
    os.makedirs(PREP, exist_ok=True)
    slots = {}
    status = {}
    report = []
    for aid, rp in Q:
        p_, info = prep(aid, rp, 'q')
        slots[aid] = dict(path=p_, kind='q', anchor=[512, 950]); status[aid] = 'codex'; report.append(info)
    for aid, rp in ROOM:
        p_, info = prep(aid, rp, 'room')
        slots[aid] = dict(path=p_, kind='room'); status[aid] = 'codex'; report.append(info)
    for aid, rp in CU:
        p_, info = prep(aid, rp, 'closeup')
        slots[aid] = dict(path=p_, kind='closeup'); status[aid] = 'codex'; report.append(info)
    for aid, rp in FULL:
        p_, info = prep(aid, rp, 'full')
        slots[aid] = dict(path=p_, kind='full'); status[aid] = 'codex'; report.append(info)
    cheer = {}
    for cid, ra, rb in CHEER:
        pa, ia = prep(cid + '_A', ra, 'cheer')
        pb, ib = prep(cid + '_B', rb, 'cheer')
        cheer[cid] = dict(A=pa, B=pb, status=['codex', 'codex'])
        status[cid + '_A'] = 'codex'; status[cid + '_B'] = 'codex'
        report += [ia, ib]
    fx = {}
    for aid, rp in FX:
        p_, info = prep(aid, rp, 'fx')
        fx[aid] = p_; status[aid] = 'codex'; report.append(info)

    # ---- baked dark variants for the B1 dark beat (977-1223) -------------------
    grade = None
    gpath = os.path.join(ROOT, 'plates', 'grade_b1.json')
    if os.path.exists(gpath):
        grade = json.load(open(gpath, encoding='utf-8'))['linear']
    variants = {}
    if grade:
        for slot, outname in (('R01', 'room_b1_crouch_dark.png'),):
            src = os.path.join(ROOT, slots[slot]['path'].replace('/', os.sep))
            out = os.path.join(ASSETS, '_prepared', 'deepseek_room', outname)
            save_rgba(apply_grade(load_rgba(src), grade), out)
            variants['R01_dark'] = 'assets/_prepared/deepseek_room/' + outname
        src = os.path.join(ROOT, fx['W05'].replace('/', os.sep))
        out = os.path.join(ASSETS, '_prepared', 'deepseek_whale_fx', 'fx_empty_bowl_dark.png')
        save_rgba(apply_grade(load_rgba(src), grade), out)
        variants['W05_dark'] = 'assets/_prepared/deepseek_whale_fx/fx_empty_bowl_dark.png'

    manifest = dict(root=ROOT, slots=slots, cheer=cheer, fx=fx, variants=variants,
                    status=status, count=len(slots) + len(cheer) * 2 + len(fx),
                    note='42 native-RGBA Codex assets, copied without erosion/rescale; '
                         'placeholders=0')
    write_json(manifest, os.path.join(ROOT, 'ae_project', 'asset_manifest.json'))
    write_json(dict(assets=report, variants=variants,
                    counts=dict(q=len(Q), room=len(ROOM), closeup=len(CU), full=len(FULL),
                                cheer=len(CHEER) * 2, fx=len(FX),
                                total=len(Q) + len(ROOM) + len(CU) + len(FULL) + len(CHEER) * 2 + len(FX))),
               os.path.join(ASSETS, '_prepared', '_prep_report.json'))
    keyed = [r['slot'] for r in report if r['color_keyed']]
    resized = [r['slot'] for r in report if r['resized']]
    print('assets prepared:', len(report), 'total slots:', manifest['count'])
    print('color keyed:', keyed or 'none', '| rescaled:', resized or 'none')
    print('variants:', variants)
    print('semi-alpha range: %.2f%% .. %.2f%%' % (min(r['semi_pct'] for r in report),
                                                  max(r['semi_pct'] for r in report)))


if __name__ == '__main__':
    main()
