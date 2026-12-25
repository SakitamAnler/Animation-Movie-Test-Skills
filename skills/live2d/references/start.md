# 第一次用 live2d

**在 Codex 输入 `$live2d`，附上你手头的素材即可。** 不用先学参数名，也不用自己按顺序调用三个项目。

| 我现在有 | 可以直接这样说 | 技能先做什么 |
| --- | --- | --- |
| 还没有素材 | `$live2d 先帮我检查电脑能不能做完整模型。` | 看已经装好的工具、能复用的 Python 和缺失的文件，不开始生图 |
| 一张 PNG 或 JPG | `$live2d 做可以导入 VTube Studio 的角色和 5 秒演示。两只手都要动，别把衣服扯变形。` | 核对母图、风格和取景，看手、头发和衣服的遮挡关系 |
| 分层 PSD | `$live2d 用这份 PSD 做绑定。缺的层先指出来。` | 保留原件，检查图层、默认合成、口眼状态、隐藏部分和同源清单 |
| 已有角色目录或 ZIP | `$live2d 直接回放原来的待机，确认双手和发摆，给我成片。` | 找模型入口，检查贴图和动作，在副本里回放 |
| 上次的工程 | `$live2d 继续上次，先修耳后断发，脸不要改。` | 校验已选版本，定位最早需要返修的步骤，保留上一版 |
| 只想要图层 | `$live2d 只拆一份可编辑 PSD，先让我看手后面和刘海下面。` | 只走拆层与揭底检查，不要求安装模型回放或教师环境 |

**可以随时补一句要求。** 比如“保持原图比例”“手指离开脸颊时别把发丝带走”“只用本地 ComfyUI”“先给我看拆下来的发片”。技能应沿用已确认的目标和旧版证据。你无需重新描述整个角色。

## 第一次会看到什么

1. **先看材料。** 只有多个底图或多个模型版本都合理时才问你选哪个。需要修局部时，缺陷截图只用来定位。
2. **列出缺项。** 说明现在能完成什么、哪些工具由 Codex 处理、哪一步确实需要你。安装器只注册一个技能。需要的外部项目和取得方式见[依赖表](dependencies.md)。
3. **按目标制作。** 新角色先核对分区、发片揭底和接缝，再绑定。已有模型直接查可用动作。已指定最终效果时由执行者自行复核，不需要你批准每一张中间图。
4. **用成品验证。** 从带待机动作的 ZIP 重开，回放首尾、手部和发摆峰值。检查视频能否完整解码。最终附上使用说明，明确是否做了 VTS 实机或面捕测试。

### 有些步骤只需你做一次

