# Codex 资产绘制任务清单（CODEX_TASK_MANIFEST）

> **执行前必读**：`<repo>\AGENTS.md`（含画风、角色设定红线、底色/锚点规范）。
> **工作区根目录**：`<repo>\`
> **输出原则**：**优先直接输出透明底 RGBA PNG**；如必须带纯色底再交 DeepSeek 抠图，一律使用纯亮绿 `#00FF00`（绝不用蓝/青/白底），画布内绝不带原片文字、气泡、阴影地毯或背景云朵。

---

## Phase 1：风格定标试画（先画这 3 张，验收定调后再批量扫 Phase 2！）

| 序号 | 输出路径 | 尺寸 | 参考角色图 | 原片构图参考帧 | 绘制要求与「蓝色大肥鱼」要点 |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **P1-1** | `assets/deepseek_q/q_01_cross_deadeye.png` | `1024×1024` | `refs/ref_deepseek.jpg` | `src_frames/01_Q_cross_deadeye.png` | **【Q版全片总母版】** 寺田てら粗黑描边 Q 版风。DeepSeek 娘居中全身站姿，双臂在胸前交叉比「×（ダメ）」、右脚微微抬起、经典厌世半睁死鱼眼；头顶弯曲呆毛+白蕾丝女仆发箍+两侧鲸鱼鳍耳（右耳系浅蓝蝴蝶结），深蓝白女仆装+围裙小蓝鲸Logo+白裤袜+玛丽珍鞋。**原片背后小天使翅膀替换为：身后自然甩出的深蓝鲸鱼大尾巴 + 身体左右两侧各悬浮 1 只圆滚滚 Q 版蓝色小肥鲸（可带迷你水花）**。严格对齐脚底中心 `(512, 950)`、发箍顶中心 `(512, 110)`。 |
| **P1-2** | `assets/deepseek_full/full_fly_open.png` | `1920×1080` | `refs/ref_deepseek.jpg` | `src_frames/26_FULL_fly_open.png` | **【正比全片总母版】** 寺田てら精致正比插画风！DeepSeek 娘斜向漂浮飞行姿势，略微回眸微垂蓝瞳（带浓密睫毛与透粉腮红），长卷蓝发随风扬起，深蓝女仆装与荷叶边褶皱随动，**深蓝鲸鱼大尾巴舒展扬起 + 原片翅膀位置改为一对通透晶莹的水蓝色半透明鱼鳍/飘浮迷你小蓝鲸**。不要画背景蓝天和大字，纯透明底（或纯绿 `#00FF00`）。 |
| **P1-3** | `assets/cheer_squad/cheer_gemini_a.png` | `768×768` | `refs/ref_gemini.jpg` | `src_frames/31_CHEER_motto.png`（左下内侧小人） | **【打Call风定标试画】** 寺田てら Q 版粗黑描边风，Gemini 娘半身元气打 Call 姿势（双手蓄力准备挥舞发光彩虹四芒星），蓝紫渐变卷发+紫蓝猫耳+左红右金异色瞳+四芒星发饰，张嘴开心打 Call 表情。 |

---

## Phase 2：全片量产资产（Phase 1 风格定标通过后批量执行）

### 模块 A：Q 版居中舞蹈套组（`assets/deepseek_q/`，均 `1024×1024`）
> **铁律**：全部以审定版 `assets/deepseek_q/q_01_cross_deadeye.png` 为唯一母版做 **Edit 局部改图**，保持头身比、发箍位置、裙摆大小与脚底锚点像素级锁定，杜绝切帧跳动！

