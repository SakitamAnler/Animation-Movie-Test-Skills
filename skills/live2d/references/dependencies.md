# 第一次用 live2d，先看手头的素材

只需调用 **`$live2d`**。它是制作流程的入口，运行时会用到其他项目。先选一行判断需要安装什么，已装的项目可以复用。

| 你想做什么 | 依赖哪些项目 | 哪些可以跳过 | 环境检查 |
| --- | --- | --- | --- |
| 只拆立绘、整理 PSD | Python 基础包、EasyVtuberLive2D。需要生成缺失的画面时再接本地 ComfyUI | live、THA4、Node.js、Web Core | `psd` |
| 已有模型，制作演示视频 | Python 基础包、EasyVtuberLive2D、live、Node.js、Cubism SDK for Web 的 Core、FFmpeg | THA4、ComfyUI、PyTorch、摄像头 | `video` |
| 从立绘或分层 PSD 建模并出片 | 上述出片工具，再加 PyTorch、THA4 源码和五个 mode_07 权重。补画按需使用 ComfyUI | 只做离线交付可暂不装 VTube Studio | `full` 或 `from-psd` |
| 直接播放完成的模型包 | VTube Studio 与完整的角色目录 | 整套制作环境 | 应用内实测 |

## 先让 Codex 查缺项

~~~text
$live2d 我要从立绘制作完整模型。先检查本机依赖，复用我的 ComfyUI Python 和 PyTorch。
分别列出已有、缺少和可以跳过的工具。不要修改 ComfyUI 环境，也不要重复下载权重。
~~~

执行者应先看安装器的 `live2d-runtime/local.json`、环境变量、用户提供的目录和 [只读探测脚本](../scripts/find-local.ps1)，再按目标运行 `doctor`。检查不会启动 ComfyUI。不要仅凭显卡名称、某个目录存在或 GPU 驱动已安装判断可以建模。用户只提供 ComfyUI 服务地址时，不能据此推断解释器路径，先核对本机启动配置或请用户指明安装目录。

## 每个外部项目负责什么

