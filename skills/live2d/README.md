# live2d

[技能合集](https://github.com/SakitamAnler/Animation-Movie-Test-Skills) · [动作演示](https://github.com/SakitamAnler/Animation-Movie-Test-Skills#live2d) · [安装](#从仓库安装) · [制作手册](references/runbook.md) · [示例](examples/)

在 Codex 输入 `$live2d`，附上立绘、分层 PSD 或完整模型 ZIP。你可以只做拆层，也可以继续绑定、编排手势，输出 VTube Studio 角色包和用这个包回放的演示视频。

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills --skill live2d -a codex
~~~

在项目根目录运行，需要 Git 和 [Node.js 22.20+](https://github.com/vercel-labs/skills#quick-start)。新开 Codex 会话，输入 `$live2d 先查环境，能复用的工具继续用。` 这条安装命令只注册技能，后续按任务[配置外部工具](references/dependencies.md#只下载了技能文件夹)。已装用户直接使用原来的入口。

## 怎么说

**[第一次使用，按已有素材选一句](references/start.md)**　·　[缺少的项目怎么补](references/dependencies.md)　·　[按问题返修](references/dialogue.md)

~~~text
$live2d 用这张最终立绘做 VTube Studio 角色和五秒演示。
保留姿势和颗粒。把手移开，看看后面有没有断发。
刘海、编发和耳后分别检查。用本机 ComfyUI 补画，
保持原图尺寸和位置，脸和衣服不动。
~~~

已有模型时，直接说「`$live2d 这是完整模型 ZIP。沿用待机动作，检查双手与头发，给我视频和能导入的角色包。`」

返修可以接着说「这版挥手时头发也在动。固定镜头，单独测试手腕和发梢，再修错误的联动。」

## 流程

~~~text
已确认的母图
  → P0 透明边缘与原图坐标
  → Color-ID 规划 → 像素归属复核 → 前发总成 M0
  → 独立部件与遮挡补全 ⇄ 本机 ComfyUI
  → P1.5 边界精修 → PSD 回读、实层分色、错位揭底
  → THA4 教师 → Cubism 编译、物理和参数映射
  → 官方 Core 实测 → VTS 审核与打包
  → live 编排 → 实模渲染、动作峰值抽帧和 MP4 解码
~~~

| 用途 | 需要的本地工具 | 主要输出 |
|---|---|---|
| 拆层或只要 PSD | EasyVtuberLive2D、Python，需要补图时用 ComfyUI | 分层 PSD、透明原尺寸 PNG、清单、分区图和接点证据 |
| 做模型 | 上一行加真实 THA4 教师环境、Node.js 和官方 Cubism Core | 可重建绑定资料、运行时模型与通过审核的 VTS 包 |
| 用已有模型出片 | EasyVtuberLive2D 的回读与光栅模块、官方 Core、Node.js、live、FFmpeg | 场景、基础 motion3、物理轨迹、实模视频及验证报告 |
| 实机核验 | VTube Studio，真人面捕另需设备与授权 | 应用加载和实测范围记录 |

## 从仓库安装

**已用 npx 安装**　在项目根目录运行 `python .agents/skills/live2d/install.py --configure --with-tools --target video` 配置已有模型回放。拆层用 `psd`，从立绘或 PSD 建模用 `full`。工具保存在用户的 `live2d-runtime`。无需再运行 `--install`。更新前备份项目内的改动，运行 `npx skills update live2d -p`。

**[先看外部项目清单与下载入口](references/dependencies.md)**。只用一个 `$live2d` 入口。EasyVtuberLive2D 负责分层、编译与回读，live 负责编排与渲染。只有从立绘或 PSD 建模才要用 PyTorch、THA4 源码和五个模型文件。

**首次制作模型或出片**　请在电脑上打开 [Live2D 官方中文下载页](https://www.live2d.com/zh-CHS/sdk/download/web/)，阅读并按需同意页面条款，在 **Cubism SDK for Web** 下选择“下载最新版”。将 ZIP 解压到固定位置，找到含有 `Core/live2dcubismcore.min.js` 的目录。仅拆分 PSD 可跳过此步。

安装后直接告诉 Codex「`$live2d 配置 SDK，解压目录是 D:/Tools/CubismSdkForWeb`」，或在本模块目录执行 `python install.py --configure-core "D:/Tools/CubismSdkForWeb"`。换成自己的路径。已有官方 Web SDK 时可沿用，无需重复下载。

<details>
<summary><strong>在多个项目共用技能，使用 Python 安装器</strong></summary>

下面的命令在含有 `install.py` 的**模块目录**执行。从合集根目录先运行 `cd skills/live2d`。使用 Python 3.10 以上版本。Windows 可把 `python` 换成 `py -3.11`。默认只显示安装计划。已有依赖时用下面第一种方式，路径换成你已有的安装。仅安装技能可省略所有路径选项，后续用环境变量指定工具。

~~~powershell
python install.py
python install.py --install --easy "D:/tools/EasyVtuberLive2D" --live "D:/tools/live" --core "D:/tools/CubismSdkForWeb/Core/live2dcubismcore.min.js" --tha4 "D:/tools/tha4" --python "D:/tools/venv/Scripts/python.exe"
~~~

还没安装 Easy 和 live 时，可以显式选择联网获取它们，并在专用虚拟环境安装基础 Python 依赖。需要 Git。另行提供自己取得的官方 Core 和教师环境。

~~~powershell
python install.py --install --with-tools
~~~

**已有 ComfyUI 和 PyTorch** 时，用下面一行替换上面的基础安装。安装器在技能自己的目录创建环境，只补其中缺少的包。把示例改为实际解释器路径。旧版用户在 `--install` 后加 `--update`。

~~~powershell
python install.py --install --with-tools --comfy-python "D:/ComfyUI/.venv/Scripts/python.exe" --device auto
~~~

**如果只缺 THA4**，可用 `--tha4` 指向源码，`--tha4-weights` 指向已有权重目录或原版 ZIP。阅读[作者的模型许可 CC BY-NC 4.0](https://github.com/pkhungurn/talking-head-anime-4-demo#disclaimer)并确认下载后，可执行 `python install.py --configure --with-tha4`，完整权重 ZIP 约 610 MB。AMD 机器务必用配置的解释器执行 `scripts/live2d.py doctor --target full --probe-teacher`。查看[设备选择、回退与验证方法](references/dependencies.md#amd-和其他设备)。

- 新安装只向技能目录写入 `live2d`。安装器把缺少的 Easy 和 live 放到独立的 `live2d-runtime` 目录，使用已测试的 [Easy 版本](https://github.com/yuyuyzl/EasyVtuberLive2D/tree/15f60358a878a5ebeaee89d645e5e307fd337067) 与 [live 版本](https://github.com/vibe-motion/live/tree/dcc5ee8384497c351b725ec1eff23ba17c16377d)。已有工具会继续沿用，安装器保留用户自己安装的其他技能。
- 默认安装到 `~/.codex/skills/live2d`。可设置 `CODEX_HOME` 或指定 `--home`。本地工具路径写进同一 Codex 主目录的 `live2d-runtime/local.json`，不进入仓库。后续以其中的 Python 运行脚本，环境变量可覆盖路径。
- 更新技能从最新仓库使用 `--install --update`，原技能和配置会备份到同一 Codex 主目录下的 `backups`。只配置依赖则可[在已安装副本中使用 `--configure`](references/dependencies.md#只下载了技能文件夹)。随后在可用该技能的新对话里调用 `$live2d`。
- `--with-tools` 不会获取权重、SDK、VTube Studio、ComfyUI、GPU 版 PyTorch 或用户角色。缺少授权依赖时会指出具体环节。已有运行模型的用户可以跳过生图和 THA4。
- 使用时直接说“`$live2d` 按原图完成 VTS 角色和演示，保留双手动作、头发和表情联动，自己复查交付”。执行者负责绘制层级表、按角色创建绑定和动作检查计划，不用用户先学参数名。

</details>

## 手动安装与环境检查

<details>
<summary><strong>手动指定工具路径、依赖版本和 Python 解释器</strong></summary>

已有本地环境时，先在作品目录运行 `& "$HOME/.codex/skills/live2d/scripts/find-local.ps1" | ConvertTo-Json` 检查候选。按 [实操手册](references/runbook.md) 选择已安装的依赖，只安装缺失项。

1. 把合集里的 `skills/live2d` 目录放到 `$CODEX_HOME/skills/live2d`，默认是 `~/.codex/skills/live2d`。根下应直接看到 [SKILL.md](SKILL.md) 和 `agents/openai.yaml`。也可以按工作区约定放在 `.agents/skills/live2d`。避免同时启用多份同名技能。
2. 按需要准备 [EasyVtuberLive2D](https://github.com/yuyuyzl/EasyVtuberLive2D) 和 [live](https://github.com/vibe-motion/live)。可直接使用用户已有安装，无需复制它们的源码到本仓库。实现对照的 Easy 版本为 `15f60358a878a5ebeaee89d645e5e307fd337067`。live 需要 `scripts/motion.py` 的 `track` 和 `scripts/render.py` 的 `main(renderer_class)`。上游更新后重新检查接口。
3. 使用 Python 3.10+，建议 3.11 的独立环境。按 [requirements.txt](requirements.txt) 安装基础依赖。正式蒸馏另按设备安装匹配的 PyTorch、[THA4](https://github.com/pkhungurn/talking-head-anime-4-demo) 源码与 mode_07 权重。运行模型需从 [Live2D 官方](https://www.live2d.com/zh-CHS/sdk/download/web/) 获取适用的 Core JS。视频需要支持 libx264 的 FFmpeg，找不到系统命令时会尝试使用 imageio-ffmpeg。
4. 生成素材时使用已配置的本机 ComfyUI 及可信的 API 工作流。仓库提供单参考图模板，不含模型。多参考和其他模型接法见 [本地生成](references/comfy.md)。本技能不会自动启动服务、下载权重、切换到云端或上传素材。

以下示例在空的依赖目录使用 PowerShell 7，已有安装时直接设置路径。变量只对当前会话有效。路径中有空格时保留引号。在 macOS 或 Linux 上将环境变量改用 `export`，Python 入口改为相应解释器。

~~~powershell
$S = (Resolve-Path "$HOME/.codex/skills/live2d").Path
git clone https://github.com/yuyuyzl/EasyVtuberLive2D.git EasyVtuberLive2D
git -C EasyVtuberLive2D checkout --detach 15f60358a878a5ebeaee89d645e5e307fd337067
git clone https://github.com/vibe-motion/live.git live
git -C live checkout --detach dcc5ee8384497c351b725ec1eff23ba17c16377d
$env:EASYVTUBER_ROOT = (Resolve-Path ./EasyVtuberLive2D).Path
$env:LIVE_SKILL_ROOT = (Resolve-Path ./live).Path
$env:CUBISM_CORE = "D:/tools/CubismSdkForWeb/Core/live2dcubismcore.min.js"
$env:THA4_ROOT = "D:/tools/talking-head-anime-4-demo"
$env:NB3_BACKEND = "manual"
$env:PYTHONUTF8 = "1"
py -3.11 -m venv .venv
$py = (Resolve-Path .venv/Scripts/python.exe).Path
& $py -m pip install -r "$S/requirements.txt"
& $py "$S/scripts/live2d.py" doctor --target video
~~~

按目标改为 `psd`、`model`、`from-psd` 或 `full`。工具按显式 `--easy` / `--live`、环境变量、安装器写入的本地配置、Codex 技能目录的顺序定位依赖。已有项目级副本时由执行者确认其来源并设置变量，工作目录名不会触发自动执行。

</details>

## 默认交付什么

先按 [实操手册](references/runbook.md) 完成基础模型，再走 [完整动作与同源出片](references/performance.md)。把实际动作写入 VTS 副本，重新读取模型对应的待机文件，用它渲染视频。检查手、头发、表情和身体是否真的在动。最终得到 `VTS-with-idle.zip`、`performance.mp4`、`delivery.json` 和独立制作工程。

已安装模型可以直接回放。以下用 `$S` 表示技能目录，`$py` 是已配置 Python。文件名和输出位置按实际替换。

~~~powershell
$M = (Resolve-Path "./my-model/avatar.model3.json").Path
& $py "$S/scripts/shot.py" --model "$M" --idle --size 1440 1440 --fps 60 --out "./jobs/idle01"
~~~

若只要检查现有 VTS 动作，可先看 `jobs/idle01/out/loop.mp4` 和 `out/beats-*.jpg`。需要正式成品时，以真实参数和网格 ID 填好 `performance.json`，执行以下命令。`produce` 不会覆盖原模型。

~~~powershell
& $py "$S/scripts/performance.py" produce --model "$M" --plan "./jobs/performance.json" --out "./jobs/perform01"
~~~

[双手动作示例](examples/full-scene.json) 有 31 条轨道，供有相应能力的角色参考。没有现成待机时，通过 `--scene` 提供根据该角色重新编排的循环。缺少独立手腕或手指时，先参考 [绑定扩展](examples/gestures.json) 回到源 PSD 和 P3 编译。用户只需描述期望，执行者应根据角色实际姿态拆分、确定关节、编排并检验。不要照搬示例框和参数。

## 文档与实例

| 入口 | 解决的问题 |
|---|---|
| [技能入口](SKILL.md) · [多轮对话](references/dialogue.md) | 如何接单、追问、记住偏好、响应批评和续做 |
| [分阶段命令](references/runbook.md) · [本地 ComfyUI](references/comfy.md) | 如何在人工后端停点接力、回到母图坐标、复用缓存 |
| [发片和遮挡](references/parts.md) · [案例复盘](references/casebook.md) | 如何检查白边、分叉、手指负空间、错误底板与发片连接 |
| [绑定与镜头](references/rig-motion.md) · [验收与交付](references/release.md) | 如何识别串动、做真人面捕前的核验、区分候选和正式包 |
| [样例目录](examples/) · [交接表](examples/handoff.md) | 部件表、位移框、隔离测试、动作曲线、生成模板和交付记录 |

## 验证与发布边界

运行 `python -m unittest discover -s tests -v` 可离线检查脚本。实机回归另需可信模型和官方 Core。示例中的部件名、位移与坐标用于解释格式，必须按新角色重建。默认无音频。普通混合模型的 CPU 演示无法代替 VTS 真人面捕。正式发布需要项目证据与视觉验收。运行时 `moc3` 不等同于可在 Cubism Editor 里重开的 `cmo3`。

本仓库只放技能、适配脚本、测试与脱敏示例。任务目录请放在技能外。公开前检查 Git 暂存内容，排除工程原图、模型、日志、绝对路径和密钥。第三方软件、素材、SDK 与权重需按各自条款取得并使用。仓库未附带其授权或文件。