| 资产ID | 输出路径 | 原片参考帧 | 与母版 `q_01` 的精确差分要点 |
| :--- | :--- | :--- | :--- |
| `Q02` | `assets/deepseek_q/q_02_cross_altfoot.png` | `src_frames/02_Q_cross_altfoot.png` | 与 `q_01` 姿势相同，仅**左右腿互换抬起（变成左脚微抬）**，鲸鱼尾与两侧小肥鲸微向反方向摆动。 |
| `Q03` | `assets/deepseek_q/q_03_cross_xd.png` | `src_frames/05_Q_cross_xd.png` | 保持 `q_01` 双臂交叉身体，面部改为 **`><` 紧闭眯眼 + 开心/慌张张嘴**，两侧小肥鲸跟着吐小水泡。 |
| `Q04` | `assets/deepseek_q/q_04_cross_spiral.png` | `src_frames/06_Q_cross_spiral.png` | 保持 `q_01` 双臂交叉身体，面部改为 **双圈蚊香眼 + 紧张汗滴 + 抿嘴**（社恐晕眩态）。 |
| `Q05` | `assets/deepseek_q/q_05_hands_up.png` | `src_frames/03_Q_hands_up.png` | 身体与厌世死鱼眼保持与 `q_01` 一致，双臂改为 **向左右两侧斜上举起摊开手掌**（与 `03_Q_hands_up.png` 相同角度）。 |
| `Q06` | `assets/deepseek_q/q_06_hands_flat.png` | `src_frames/04_Q_hands_flat.png` | 与 `q_05` 配套卡点循环，仅手腕改为 **左右水平摊平手掌**（与 `04_Q_hands_flat.png` 相同），脚部换另一侧微抬。 |
| `Q07` | `assets/deepseek_q/q_07_hands_up_smile.png` | `src_frames/09_Q_shrug.png` | 保持 `q_05` 双手上举身体，面部改为 **张嘴元气大笑 / `><` 开心笑**（用于副歌高潮与片尾挥手）。 |
| `Q08` | `assets/deepseek_q/q_08_happy_spread.png` | `src_frames/07_Q_happy_spread.png` | 双臂向斜下方轻快张开、单脚欢快抬起，开心闭眼/眯眼笑，两侧小蓝鲸欢快跃起。 |
| `Q09` | `assets/deepseek_q/q_09_heart.png` | `src_frames/08_Q_heart.png` | 双手在胸前精准**比一个爱心手势**，元气温柔微笑（用于「愛してね」「ドキドキを」核心副歌）。 |
| `Q10` | `assets/deepseek_q/q_10_pose_cheek.png` | `src_frames/10_Q_pose_cheek.png` | 轻松俏皮单手/双手平托下巴侧摆 Pose（「やるよ多分」），半睁自信俏皮眼神。 |
| `Q11` | `assets/deepseek_q/q_11_flat_sweat.png` | `src_frames/11_Q_flat_sweat.png` | 保持 `q_06` 摊手动作，面部改为 **尴尬流冷汗、苦笑/无奈张嘴**（「でも頭はちっとも…」）。 |

### 模块 B：房间坐姿套组（`assets/deepseek_room/`，均 `1024×1024` 透明底人物，不含房间背景）
| 资产ID | 输出路径 | 原片参考帧 | 绘制要求（融入「大白饭」反差萌！） |
| :--- | :--- | :--- | :--- |
| `R01` | `assets/deepseek_room/room_b1_crouch.png` | `src_frames/12_ROOM_B1_dark.png` & `13_ROOM_B1_bright.png` | DeepSeek 娘抱膝蜷缩坐地正面构图（比例与原片一致），深蓝女仆裙包裹双腿、鲸鱼大尾巴乖巧盘在身侧、2 只无精打采的迷你小蓝鲸趴在左右脚边，略带失落/委屈眼神；**脚边地板多放一只见底的空白色饭碗 + 歪斜的筷子（断粮/缺 Token 没干劲）**。明暗调色与头顶闪烁蓝鲸光环交由 DeepSeek 在 AE 控制！ |
| `R02` | `assets/deepseek_room/room_b1_crouch_happy.png` | `src_frames/13_ROOM_B1_bright.png` | 以 `R01` 为底图编辑：表情变为**两眼放光、脸颊泛红开心微抬头**，**双手捧着（或身前摆着）一碗堆得像小山一样冒尖、冒着热气的大白米饭（插着筷子）**，身旁小蓝鲸恢复活力吐爱心泡泡！ |
| `R03` | `assets/deepseek_room/room_b2_sit.png` | `src_frames/14_ROOM_B2_sit.png` | DeepSeek 娘双腿微伸理直气壮瘫坐地板上，深蓝鲸鱼尾自然垂在身后，身旁 1 只圆滚滚小蓝鲸；**一手端着一碗堆得冒尖的大白米饭、一手举着筷子、嘴角沾着两颗白米粒**，一副呆萌理直气壮“干完这碗再说”的摸鱼神情！ |

