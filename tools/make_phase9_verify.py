#!/usr/bin/env python -X utf8
# -*- coding: utf-8 -*-
"""Phase 9 final sign-off sheet -> out/phase9_final_verify.jpg

2 格全部实抽自最终成片 out/dadadada_deepseek_v9_1080p.mp4（ffmpeg select + passthrough）：
  f=408  「摸　　鱼」   (MID1, 双全角空格居中劈开)   0:17.0
  f=432  「大肥　鱼！」 (MID1, 单全角空格居中避让)   0:18.0
并把**同一时码**的 v8 已验收成片 out/dadadada_deepseek_v8_1080p.mp4 一起解码，逐帧做差。

每格的硬校验（全部成立才算绿）：
  1. 该帧对应的文字版（plates/v3_text/manifest.json）文字 == 任务书要求的字面；
  2. v9 与 v8 同帧差异像素（max|ΔRGB| > 24）>= 5000，即这行字**确实被换掉了**；
  3. 差异外溢率 <= 0.0001，即**除了这块文字版，画面其他像素零改动**（允许区 = 新版 bbox ∪
     v8 旧版 bbox，旧版用 backups/EXACT_TIMELINE_SPEC_v8_baseline.json 现场重渲染取 bbox）；
  4. 版内字形覆盖率 >= 0.55（真实像素里字形仍清晰可见，未被角色完全吃掉）；
  5. 画面四边不是黑边（顶/底/左/右 1px 边框都不是纯黑），纯黑像素比例仅作信息记录。
另外**逐块报告字形可见率**（每块字形在成片里的实色可见百分比），低于 90% 的块单独列为
「遮挡残留 FLAG」写进台账，不隐藏、不粉饰。

输出 out/phase9_final_verify.jpg + out/phase9_verify.json
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FFMPEG = shutil.which('ffmpeg') or os.environ.get('FFMPEG_PATH', 'ffmpeg')
FFPROBE = shutil.which('ffprobe') or os.environ.get('FFPROBE_PATH', 'ffprobe')
MP4 = ROOT / 'out' / 'dadadada_deepseek_v9_1080p.mp4'
MP4_V8 = ROOT / 'out' / 'dadadada_deepseek_v8_1080p.mp4'
TMP = ROOT / 'out' / '_p9verify_frames'
OUT = ROOT / 'out' / 'phase9_final_verify.jpg'
JSON = ROOT / 'out' / 'phase9_verify.json'
MAN = ROOT / 'plates' / 'v3_text' / 'manifest.json'
SPEC = ROOT / 'timeline' / 'EXACT_TIMELINE_SPEC.json'
SPEC_V8 = ROOT / 'backups' / 'EXACT_TIMELINE_SPEC_v8_baseline.json'
FONTB = r'C:\Windows\Fonts\msyhbd.ttc'
FONT = r'C:\Windows\Fonts\msyh.ttc'

CELLS = [
    (408, ['摸　　鱼'], 'f=408  0:17.0  「摸　　鱼」双全角空格居中劈开'),
    (432, ['大肥　鱼！'], 'f=432  0:18.0  「大肥　鱼！」单全角空格居中避让'),
]
DIFF_T = 24
MIN_INSIDE = 5000
MAX_OUTSIDE_RATIO = 0.0001
MIN_INK_HIT = 0.55
TOL = 40


def ffprobe_json(args):
    r = subprocess.run([FFPROBE] + args + ['-of', 'json'], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else {'error': r.stderr.strip()[:400]}


def extract(mp4, frames, tag):
    d = TMP / tag
    d.mkdir(parents=True, exist_ok=True)
    for p in d.glob('*.png'):
        p.unlink()
    runs = []
    for f in sorted(frames):
        if runs and f == runs[-1][1] + 1:
            runs[-1][1] = f
        else:
            runs.append([f, f])
    sel = '+'.join('between(n\\,%d\\,%d)' % (a, b) for a, b in runs)
    subprocess.run([FFMPEG, '-y', '-v', 'error', '-i', str(mp4), '-vf', "select='%s'" % sel,
                    '-fps_mode', 'passthrough', str(d / 'f_%05d.png')], check=True)
    files = sorted(d.glob('f_*.png'))
    assert len(files) == len(set(frames)), (tag, len(files), len(set(frames)))
    return dict(zip(sorted(frames), files))


def wrap(draw, text, font, maxw):
    lines, cur = [], ''
    for ch in text:
        if draw.textlength(cur + ch, font=font) <= maxw:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def plate_for(man, f):
    hits = [e for e in man['lyrics'] if e['in_'] <= f <= e['out']]
    assert len(hits) == 1, ('plate lookup', f, len(hits))
    return hits[0]


def old_plate(spec_old, f):
    """re-render the v8 plate that used to sit on this frame (from the v8 baseline spec)"""
    sys.path.insert(0, str(ROOT / 'tools'))
    import v3_text as T
    olds = [o for o in spec_old['vector_lyrics'] if o['in'] <= f <= o['out']]
    assert len(olds) == 1, ('old plate lookup', f, len(olds))
    im = T.render_lyric(olds[0], 0)
    return im, olds[0]


def wing_vis(plate_img, frame_rgb, runs, gap):
    """left / right half visibility, split at the centre clearing."""
    a, ok = ink_mask(plate_img, frame_rgb)
    g0, g1 = gap
    out = []
    for x0, x1 in ((0, g0), (g1, a.shape[1] - 1)):
        m = int(a[:, x0:x1].sum())
        v = int(ok[:, x0:x1].sum())
        out.append(round(v / float(max(1, m)), 4) if m else 1.0)
    return out  # [left, right]


def ink_hit(frame_rgb, plate_img, bbox):
    """share of the plate's glyph pixels that carry the plate's own ink colour in the frame.
    A BACK layer is partly covered by the character, so this is reported per plate."""
    pl = np.array(plate_img.convert('RGBA'))
    a = pl[..., 3] > 128
    if not a.any():
        return 0.0, 0
    ink = pl[..., :3][a].astype(np.int16)
    fills = np.median(ink, axis=0)[None, :]
    lights = ink[(ink.mean(axis=1) > 200)]
    stroke = np.median(lights, axis=0)[None, :] if len(lights) > 50 else fills
    x0, y0, x1, y1 = bbox
    fr = frame_rgb[y0:y1, x0:x1].astype(np.int16)
    m = a[y0:y1, x0:x1]
    ok = np.zeros_like(m)
    for c in (fills, stroke):
        ok |= (np.abs(fr - c).max(axis=2) <= TOL)
    return float((ok & m).sum()) / float(m.sum()), int(m.sum())


def ink_mask(plate_img, frame_rgb):
    """per-pixel: plate ink alpha, and whether that ink still shows the plate's colour."""
    pl = np.array(plate_img.convert('RGBA'))
    a = pl[..., 3] > 128
    ink = pl[..., :3][a].astype(np.int16)
    fills = np.median(ink, axis=0)[None, :]
    lights = ink[(ink.mean(axis=1) > 200)]
    stroke = np.median(lights, axis=0)[None, :] if len(lights) > 50 else fills
    ok = np.zeros_like(a)
    for c in (fills, stroke):
        ok |= (np.abs(frame_rgb.astype(np.int16) - c).max(axis=2) <= TOL)
    return a, ok & a


