# 实操手册

**索引**　1 环境　2 新建和续做　3 P0–M0　4 分层验收　5 构建打包　6 现有资产　7 返修

下面用 PowerShell 7。路径是示例，执行者先确认用户实际的解释器、项目与依赖位置。脚本也可在其他平台用 Python 运行。CLI 是执行工具，审片、任务分流和下一步判断由技能完成。

## 1　环境与信任边界

先读 [依赖和设备选择](dependencies.md) 与 [仓库安装说明](../README.md)。`S` 表示本技能根，`E` 表示 EasyVtuberLive2D 根，`L` 表示 live 根，`J` 表示单次任务目录。环境变量只为当前会话设置。依赖来自用户认可的本地安装。工作流、Python 脚本和 Core JS 会执行代码，先识别来源。不要执行素材包里不明脚本。

在 Windows 上，先在用户项目根执行只读路径探测。脚本只列出候选，不导入或启动找到的代码。项目安装时将 `$S` 换成当前技能实际路径。

~~~powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$S = (Resolve-Path "$homeDir/skills/live2d").Path
$localTools = & "$S/scripts/find-local.ps1"
$localTools | ConvertTo-Json
~~~

仅在每项都只有一个可信候选且路径与用户环境相符时使用下面的索引。若有多项，优先用户已指定的安装。没有匹配时按 README 补齐本阶段所需的部分。不要把 WindowsApps 的 python 启动别名当成装好依赖的解释器。

~~~powershell
$py = $localTools.Python[0]
$E = $env:EASYVTUBER_ROOT = $localTools.EASYVTUBER_ROOT[0]
$L = $env:LIVE_SKILL_ROOT = $localTools.LIVE_SKILL_ROOT[0]
$env:CUBISM_CORE = $localTools.CUBISM_CORE[0]
$env:THA4_ROOT = $localTools.THA4_ROOT[0]
$ctl = "$S/scripts/live2d.py"
$env:PYTHONUTF8 = "1"
$env:NB3_BACKEND = "manual"
& $py $ctl doctor --target full --probe-teacher
~~~

- `doctor` 检查 Python、源码、权重文件清单及设备候选，退出 2 时读缺项。`--probe-teacher` 校验五个文件并跑两次真实推理。Easy 自带的 `env_doctor.py` 按 CUDA/MPS 与默认权重目录判定，可能漏掉 CPU、DirectML 或外置权重。此时核对本技能的实际探测及构建报告。模型能否交付仍由上游审查和审片决定。
- `step … build` 通过 `teacher_build.py` 在子进程中对固定版本的 Easy 选择设备、指定权重、限制口型批量。保留原有的采样、手势扩展与编译审核。结果见 `build/p2/teacher-runtime.json`。仅执行 `workflow.py` 无法复现这些设置。临时指定设备时，预检与实际构建传同一个 `--device`。
- `psd` 用 `doctor --target psd` 和上游 `--target p1_psd`，无需教师、Core 和 live。`model` 用 live 做内部动作检查。`video` 不需 ComfyUI、THA4 和教师训练，仍需官方 Core、Easy 光栅器和 live。
- 只在需要时加载 `E/SKILL.md` 及当前步骤引用。发现版本不同先核对脚本 `--help`、结构和目录命名。缺少依赖时先完成可独立的部分，说明哪一步受影响。不要自动下载大权重、改全局环境或误动其他项目。
- 执行命令后检查 `$LASTEXITCODE` 和文件。`manual` 有一个可预期停点，明确报 `Manual backend active` 且产生了对应任务时转入 [本地生成](comfy.md)。其他非零退出先诊断。不要把一整页命令盲目串行执行。

## 2　定版和状态

把实际选择写进 `--brief`。原图保持原位。若路径未来可能变化，先在作品工程中保留只读副本。提前查看项目的 `project.json`、现有素材路径和历史批准记录，区分 design、图集与母图。以下假设母图已认可。