*(注：B2 黑色剪影 `15_ROOM_B2_silhouette.png` 直接由 DeepSeek 在 AE 取 `R03` Alpha 通道纯黑化 + 胸口叠发光蓝色小肥鱼剪影，无需重复绘制！)*

### 模块 C：漫画粗描边特写 / 念白套组（`assets/deepseek_closeup/`，均 `1920×1080` 透明底）
| 资产ID | 输出路径 | 原片参考帧 | 绘制要求（融入「大白饭」摸鱼吐槽彩蛋！） |
| :--- | :--- | :--- | :--- |
| `C01` | `assets/deepseek_closeup/cu_01_eyes_closed.png` | `src_frames/16_CU_eyes_closed.png` | 满屏面部特写：粗黑漫画描边，蓝发刘海垂下、**双眼安详紧闭、微微抿嘴微笑**。 |
| `C02` | `assets/deepseek_closeup/cu_02_eyes_open.png` | `src_frames/17_CU_eyes_open.png` | 以 `C01` 同机位编辑：**突然睁开厌世半睁蓝瞳、张嘴露齿略带理直气壮的吐槽表情**（用于「やんないんじゃない！」）。 |
| `C03` | `assets/deepseek_closeup/cu_03_halfbody_talk.png` | `src_frames/18_CU_halfbody_talk.png` | 镜头拉远至半身：DeepSeek 娘呆毛+女仆发箍+鲸鱼鳍耳完整露出，深蓝女仆装上半身，**委屈理直气壮张嘴**（「できないんだ！」）。 |
| `C04` | `assets/deepseek_closeup/cu_04_nee.png` | `src_frames/19_CU_nee.png` | 同 `C03` 半身构图：**眼神清澈亮晶晶、轻轻张口期待神情**（「ねぇ」）。 |
| `C05` | `assets/deepseek_closeup/cu_05_grin.png` | `src_frames/20_CU_grin.png` | 同 `C02` 特写构图：**坏笑/狡黠露齿笑**（1:32 过渡用）。 |
| `C06` | `assets/deepseek_closeup/cu_06_rant_angry.png` | `src_frames/21_CU_rant_angry.png` | 同 `C03` 半身构图：**皱眉鼓嘴理直气壮辩解，嘴角沾着一颗明显的小白米粒**（A2 念白段「不是没干劲，是做不到的设定！」）。 |
| `C07` | `assets/deepseek_closeup/cu_07_rant_smug.png` | `src_frames/22_CU_rant_smug.png` | 同 `C03` 半身构图：**笑眯眯地把一碗堆得冒尖的大白米饭端到胸前**，小得意娇憨感（A2 念白收尾「没办法啦原谅我嘛」）。 |
| `C08` | `assets/deepseek_closeup/cu_08_fly_ask.png` | `src_frames/23_CU_fly_ask.png` | 靠左偏景半身特写（右侧留白给原片气泡「本気をだしたら飛べますか？」）：**认真盯着镜头、微微歪头半睁蓝瞳**。 |
| `C09` | `assets/deepseek_closeup/cu_09_doya.png` | `src_frames/24_CU_doya.png` | 满屏大特写：**极致嚣张得意「ドヤッ！」半睁死鱼眼+上扬猫嘴微笑，嘴角明晃晃沾着一颗大白米粒**（全片灵魂名场面！）。 |
| `C10` | `assets/deepseek_closeup/cu_10_effort.png` | `src_frames/25_CU_effort.png` | 特写/半身：**额头狂冒冷汗、心虚又认真的眼神，手里还慌慌张张端着一碗冒尖大白米饭和筷子**（抓包现场「いや、でも、努力はします…」！）。 |

