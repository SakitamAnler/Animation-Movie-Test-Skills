[合集首页](../README.md) / [live2d](../skills/live2d/README.md) / 安装

# 安装 live2d

安装的目标是让 Codex 识别 **`$live2d`**。它会按任务调用依赖。你只需要准备当前任务要用的工具。

基础安装包括 [EasyVtuberLive2D](https://github.com/yuyuyzl/EasyVtuberLive2D)、[live](https://github.com/vibe-motion/live) 和 [基础 Python 包](../skills/live2d/requirements.txt)，含视频编码工具 imageio-ffmpeg。[全部外部项目的用途和下载入口](../skills/live2d/references/dependencies.md) · [已有 ComfyUI 或 AMD 显卡](#复用-comfyui-和补齐-tha4)

| 想完成的事 | 基础安装之外要准备 | 检查目标 |
| --- | --- | --- |
| 分层、整理 PSD | 补画时需要本地 ComfyUI、可用的工作流及相应模型 | `psd` |
| 用现有角色演示动作 | Node.js、[官方 Cubism SDK for Web](https://www.live2d.com/zh-CHS/sdk/download/web/) 中的 Core JS、完整的运行模型目录 | `video` |
| 从立绘生成 VTube Studio 模型和演示 | 上述环境、[THA4](https://github.com/pkhungurn/talking-head-anime-4-demo) 的源码与 mode_07 权重、适配设备的 PyTorch | `full` |
| 模型实机加载与面捕 | VTube Studio，使用真人跟踪时还需设备和权限 | 在应用内另行测试 |

## 首次安装

**让 Codex 代办**　复制[首页的安装请求](../README.md#技能目录)到 Codex。必要时把“从立绘做模型和视频”改成“只检查现有 PSD”或“我有模型 ZIP，只要视频”。装完在新会话输入 `$live2d`，选项名是 `live2d`，下方有中文说明。检查通过后继续原任务。

**自己安装**　按下面三行操作。已有本地 ComfyUI 时先看[复用已有环境](#复用-comfyui-和补齐-tha4)，再执行第三行。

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

也可以直接执行检查。以下示例验证已有模型出片，将 `video` 换成表中的检查目标可切换任务。

**Windows · PowerShell**

~~~powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$config = Get-Content -LiteralPath "$homeDir/live2d-runtime/local.json" -Encoding UTF8 -Raw | ConvertFrom-Json
$py = $config.Python
$S = "$homeDir/skills/live2d"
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
"$py" "$home_dir/skills/live2d/scripts/live2d.py" doctor --target video
~~~

`checks` 中每项应为有效路径或 `true`，`missing_scripts` 应为空。`doctor` 检查的是依赖是否就位。用 [已有模型回放](live2d.md#从现有模型开始) 确认能否得到实际画面。示例验收使用 Windows、Python 3.11。其他系统的命令供适配时参考。

## 更新与排查

在克隆的合集根目录执行更新。ZIP 用户下载新版本解压后，直接执行第二行。

~~~sh
git pull --ff-only
python skills/live2d/install.py --install --update
~~~

安装器将旧技能和配置备份到 Codex 主目录的 `backups` 下。更新技能会沿用已配置的工具，保留用户原有的依赖版本。不要从已安装的 `skills/live2d` 副本中更新它自己。

| 看到的情况 | 先检查这里 |
| --- | --- |
| 输入 `$live2d` 没有选项 | 核对安装输出与 Codex 当前的 `CODEX_HOME`，确认 `skills/live2d/SKILL.md` 直接存在，重开会话 |
| 提示 `Already installed` | 从合集源码运行 `--install --update`，保留旧版本备份 |
| 缺 `CUBISM_CORE` | `--core` 要指向官方的 `live2dcubismcore.min.js` 文件，检查 Node.js 命令是否可用 |
| 装完只能拆层 | 核对目标所需的 Core、教师权重与实际使用的 Python。只回放模型时用 `--target video` |
| 安装了 ComfyUI 仍提示缺 THA4 | ComfyUI 提供的 Python 和 PyTorch 可以复用。教师源码和模型权重是额外文件，按 [补齐步骤](#复用-comfyui-和补齐-tha4) 检查 |
| AMD 机器显示 `cuda` | ROCm 也使用 PyTorch 的 `cuda` 接口。查看 `teacher.backend` 和 `teacher.hip`，以实际推理检查结果为准 |
| 显示 `fresh reliable THA4 rig required` | 检查 `p2/teacher-runtime.json` 的 `unreliable` 和表情分层。已成功采样时，重新安装依赖不能修复口型或眼睛的可靠性 |
| 服务在线但不能补画 | 检查 [工作流、模型名和 API 格式](../skills/live2d/references/comfy.md)，不要把用户的素材上传到其他服务 |

[开始第一个角色](live2d.md) · [查看实测样例](silver-r2.md)
