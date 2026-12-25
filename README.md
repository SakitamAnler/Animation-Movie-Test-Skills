<p align="center">
  <img src="assets/cover.svg" alt="Animation Movie Test Skills" width="100%">
</p>

<p align="center">
  <strong>让一张立绘动起来，也让每一个动作都能拆开检查。</strong><br>
  面向 Codex 的动画制作技能集 · 每个模块独立安装，按作品选择入口
</p>

<p align="center">
  <a href="#技能目录">技能目录</a>　·　<a href="#动作演示">动作演示</a>　·　<a href="#快速安装">快速安装</a>　·　<a href="#制作教程">制作教程</a>　·　<a href="#常见问题">常见问题</a>
</p>

## 技能目录

| 模块 | 在 Codex 中输入 | 能做什么 | 入口 |
| :--- | :--- | :--- | :--- |
| 01 · [live2d](skills/live2d/) | `$live2d` | 从立绘拆层、绑定手势与发摆，生成 VTube Studio 模型和演示视频 | [演示](#动作演示) · [安装](#快速安装) · [教程](#制作教程) |

## 动作演示

**Silver R2　/　指尖离开脸颊的五秒**

<p align="center">
  <a href="docs/silver-r2.md"><img src="assets/live2d/silver-r2.gif" width="670" alt="Silver R2 动作循环。左侧是原构图，右上展示眨眼、食指离开脸颊与回位，右下展示另一只手的转腕和展指。"></a>
</p>

先看右上角。角色眨眼时手腕开始转动，食指离开脸颊。再看右下角，另一只手随身体轻摆而舒展开。最后看左侧的发梢，它跟着头部动作稍晚回落。三个画面来自同一段视频。

| 原片 | 动作曲线 | 单项检查 | 抽帧复核 |
| :--- | :--- | :--- | :--- |
| 1440 × 1440 · 60 fps · 298 帧 | 31 条，含 13 条发摆 | 双手 7 项、发片 3 项 | 解压模型包后复渲染 6 帧 |

这次演示用 Cubism Core 离线回放了模型在 VTube Studio 中配置的待机动作。网页动图压缩为 20 fps。真人面捕和插件效果需要在 VTube Studio 内另行测试。

[查看动作时间点和实测位移](docs/silver-r2.md)　·　[打开动图](assets/live2d/silver-r2.gif)　·　[查看动作编排示例](skills/live2d/examples/full-scene.json)

## 快速安装

准备好 Codex、Git 和 Python 3.10 或更高版本。首次安装建议使用 Python 3.11。

~~~sh
git clone https://github.com/SakitamAnler/Animation-Movie-Test-Skills.git
cd Animation-Movie-Test-Skills
python skills/live2d/install.py --install --with-tools
~~~

安装器会下载指定版本的 EasyVtuberLive2D 和 live，并创建独立的 Python 环境。全新安装只注册一个技能。打开 Codex 新会话，输入 **`$live2d`**，选择 **`live2d`**。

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

**按任务补齐依赖。** 已有模型出片需 Node.js 和自行取得的官方 Cubism Core。立绘完整建模另需 THA4 权重及匹配的 PyTorch 环境。需要本地补画时准备 ComfyUI 和模型。已有工具的用户可复用环境。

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
