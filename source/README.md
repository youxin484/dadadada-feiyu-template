# `source/` 目录说明

出于版权与仓库体积限制，本目录默认不包含音视频源文件。渲染前请自行准备并放入：

1. `source/audio.wav`（必需）
   - 时长需与全片 5246 帧 @ 24fps（`218.583s`）对齐，推荐 48000 Hz 立体声 WAV。
2. `source/not_a_sin_multi.mp4`（可选）
   - 供 `python tools/build_tv_v5.py` 生成 B1/B2 房间复古电视机内嵌贴片（`plates/tv_screen/tv_screen_b1_v5.mov` 与 `tv_screen_b2_v5.mov`）。