### 模块 D：高精正比立绘套组（`assets/deepseek_full/`，均 `1920×1080` 透明底）
| 资产ID | 输出路径 | 原片参考帧 | 绘制要求 |
| :--- | :--- | :--- | :--- |
| `F01` | `assets/deepseek_full/full_fly_open.png` | `src_frames/26_FULL_fly_open.png` | *(Phase 1 已定标)* 精致正比斜飞睁眼。 |
| `F02` | `assets/deepseek_full/full_fly_blink.png` | `src_frames/27_FULL_fly_blink.png` | **以 `F01` 像素锁定局部编辑**：仅双眼自然闭合眨眼，头发、身躯、裙摆、鲸鱼尾 100% 纹丝不动！ |
| `F03` | `assets/deepseek_full/full_pray_open.png` | `src_frames/28_FULL_pray_open.png` | **正面双手合十祈祷高精正比**：寺田てら精致画风，DeepSeek 娘双手在胸前轻合、略微仰视湿润大蓝瞳（微楚楚可怜「駄目ですか？」），蓝发长卷自然垂落，身后舒展水蓝鱼鳍光晕与若隐若现的深蓝鲸鱼尾。 |
| `F04` | `assets/deepseek_full/full_pray_closed.png` | `src_frames/29_FULL_pray_closed.png` | **以 `F03` 像素锁定局部编辑**：仅双眼温柔闭合、嘴角微抿（C 段前奏祈祷用）。 |
| `F05` | `assets/deepseek_full/full_pray_smile.png` | `src_frames/30_FULL_pray_smile.png` | **以 `F03` 像素锁定局部编辑**：仅表情改为 **眯眼灿烂大笑、双颊绯红闪耀**（C 段高潮「考えてたんだ！」灵魂帧）。 |

### 模块 E：4 位打 Call 应援小人（`assets/cheer_squad/`，均 `768×768` 透明底，每人 A/B 两帧卡点循环）
> 参考站位帧：`src_frames/31_CHEER_motto.png`、`32_CHEER_angel.png`、`33_CHEER_hai.png`、`34_CHEER_ending.png`

| 角色 | 帧 A（蓄力/低挥） | 帧 B（高举欢呼/大喊） | 寺田てら Q 版动作要点 |
| :--- | :--- | :--- | :--- |
| **Claude 娘**（左下大号） | `cheer_claude_a.png` | `cheer_claude_b.png` | A：微侧身手握棕皮精装书蓄力微笑；B：高举书本+另一手挥舞、开心张嘴欢呼（太阳花发饰清晰）。 |
| **Gemini 娘**（左下小号） | `cheer_gemini_a.png` *(P1已画)* | `cheer_gemini_b.png` | A：猫耳翘起双手胸前握四芒星；B：双手高举发光彩虹四芒星跳起欢呼（红金异色瞳清晰）。 |
| **ChatGPT 娘**（右下小号） | `cheer_chatgpt_a.png` | `cheer_chatgpt_b.png` | A：银发白龙角乖巧举手、身旁蓝白小云朵晃动；B：双臂高举、小云朵蹦起一起打 Call（六瓣绳结发饰清晰）。 |
| **MiniMax 娘**（右下大号） | `cheer_minimax_a.png` | `cheer_minimax_b.png` | A：戴白报童帽元气侧身握着橙色大海螺；B：高举大海螺+挥拳张大嘴元气爆表大喊「ハイ！」。 |