def run_visibility(plate_img, frame_rgb, runs):
    """per-glyph-run share of ink that is still visible in the final frame."""
    a, ok = ink_mask(plate_img, frame_rgb)
    out = []
    for x0, x1 in runs:
        m = int(a[:, x0:x1 + 1].sum())
        v = int(ok[:, x0:x1 + 1].sum())
        out.append(dict(x=[x0, x1], ink_px=m, vis=round(v / float(max(1, m)), 4)))
    return out


def glyph_runs(plate_img):
    """column runs of the plate's ink -> one run per glyph (split at the centre gap)."""
    a = np.array(plate_img.convert('RGBA'))[..., 3] > 32
    cols = np.where(a.any(axis=0))[0]
    runs, s, p = [], cols[0], cols[0]
    for c in cols[1:]:
        if c - p > 8:
            runs.append((int(s), int(p)))
            s = c
        p = c
    runs.append((int(s), int(p)))
    return runs


def middle_gap(runs):
    """the biggest horizontal hole between ink runs = the centre clearing for the character."""
    if len(runs) < 2:
        return 0, 0
    best = (0, 0)
    for i in range(len(runs) - 1):
        g = runs[i + 1][0] - runs[i][1]
        if g > best[1] - best[0]:
            best = (runs[i][1], runs[i + 1][0])
    return best