~~~powershell
$master = (Resolve-Path "./art/approved.png").Path
$J = Join-Path (Get-Location) "jobs/character/r01"
& $py $ctl init "$J" --source "$master" --target full --tier fullbody --brief "原画构图与颗粒不动，修耳后与指缝，原生同坐标，VTS 和五秒短片"
& $py $ctl status "$J"
& $py $ctl step "$J" matte
~~~

`init` 只建新目录，拒绝覆盖。`fullbody` 也适用于带手臂的半身像，`head` 供纯头肩。短边从母图读取，绝不把 1024 输入写成已通过 4K。`step` 默认打印 JSON 参数数组。审核路径后加 `--execute`。工具不自动确认审片。`review` 是执行者完成目检后登记证据，附真实笔记，必要时增加多个文件路径。不能提供虚假的通过记录。

`job.json` 使用本机绝对路径与 SHA256。`status` 重读底图和已登记证据，显示下一项。只登记已冻结的文件，不登记随后还要改写的缓存、滚动日志或台账自身。台账不是唯一的验收报告。工程迁移后按新路径重建证据，不手改哈希。

## 3　母图、归属与前发总成

按 [拆分指南](parts.md) 逐处目检。上游抠图工具会按 RGB 重新求透明度。已有认可透明度的母图用 matte --keep-alpha --execute 保留，重新检查三种背景。一次只签当前步骤。示例中的 `$notes` 每次换成这一次审片写下的结论。`$color` 指已经审过的全尺寸 Color-ID。

~~~powershell
& $py $ctl step "$J" matte --execute
& $py $ctl review "$J" matte --note "$notes" --files "$J/p0/matte_preview.png"
& $py "$S/scripts/native.py" id "$J" "$J/gen/id01"
~~~

此时执行 [原生生成第 2–3 节](comfy.md)，将通过的图写入 `$J/gen/id01/plate.png`。已有对应配色的同尺寸分区图可直接使用。未经核对的模型预测不能当最终图。只有允许上游默认小图规划时才不传 `--color-id`。

~~~powershell
$color = "$J/gen/id01/plate.png"
& $py $ctl step "$J" plan --color-id "$color" --execute
$work = "$J/p1/work"
Copy-Item -LiteralPath "$work/ownership.template.json" -Destination "$J/ownership.json"
~~~

核对 `orig_normalized.png`、`scene_plan.json`、`color_id_preview.png`。必要时按上游 `review_plan.py` 的字段修 `replace`、`part_prompts`、`place_below`、`selected_candidates` 等。遮挡顺序由图像决定。用显式 alpha 蒙版，不用 JPEG 或假透明。保留模板里的输入哈希与画布数据。逐项确认后才设置 `reviewed` 为 true。重新运行时不要覆盖已编辑的 ownership 文件。

~~~powershell
& $py $ctl step "$J" apply --execute
& $py $ctl review "$J" ownership --note "$notes" --files "$work/color_id_preview.png" "$work/color_id_masks.npz" "$color"
& $py $ctl step "$J" m0 --trace-crops --execute
~~~

Wave 1a 会同时产生发、脸、躯干等依赖任务，`m0` 表示审查停点。每个未完成的 `*.manual_task.json` 按 [本地生成](comfy.md) 处理，原生任务使用 `native.py expand`。保留每个候选身份。按同样命令续跑。查看 `w1_hair_m0_review.png` 的深底和青底，逐一核对发冠、侧发、编发、发饰和空出的脸区。填 `$chosen` 为实际选用的候选路径，记录总成及后续分束依据。

~~~powershell
& $py $ctl review "$J" m0 --note "$notes" --files "$work/w1_hair_m0_review.png" "$chosen"
& $py $ctl step "$J" split --trace-crops --execute
~~~

若需 `--only w1_hair_m0 --stop-after wave1a`、`--m0-candidate` 或其他上游选项，先用 `step` 查看参数数组，再对同一可信入口追加相应参数运行，保留 `--backend manual` 与实际命令。不要把单个局部重抽扩成全角色重绘。

## 4　分层、边缘、穿插