### 模块 F：蓝色大肥鱼 & 大白饭特效部件（`assets/deepseek_whale_fx/`，均 `512×512` 透明底）
| 资产ID | 输出路径 | 绘制要求 |
| :--- | :--- | :--- |
| `W01` | `assets/deepseek_whale_fx/fx_chibi_whale.png` | 单独 1 只超可爱 Q 版圆滚滚**蓝色大肥鲸鱼**（寺田てら粗黑线平涂，圆眼微笑头顶喷小水花），供 AE 做房间闪烁光环、副歌飘浮粒子、B2 胸口发光鲸鱼图标使用！ |
| `W02` | `assets/deepseek_whale_fx/fx_whale_halo.png` | 发光的浅蓝色**鲸鱼尾巴+圆环组合光环**（透明底，供 B1 房间头顶闪烁替换原片天使环）。 |
| `W03` | `assets/deepseek_whale_fx/fx_bubble_sparkle.png` | 一组晶莹水蓝小气泡 + 迷你蓝鲸剪影 + 白色四角星光贴图，供 AE 正比副歌做粒子叠加。 |
| `W04` | `assets/deepseek_whale_fx/fx_rice_bowl.png` | **【大白饭核心道具】** 寺田てら粗黑线手绘风：一只白底带深蓝小波浪/小鲸鱼花纹的瓷碗，里面**堆得像小山一样冒尖、晶莹饱满、冒着可爱白色热气的大白米饭** + 旁侧一对木筷！供 AE 摆上房间茶几、在「やるよ多分」空拍弹出以及粒子彩蛋使用。 |
| `W05` | `assets/deepseek_whale_fx/fx_empty_bowl.png` | 与 `W04` 同款花纹瓷碗，但**已经吃得干干净净见底（碗底粘着两三颗剩米粒）+ 歪放着木筷**，供房间 B1 暗调段使用。 |


---

## Phase 4：原片级运镜与口型精修补图（共 7 张，极速补齐！）

> **核心要求**：全部原生 RGBA 透明底，严格沿用已过审的寺田てら风（路线 1），**零文字、零气泡、零背景、零直边裁切**！
> *(注：`q_01..q_07` 与 `q_09..q_11` 共 10 张的左右悬浮小鲸鱼均为独立连通块，将由 DeepSeek 脚本无损自动清除，无需 Codex 重画；仅 `q_08` 右侧小鲸微贴鱼耳需 Codex 精修擦除。)*

