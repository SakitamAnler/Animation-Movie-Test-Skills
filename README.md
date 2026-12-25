<p align="center">
  <img src="assets/cover.svg" alt="Animation Movie Test Skills" width="100%">
</p>

<p align="center">
  <strong>让一张立绘动起来，也让每一个动作都能拆开检查。</strong><br>
  面向 Codex 的动画制作技能集 · 每个模块独立安装，按作品选择入口
</p>

<p align="center">
  <a href="#技能目录">技能目录</a>　·　<a href="skills/live2d/references/start.md">第一次使用</a>　·　<a href="#动作演示">动作演示</a>　·　<a href="#快速安装">快速安装</a>　·　<a href="#制作教程">制作教程</a>　·　<a href="#常见问题">常见问题</a>
</p>

## 技能目录

| 模块 | 在 Codex 中输入 | 能做什么 | 入口 |
| :--- | :--- | :--- | :--- |
| 01 · [live2d](skills/live2d/) | `$live2d` | 从立绘拆层、绑定手势与发摆，生成 VTube Studio 模型和演示视频 | [演示](#动作演示) · [安装](#快速安装) · [教程](#制作教程) |

**还没安装，或想更新旧版？** 把下面一段发给 Codex 即可。请先看一遍，按自己的目标修改最后一句。

~~~text
请从 https://github.com/SakitamAnler/Animation-Movie-Test-Skills 安装 skills/live2d。
已有旧版就备份后更新，保留配置。只注册 live2d，先找本机的 ComfyUI 和已有工具。
我要从立绘做模型和视频。请帮我检查环境，只补缺失的基础工具。大模型下载前先告诉我用途和大小。
~~~

**已经安装？** 打开 Codex 新会话，输入 `$live2d`，附上立绘、分层 PSD 或完整角色 ZIP。只想先检查电脑时直接说「`$live2d 先查环境，已有工具尽量复用。`」如果只是下载了合集 ZIP，请先解压并按[安装步骤](docs/install.md#首次安装)注册技能。

[按手头素材开始](skills/live2d/references/start.md)　·　[只下载了技能文件夹](skills/live2d/references/dependencies.md#只下载了技能文件夹)　·　[为什么还要别的项目](skills/live2d/references/dependencies.md#每个外部项目负责什么)

## 动作演示

**Silver R2　/　指尖离开脸颊的五秒**

<p align="center">
  <a href="docs/silver-r2.md"><img src="assets/live2d/silver-r2.gif" width="670" alt="Silver R2 动作循环。左侧是原构图，右上展示眨眼、食指离开脸颊与回位，右下展示另一只手的转腕和展指。"></a>
</p>

先看右上角。角色眨眼时手腕开始转动，食指离开脸颊。再看右下角，另一只手随身体轻摆而舒展开。最后看左侧的发梢，它跟着头部动作稍晚回落。三个画面来自同一段视频。

| 原片 | 动作曲线 | 单项检查 | 抽帧复核 |
| :--- | :--- | :--- | :--- |
| 1440 × 1440 · 60 fps · 298 帧 | 31 条，含 13 条发摆 | 双手 7 项、发片 3 项 | 从交付 ZIP 复播首尾与峰值，共 15 帧 |

这次演示用 Cubism Core 离线回放了模型在 VTube Studio 中配置的待机动作。网页动图压缩为 20 fps。真人面捕和插件效果需要在 VTube Studio 内另行测试。

[查看动作时间点和实测位移](docs/silver-r2.md)　·　[打开动图](assets/live2d/silver-r2.gif)　·　[查看动作编排示例](skills/live2d/examples/full-scene.json)

## 快速安装

**在 Codex 里只调用 `$live2d`。** 这个技能会调用以下项目。先看你要做哪一步，再决定下载哪些文件。[查看逐项下载地址、复用方式和故障排查](skills/live2d/references/dependencies.md)

| 任务 | 需要的项目 | 可以跳过 |
| --- | --- | --- |
| 立绘拆层、整理 PSD | [EasyVtuberLive2D](https://github.com/yuyuyzl/EasyVtuberLive2D) 和 Python 基础包。需要补画时再接本地 ComfyUI | live、THA4、Web SDK |
| 已有模型出片 | Easy 回读模型，[live](https://github.com/vibe-motion/live) 编排动作，另需 Node.js、Cubism SDK for Web 和 FFmpeg | THA4、PyTorch、ComfyUI |
| 从立绘或 PSD 做模型并出片 | 以上工具，加 PyTorch、[THA4 源码](https://github.com/pkhungurn/talking-head-anime-4-demo) 和 [五个独立权重](https://github.com/pkhungurn/talking-head-anime-4-demo#tha4-models) | 离线演示可跳过 VTube Studio 实机跟踪 |

准备好 Codex、Git 和 Python 3.10 或更高版本。**已有 ComfyUI 的用户**可以在第三行末尾加 `--comfy-python "D:/ComfyUI/.venv/Scripts/python.exe"`，替换成自己的解释器路径。这样可以复用现有 PyTorch，只在技能的独立环境补缺失的基础包。

~~~sh
git clone https://github.com/SakitamAnler/Animation-Movie-Test-Skills.git
cd Animation-Movie-Test-Skills
python skills/live2d/install.py --install --with-tools
~~~

`--with-tools` 会取得缺少的 EasyVtuberLive2D、live 和基础 Python 包。全新安装只注册一个技能。打开 Codex 新会话，输入 **`$live2d`**，选择 **`live2d`**。

如果只做分层，在安装命令后加 `--target psd`，可跳过 live 和视频编码包。只有现成模型要出片可加 `--target video`，跳过 PSD 专用工具。以后想继续建模，用 `--configure --with-tools --target full` 补齐基础工具。

**建模还缺 THA4 时**，先阅读[作者标明的模型许可 CC BY-NC 4.0](https://github.com/pkhungurn/talking-head-anime-4-demo#disclaimer)。可以直接指定已有源码、权重目录或官方 ZIP。确认需要下载时再加 `--with-tha4`，完整权重压缩包约 610 MB。[只补缺失项与 AMD 设备检查](docs/install.md#复用-comfyui-和补齐-tha4)

> [!IMPORTANT]
> **首次制作模型或导出视频，请先到 [Live2D 中文官网下载 Cubism SDK for Web](https://www.live2d.com/zh-CHS/sdk/download/web/)。** 阅读页面条款，在 **Cubism SDK for Web** 下选择“下载最新版”，解压后告诉 Codex「`$live2d 配置 SDK，解压目录是 D:/Tools/CubismSdkForWeb`」。请换成自己的路径。只做 PSD 拆层可跳过。[下载和验证步骤](docs/install.md#配置网页端核心库)

> **live2d**<br>
> 从立绘拆层、绑定手势与发摆，生成 VTube Studio 模型和演示视频

附上角色素材，然后直接描述你希望看到的动作。

~~~text
$live2d 用这张立绘做一个能在 VTube Studio 播放的角色和 5 秒演示。
让食指轻轻离开脸颊，另一只手慢慢张开，发梢稍晚回落。
保留原图的颗粒感，检查手指后面的头发是否完整，交付前用最终模型回放。
~~~

还没准备素材时，也可以先说「`$live2d 我用 AMD 显卡，ComfyUI 在 D:/ComfyUI。先检查完整建模环境，告诉我还缺哪些项目，实际推理用的是哪个设备。`」

[按系统安装、检查和更新](docs/install.md)　·　[已有工具如何接入](skills/live2d/README.md#从仓库安装)

## 制作教程

| 手边有什么 | 推荐读法 | 可以得到什么 |
| :--- | :--- | :--- |
| 一张角色立绘 | [原图与分层](docs/live2d.md#从立绘开始) → [发片与遮挡](skills/live2d/references/parts.md) → [本机补画](skills/live2d/references/comfy.md) | 原图坐标的分层 PSD、部件和遮挡检查 |
| 一份分层 PSD | [检查接点](docs/live2d.md#从分层文件开始) → [参数绑定](skills/live2d/references/rig-motion.md) → [手势示例](skills/live2d/examples/gestures.json) | 可重建的绑定资料和运行模型 |
| 一套 VTS 模型 | [回放待机](docs/live2d.md#从现有模型开始) → [编排与验证](skills/live2d/references/performance.md) → [打包](skills/live2d/references/release.md) | 带待机动作的 VTS 包、MP4 和验收记录 |
| 一段不满意的演示 | [按画面定位问题](docs/live2d.md#返修时怎么说) → [案例复盘](skills/live2d/references/casebook.md) | 查清手势缺失、发片牵连、白边与断层的原因 |

## 常见问题

<details>
<summary><b>需要在 Codex 里分别调用三个技能吗？</b></summary>

只用 `$live2d`。它先用 EasyVtuberLive2D 完成拆层、绑定和模型核验，再用 live 编排镜头和动作。安装器把依赖放在技能目录外，保留你原来装过的工具。

</details>

<details>
<summary><b>为什么模型能眨眼，手却不动？</b></summary>

先查待机文件有没有用到手腕和手指参数，再查参数能否单独驱动对应部件。缺少动作就补曲线，缺少独立网格就回到分层与绑定。可以参考 [Silver R2 的排查方式](docs/silver-r2.md#排查手势缺失)。

</details>

<details>
<summary><b>能直接下载演示角色，或者套用同一套手势参数吗？</b></summary>

仓库提供演示动图、脚本和配置样例。角色原图、模型、纹理、授权 SDK 和权重不随仓库分发。每个角色的图层名、关节、参数范围和遮挡都要按自己的素材重建。

</details>

---

[技能定义](skills/live2d/SKILL.md) · [分阶段手册](skills/live2d/references/runbook.md) · [添加新模块](CONTRIBUTING.md) · [返回目录](#技能目录)