核对上游 `references/p1_split_spec_and_prompts.md`、`manifest_and_layer_spec.md`、`edge_quality.md`、`p1_hair_probe.md`。Wave 1b 只从已通过的总成派生，Wave 2 做五官状态，Wave 3 合成并过 P1.5 和 QC。遇到人工后端停点，按当前任务续跑。先看 `p1/qc/qc_report.json`、`p1/edges/report.json`，再生成审片资料。

~~~powershell
& $py $ctl step "$J" hair --execute
& $py $ctl step "$J" occlusion --execute
& $py "$S/scripts/layers.py" --source "$master" --psd "$J/p1/avatar.psd" --manifest "$J/p1/layers_manifest_avatar.json" --probes "$J/probes.json" --out "$J/evidence/split01" --export
~~~

按角色填写 [probes](../examples/probes.json)，首次还没有框时可去掉 `--probes`，先看实层再补做。`hair`、`occlusion` 和 `layers.py` 需要新输出目录。复查时用新的编号和上游 `--out`，不要覆盖已出示的证据。不得把某次无异常报告套到另一份 PSD。

~~~powershell
& $py $ctl review "$J" split --note "$notes" --files "$J/p1/avatar_closed_mouth_composite.png" "$J/p1/edges/report.json" "$J/p1/qc/qc_report.json" "$J/evidence/split01/layers.json"
~~~

只需 PSD 时，完成 [交付核对](release.md) 并停在这里。

## 5　绑定、编译、发布与视频

~~~powershell
& $py $ctl step "$J" profile --execute
Get-Content "$J/fit.json"
~~~

审查实际配置和姿态。`build` 使用当前通过审片的 PSD 哈希，默认 GPU 份额参数 0.22 仅为起点，并发 1。显存不足时先定位模型加载、教师或解码环节，不能静默缩小母图。若用户指定其他配置，保留上游参数与理由。

~~~powershell
& $py $ctl step "$J" build --execute
$variant = "avatar"
$M = "$J/build/p3/model_$variant/$variant.model3.json"
~~~

按 [绑定和隔离](rig-motion.md) 及上游验收清单做完审查，包含模型极值、VTS 模拟和视觉检查。`$proof` 是额外的动作报告，必要时扩展文件列表。打包前的专门开关表示执行者真实看过本次证据。输出 ZIP 使用实际名称。

~~~powershell
& $py $ctl review "$J" build --variant "$variant" --note "$notes" --files "$J/fit.json" "$proof"
& $py $ctl step "$J" package --execute --visual-review-complete
$archive = "$J/release/${variant}_VTS.zip"
& $py "$S/scripts/check_bundle.py" "$M" --vts --report "$J/refs.json"
& $py $ctl review "$J" release --note "$notes" --files "$archive" "$J/refs.json"
~~~

编译器会输出同名的 `_nophys` 诊断配置，不能用通配符把它和正式入口一起传给渲染器。若 `build/result.json` 中还有 `avatar_transbrow`，逐版审查。需要透眉版就把 `$variant` 改为它，绑定该版的模型文件、报告与包。一次台账签一个版本，额外交付另一版时按上游 `package_vts.py` 显式指定那版目录和审查文件，另记证据。

接下来必须走 [完整动作与同源出片](performance.md)。`release` 是上游基础包，最终发布包需要包含待机。`model` 只向用户交付模型，内部仍渲染和审查动作。`full` 和 `from-psd` 同时交付视频。以实际的 `$take` 路径登记，`status` 的 `next_review` 应为 null。

~~~powershell
& $py $ctl review "$J" movie --delivery "$J/delivery" --note "$notes" --files "$take/shot/report.json" "$take/proof/performance.json"
& $py $ctl status "$J"
~~~

## 6　从现有输入接手

