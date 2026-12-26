[合集首页](../README.md#expression) / 立绘表情差分

# 从六种表情到会眨眼的角色

上传一张立绘，在同一个对话里完成选表情、改嘴型和绑定。已有 PSD 时也可以从中间开始。

<p align="center">
  <a href="https://xiaobuhua.github.io/Animation-Movie-Test-Skills/#1-auto"><img src="../assets/expression/silver.webp" width="670" alt="银发角色轮换十种表情，演示困倦慢眨、无奈说话和微笑复位。"></a>
</p>

<p align="center">
  <a href="https://xiaobuhua.github.io/Animation-Movie-Test-Skills/"><strong>打开交互演示</strong></a> · <a href="../assets/expression/Silver.html">离线 HTML</a> · <a href="../skills/expression/README.md#在-codex-里开始">单独安装</a>
</p>

## 先试一下银发角色

按 <kbd>A</kbd> 看困倦，点「眨眼测试」看上眼睑慢慢落下。换成 <kbd>S</kbd> 无奈，点「说话测试」看嘴角怎么回到原位。按 <kbd>9</kbd> 回到微笑。点「查看全图」可以观察手、衣服与头发是否固定。「自动演示」会依次切换十种表情。

首页三张特写分别打开[微笑眨眼](https://xiaobuhua.github.io/Animation-Movie-Test-Skills/#1-blink)、[困倦慢眨](https://xiaobuhua.github.io/Animation-Movie-Test-Skills/#A-blink)和[无奈说话](https://xiaobuhua.github.io/Animation-Movie-Test-Skills/#S-talk)。本页上方是录屏，点图直接进入 [GitHub Pages 交互版](https://xiaobuhua.github.io/Animation-Movie-Test-Skills/#1-auto)。也可以在 GitHub 的离线 HTML 页面选择 **Download raw file**，再用浏览器打开下载的文件。两种方式都无需安装 Live2D 或开启摄像头。

## 从一张立绘开始

> $expression 给这个角色制作六种表情，保留原画，导出透明 PNG 和分层 PSD。

人物表可以加一句「只做左上角红发角色」。分辨率低时先看原尺寸效果，再决定要不要高清重绘。已有清晰透明立绘或 PSD 时直接上传。只查依赖可以先输入 `$expression 检查环境，我只需要静态差分。`

默认先做常态、开心、惊讶、生气、难过、害羞。单张原画需要先准备净脸和同角度的表情素材。若当前环境没有可用的图像编辑工具，技能会说明还缺哪些素材。你不需要给出眼睛坐标。

拿到结果后，打开 `preview/index.html` 并排看脸。把 `exports/native/` 里的 PNG 叠放检查姿势是否一致。在 Photoshop 打开 `masters/Expressions.psd`，通过「窗口 → 图层复合」切换表情。继续制作需要保留旁边的 `manifest.json` 和 `layers/`。

## 追加和局部返修

> 再增加困倦和无奈两个表情。

原来的六张保持不变。新做两种后共八种。重点看眼皮的重量、眉尾的方向、嘴角是否能区分两种情绪。

> 困倦的嘴巴有点奇怪，给我几个版本看看。

这一步只展示原版和候选。比如 A 轻合、B 微张、C 轻抿。眉眼、姿势、构图保持一致。选定前不覆盖原包。

> 我喜欢 A，做成可以眨眼、说话、切换表情的 Live2D。

技能会沿用选中版本的笔触。要是只想要能切换和说话的角色，可以补一句「已有的图层够用，身体、头发和手都别动」。拿到模型包后，解压并把角色目录放到 VTube Studio 的 `Live2DModels` 目录。按分配的热键切换，数字 9 清除表情。

## 银发案例记录

展示来自已有的银发 R03 工程。它在八种基础姿态上添加困倦和无奈，合计十种。上面的示例对话是另一种数量选择。

| 项目 | 记录 |
| --- | --- |
| 原画和静态层 | 4096 × 4096 画布，原尺寸 1024 × 1024 脸部窗口。19 个像素层，10 个图层复合 |
| 面部绑定 | 15 个网格。复用闭眼与说话笔触，睫尾随眼睑移动。困倦静息嘴型采用候选 A 轻合 |
| 网页 | 使用原工程采样的图像和过渡播放无声动作。快捷键 1–8、A、S，9 复位。HTML 内嵌素材，可断网打开 |
| 首页特写 | 三张 460 × 514 的角色特写，取自同一播放器，分别演示微笑眨眼、困倦慢眨和无奈说话。每张循环 8.1 秒，开启减少动态效果时首页显示静帧 |
| 完整录屏 | 展开首页下方的录屏即可观看。1036 × 688，约 22.8 秒循环，包含十种表情、眨眼和开口 |
| 范围 | 该案例保留原工程的手工校准。展示不代表新技能已在陌生环境或 VTube Studio 真人面捕下通过测试。公开文件不包含原始 PSD、模型、SDK 或权重 |

[环境与命令](../skills/expression/README.md) · [准备脸部素材](../skills/expression/references/artwork.md) · [面部绑定](../skills/expression/references/live2d.md) · [验收清单](../skills/expression/references/acceptance.md)