| 序号 | 输出路径 | 尺寸 | 底图参考 | 精确绘制/修改要求 |
| :---: | :--- | :--- | :--- | :--- |
| **P4-1** | `assets/deepseek_q/q_08_happy_spread.png` | `1024×1024` | 原 `assets/deepseek_q/q_08_happy_spread.png` | **仅局部擦除左右两只悬浮小蓝鲸**，自然补全被右侧小蓝鲸轻微碰到的右侧鲸鱼鳍耳边缘黑线；主体人物、锚点 `(512, 950)`、表情、裙摆与鲸鱼尾 100% 保持原样不变！ |
| **P4-2** | `assets/deepseek_closeup/cu_01_fullhead_closed.png` | `1920×1080` | **以完整头顶的 `assets/deepseek_closeup/cu_03_halfbody_talk.png` 为唯一底图** | **【完整头顶闭眼母版】** 100% 锁死 `cu_03` 的完整头顶呆毛、白蕾丝女仆发箍、两侧鲸鱼鳍耳、蓝发轮廓与半身女仆装（**绝不可切平头顶或耳朵！**）；仅面部改为**安详紧闭双眼 + 温柔微笑闭嘴**（用于 `0:00` 开场、`0:59` 与 `2:25` 分段拉远，透明底露出薄荷青蓝底！）。 |
| **P4-3** | `assets/deepseek_closeup/cu_02_fullhead_mouth_open.png` | `1920×1080` | **以 `assets/deepseek_closeup/cu_03_halfbody_talk.png` 为唯一底图** | **【完整头顶大张嘴对口型帧】** 与 `cu_03` 像素级锁定完整头顶发箍、鱼耳与身体轮廓；仅嘴部改为**理直气壮露齿大张吐槽嘴**（略带半睁厌世蓝瞳，用于开场/间奏/结尾和 `1:55` 快速 Rap 对口型的“张嘴”态，与 `cu_03` 小 O 嘴、`cu_06` 闭嘴形成三态流畅口型！）。 |
| **P4-4** | `assets/deepseek_closeup/cu_03_fullhead_mouth_o.png` | `1920×1080` | **以 `assets/deepseek_closeup/cu_03_halfbody_talk.png` 为唯一底图** | **【完整头顶闭眼张小嘴帧】** 与 `cu_03` 像素级锁定完整头顶与身体；面部改为**双眼紧闭 + 微微张开小 O 嘴唱歌**（用于开场 `0:00.5` 闭眼开唱那一拍的精准口型衔接！）。 |
| **P4-5** | `assets/deepseek_closeup/cu_09_fullhead_doya.png` | `1920×1080` | **以 `assets/deepseek_closeup/cu_03_halfbody_talk.png` 为唯一底图** | **【完整头顶「摸鱼！/真香！」得意母版】** 彻底解决旧 `cu_09_doya.png` 头顶和鱼耳被画幅切平直边缺失的问题！严格锁死 `cu_03` 的**完整头顶呆毛、完整女仆发箍、完整左右鲸鱼鳍耳与半身领结**（顶部与左右均留足安全透明边！），面部绘制极致嚣张的**半睁死鱼眼 + 上扬猫嘴得意微笑 + 右嘴角沾着一颗超显眼的大白米粒**！ |
| **P4-6a** | `assets/deepseek_full/pray_rig_body.png` | `1920×1080` | **以 `assets/deepseek_full/full_pray_open.png` 为底图拆层** | **【1:27 & 3:13 AE 歪头撒娇拆层① · 躯干+后发层】** 1:1 保持 `full_pray_open` 坐标，**彻底擦除头部和胸前合十双手**，自然补全被挡住的脖颈、黑领结、胸口白褶边女仆装与背后蓝发、水蓝鱼鳍、深蓝鲸尾！ |
| **P4-6b** | `assets/deepseek_full/pray_rig_head.png` | `1920×1080` | **以 `assets/deepseek_full/full_pray_open.png` 为底图拆层** | **【AE 拆层② · 独立头部层（睁眼）】** 1:1 保持 `full_pray_open` 头部坐标，**仅保留完整头部（呆毛、女仆发箍、两侧鲸鱼鳍耳、前刘海与脸颊垂发、楚楚可怜湿润大蓝瞳）**，下巴与脖颈交界自然收口，**彻底擦除胸前合十双手与躯干**（补齐被手轻微遮挡的右脸颊边缘线条）！ |
| **P4-6c** | `assets/deepseek_full/pray_rig_head_closed.png` | `1920×1080` | **以 `pray_rig_head.png` 像素锁定编辑** | **【AE 拆层②b · 独立头部层（闭眼眨眼）】** 仅将 `pray_rig_head.png` 双眼改为温柔闭合眨眼，其余像素 100% 锁定，供 AE 实现“边眨眼边反向歪头歪手”！ |
| **P4-6d** | `assets/deepseek_full/pray_rig_hands.png` | `1920×1080` | **以 `assets/deepseek_full/full_pray_open.png` 为底图拆层** | **【AE 拆层③ · 独立合十双手层】** 1:1 保持 `full_pray_open` 坐标，**仅保留胸前合十的双手、白色蕾丝袖口与小段前臂**，其余头部/头发/躯干全部透明清除，供 AE 在手腕底设锚点做与头部相反方向的撒娇倾斜旋转！ |
| **P4-7** | `assets/deepseek_whale_fx/fx_deepseek_logo_glow.png` | `512×512` | DeepSeek 官方商业蓝鲸 Logo | **【2:20 黑剪影胸口商业 Logo 发光图标】** 精准还原 **DeepSeek 官方商业蓝鲸剪影 Logo** 造型（极简、圆润、现代几何感向右侧/左侧游动的蓝鲸剪影标志，不要卡通大眼睛和肚皮条纹！），采用高亮霓虹科技蓝/冰天蓝色（`#58A6FF` ~ `#7CE8FF`）主体 + 柔和青白外发光光晕，供 `2:20` B2 黑色剪影胸口脉冲发光！ |

---

## Phase 5 追加任务（`pray_rig` 2.5D 撒娇分层重构 v2 — 仅 3 张）

> **目标**：把 `1:27 / 3:13` 撒娇歪头动作的拆分重构为**「头 + 全部前后长发为一整块」+「脖子到身子（无任何头发与手）为一整块」+「双手单独一块（直接复用已有 `pray_rig_hands.png`）」**，让头部歪头时**所有前后飘逸蓝长发跟随头部整体旋转**，不再出现后发僵直不动的问题！
> **唯一几何母版**：`assets/deepseek_full/full_pray_open.png`（1920×1080 RGBA）。3 张新图必须与 `full_pray_open.png` **100% 像素级同画布、同比例、同坐标对齐**，禁止改变人物大小、居中位置、线条粗细或配色，严禁自带背景色（必须纯透明 RGBA）。

