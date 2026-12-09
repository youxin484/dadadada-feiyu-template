# 大大大大肥鱼（ダダダダ天使）2D 二创 MV 创作模板

> **开箱即用的 After Effects 2022+ 原工程模板（`.aep`）· 583 层完整时间轴 + 4 层 Live2D 颈根绑定 + 中文玩梗大字版 + 自动化重建脚本**

<p align="center">
  <img src="showcase/cover_03_moyu_cn_1080p.png" alt="大大大大肥鱼 AE 创作模板" width="760" />
</p>

## 一键获取 AE 原工程模板（推荐）

- **B 站无人物占位模板预览**：[BV1GrCvz5Ecm（583 层 AE 原工程模板演示）](https://www.bilibili.com/video/BV1GrCvz5Ecm)
- **GitHub Releases 一键包**：[v1.0.0 (`dadadada-feiyu-ae-template-v9.zip`)](https://github.com/youxin484/dadadada-feiyu-template/releases/latest)

不想配 Python 环境、只想直接用 After Effects 打开改图换角色？

1. 前往本仓库 **[Releases (`v1.0.0`)](https://github.com/youxin484/dadadada-feiyu-template/releases/latest)** 下载完整打包好的 **`dadadada-feiyu-ae-template-v9.zip`**（解压即用，内置 `ae_project/dadadada_deepseek_v9.aep` + 全部净底板/大字版/示例立绘）。
2. 解压后用 **Adobe After Effects 2022 或更高版本** 直接打开 `ae_project/dadadada_deepseek_v9.aep`：
   - 工程内的 `01_BG`、`02_LYR_BACK`、`04_MAIN`、`06_CHEER`、`08_BUBBLES`、`09_LYR_FRONT`、`ROOM_B1_WORLD`、`ROOM_B2_WORLD`、`PRAY_RIG_COMP` 等 583 层已全部排好时间轴与关键帧；
   - 在 AE 项目面板中对任意素材右键 **「替换素材 → 文件」** 即可无痛换角；
   - 仓库因版权与体积限制不含 `source/audio.wav` 与两个电视机 `.mov`，打开时若提示缺失这 3 个外部文件，右键替换为你的音频/电视画面即可。
3. 如需批量改歌词文字版或通过脚本从头重建工程，请继续阅读下方 Python + JSX 自动化流程。

---

本仓库是 **《ダダダダ天使（大大大大肥鱼）· DeepSeek 娘 × AI 模型拟人团》**（`1920×1080 / 24fps / 5246 帧 / 03:39`）的完整开源 AE 二创制作模板。

只要按本仓库的像素坐标契约替换你自己的角色立绘与中文歌词，即可通过 **Python + After Effects ExtendScript (JSX)** 一键重建完整的 583 层 AE 工程并渲染 1080p 帧锁成片——**全程不对成片做 AI 视频扩散**，保证动态大字 100% 锐利、BPM 卡点 0 帧漂移、角色五官全程零崩坏。

---

## 核心特性

1. **Shortcut-A 净底板 + 确定性 AE 装配**
   - 用 `timeline/EXACT_TIMELINE_SPEC.json` + `timeline/orig_q_flip_track.json` 精确锁死 5246 帧镜头切换、180° Q 版左右镜像节拍轨、喊话气泡与大字出现时机。
   - `tools/build_layout_v9.py` 编译 `ae_project/layout_v9.json`，再由 `ae_project/build_dadadada_aep_v9.jsx` 在 After Effects 2022+ 中自动装配 583 层工程（`0 failures`）。
2. **4 层 Live2D 级歪头绑定（`PRAY_RIG_COMP`）**
   - 拆分为原生透明 RGBA 四件套（`BACK_HAIR` / `BODY` 延长颈部 / `FACE_FRONT` 含眨眼帧 / `HANDS`），前后发共享同一颈根枢轴 `NECK_PIVOT = [986, 654]` 与完全同步的关键帧，彻底消除单层歪头导致的“断脖缝/后发撕裂”问题。
3. **0 豆腐块中文玩梗大字 + 居中人物自动避让**
   - `tools/v3_text.py` 自动对 `EXACT_TIMELINE_SPEC.json` 中的所有中/日文字符做字体缺字审计（SC + JP 双字库），支持用全角空格劈开背景超大字避让居中角色发丝，并附 `tools/make_phase9_verify.py` 像素级可见率验收脚本。
4. **固定机位房间 + 复古 CRT 电视机内嵌**
   - 附带已去人物的房间明暗净底板与电视屏幕圆角遮罩（`plates/tv_screen/tv_mask_b1.png` / `tv_mask_b2.png`），可通过 `tools/build_tv_v5.py` 将任意自制小动画压成带扫线噪点与显像管关机坍缩特效的电视贴片。
5. **开箱即用的 AI 导演工作流 Skill**
   - `skill/dadadada-layered-rig-mv/` 完整沉淀了三方协作规范（总导演规划与抽验 + 角色原画坐标契约 + 工程装配与差量防回归门禁），可直接复制到你的 Agent Skill 目录复用。

<p align="center">
  <img src="showcase/rig_v3_test.jpg" alt="4层Live2D颈根绑定实测" width="48%" />
  <img src="showcase/phase9_final_verify.jpg" alt="大字避让与成片验收" width="48%" />
</p>

---

## 目录结构

```text
dadadada-feiyu-template/
├── skill/dadadada-layered-rig-mv/   # 可直接安装的 Agent Skill（SKILL.md + 硬规范参考）
├── timeline/                        # 5246 帧全片时间轴、歌词/气泡清单、原片180°镜像节拍轨
│   ├── EXACT_TIMELINE_SPEC.json
│   ├── orig_q_flip_track.json
│   └── timeline_master.json
├── tools/                           # Python 排版/文字/绑定/电视贴片脚本 + PS1 一键构建渲染
│   ├── v3_text.py                   # 中日双语大字 & 漫画气泡渲染（带 0 缺字审计）
│   ├── pray_rig_v3.py               # 4 层 Live2D 绑定几何与零镂空门禁
│   ├── build_layout_v9.py           # 编译 583 层 ae_project/layout_v9.json
│   ├── build_tv_v5.py               # 生成 CRT 复古电视内嵌贴片（需自备电视内视频源）
│   ├── render_v9.ps1                # AfterFX 建工程 -> aerender 渲染 -> ffmpeg 封装验收
│   ├── make_phase9_verify.py        # 成片抽帧可见率 & 防回归核验
│   └── common.py
├── ae_project/                      # AE 2022+ 原工程模板 (.aep)、JSX 构建脚本与 JSON 版面真源
│   ├── dadadada_deepseek_v9.aep     # 583 层完整 AE 原工程文件（双击直开）
│   ├── build_dadadada_aep_v9.jsx    # 相对路径读取 layout_v9.json 自动重建工程
│   ├── layout_v9.json               # 583 层完整工程描述
│   └── prep_codex_assets.py         # 角色立绘透明通道与统一锚点预处理脚本
├── plates/                          # 干净无人物背景底板、126张文字/气泡版、虹膜转场序列、TV遮罩
├── assets/                          # DeepSeek 娘 × AI 模型拟人团 55 张示例透明 RGBA 立绘
├── docs/                            # 制作总规划、画师坐标契约、歌词定稿与 Phase 9 验收报告
├── showcase/                        # 3 套 B 站 16:9 封面候选、绑定实测图与成片验收图
└── source/                          # 自备音频与可选电视视频源放置目录（仓库不含版权音视频）
```

> **关于未入仓的大文件与版权文件**：
> 1. 原曲音频 `source/audio.wav` 与原版参考 MV 不包含在仓库中，请自行准备合法音频放入 `source/audio.wav`。
> 2. 两个超过 130 MB 的透明通道电视贴片（`plates/tv_screen/tv_screen_b1_v5.mov` / `tv_screen_b2_v5.mov`）未直接提交，可放入自制循环视频后运行 `python tools/build_tv_v5.py` 一键生成。

---

## 快速上手：把角色换成你自己的 OC / 推

### 1. 环境准备

- **Windows 10/11** + **Adobe After Effects 2022**（或更高版本）
- **Python 3.10+** 与 **FFmpeg / FFprobe**（加入系统 `PATH`，或设置环境变量 `FFMPEG_PATH`）
- 字体：Windows 系统自带微软雅黑（`msyhbd.ttc`），建议安装 **Noto Sans SC** 与 **Noto Sans JP** 可变字体（`NotoSansSC-VF.ttf` / `NotoSansJP-VF.ttf`）以获得最佳中日混排粗黑字效。

```bash
pip install -r requirements.txt
```

### 2. 放置音频与电视机内嵌素材

1. 将与原曲时长一致（`218.583s`，48kHz 立体声 WAV）的音频放至 `source/audio.wav`。
2. 如需保留 B1/B2 房间老电视里的播放动画，将循环小视频放入 `source/not_a_sin_multi.mp4` 并执行：
   ```bash
   python tools/build_tv_v5.py
   ```
   （如果不放电视视频，也可在 `layout_v9.json` 中移除或替换 `tv_screen_b*_v5.mov` 图层。）

### 3. 替换角色立绘（严格遵守像素锚点契约）

参考 `docs/AGENTS.md` 与 `docs/CODEX_TASK_MANIFEST.md`，按原文件名覆盖 `assets/` 对应 PNG 即可零改代码直接换角：

| 资产类别 | 分辨率与格式 | 核心坐标契约 |
| :--- | :--- | :--- |
| **Q 版舞蹈差分** (`assets/_prepared/deepseek_q/`) | `1024×1024` 透明 RGBA | 头饰中心锁 `(512, 110)`，脚底接地锁 `(512, 950)`，切换姿态 0px 抖动 |
| **副歌打 Call 应援团** (`assets/_prepared/cheer_squad/`) | `768×768` 透明 RGBA | 每角色 A/B 两帧（预备 / 举手打 Call） |
| **半身特写 / 房间立绘** (`assets/deepseek_closeup/`, `assets/_prepared/deepseek_room/`) | `1920×1080` 透明 RGBA | 底部出血对齐底边，防止缓动缩放露出底缝 |
| **4 层 Live2D 歪头祈祷** (`assets/deepseek_full/pray_rig_*`) | `1920×1080` 透明 RGBA | 同坐标系拆为后发 / 延长脖子身子 / 前脸(睁闭眼) / 双手，枢轴见 `tools/pray_rig_v3.py` |

### 4. 自定义中文玩梗歌词与气泡

编辑 `timeline/EXACT_TIMELINE_SPEC.json` 中的 `vector_lyrics` / `bubbles` / `calls` 条目，然后重新渲染文字版并编译布局：

```bash
python tools/v3_text.py
python tools/build_layout_v9.py
```

### 5. 一键搭建 AE 工程并渲染 1080p 成片

```powershell
powershell -ExecutionPolicy Bypass -File tools\render_v9.ps1 `
  -AeDir "C:\Program Files\Adobe\Adobe After Effects 2022\Support Files"
```

脚本会自动完成：
1. 调用 `AfterFX.exe -r ae_project\build_dadadada_aep_v9.jsx` 生成 `ae_project\dadadada_deepseek_v9.aep`；
2. 调用 `aerender.exe` 渲染无损临时 ProRes 422 `.mov`；
3. 调用 `ffmpeg` 混入 `source\audio.wav` 封装为 `out\dadadada_deepseek_v9_1080p.mp4`（H.264 CRF 16 + AAC 192k + faststart），自动清理临时 `.mov` 并用 `ffprobe` 做 2 流 / 5246 帧硬断言。

> 如只想快速试渲某一段（例如第 400–451 帧），可加 `-Test -Start 400 -End 451`。

---

## 作为 AI Agent Skill 使用

把 `skill/dadadada-layered-rig-mv/` 复制到你的 Agent Skills 目录（例如 `~/.gemini/config/skills/dadadada-layered-rig-mv/`），即可在制作任意同类型 2D 节奏排版 / 波普风二创 PV 时直接复用整套 5 阶段流水线与防穿帮硬门禁。

---

## 致谢与版权声明

- **原曲与原 MV 致敬**：《ダダダダ天使》（Vocal：ナナヲアカリ / 作词作曲：ナユタン星人 / 插画：寺田てら）。原曲词曲与原 MV 版权归原作者所有，本仓库**不含任何原曲音频与原 MV 视频文件**。
- **开源协议**：本仓库中的 Python / ExtendScript (JSX) / PowerShell 脚本、时间轴结构与 Skill 文档采用 [MIT License](LICENSE) 开源；`assets/` 与 `showcase/` 中的 DeepSeek 娘及 AI 拟人团示例立绘仅限二创学习与非商业交流使用。