| 项目 | 用途和取得方式 |
| --- | --- |
| [EasyVtuberLive2D](https://github.com/yuyuyzl/EasyVtuberLive2D) | 分层、PSD 检查、蒸馏、编译和回读。`--with-tools` 下载已测试版本，或用 `--easy` 指向已有项目根目录。 |
| [live](https://github.com/vibe-motion/live) | 动作编排和视频渲染。`--with-tools` 一并取得，或用 `--live` 指定。两个项目都作为依赖使用，不必额外调用技能。 |
| [THA4](https://github.com/pkhungurn/talking-head-anime-4-demo) | 用五个神经网络推理角色变形。源码和模型分开取得。只有建模用到。 |
| [PyTorch](https://pytorch.org/) | 运行 THA4。优先复用已能运行的 ComfyUI 环境；安装器不会给 ComfyUI 换驱动、升级 torch 或安装另一套 GPU 版 torch。 |
| [ComfyUI](https://github.com/Comfy-Org/ComfyUI) | 执行本地生成工作流。借用 Python 不需要启动服务；需要补画时，另查运行中的服务、工作流、自定义节点和所选模型。见 [补画指南](comfy.md)。 |
| [Cubism SDK for Web](https://www.live2d.com/zh-CHS/sdk/download/web/) 和 [Node.js](https://nodejs.org/) | 官方 Core 读取模型，Node.js 执行本地检查。自行阅读官网条款、下载 Web 正式版并解压，再给出含 `Core/live2dcubismcore.min.js` 的目录。安装器不代签或分发 SDK。 |
| [FFmpeg](https://ffmpeg.org/) | 编码 MP4。可用系统命令，基础环境也提供 `imageio-ffmpeg`。 |
| [VTube Studio](https://denchisoft.com/) | 最终导入、待机播放与跟踪检查。离线演示无需读取摄像头。 |

## 只下载了技能文件夹

**用 npx 安装到了项目里**　从原项目根目录运行 `python .agents/skills/live2d/install.py --configure --with-tools --target video`。只拆层改用 `psd`，从立绘或 PSD 建模改用 `full`。已有 ComfyUI 可在同一条命令后加下文的 `--comfy-python` 参数。工具路径仍保存在用户的 Codex 主目录。下方 PowerShell 中的 `$S` 设为本项目的可信技能目录，`$homeDir` 保持不变。

如果你已通过 Codex 安装了新版 `live2d`，可以在技能目录里直接配置依赖。无需再次克隆合集。先用 `doctor` 读出缺项。若尚无本地配置，用你已有的 Python 3.10+ 执行下面的示例。Windows 便携版的解释器示例需要换成你实际的路径。

~~~powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$S = Join-Path $homeDir "skills/live2d"
# 项目安装改用 $S = (Resolve-Path -LiteralPath ".agents/skills/live2d").Path
python "$S/scripts/live2d.py" doctor --target full
python "$S/install.py" --configure --with-tools --comfy-python "D:/ComfyUI_windows_portable/python_embeded/python.exe" --device auto
~~~

`--configure` 只配置工具和运行环境，保留技能文件并备份旧配置。没有 ComfyUI 时，去掉 `--comfy-python` 及其路径。已有 Easy、live 和基础包时可省略 `--with-tools`，用 `--easy`、`--live` 和 `--python` 指定它们。后续仅需补 THA4 时看[下方选项](#只缺-tha4-怎么办)。如果旧版安装器没有 `--configure`，先按安装说明更新技能。

**按当前任务安装**。仅拆分时用 `python "$S/install.py" --configure --with-tools --target psd`，跳过 live 和视频包。只做现有模型回放时用 `--target video`，跳过 PSD 专用包。两者都可加 `--comfy-python` 指向已有环境，无需传教师设备参数。要继续完整建模时再运行 `--configure --with-tools --target full`。

## 已有 ComfyUI 的安装方式

下面的示例在**合集根目录**执行，独立模块用户把 `skills/live2d/install.py` 换成 `install.py`。基础安装需要 Python 3.10+，拉取代码需 Git。若此前已安装技能，先进入最新的合集源码目录，安装命令加 `--update` 保留旧版备份。

**先复用 Python，检查还缺什么。** 路径替换为实际用于运行 ComfyUI 的 Python。常见位置是 `ComfyUI/.venv/Scripts/python.exe`、`ComfyUI_windows_portable/python_embeded/python.exe` 或 `ComfyUI/.venv/bin/python`。可以提供只含一个候选解释器的目录。多个候选时指定可执行文件。

~~~powershell
python skills/live2d/install.py --install --with-tools --comfy-python "D:/ComfyUI/.venv/Scripts/python.exe" --device auto
~~~

安装器在 Codex 自己的 `live2d-runtime/comfy-…` 里创建虚拟环境，通过该环境自己的 `.pth` 引用原环境的包。不要执行来路不明的解释器。原来的 ComfyUI 目录要保留。只补缺失的基础包，安装器不会向原环境运行 pip install。完全离线且已有工具时去掉 `--with-tools`，用 `--easy` 和 `--live` 指定本地目录。`--python` 适合已经装齐全部依赖的单独解释器，与 `--comfy-python` 二选一。

便携版内置 Python 若缺少 `venv`，请用同架构、同主次版本的完整 Python 启动安装器，例如 `py -3.12 skills/live2d/install.py …`。不要改便携版的 `._pth` 文件。若 ComfyUI 使用专用启动脚本或 DLL 路径，普通 Python 进程可能无法直接加载同一 GPU 后端，需通过下方的实际推理检查。

## 只缺 THA4 怎么办

[THA4 作者的说明](https://github.com/pkhungurn/talking-head-anime-4-demo#download-the-modelsdataset-files)将源码与模型分开发放。**作者标注模型采用 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)**。商业用途请先向权利人核实授权。确认使用条件并同意下载后再启用 `--with-tha4`。仅安装 `--with-tools` 不下载 THA4。

| 现有文件 | 追加到安装命令的参数 |
| --- | --- |
| 源码和权重都没有 | `--with-tha4`，拉取指定版本源码及约 610 MB 的原版模型 ZIP |
| 只有源码 | `--tha4 "D:/tools/tha4" --with-tha4`，优先检查源码目录下是否已有完整权重 |
| 只有官方 ZIP 或解压后的五个文件 | `--with-tha4 --tha4-weights "D:/Models/tha4-models.zip"`，或替换为权重目录，只补源码 |
| 已有源码和独立权重目录 | `--tha4 "D:/tools/tha4" --tha4-weights "D:/Models/tha4"`，不重新下载 |
| 权重已放在源码的 `data/tha4` 或 `data/models/mode_07` | `--tha4 "D:/tools/tha4"` |

例如已经复用 ComfyUI、只差教师，在合集根目录执行第一行。仅安装了技能且已按上文设置 `$S` 时改用第二行。**两行只选一行**。源码和权重都已有时使用表中的本地参数替代 `--with-tha4`。

~~~powershell
python skills/live2d/install.py --configure --with-tha4
python "$S/install.py" --configure --with-tha4
~~~

源码目录应包含 `src/tha4/poser/modes/mode_07.py`。五个文件为 `eyebrow_decomposer.pt`、`eyebrow_morphing_combiner.pt`、`face_morpher.pt`、`body_morpher.pt`、`upscaler.pt`。本模块不训练 THA4 学生模型，不需要 `pose_dataset.pt`。下载中断或校验失败时保留已有安装，使用作者提供的官方 ZIP 重试。请勿用来源不明的同名文件替代。

## AMD 和其他设备

| 设备选项 | 行为 |
| --- | --- |
| `auto` | 优先尝试当前 PyTorch 报告可用的 GPU，再尝试已安装的 DirectML，最后是 CPU。真实教师预检会记录失败的尝试与最终选择。 |
| `rocm` | 要求 PyTorch 报告 HIP 且 GPU 可用。按 [PyTorch 的 ROCm 接口](https://docs.pytorch.org/docs/stable/notes/hip.html) 使用 `torch.cuda` 与 `cuda` 设备名。检查报告的 `backend` 才表示实际后端。 |
| `directml` | 实验路径。仅在已有兼容的 [torch-directml](https://learn.microsoft.com/en-us/windows/ai/directml/pytorch-windows) 时尝试，不自动安装。部分算子可能不支持或回到 CPU。 |
| `cpu` | 仍用五个真实权重，限制 CPU 线程和口型批量，耗时通常更长。 |
| `cuda` / `mps` | 分别要求非 HIP 的 CUDA 环境或可用的 Apple MPS。 |

显式指定设备时，预检失败会报错。不要把无声切换到 CPU 当成 AMD 加速成功。出现显存不足、算子不支持或 GPU 错误时，用 `--device cpu` 在新输出目录重试。`auto` 只在预检阶段尝试下一设备，已执行到一半的构建不会自动重跑。设备选择仅影响 THA4，不会改变 ComfyUI 服务的设备。

## 验证环境

安装后可以直接发送「`$live2d 检查完整建模环境，实际跑两次 THA4 姿态，告诉我用了哪个设备。`」以下是对应的 Windows PowerShell 操作。

~~~powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$cfg = Get-Content -LiteralPath "$homeDir/live2d-runtime/local.json" -Encoding UTF8 -Raw | ConvertFrom-Json
$py = $cfg.Python
$S = Join-Path $homeDir "skills/live2d"
# 项目安装改用 $S = (Resolve-Path -LiteralPath ".agents/skills/live2d").Path
$ctl = "$S/scripts/live2d.py"
& $py $ctl doctor --target full --probe-teacher
~~~

- `doctor --target full` 检查路径、包和设备候选。`--probe-teacher` 还会校验五个权重，实际运行中立与转头两个姿态，检查图像、形变场和非零位移。它不会提交生图任务。
- 查看 `teacher.backend`、`teacher.failed_attempts`、`teacher.probe` 及 `checks.teacher_probe`。探测完成后还要核对整个 `checks` 和退出码。教师成功但 Web Core 缺失时，仍需按提示准备 SDK。
- 只测试 CPU 时在命令末尾加 `--device cpu`。若要让实际构建也固定用 CPU，请在 `step … build --execute` 同样加上 `--device cpu`，或用安装器 `--configure --device cpu` 持久化。
- 若显式环境变量覆盖了持久配置，检查 `THA4_ROOT`、`LIVE2D_THA4_WEIGHTS`、`LIVE2D_DEVICE` 和 `CUBISM_CORE`。验证能力后继续 [分阶段制作](runbook.md)。

## 根据结果定位问题

| 结果 | 下一步 |
| --- | --- |
| `import_errors` 列出包名 | 用 `interpreter` 核对运行解释器。缺包时通过技能的安装器补齐。DLL 或二进制版本错误时先验证原 ComfyUI 是否能导入该包，保留原环境。 |
| `Easy_teacher_adapter` 失败 | 当前 Easy 的蒸馏脚本与适配版本不符。保留已有项目，另备[已验证的提交](https://github.com/yuyuyzl/EasyVtuberLive2D/tree/15f60358a878a5ebeaee89d645e5e307fd337067)，用 `--configure --easy 路径` 指向它。 |
| `THA4_source` 或 `THA4_weights` 失败 | 前者查仓库根目录，后者查 `teacher.missing_weights` 或 `teacher.error`。Git 克隆的空占位目录不包含权重。 |
| `teacher_probe` 成功，`backend` 显示 `cpu` | 已跑通 CPU 推理。若想验证 AMD 加速，用 `--device rocm` 或 `--device directml` 显式预检，查看错误信息。 |
| `teacher_probe` 成功，构建报 `fresh reliable THA4 rig required` | 打开输出目录的 `p2/teacher-runtime.json`，核对 `rig_sha256` 和 `unreliable`。检查对应的眼睛、嘴部图层和人脸取景，修正后重新采样，不得把模拟结果当成真实测量。 |
| 签收前 | `teacher_probe` 只覆盖短推理，继续检查构建、官方 Core 回读、表情、手部与发摆，按实际完成范围报告。 |