- 需要制作模型或出片且电脑没有 Web Core 时，在 [Live2D 中文官网](https://www.live2d.com/zh-CHS/sdk/download/web/) 阅读条款并按需下载 **Cubism SDK for Web**。解压后回复「`$live2d SDK 在 D:/Tools/CubismSdkForWeb，帮我配好并接着做。`」无需上传 SDK。
- 从图建模还需要 [THA4 源码和五个权重](dependencies.md#只缺-tha4-怎么办)。已有权重目录或 ZIP 直接说路径。作者标注模型采用 [CC BY-NC 4.0](https://github.com/pkhungurn/talking-head-anime-4-demo#disclaimer)。确认要下载时才获取约 610 MB 的原版模型 ZIP。
- 有 ComfyUI 可以直接说明安装目录。技能可借用现有 PyTorch。需要补画时再核对本机工作流和模型。**只借用 Python 无需开启 ComfyUI 服务。**
- 只有单个 `.moc3` 缺贴图和配置时，补上模型目录或完整 ZIP。只有运行模型且手指从未独立绑定时，要做新指节动作还需分层资料或原图。

### 交付后怎么用

先看 `performance.mp4` 的动作，再解压 `VTS-with-idle.zip`。将**包含模型入口、动作和贴图的整个角色目录**放入 VTube Studio 的 `Live2DModels`，保留旧版备份。从模型列表选择新角色。先看待机，再测试跟踪。[官方导入图解](https://github.com/DenchiSoft/VTubeStudio/wiki/Loading-your-own-Models)

若视频在动、导入后没动，告诉 Codex「`$live2d 对比视频和当前模型用的是不是同一份待机，先不要改模型。`」执行者应对比实际加载版本、入口引用、动作文件、物理和跟踪覆盖情况。

---

## 给执行者的最短操作路径

以下由执行者在本地完成。向用户说明结果即可。使用可信的技能目录与安装配置，不执行角色包自带的程序。命令默认以 Windows PowerShell 为例，其他系统直接向同一 Python 脚本传入对应路径。

### 第一次定位

~~~powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$S = Join-Path $homeDir "skills/live2d"
$ctl = "$S/scripts/live2d.py"
$config = "$homeDir/live2d-runtime/local.json"
$py = if (Test-Path -LiteralPath $config) { (Get-Content -LiteralPath $config -Raw -Encoding UTF8 | ConvertFrom-Json).Python }
if (-not $py -or -not (Test-Path -LiteralPath $py)) { $py = "python" }
& $py $ctl guide
~~~

若是 npx 项目安装，在执行代码前将 `$S` 那行换成 `$S = (Resolve-Path -LiteralPath ".agents/skills/live2d").Path`，或使用当前技能的绝对路径。`$config` 继续指向用户的 Codex 主目录。先在可信位置检查解释器能运行，Windows 商店别名失效时改用已找到的 Python 3.10+ 实际路径。执行 `find-local.ps1` 查看候选。缺少配置可直接从技能目录[补依赖](dependencies.md#只下载了技能文件夹)，配置后再次读取 `$py`。

### 按本轮素材选一条

- 只查机器。执行 `& $py $ctl guide --target full`。只拆 PSD 或仅回放就改用 `psd` 或 `video`。准备建模时再执行 `doctor --target full --probe-teacher`。只读引导不等同于已通过检查。
- 用户发了文件。把 `$source` 设为绝对路径，执行 `& $py $ctl guide --source "$source" --json`。先读 `missing_now`、`missing_later` 和 `setup`，需要具体文件名再查 `environment.next_steps`。已能开始的工作继续做。只有用户授权的下载、安装或生成才实际执行。
- 用户说“继续上次”但没给路径。用 `& $py $ctl guide --resume --json` 查当前项目的 `jobs`，或在 `--resume` 后传已知的工程父目录。只查本层和下面两层。单一记录会校验后直接返回进度。若返回 `candidates`，按对话和角色选中版本再用 `--job`，无法区分时只问版本。`issues` 表示任务记录有问题，先保留原件并检查。
- 已有 `job.json`。运行 `& $py $ctl guide --job "$J" --json`。核对 `brief`、`reviewed` 和 `next`。证据过期时不要重新写哈希，退回 [版本与回退](runbook.md#7增量与回退)。
- 只装了代码没有工作区。使用用户当前项目下的新版本目录。没有用户给定的交付目录时，工作目录例如 `jobs/角色名/r01`。不要把用户角色写入技能仓库。

~~~powershell
$J = Join-Path (Get-Location) "jobs/角色名/r01"
& $py $ctl guide --source "$source" --job "$J" --begin --brief "$actualRequest"
& $py $ctl guide --job "$J"
~~~

`$actualRequest` 取用户已确认的目标和约束。只要 PSD 或只交模型时加 `--target psd` 或 `--target model`。`--begin` 仅建档。立绘接[分阶段制作](runbook.md)，PSD 先接[已有素材](runbook.md#6从现有输入接手)。模型 ZIP 只导入选中入口实际引用的数据文件。多入口、无入口、路径错误或缺贴图时先修复来源。

### 已有分层 PSD

运行 `& $py $ctl step "$J" inventory --execute`，检查 `raw/inventory.json` 中的画布、层数、显隐、特殊混合和同源文件。按实际发现告诉用户哪些能用、哪些需要转换。已有标准清单和精修记录并且检查通过时，运行 `& $py $ctl step "$J" adopt --master "$master" --execute`，再看发片、揭底和接缝。`$master` 是已核对的同坐标 PNG 母图。没有母图时可以先省略 `--master`，单独验层。自定义 PSD 保留原件和原有绑定方案，按 [已有素材接手](runbook.md#6从现有输入接手) 继续。

### 现成模型到最终视频

1. 执行 `& $py $ctl step "$J" inspect --execute`。查看 `neutral/controls.json` 的参数范围、实际网格、待机和问题。结合角色外观确认可见手数。先处理缺映射和控制，再登记 `model_input`。
2. 使用[表演要求与样例](performance.md)准备 `$J/performance.json`。根据模型改实际目标、要保持不动的网格和位移阈值。每次只登记真实审片结果，下面的变量来自本次检查。
3. `perform` 默认采用实际的 VTS 待机。新编排时显式加 `--scene "$J/scene.json"` 或 `--motion "$motion"`。默认渲染 1440 × 1440、60 fps，用户指定画幅和帧率时使用 `--size 宽 高 --fps 帧率`。原画和贴图尺寸单独核对。

~~~powershell
& $py $ctl review "$J" model_input --note "$modelReview" --files "$J/neutral/report.json" "$J/neutral/controls.json"
& $py $ctl step "$J" perform --execute
& $py $ctl guide --job "$J"
~~~

4. 打开 `perform01/shot/out/loop.mp4`、`beats-*.jpg` 和关键帧。对照 `perform01/proof/performance.json`。不动、穿帮、串动都要修复，不能用一句审片笔记替代检查。
5. 审片通过后才打包。`deliver` 自动从 ZIP 解压复播。若包已完成但复播中断，单独执行 `step "$J" replay --execute`，不要重做整个镜头。

~~~powershell
& $py $ctl step "$J" deliver --execute --visual-review-complete --note "$visualReview"
& $py $ctl review "$J" movie --note "$finalReview" --files "$J/perform01/shot/report.json" "$J/perform01/proof/performance.json"
& $py $ctl guide --job "$J"
~~~

每一步查退出码，先解决失败再继续。新角色过了 `release` 后也从本节第 2 步进入表演。完整交付时确认 `delivery` 中有视频、动作包、说明和复播证据。实机加载、摄像头跟踪、Cubism 编辑器源工程都只按实际验证结果报告。

### 如果中途退出

先用 `guide --job "$J" --json` 读取当前任务，核对 `paths.take`、`paths.proof`、`paths.delivery`。以上命令示范默认目录。换版本后用实际路径登记。

| 已有证据 | 怎么接着做 |
| --- | --- |
| 只有部分帧，没有渲染报告 | 先查进程和日志。仍在渲染时继续观察，确认失败后保留旧目录，使用 `--take` 指定新一轮输出 |
| 有完整的 `shot/report.json` 和视频，但动作检查中断 | 用 `step "$J" verify --execute`，只补动作检查，旧报告保留。已有镜头在别处时加 `--take "$take"` |
| 已审片打包，但复播中断 | 用 `step "$J" replay --execute`，检查 ZIP 与已审片视频，不重新生成角色 |
| 改了手势、贴图或母图 | 用 [增量与回退](runbook.md#7增量与回退) 决定从哪一步返工。不可把旧版签核套到新版 |