- **第一次从模型或 ZIP 制作**。先走 [首次接手流程](start.md#现成模型到最终视频)。`step "$J" inspect --execute` 自动做中立回读。`step "$J" perform --execute` 生成镜头和动作证据。已生成视频、只有动作检查中断时用 `step "$J" verify --execute`。它保留已有报告并创建新的检查目录。`current-take.json` 保存当前的镜头、动作报告和交付路径，下一次 `guide --job "$J" --json` 可接着做。
- **先检查 PSD**。`guide --source "$psd" --job "$J" --begin --brief "$actualRequest"` 按现有 PSD 建档。只查分层时加 `--target psd`，只交付模型时加 `--target model`。执行 `step "$J" inventory --execute`，查看 `raw/inventory.json` 中的实际画布、层序、分组、蒙版、显隐、混合方式、清单和缺失记录。没有标签不能据此断言某一层缺画。
- **接入已精修的 PSD**。若 `can_stage` 为真且与原画一致，执行 `step "$J" adopt --master "$master" --execute`。现有母图应为同坐标 PNG。脚本会重读清单、图层和哈希，在空闲的 `p1` 目录保留一份工作副本。没有母图时可先省略 `--master` 检查发片。撤层对照仍需同源母图。`adopt` 不会写入任何审核结论。
- **已有正式模型**。`init "$J" --target video --source "$M" --brief "…"`。先回读 `neutral`，审查后用 `review "$J" model_input --note "$notes" --files "$J/neutral/report.json"`。接 [实际动作与检查](performance.md)。只有用户明确只要局部镜头时才在 init 加 `--shot-only`，审查独立影片后登记实际视频。做片时不需要补 PSD 或教师报告。只查串动可直接执行隔离测试。
- **已有 PSD**。`--target from-psd` 会复制一份到 `raw/avatar.psd`。原文件保持不动。确认是否为兼容的平层 RGBA，补齐同源 manifest、默认复合、同尺寸原画及 `work/orig_normalized.png`。如已过 P1.5，把已核对的 PSD 复制到 p1/avatar.psd，并接入对应的 `edges`、`qc` 报告，复核 PSD 哈希。不可重复做边缘精修。普通美术 PSD 先在副本展开组、烘焙特殊混合，按上游规范重建可追溯图层并核对合成。只有一张扁平预览时回到母图路线。
- **未精修 PSD**。用独立的原始目录 `$raw`，调用 `p15_edges.py --psd "$raw/avatar.psd" --manifest "$raw/layers_manifest_avatar.json" --orig "$master" --tag avatar --out-dir "$J/p1"`，核对本版本输出和缺失的 QC。仅在新建副本内操作。随后从第 4 节开始。
- **上游不能表达的角色**。保持同坐标 PSD、原始蒙版、约束源与核验报告。自定义绑定须提供真实可执行编译入口，按候选与正式条件分开报告。不能用 `--custom-roles` 把自定义层自动判为可发布。

## 7　增量与回退

`reopen "$J" ownership --note "指缝中一束侧发误归到手掌"` 会把该步和下游的签核移入旧记录。它不删除缓存、不重写文件。若上游会覆盖已交付内容，新建 r02，复制所需源文件和基线证据。在新目录重算计划、更新绝对路径，按同一构图复检。

| 实际改动 | 最早重跑处 | 可沿用 |
|---|---|---|
| 节奏、镜头、背景色 | scene、抽帧、完整渲染、解码 | 模型及其验证 |
| 同 PSD 的物理、参数映射 | 重新编译或配置、Core 及 VTS 验证 | 经哈希核对的教师 `--rig` |
| 框内 RGB、局部遮挡底色 | 原始层、P1.5、QC、构建与动作 | `--only <role> --reuse-refined <旧 PSD>`，仅在上游兼容校验通过后用 `--reuse-rig <旧 rig_bundle.json> --base-psd <旧 PSD>` |
| 轮廓、分叉、添层、脸型、眼口位置、发顶、领线变化 | 归属或 M0、受影响层、P1.5、完整 P2、P3、短片 | 未受影响且坐标一致的原画和参考 |
| 换母图、镜像、裁切或分辨率 | 新建任务，从 P0 做 | 已确认的需求与动作意图 |

`--rig` 与 `--reuse-rig` 不可混用。不要把校准后的文件当教师源。遇到上游拒绝复用，读拒绝原因并重新蒸馏。其他参数细节以对应版本 `references/v86_profiles.md` 为准。
