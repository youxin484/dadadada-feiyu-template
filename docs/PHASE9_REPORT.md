# PHASE 9 终结版 · 单点精修报告（`dadadada_deepseek_v9`）

> 范围锁定：v8 全部已验收成果与硬门禁 100% 保留，只改 `f=400..451` 这一处背景大字。
> 产出：`ae_project/dadadada_deepseek_v9.aep` + `out/dadadada_deepseek_v9_1080p.mp4` + `out/phase9_final_verify.jpg`

## 1. 唯一修改（`timeline/EXACT_TIMELINE_SPEC.json` -> `vector_lyrics`）

| 帧段 | v8 | v9 |
|---|---|---|
| f=400..415 | `LEFT1` `["铁锅"]` | `MID1` `["摸　　鱼"]`（双全角空格居中劈开） |
| f=416..451 | `MID1` `["大肥鱼！"]` | `MID1` `["大肥　鱼！"]`（单全角空格居中避让） |

结构化比对：除这 2 条外，spec 其余字段（79 条歌词 / 35 条气泡 / 18 条 cheer_runs / shots / meta）逐字段相同。

## 2. 文字版重建（`tools/v3_text.py`）

* `font audit ok: 259 unique chars, families {'sc': 249, 'jp': 8}` —— 0 缺字、0 豆腐块。
* `plates 81 bubbles 35 calls 10`（126 张 PNG）。
* 126 张版逐张 SHA-256 对照：124 张逐字节不变；`v3l_011_mid1_416.png` 重渲染；`v3l_010_mid1_400.png` 新增（旧的 `v3l_010_left1_400.png` 已删除，无孤儿引用）。

## 3. 版面保全（`tools/build_layout_v9.py`）

`layout_v9.json`：583 层，与 `layout_v8.json` 完全同构（layer counts 零增减）。

* 571 个非歌词层 + 79 个未改动歌词层 + 10 个 rig 层 + 14 个 main 条目 + 全部 global（w/h/fps/frames/order/audio/counts/world_counts/rig_counts/tv_v5/rig_v3/flip_track）逐字节一致 = **581 层一致**。
* 唯一 JSON 差异：`02_LYR_BACK.LYR_LEFT1_400` -> `LYR_MID1_400`（`src` 换成新 `_mid1_400.png`，transform/timing 未变）。
* `LYR_MID1_416` 的 JSON 完全没有变化（同名同尺寸 `v3l_011_mid1_416.png`，仅版内容重渲染）。
* 全部继承硬门禁仍然通过：3:22 顶边零切、0:00/3:20 无双倍偏移、Phase 5A TV 版、180° 镜像轨、底边零镂空、RIG 颈部同框、chevron/气泡/IRIS 计数。

## 4. AE 装配与渲染

* `AfterFX.exe -r ae_project/build_dadadada_aep_v9.jsx` -> `dadadada_deepseek_v9.aep`（6,856,062 B，74.4 s，`layers built 583 failures 0`，`main comp layers=15`）。
* `aerender`：comp `Dadadada_DeepSeek_v9_Main`，0..5245，ProRes 422 临时 `.mov` 3,165,763,252 B，159.8 s，exit 0。
* 封装：`ffmpeg -i tmp.mov -i source/audio.wav -map 0:v:0 -map 1:a:0 -dn -map_metadata -1 -c:v libx264 -crf 16 -preset medium -pix_fmt yuv420p -r 24 -c:a aac -b:a 192k -movflags +faststart -shortest` -> **`out/dadadada_deepseek_v9_1080p.mp4`（131,272,929 B）**，临时 `.mov` 已删除。

ffprobe 硬断言（脚本自动 + 独立复核）：

```
nb_streams=2 : 0=video/h264 1920x1080 24/1 nb_read_frames=5246 | 1=audio/aac 48000Hz 2ch
duration=218.583333 s (= 5246/24)   size=131,272,929 B
```

## 5. 成片实抽终验（`out/phase9_final_verify.jpg`，2 格）

| 帧 | 版文 | v8 同帧差异 | 外溢 | 字形可见（v8 -> v9） | 左/右半 |
|---|---|---|---|---|---|
| f=408 | `摸　　鱼` | 270,054 px（全在版内） | 62 px (3.0e-05) | 85.4% -> **98.1%** | 摸 98% / 鱼 98% |
| f=432 | `大肥　鱼！` | 269,038 px（全在版内） | 20 px (9.7e-06) | 70.6% -> **85.8%** | 大肥 78% / 鱼！ 98% |

两格均：无黑边（四边 1px 非纯黑）、无异常黑块/杂点（外溢合计仅 82 px）、缺口两侧干净避开居中人物。

**需要如实说明的一点（遮挡残留）**：f=416..451 的「肥」右竖笔（x=646..869）仍有 **45%** 被角色左侧发丝压住。
原因是几何上限：`MID1` 单全角空格版在 440px 字号下 5 个字格已顶满 `max_w=1820`，空格无法再被拉宽，
左半「大肥」右缘固定在 x=869，而角色发丝左缘约在 x=646。相比 v8（「肥」仅 34%、「鱼」仅 36% 可见）已明显改善，
但要 100% 清空需再动一次版式（例如把该段拆成左右两块独立的翼侧版，或改用更小字号的翼侧排法）——
那已超出本次「单点唯一修改」的锁定范围，故未擅自执行。

## 6. 全片一致性抽查（v8 vs v9）

抽 14 帧逐像素比对：f=0/100/200/300/352/1000/2000/3000/4000/5000/5245 **完全一致（max|Δ|=0）**；
仅改动区两侧的 f=398、f=452、f=460 出现 max|Δ|=13..19、平均 0.02~0.25 灰阶的编码器参考帧残留（x264 参考链），
内容层面无任何改动。

## 7. 交付物

```
ae_project/dadadada_deepseek_v9.aep              6,856,062 B   583 层 / 0 failures
out/dadadada_deepseek_v9_1080p.mp4             131,272,929 B   2 流 / 5246 帧 / 1920x1080 / 24fps / 218.583s
out/phase9_final_verify.jpg                              —     2 格实抽终验（f=408 / f=432）
out/phase9_verify.json                                   —     逐块可见率台账
tools/build_layout_v9.py  ae_project/build_dadadada_aep_v9.jsx  tools/render_v9.ps1  tools/make_phase9_verify.py
```
