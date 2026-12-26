# expression

给同一张立绘制作能切换的表情。可从单张立绘、现有分层 PSD、透明部件或上次的导出目录继续。先交付静态差分，需要时再做面部 Live2D。

[十种表情交互演示](https://raw.githack.com/xiaobuhua/Animation-Movie-Test-Skills/c349a3822efcf42f6dcc426f678d74f6505dfe67/assets/expression/Silver.html) · [对话与银发案例](https://github.com/xiaobuhua/Animation-Movie-Test-Skills/blob/feat/expression/docs/expression.md) · [技能指令](SKILL.md)

## 在 Codex 里开始

本分支单独安装，需 Git 和 Node.js 22.20+。在目标项目运行，已有本分支副本时直接用它的路径执行最后一行。

~~~sh
git clone --depth 1 --branch feat/expression --filter=blob:none --sparse https://github.com/xiaobuhua/Animation-Movie-Test-Skills.git expression-src
git -C expression-src sparse-checkout set skills/expression
npx skills add ./expression-src --skill expression -a codex
~~~

新开同一项目的会话，附图输入 `$expression 给这个角色制作六种表情，保留原画，导出透明 PNG 和分层 PSD。` 也可以只说 `$expression 检查环境，我只要 PNG 和 PSD。`

## 运行环境

| 目标 | 所需条件 | 可以跳过 |
| --- | --- | --- |
| 看银发展示 | 浏览器。下载 HTML 后可断网播放 | 开发环境、SDK、模型 |
| 检查和安装 | Python 3.10+，推荐 3.11。自动获取工具需要 Git、Node.js 和 npm | 不需要上传立绘 |
| 组装 PNG 和 PSD | [VN Sprite Expression Workflow](https://github.com/TongjiAI4E/VN_Sprite_Expression_Workflow/tree/8364bb7be003d1ba9eb0b5a29393790baa5bde13)，Node.js 20.9+，锁文件中的 sharp 0.35.4、ag-psd 31.0.2，[Python 依赖](requirements.txt) | Photoshop、Cubism、显卡模型 |
| 从一张图开始 | 净脸、同角度表情候选，或能获准编辑图像的工具。需要透明输出时先分离角色 | 有可用分层时直接映射 |
| 绑定面部 | 静态环境加 [EasyVtuberLive2D](https://github.com/yuyuyzl/EasyVtuberLive2D/tree/15f60358a878a5ebeaee89d645e5e307fd337067)、[模型依赖](requirements-model.txt) 和用户取得的[官方 Cubism SDK for Web](https://www.live2d.com/zh-CHS/sdk/download/web/) 中的 Core | 面部网格无需 THA4、训练或视频渲染器 |
| 实机验收 | 对应平台的 VTube Studio。真人跟踪另需用户相机或手机 | 只看静态预览可跳过 |

链接指向安装器锁定的上游提交。工具和素材的许可分别适用。仓库不附带 Core、权重、角色原工程或绘图服务凭证。组装器提取、合成并核对已准备的美术素材。缺少新表情笔触时，按[素材准备](references/artwork.md)补齐。

以下命令从安装后的技能目录运行。先确认 `python --version` 能执行。Windows 可用 `py -3.11` 或 PowerShell 的 `& (uv python find 3.11)` 替换 `python`，macOS 和 Linux 常用 `python3`。示例路径根据项目替换，工作目录置于技能目录之外。

~~~sh
python install.py
python install.py --check
python install.py --install
python scripts/expression.py guide
~~~

第一条只列计划。第二条只检查本地，缺项时返回非零。第三条才下载固定版本、执行 `npm ci`、创建独立虚拟环境并安装 Python 依赖。默认位置为 `$CODEX_HOME/expression-runtime`，未设置时使用 `~/.codex/expression-runtime`。用 `EXPRESSION_HOME` 改位置。成功后 `local.json` 只记录本机路径。制作入口自动使用配置中的解释器。

### 复用工具与追加模型依赖

已有源码、Node 依赖和 Python 环境时可以直接登记。把下面的示意路径换成可信的实际位置。指定的现有目录不执行安装、拉取或覆盖。若只复用 VN，省略 `--python` 即新建独立 Python 环境。

~~~sh
python install.py --check --vn "/tools/VN_Sprite_Expression_Workflow" --python "/tools/env/bin/python"
python install.py --install --vn "/tools/VN_Sprite_Expression_Workflow" --python "/tools/env/bin/python"
~~~

模型可复用合集 `live2d-runtime/local.json` 中的 Easy 和 Core，或用 `--easy`、`--core` 指定。只读取可信工具安装目录。请从官网自行接受授权并解压 SDK，传入 Core 文件路径。已有静态配置时先看路径差异，确认后加 `--update`。保留自选解释器时仍要显式传入 `--python` 并预先装齐模型依赖。

~~~sh
python install.py --check --model
python install.py --install --model --core "/tools/CubismSdkForWeb/Core/live2dcubismcore.min.js" --update
~~~

也可用环境变量 `VN_ROOT`、`EASYVTUBER_ROOT`、`CUBISM_CORE` 临时覆盖。检查到缺项时优先解释如何复用或补齐该项，别反复下载整个工具链。

## 制作命令

以下为执行者示例。用户不需要填写坐标。先看图与目标，再选一种起点。输出使用新目录，命令失败时不会发布半成品。

### 从立绘开始

~~~sh
python scripts/expression.py init /work/job --image /work/actor.png --crop 480 150 640
~~~

`--crop` 表示左、上、边长，保持原图 1:1。根据参考校准 [rig 示例](examples/rig.json)，准备 `/work/job/sources/clean.png` 和 `sources/expressions/<id>.png`。运行前读[美术规范](references/artwork.md)。`init` 不会自动生成表情。

~~~sh
python scripts/expression.py build /work/job --out /work/six
~~~

### 从已有图层开始

用[图层映射示例](examples/layers.json)指定现有 PSD 或 RGBA 部件。可另开一个项目独立运行，不用先做净脸提取。

~~~sh
python scripts/expression.py layers /work/art/layers.json --out /work/mapped
~~~

### 追加和口型选稿

在 `rig.json` 里把当次 `expressions` 设为 `["sleepy","resigned"]`，补齐两个新候选，保留同一净脸与校准。只用分层时给 `layers` 传本轮映射和同样的 `--previous`。

~~~sh
python scripts/expression.py build /work/job --previous /work/six --out /work/eight
python scripts/expression.py compare /work/eight --pose sleepy --box 700 538 204 128 --options /work/a.png /work/b.png /work/c.png --out /work/mouth
~~~

打开 `/work/mouth/index.html` 给用户选。字母依次对应输入的透明嘴型小图，示例的每张为 204 × 128。这里的坐标从完整画布量取。选中 A 后执行下列命令。

~~~sh
python scripts/expression.py choose /work/eight --study /work/mouth --letter A --out /work/approved
~~~

### 生成面部模型

按[面部绑定](references/live2d.md)提供真实闭眼与说话端点。已有同名姿态时参考 [motion.json](examples/motion.json)，只有静态情绪时参考[独立端点](examples/patches.json)。

~~~sh
python scripts/expression.py model /work/approved --motion /work/art/motion.json --out /work/model
~~~

## 打包和复核

| 查看位置 | 说明 |
| --- | --- |
| `preview/index.html` | 原尺寸脸部对照。连同旁边 PNG 一起保留 |
| `exports/native/` | 每个 ID 对应一张原画布 PNG，保留输入透明度 |
| `masters/Expressions.psd` | 共用底图和按需复用的部件。在 Photoshop 的「窗口 → 图层复合」切换表情 |
| `layers/`、`manifest.json` | 下一次追加、选稿和建模使用的坐标、笔触及摘要，留在工作区 |
| `qa/report.json`、`qa/vn.json` | PSD 与 PNG 读回情况。后者仅在 VN 路线生成，Photoshop 实际重开另记 |
| `VTubeStudio/<名称>/`、`qa/core.json` | 模型文件及官方 Core 回读信息。实机和相机效果需分开验证 |

~~~sh
python scripts/expression.py pack /work/approved --zip /work/Expressions.zip
python scripts/expression.py pack /work/model --zip /work/Actor.zip
~~~

静态包只含 PNG、PSD 和对照页。模型包只含运行文件。打包器核对归档清单、CRC 和解压内容摘要，不含 SDK、绝对路径配置或原始工程。每次替换必须在明确指定的同类交付包上操作。若包中还有个人设置、额外素材或其他模型，先保留这些内容，再按用户范围更新。只对内容已核对的标准包使用 `--replace-sha256 旧包摘要`，避免误改同名文件。

离线回归用 `python -m unittest discover -s tests -v`。基础检查不访问网络，图像和模型集成用例需要对应依赖。运行前阅读[验收清单](references/acceptance.md)。