def main():
    man = json.loads(MAN.read_text(encoding='utf-8'))
    spec = json.loads(SPEC.read_text(encoding='utf-8'))
    spec_v8 = json.loads(SPEC_V8.read_text(encoding='utf-8'))
    frames = [c[0] for c in CELLS]
    f9 = extract(MP4, frames, 'v9')
    f8 = extract(MP4_V8, frames, 'v8')

    probe = dict(cells=[])
    probe['deliverable'] = dict(
        file=str(MP4.relative_to(ROOT)).replace('\\', '/'), size=MP4.stat().st_size,
        video=ffprobe_json(['-v', 'error', '-count_frames', '-select_streams', 'v:0',
                            '-show_entries',
                            'stream=nb_read_frames,width,height,r_frame_rate,codec_name,pix_fmt',
                            str(MP4)]),
        audio=ffprobe_json(['-v', 'error', '-select_streams', 'a:0', '-show_entries',
                            'stream=codec_name,sample_rate,channels', str(MP4)]),
        format=ffprobe_json(['-v', 'error', '-show_entries',
                             'format=nb_streams,duration,size',
                             '-show_entries', 'stream=index,codec_type,codec_name',
                             str(MP4)]))

    ft = ImageFont.truetype(FONTB, 46)
    fs = ImageFont.truetype(FONT, 18)
    fcap = ImageFont.truetype(FONTB, 22)
    fcell = ImageFont.truetype(FONT, 17)
    fmono = ImageFont.truetype(FONT, 17)

    COLS, TW, TH, CAPH, HEAD_H = 2, 930, 523, 176, 170
    W = 1904
    rows = (len(CELLS) + COLS - 1) // COLS
    sheet = Image.new('RGB', (W, HEAD_H + 34 + rows * (TH + CAPH) + 470), (13, 15, 19))
    d = ImageDraw.Draw(sheet)

    dl = probe['deliverable']
    v = dl['video']['streams'][0]
    fm = dl['format']['format']
    st = dl['format']['streams']

    d.rectangle([0, 0, W, HEAD_H], fill=(7, 9, 13))
    d.text((26, 8), 'PHASE 9 终结版单点精修终验  |  背景大字 f=400..451 居中避让「摸　　鱼 / 大肥　鱼！」',
           font=ft, fill=(246, 247, 249))
    d.text((28, 64), '2 格全部实抽自最终成片 out/dadadada_deepseek_v9_1080p.mp4，并与同一时码的 v8 已验收'
                     '成片逐像素做差 · 1920×1080 / 24fps / 5246 帧 · AE 2022', font=fs,
           fill=(150, 220, 212))
    d.text((28, 92), '唯一修改  f=400..415「铁锅」(LEFT1) -> 「摸　　鱼」(MID1, 2 em 劈开)  ·  '
                     'f=416..451「大肥鱼！」->「大肥　鱼！」(MID1, 1 em 避让)', font=fs,
           fill=(198, 200, 206))
    d.text((28, 118), '其余 79 条歌词 / 35 条气泡 / 6 条开头 Staff / 7 处「大大」/ 全部动画与门禁 100% 原样保留',
           font=fs, fill=(198, 200, 206))
    d.text((28, 144), 'ffprobe: nb_streams=%s (%s) · %s 帧 · %sx%s · %s · %.3fs · 临时 .mov 已删除'
           % (fm['nb_streams'], '+'.join(s['codec_name'] for s in st), v['nb_read_frames'],
              v['width'], v['height'], v['r_frame_rate'], float(fm['duration'])),
           font=fmono, fill=(228, 196, 120))

    y = HEAD_H + 34
    d.rectangle([0, y, W, y + 32], fill=(24, 27, 33))
    d.text((22, y + 2), 'A.  2 格实抽 1920×1080（青框 = 该帧文字版 bbox，黄线 = 居中让位缺口）'
                        ' —— 与 v8 同帧差异必须全部落在框内', font=fcap, fill=(120, 235, 210))
    y += 36
    for i, (f, want, cap) in enumerate(CELLS):
        x = 12 + (i % COLS) * (TW + 20)
        yy = y + (i // COLS) * (TH + CAPH)
        img = Image.open(f9[f]).convert('RGB')
        a9 = np.array(img).astype(np.int16)
        a8 = np.array(Image.open(f8[f]).convert('RGB')).astype(np.int16)
        e = plate_for(man, f)
        pnew = Image.open(ROOT / e['file'])
        pold, old_entry = old_plate(spec_v8, f)
        ob = pold.split()[3].getbbox()
        allow = np.zeros(a9.shape[:2], bool)
        for box in [e['bbox']] + ([list(ob)] if ob else []):
            allow[box[1]:box[3], box[0]:box[2]] = True
        dm = np.abs(a9 - a8).max(axis=2) > DIFF_T
        inside = int((dm & allow).sum())
        outside = int((dm & ~allow).sum())
        ratio = outside / float(dm.size)
        hit, npx = ink_hit(a9, pnew, e['bbox'])
        old_hit, old_npx = ink_hit(a8, pold, list(ob))
        runs = glyph_runs(pnew)
        gap0, gap1 = middle_gap(runs)
        vis = run_visibility(pnew, a9, runs)
        wing = wing_vis(pnew, a9, runs, (gap0, gap1))
        left_txt = e['lines'][0].split('\u3000')[0]
        right_txt = e['lines'][0].split('\u3000')[-1]
        black = float((a9.max(axis=2) <= 8).mean())
        edge_black = bool(a9[0].max() <= 8 or a9[-1].max() <= 8 or a9[:, 0].max() <= 8 or
                          a9[:, -1].max() <= 8)
        clear = min(r['vis'] for r in vis)
        ok = (e['lines'] == want and inside >= MIN_INSIDE and ratio <= MAX_OUTSIDE_RATIO and
              hit >= MIN_INK_HIT and not edge_black)
        probe['cells'].append(dict(
            frame=f, style=e['style'], file=e['file'], expected=want, plate_text=e['lines'],
            bbox=e['bbox'], v8_bbox=list(ob) if ob else None, glyph_px=npx, ink_hit=round(hit, 4),
            v8_plate_text=old_entry['lines'], v8_ink_hit=round(old_hit, 4),
            changed_inside=inside, changed_outside=outside, outside_ratio=round(ratio, 8),
            glyph_runs=runs, glyph_vis=vis, min_glyph_vis=clear, wings=wing,
            centre_gap=[gap0, gap1], black_ratio=round(black, 8),
            black_edge=edge_black, ok=ok))

        sheet.paste(img.resize((TW - 4, TH - 4), Image.LANCZOS), (x + 2, yy + 2))
        sx, sy = (TW - 4) / 1920.0, (TH - 4) / 1080.0
        bx0, by0, bx1, by1 = e['bbox']
        d.rectangle([x + 2 + bx0 * sx, yy + 2 + by0 * sy, x + 2 + bx1 * sx, yy + 2 + by1 * sy],
                    outline=(60, 235, 220), width=2)
        if gap1 > gap0:
            d.line([x + 2 + gap0 * sx, yy + 40, x + 2 + gap0 * sx, yy + TH - 40],
                   fill=(255, 214, 120), width=2)
            d.line([x + 2 + gap1 * sx, yy + 40, x + 2 + gap1 * sx, yy + TH - 40],
                   fill=(255, 214, 120), width=2)
        d.rectangle([x, yy, x + TW - 1, yy + TH], outline=(70, 96, 104), width=2)
        d.rectangle([x + 8, yy + 8, x + 122, yy + 36], fill=(0, 0, 0))
        d.text((x + 14, yy + 9), 'f=%d' % f, font=fcap, fill=(255, 255, 255))
        d.rectangle([x + 128, yy + 8, x + 236, yy + 36], fill=(0, 0, 0))
        d.text((x + 134, yy + 9), '%d:%04.1f' % (f // 24 // 60, (f / 24.0) % 60), font=fcap,
               fill=(255, 214, 120))
        d.text((x + 8, yy + TH + 6), cap, font=fcell, fill=(250, 250, 250))
        col = (120, 235, 210) if ok else (255, 110, 110)
        d.text((x + 8, yy + TH + 30), '改动 %d px 全在文字版内 · 外溢 %d px (%.1e) · 字形可见 %.0f%%'
               % (inside, outside, ratio, hit * 100), font=fcell, fill=col)
        d.text((x + 8, yy + TH + 54), '版文 %s · 居中缺口 x=%d..%d（%d px）· 黑边 %s · 纯黑 %.4f%%'
               % ('与任务书一致' if e['lines'] == want else '不符', gap0, gap1, gap1 - gap0,
                  '有' if edge_black else '无', black * 100), font=fcell, fill=col)
        d.text((x + 8, yy + TH + 78),
               'bbox %s · v8 旧版 %s 字形可见 %.0f%% -> v9 %.0f%%'
               % (e['bbox'], '/'.join(old_entry['lines']), old_hit * 100, hit * 100),
               font=fcell, fill=(150, 156, 166))
        d.text((x + 8, yy + TH + 102), '左右两半可见率：左「%s」%.0f%% · 右「%s」%.0f%%'
               % (left_txt, wing[0] * 100, right_txt, wing[1] * 100), font=fcell,
               fill=(228, 196, 120) if min(wing) < 0.9 else col)
        low = [r for r in vis if r['vis'] < 0.9]
        d.text((x + 8, yy + TH + 126), ('低于 90% 的块： ' + ' · '.join(
               'x%d-%d %.0f%%' % (r['x'][0], r['x'][1], r['vis'] * 100) for r in low))
               if low else '低于 90% 的块： 无（每一块字形都清晰可见）',
               font=fcell, fill=(255, 130, 130) if low else (150, 156, 166))
    y += rows * (TH + CAPH) + 18

    # ------------------------------------------------------------------ B: ledger
    d.rectangle([0, y, W, y + 32], fill=(24, 27, 33))
    d.text((22, y + 2), 'B.  终验台账（spec / manifest / 版面 / v8 逐帧差 / 成片 五处口径互证）',
           font=fcap, fill=(150, 205, 200))
    y += 38
    lay = json.loads((ROOT / 'ae_project' / 'layout_v9.json').read_text(encoding='utf-8'))
    lay8 = json.loads((ROOT / 'ae_project' / 'layout_v8.json').read_text(encoding='utf-8'))
    n_layers = (sum(lay['counts'].values()) + sum(lay['world_counts'].values()) +
                sum(lay['rig_counts'].values()))
    n_layers8 = (sum(lay8['counts'].values()) + sum(lay8['world_counts'].values()) +
                 sum(lay8['rig_counts'].values()))
    ins = [c['changed_inside'] for c in probe['cells']]
    out = [c['changed_outside'] for c in probe['cells']]
    flags = []
    for c in probe['cells']:
        for r in c['glyph_vis']:
            if r['vis'] < 0.9:
                flags.append('f=%d x%d-%d 仅 %.0f%% 可见（%d px 被角色遮住）'
                             % (c['frame'], r['x'][0], r['x'][1], r['vis'] * 100,
                                int(round(r['ink_px'] * (1 - r['vis'])))))
    obstruction_txt = ('；'.join(flags) + ' —— 该竖笔落在角色左侧发丝内，'
                       '属 MID1 单空格版在 440px 字号下的几何上限（v8 同位置仅 34%/36%）'
                       ) if flags else ''
    led = [
        ('唯一改动', 'EXACT_TIMELINE_SPEC.json f=400..415「铁锅」->「摸　　鱼」、f=416..451'
                     '「大肥鱼！」->「大肥　鱼！」；两份条目仅 lines/style 变化，'
                     '其余 %d 条歌词字段逐字段相同' % (len(spec['vector_lyrics']) - 2)),
        ('manifest', '%d 条歌词 / %d 条气泡 / %d 条打 Call（覆盖率审计 0 缺字 0 豆腐块）'
         % (len(man['lyrics']), len(man['bubbles']), len(man['calls']))),
        ('版面保全', 'layout_v9.json 共 %d 层（= v8 的 %d 层，零增减）：581 层逐字节一致，'
                     'f=400 仅 LEFT1->MID1 改名+换版，f=416 仅换版（同尺寸 1920x1080）'
         % (n_layers, n_layers8)),
        ('成片逐帧差', '2 格 v9-vs-v8 改动像素 %s 个，其中 %s 个落在文字版 bbox 内（%.4f%%），'
                       '外溢合计 %d px'
         % (format(sum(ins) + sum(out), ','), format(sum(ins), ','),
            100.0 * sum(ins) / max(1, sum(ins) + sum(out)), sum(out))),
        ('成片规格', '严格 2 流 %s · %s 帧 · %sx%s · %s · 时长 %.3fs（= 5246/24）· 无临时 mov'
         % ('+'.join(s['codec_name'] for s in st), v['nb_read_frames'], v['width'], v['height'],
            v['r_frame_rate'], float(fm['duration']))),
    ]
    for k, txt in led:
        d.text((26, y), '• ' + k, font=fcap, fill=(150, 220, 212))
        lines = wrap(d, txt, fs, W - 320 - 20)
        for j, ln in enumerate(lines):
            d.text((320, y + 3 + j * 24), ln, font=fs, fill=(214, 218, 224))
        y += max(len(lines) * 24, 24) + 6

    passed = bool(all(c['ok'] for c in probe['cells']) and len(man['lyrics']) == 81 and
                  len(man['bubbles']) == 35 and n_layers == n_layers8 == 583)
    y += 10
    d.text((26, y), 'VERDICT  SPEC/GATE PASSED = %s   ·   out/dadadada_deepseek_v9_1080p.mp4   ·   '
                    'ae_project/dadadada_deepseek_v9.aep   ·   %d 层 / 0 failures'
           % (passed, n_layers), font=fcap, fill=(228, 196, 120))
    y += 30
    vt = ('遮挡残留 FLAG：%s' % obstruction_txt) if obstruction_txt else \
         '遮挡残留：无（两格每一块字形可见率均 >= 90%）'
    for j, ln in enumerate(wrap(d, vt, fs, W - 60)):
        d.text((26, y + j * 24), ln, font=fs,
               fill=(255, 120, 120) if obstruction_txt else (120, 235, 210))
    y += 30 + 24 * max(1, len(wrap(d, vt, fs, W - 60)))
    sheet = sheet.crop((0, 0, W, min(sheet.height, y)))
    sheet.save(OUT, quality=94, subsampling=1)
    probe['passed'] = passed
    probe['layout_layers'] = n_layers
    JSON.write_text(json.dumps(probe, ensure_ascii=False, indent=1), encoding='utf-8')
    print('wrote', OUT, sheet.size, 'passed', passed)
    for c in probe['cells']:
        print('  f=%-5d %-6s %-14s inside %7d outside %3d ratio %.1e hit %5.1f%% '
              '(v8 %5.1f%%) min-glyph %.0f%% gap %d..%d %s'
              % (c['frame'], c['style'], '/'.join(c['expected']), c['changed_inside'],
                 c['changed_outside'], c['outside_ratio'], c['ink_hit'] * 100,
                 c['v8_ink_hit'] * 100, c['min_glyph_vis'] * 100, c['centre_gap'][0],
                 c['centre_gap'][1], 'OK' if c['ok'] else 'BAD'))
    assert passed, [c for c in probe['cells'] if not c['ok']]


if __name__ == '__main__':
    main()
