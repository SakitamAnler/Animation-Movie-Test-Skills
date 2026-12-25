[合集首页](../README.md) / [live2d](../skills/live2d/README.md) / 安装

# 安装 live2d

只选一种安装方式。已经用过 `$live2d` 时，先看[如何更新](#更新与排查)，避免同一项目出现两份同名技能。

[让 Codex 安装](#让-codex-安装) · [只装到当前项目](#安装到当前项目) · [在多个项目里用](#首次安装) · [复用 ComfyUI](#复用-comfyui-和补齐-tha4) · [核对环境](#验证安装)

技能注册后，用 Python 3.10 或更新版本运行制作脚本。`--with-tools` 会安装缺少的 [EasyVtuberLive2D](https://github.com/yuyuyzl/EasyVtuberLive2D)、[live](https://github.com/vibe-motion/live) 和本次目标需要的 [Python 基础包](../skills/live2d/requirements.txt)。[按任务查看全部依赖](../skills/live2d/references/dependencies.md)

| 想完成的事 | 基础工具之外要准备 | 检查目标 |
| --- | --- | --- |
| 分层、整理 PSD | 补画时需要本地 ComfyUI、可用的工作流及相应模型 | `psd` |
| 用现有角色演示动作 | Node.js、[官方 Cubism SDK for Web](https://www.live2d.com/zh-CHS/sdk/download/web/) 中的 Core JS、完整的运行模型目录 | `video` |
| 从立绘生成 VTube Studio 模型和演示 | 上述环境、[THA4](https://github.com/pkhungurn/talking-head-anime-4-demo) 的源码与 mode_07 权重、适配设备的 PyTorch | `full` |
| 模型实机加载与面捕 | VTube Studio，使用真人跟踪时还需设备和权限 | 在应用内另行测试 |

## 让 Codex 安装

复制下面这段到 Codex。最后一行可以换成“只检查现有 PSD”或“我有模型 ZIP，只要视频”。

~~~text
请从 https://github.com/SakitamAnler/Animation-Movie-Test-Skills
安装 skills/live2d，只注册 live2d。已有旧版就保留配置，按原方式备份和更新。
先找本机的 ComfyUI 和已有工具。只补缺失的基础工具，下载权重前告诉我用途和大小。
我要从立绘做模型和视频。
~~~

装完在新会话里输入 `$live2d`，检查[技能名称和本机环境](#验证安装)。

## 安装到当前项目

在项目根目录使用 Git 和 [Node.js 22.20 或更新版本](https://github.com/vercel-labs/skills#quick-start) 运行以下命令。

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills --skill live2d -a codex
~~~

1. 确认项目中出现 `.agents/skills/live2d/SKILL.md` 和 `skills-lock.json`。在同一项目新开 Codex 会话，输入 `$live2d 先查环境，复用已有工具。`
2. 说明手头有立绘、PSD 还是模型包。等 Codex 列出缺项，再让它配置本次要用的工具。已有 ComfyUI 时告诉它安装目录。
3. 用现有模型出片时，按[官方 Web SDK 步骤](#配置网页端核心库)准备 Core。只拆层可跳过。最后按[验证安装](#验证安装)检查本次目标。

**手动配置**　下面以现有模型出片为例。从项目根目录运行。已有 ComfyUI 时可在命令末尾加 `--comfy-python "D:/ComfyUI/.venv/Scripts/python.exe"`，换成你自己的路径。

~~~sh
python .agents/skills/live2d/install.py --configure --with-tools --target video
~~~

按需将 `video` 换成 `psd` 或 `full`。技能留在项目里。工具和路径保存在用户的 `$CODEX_HOME/live2d-runtime`，默认是 `~/.codex/live2d-runtime`，同一用户的项目共用这份配置。

本页后续命令以合集为例。用项目安装时，将 `skills/live2d/install.py` 换成 `.agents/skills/live2d/install.py`，把 `--install` 换成 `--configure`。单独设置 SDK 时只用 `--configure-core`。无需再执行下一节。

## 首次安装

**多个项目共用**　用下面的 Python 安装器把技能装到 Codex 用户目录。已有 ComfyUI 时先看[复用已有环境](#复用-comfyui-和补齐-tha4)，再执行第三行。

在终端确认 `git --version` 和 `python --version` 能运行。Python 需 3.10 或更高版本，Windows 上可用 `py -3.11` 代替 `python`。若已下载 ZIP，解压后进入含 `skills` 子目录的合集根目录，跳过前两行。

~~~sh
git clone https://github.com/SakitamAnler/Animation-Movie-Test-Skills.git
cd Animation-Movie-Test-Skills
python skills/live2d/install.py --install --with-tools
~~~

省略 `--install` 可只看计划。`--with-tools` 会拉取缺失的 EasyVtuberLive2D 与 live，建立 Python 虚拟环境并安装基础依赖。已经有对应工具时优先复用。新下载的依赖位于 `live2d-runtime`，全新安装的技能列表里只增加 `live2d`。

**按目标精简安装。** 只拆层时在第三行末尾加 `--target psd`，跳过 live 和视频包。仅回放时加 `--target video`，跳过 PSD 专用包。这两种用途都无需 THA4。后续可以用 `python skills/live2d/install.py --configure --with-tools --target full` 补基础工具。

接下来直接看 [第一次使用](../skills/live2d/references/start.md)。不必先学命令。若卡在某一步，可以把文件路径和最后一条错误告诉 `$live2d`，让它从现有工程查起。

## 复用 ComfyUI 和补齐 THA4

已从 Codex 安装新版 `live2d` 的用户可直接[在技能目录配置依赖](../skills/live2d/references/dependencies.md#只下载了技能文件夹)。不必再下载整个合集。

**已有 ComfyUI 时**，可以用下面的命令替换首次安装的最后一行。已安装旧版时先更新合集源码，在 `--install` 后加 `--update`。便携版常见路径为 `D:/ComfyUI_windows_portable/python_embeded/python.exe`。无需启动服务或改动原来的包。

~~~powershell
python skills/live2d/install.py --install --with-tools --comfy-python "D:/ComfyUI/.venv/Scripts/python.exe" --device auto
~~~

**只差 THA4 源码和权重时**，已有的 Python、Easy、live 和 Web Core 可以保留。先看[模型许可 CC BY-NC 4.0](https://github.com/pkhungurn/talking-head-anime-4-demo#disclaimer)。确认要下载时执行下面的命令，模型 ZIP 约 610 MB。只有拆层或回放需求的用户跳过这一步。

~~~powershell
python skills/live2d/install.py --configure --with-tha4
~~~

- 已有官方 ZIP，在命令末尾加 `--tha4-weights "D:/Models/tha4-models.zip"`。已解压时传入直接包含五个 `.pt` 文件的目录。
- 已有源码和权重，用 `--tha4 "D:/tools/tha4" --tha4-weights "D:/Models/tha4"` 替换 `--with-tha4`。无需下载训练数据。详见 [THA4 文件清单](../skills/live2d/references/dependencies.md#只缺-tha4-怎么办)。
- AMD 建议先用 `auto`，按实际 PyTorch 检查 ROCm/HIP、已有的 DirectML 和 CPU。DirectML 属于实验路径。`--device rocm` 或 `--device directml` 可强制验证，设备不支持时会报错。使用 CPU 也需要完整的五个权重。
- 尚无 PyTorch 且没有可借用的 ComfyUI 环境时，按 [PyTorch 官方指引](https://pytorch.org/get-started/locally/) 为独立环境选择匹配的构建。不要用 NVIDIA 安装命令替换已有的 AMD 环境。

## 配置网页端核心库

制作模型、检查动作或导出演示需要 Cubism SDK for Web 中的 Core JS。`--with-tools` 不含 SDK。仅拆分 PSD 可跳过。已有官方 SDK 的用户直接从第 3 步开始。

1. 在电脑上打开 **[Live2D 中文官网 · Cubism SDK for Web 下载页](https://www.live2d.com/zh-CHS/sdk/download/web/)**。阅读软件许可协议及隐私政策，自行决定是否同意，按页面说明填写信息。
2. 找到 **Cubism SDK for Web** 一栏，选择 **下载最新版**。将 ZIP 解压到打算长期保留的目录。请选 Web 版，Cubism Editor、Unity 版和 Native 版均不适用。
3. 打开解压后的目录，找到包含 `Core/live2dcubismcore.min.js` 的那一层。若解压后有两层同名文件夹，选能直接看到 `Core` 的内层。无需上传 SDK 文件。
4. 在 Codex 中发送下面这句，换成实际目录。

~~~text
$live2d 配置 SDK，解压目录是 D:/Tools/CubismSdkForWeb，保存后检查模型回放环境。
~~~

也可在合集根目录手动配置。以下命令只保存路径，不会重新安装技能或下载工具。

~~~sh
python skills/live2d/install.py --configure-core "D:/Tools/CubismSdkForWeb"
~~~

首次安装时也可以将 `--core "D:/Tools/CubismSdkForWeb"` 加到安装命令末尾。两种方式均接受 SDK 根目录、`Core` 子目录或 JS 文件的完整路径。使用自定义 `--home` 安装时，配置命令应指定同一个 `--home`。

继续做 [安装检查](#验证安装)。`CUBISM_CORE` 为 `true` 表示找到了文件。若仍为 `false`，先确认解压路径，再检查旧的环境变量是否覆盖了本地配置。实际回放还需要 Node.js 及完整模型。

## 复用现有环境

已有依赖的用户可用下面的命令替代首次安装命令。如果刚才已安装，在 `--install` 后加 `--update`。这些参数都只指定本机路径，无需把文件复制进仓库。

~~~powershell
python skills/live2d/install.py --install --python "D:/env/Scripts/python.exe" --easy "D:/tools/EasyVtuberLive2D" --live "D:/tools/live" --core "D:/SDK/Core/live2dcubismcore.min.js" --tha4 "D:/tools/tha4"
~~~

`--python` 和 `--with-tools` 二选一。使用现成 Python 时先确认它装有 [基础依赖](../skills/live2d/requirements.txt)，完整建模要在同一环境准备 PyTorch。只有现成模型时可以省略 `--tha4`。

## 验证安装

打开 Codex 新会话，输入 `$live2d`。标题应为 `live2d`，中文说明为“从立绘拆层、绑定手势与发摆，生成 VTube Studio 模型和演示视频”。如果还没有素材，可以先这样说。

~~~text
$live2d 只检查本机能否用现成模型出片，列出缺少的工具。不要开始生成。
~~~

也可以直接执行检查。先通过 `--with-tools` 或指定已有环境完成工具配置。以下示例验证已有模型出片，将 `video` 换成表中的检查目标可切换任务。

**Windows · PowerShell**

~~~powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$config = Get-Content -LiteralPath "$homeDir/live2d-runtime/local.json" -Encoding UTF8 -Raw | ConvertFrom-Json
$py = $config.Python
$S = "$homeDir/skills/live2d"
# 若通过 npx 安装，在可信项目根目录改用下一行
# $S = ".agents/skills/live2d"
& $py "$S/scripts/live2d.py" doctor --target video
~~~

要验证完整建模，请改用下面的命令。它会检查源码位置、五个权重的摘要和设备，运行两个不同姿态。`teacher.backend` 显示实际选择，`teacher.failed_attempts` 记录回退原因。只有 `checks.teacher_probe` 为真才表示这次推理通过。整套环境还需检查其余项目和退出码。

~~~powershell
& $py "$S/scripts/live2d.py" doctor --target full --probe-teacher
~~~

**macOS / Linux · Shell**

~~~sh
home_dir="${CODEX_HOME:-$HOME/.codex}"
py="$(python -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["Python"])' "$home_dir/live2d-runtime/local.json")"
skill="$home_dir/skills/live2d"
# 若通过 npx 安装，在可信项目根目录改用下一行
# skill=".agents/skills/live2d"
"$py" "$skill/scripts/live2d.py" doctor --target video
~~~

`checks` 中每项应为有效路径或 `true`，`missing_scripts` 应为空。`doctor` 检查的是依赖是否就位。用 [已有模型回放](live2d.md#从现有模型开始) 确认能否得到实际画面。示例验收使用 Windows、Python 3.11。其他系统的命令供适配时参考。

## 更新与排查

**用 npx 安装的项目**　在原项目根目录先检查，再更新这一项。有本地改动时先备份或提交，更新后核对 `skills-lock.json`，重新打开会话。详见 [skills 命令说明](https://github.com/vercel-labs/skills/blob/main/docs/commands.md#skills-update)。

~~~sh
npx skills check live2d -p
npx skills update live2d -p
~~~

**用 Python 安装的用户**　在克隆的合集根目录执行更新。ZIP 用户下载新版本解压后，直接执行第二行。

~~~sh
git pull --ff-only
python skills/live2d/install.py --install --update
~~~

安装器将旧技能和配置备份到 Codex 主目录的 `backups` 下。更新技能会沿用已配置的工具，保留用户原有的依赖版本。不要从已安装的 `skills/live2d` 副本中更新它自己。

| 看到的情况 | 先检查这里 |
| --- | --- |
| 输入 `$live2d` 没有选项 | 项目安装时在同一项目打开会话，检查 `.agents/skills/live2d/SKILL.md`。用户安装时检查 `$CODEX_HOME/skills/live2d/SKILL.md` |
| 已用 npx 安装却提示“请先安装” | 先更新到支持项目配置的版本，再运行 `python .agents/skills/live2d/install.py --configure --with-tools --target video`，按需要改目标 |
| 提示 `Already installed` | 从合集源码运行 `--install --update`，保留旧版本备份 |
| 缺 `CUBISM_CORE` | `--core` 要指向官方的 `live2dcubismcore.min.js` 文件，检查 Node.js 命令是否可用 |
| 装完只能拆层 | 核对目标所需的 Core、教师权重与实际使用的 Python。只回放模型时用 `--target video` |
| 安装了 ComfyUI 仍提示缺 THA4 | ComfyUI 提供的 Python 和 PyTorch 可以复用。教师源码和模型权重是额外文件，按 [补齐步骤](#复用-comfyui-和补齐-tha4) 检查 |
| AMD 机器显示 `cuda` | ROCm 也使用 PyTorch 的 `cuda` 接口。查看 `teacher.backend` 和 `teacher.hip`，以实际推理检查结果为准 |
| 显示 `fresh reliable THA4 rig required` | 检查 `p2/teacher-runtime.json` 的 `unreliable` 和表情分层。已成功采样时，重新安装依赖不能修复口型或眼睛的可靠性 |
| 服务在线但不能补画 | 检查 [工作流、模型名和 API 格式](../skills/live2d/references/comfy.md)，不要把用户的素材上传到其他服务 |

[开始第一个角色](live2d.md) · [查看实测样例](silver-r2.md)