| 编号 | 目标输出路径 | 尺寸/格式 | 唯一母版 / 参考 | 精确绘图要求（严守像素对齐） |
|---|---|---|---|---|
| **P5-1** | `assets/deepseek_full/pray_rig_body_v2.png` | `1920×1080` 透明 RGBA | `assets/deepseek_full/full_pray_open.png` | **【仅脖子 + 上身身体（无头、无任何头发、无双手）】** 严格基于 `full_pray_open.png` 像素锁定编辑：**完整保留**脖子（顶部自然过渡至下巴位置附近）、白色蕾丝立领、深蓝宝石领结、双侧露肩皮肤、白色蕾丝荷叶边、黑蓝女仆上衣与金扣、两侧半透明浅蓝鱼鳍翅膀、右侧深蓝鲸鱼尾。**彻底抹除并透明化**：整个头部、**所有前面与后面的全部蓝色长发与发丝**（包括绕在双肩/背后/腰侧/鱼鳍旁的所有蓝卷发！）、以及胸前合十的双手与袖口。**自然补全**原本被长发和双手遮挡的露肩轮廓、白色蕾丝荷叶边、胸口百褶纹理与鱼鳍/鲸尾干净边缘！ |
| **P5-2** | `assets/deepseek_full/pray_rig_head_hair_v2.png` | `1920×1080` 透明 RGBA | `assets/deepseek_full/full_pray_open.png` | **【头 + 全部前后长发完整一大块】** 严格基于 `full_pray_open.png` 像素锁定编辑：**完整保留**整个头部（蓝色大呆毛、白色蕾丝女仆发箍、左侧浅蓝蝴蝶结、双侧鲸鱼鳍耳朵、睁眼含泪蓝瞳与委屈表情、脸颊红晕、干净下巴轮廓）**以及所有前面和后面的全部蓝色长发与卷发发尾**！**彻底抹除并透明化**：脖子、双肩、领结、女仆衣服、浅蓝鱼鳍、深蓝鲸尾、以及胸前合十的双手。**关键要求**：长发在原本被躯干/双肩遮挡的背后区域请**用自然连续的蓝色长发阴影完整补全填充，严禁在头发中间留出人形镂空洞**（AE 会把该层作为完整头+发整体旋转，并通过蒙版/层次让双肩与衣领自然压在后发前方、下巴与前发自然压在脖子前方）！ |
| **P5-3** | `assets/deepseek_full/pray_rig_head_hair_closed_v2.png` | `1920×1080` 透明 RGBA | **P5-2 产出 `pray_rig_head_hair_v2.png`** | **【头 + 全部长发 闭眼眨眼版】** 以刚生成的 `pray_rig_head_hair_v2.png` 为唯一母版做局部像素锁定编辑：**只把双眼改为温柔闭眼（微弯深色睫毛线条 + 保留委屈八字眉与脸颊红晕）**，呆毛、发箍、鱼耳、下巴、全部前后蓝色长发像素与坐标 100% 锁定不动！ |

> *(注：双手层直接沿用已过审的 `assets/deepseek_full/pray_rig_hands.png`，无需重新生成。)*

---

## Phase 6 追加任务（`pray_rig` 专业 Live2D 级 4 层精细拆分 v3 — 仅 4 张）

> **目标**：把 `1:27 / 3:13` 撒娇歪头动作从粗分升级为**专业 Live2D 四层独立结构**：
> 1. **最底层：一大撮完整后头发**（在双肩与身体后方自然随动/微微滞后摆动）
> 2. **中下层：脖子 + 身子（脖子向上多补绘一截，防止歪头露缝或缩脖子）**
> 3. **中上层：面部 + 前头发与贴脸侧发（睁眼 + 闭眼两张，自然压在脖子前方）**
> 4. **最顶层：双手（直接沿用已有 `pray_rig_hands.png`，无需重画）**
>
> **唯一几何母版**：`assets/deepseek_full/full_pray_open.png`（同时可参考 Phase 5 已对齐的 `pray_rig_body_v2.png` 与 `pray_rig_head_hair_v2.png`）。4 张新图必须全部为 **`1920×1080` 纯透明 RGBA**，与 `full_pray_open.png` **100% 像素级同坐标对齐**，禁止改动角色大小、位置、画风或线条粗细。

| 编号 | 目标输出路径 | 尺寸/格式 | 唯一母版 / 参考 | 精确绘图要求（严守 1920×1080 像素对齐） |
|---|---|---|---|---|
| **P6-1** | `assets/deepseek_full/pray_rig_back_hair_v3.png` | `1920×1080` 透明 RGBA | `assets/deepseek_full/pray_rig_head_hair_v2.png` | **【纯一大撮完整后头发（无脸、无前刘海、无发箍、无身体、无双手）】** 基于 `pray_rig_head_hair_v2.png` 精准分离出**全部披散在头后与肩后的蓝色波浪长发一大撮**（从后脑发顶位置向下延展至画面底边 `y=1080` 的全部后背长卷发）。**彻底抹除并透明化**：整张脸庞、前刘海、发箍、呆毛、蝴蝶结、鱼鳍耳朵以及下巴前方贴脸短侧发。**关键补绘**：原本被脸部/后脑遮挡的上方与中间区域，用自然连续的深蓝/靛蓝后发发丝与阴影完整无缝填满（形成一整块厚实完整的背后长发，无中空挖洞），方便 AE 歪头旋转时绝不露出透明空隙！ |
| **P6-2** | `assets/deepseek_full/pray_rig_body_v3.png` | `1920×1080` 透明 RGBA | `assets/deepseek_full/pray_rig_body_v2.png` | **【脖子（加长补绘版）+ 上身身体（无头、无任何头发、无双手）】** 严格基于 `pray_rig_body_v2.png` 像素锁定编辑：白色蕾丝立领、深蓝宝石领结、双侧露肩皮肤、女仆上衣、两侧浅蓝鱼鳍、右侧深蓝鲸尾 **100% 像素锁定不动**！**唯一修改**：将原本止于 `y=616` 的脖子皮肤**顺着纤细颈部线条向上自然延长补绘约 45~55px（延伸至约 `y=565~570` 处圆润收顶）**，保持干净粉白肤色与柔和微粉阴影过渡（类似 Live2D 拆件的加长颈柱，静息时上端藏在脸后、歪头 `-12°` 时能稳稳露出纤细修长的脖子且绝不断裂/不缩脖子！）。 |
| **P6-3** | `assets/deepseek_full/pray_rig_face_front_v3.png` | `1920×1080` 透明 RGBA | `assets/deepseek_full/pray_rig_head_hair_v2.png` | **【面部 + 前头发（睁眼版，无长后发、无脖子、无身体、无双手）】** 基于 `pray_rig_head_hair_v2.png` 像素锁定编辑：**完整保留**蓝色大呆毛、白色蕾丝女仆发箍、浅蓝蝴蝶结、双侧鲸鱼鳍耳朵、头顶前发与前额刘海、睁眼含泪蓝瞳与委屈表情、脸颊红晕、干净圆润下巴线条、以及**紧贴脸颊两侧自然垂到下巴/锁骨上沿的短鬓发卷发（前侧发）**。**彻底抹除并透明化**：双肩外侧与下巴下方垂落到胸口/腰侧的**全部长后发**，使发尾在贴脸侧发末端自然收尖干净利落，无生硬平切边！ |
| **P6-4** | `assets/deepseek_full/pray_rig_face_front_closed_v3.png` | `1920×1080` 透明 RGBA | **P6-3 产出 `pray_rig_face_front_v3.png`** | **【面部 + 前头发（闭眼眨眼版）】** 必须以刚生成的 `pray_rig_face_front_v3.png` 为唯一母版做局部像素锁定编辑：**只把双眼改为温柔闭眼（微弯深色睫毛线条 + 保留委屈八字眉与脸颊红晕）**，呆毛、发箍、鱼耳、前发、贴脸侧发与下巴轮廓 100% 像素锁定不动！ |


