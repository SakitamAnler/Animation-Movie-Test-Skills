<h1 align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/summer-still.webp">
    <img src="assets/summer.webp" width="100%" alt="Animation Movie Test Skills · 指尖的夏天。来栖的双手和发片逐层展开，合拢后她眨眼微笑，画面切换到两张全息闪卡。">
  </picture>
</h1>

<p align="center">
  <strong>Codex 动画技能</strong> · <a href="#技能目录">技能目录</a> · <a href="#快速安装">安装</a> · <a href="README.en.md" lang="en">English</a>
  <br>
  <sub>《指尖的夏天》 · <a href="https://raw.githubusercontent.com/SakitamAnler/Animation-Movie-Test-Skills/refs/heads/main/assets/summer.mp4">下载有声版</a> · 28 秒 · 60 fps · 9.4 MB</sub>
</p>

## 技能目录

| 技能与演示 | 准备素材 | 成品 | 入口 |
| --- | --- | --- | --- |
| [`$live2d`](#live2d) | 立绘、分层 PSD 或模型 ZIP | VTube Studio 模型与演示视频 | [教程](docs/live2d.md) · [源码](skills/live2d/) |
| [`$flashcard`](#flashcard) | 立绘或照片 | 交互全息卡、透明 WebP 与 GIF | [教程](docs/flashcard.md) · [源码](skills/flashcard/) |

## 快速安装

**全息闪卡**　在目标项目目录运行。首次使用时请 Codex [检查渲染环境](skills/flashcard/README.md#运行环境)。

~~~sh
npx skills add xiaobuhua/Animation-Movie-Test-Skills --skill flashcard -a codex
~~~

**Live2D**　在目标项目目录运行。

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills --skill live2d -a codex
~~~

在项目目录运行，需要 Git 和 [Node.js 22.20+](https://github.com/vercel-labs/skills#quick-start)。在同一项目新开 Codex 会话，输入 `$live2d` 检查环境。

[不用终端安装](docs/install.md#让-codex-安装) · [配置制作工具](docs/install.md#安装到当前项目) · [更新旧版](docs/install.md#更新与排查)

<a name="动作演示"></a>

## live2d

用立绘或分层 PSD 制作 VTube Studio 模型和演示视频。已有模型 ZIP 可以直接回放待机。

<p align="center">
  <a href="docs/silver-r2.md"><img src="assets/live2d/silver-r2.webp" width="670" alt="Silver R2 的五秒待机。左侧是完整构图，右上是指尖离开脸颊和眨眼，右下是另一只手转腕展指。"></a>
  <br>
  <sub><strong>Silver R2</strong> · 五秒待机 · <a href="docs/silver-r2.md">逐帧解读</a> · <a href="assets/live2d/silver-r2.gif">原版 GIF</a></sub>
</p>

看右上角的指尖离开脸颊，再看右下角的手指张开。三个画面取自同一段 Cubism Core 离线回放。

附上自己的完整模型包，试试这条指令。

~~~text
$live2d 用原来的待机做一段循环演示。
检查指尖离开脸颊时有没有带动刘海，
再看另一只手能不能自然张开。
给我角色包和用它回放的视频。
~~~

[技能主页](skills/live2d/) · [首次使用](skills/live2d/references/start.md) · [依赖清单](skills/live2d/references/dependencies.md) · [动作示例](skills/live2d/examples/full-scene.json) · [返回目录](#技能目录)

## flashcard

给一张立绘或照片，得到能拖动的离线全息闪卡、透明 WebP 和带背景的 GIF。

<p align="center">
  <a href="assets/flashcard/crimson-crown.webp"><img src="assets/flashcard/crimson-crown.webp" width="45%" alt="绯冠正面左右倾斜，流光扫过金冠和红披风。"></a>
  <a href="assets/flashcard/crimson-crown-turn.webp"><img src="assets/flashcard/crimson-crown-turn.webp" width="45%" alt="卡片旋转一周，侧边闪过金光，背面是彩窗、王冠和红宝石纹章。"></a>
  <br>
  <sub><strong>绯冠</strong> · 左侧为正面流光 · 右侧为 360° 翻面 · <a href="assets/flashcard/crimson-crown.html">离线交互版 HTML</a></sub>
</p>

点上方的「离线交互版 HTML」，选择 **Download raw file**，再用浏览器打开下载的文件。横拖旋转，按 **F** 翻面，双击复位。

~~~text
$flashcard 参考这张立绘，画一张彩窗背景的半身闪卡。
保留金发、紫瞳和红披风，卡背用王冠和红宝石。
给我能翻面的网页和一份透明动图。
~~~

[技能与安装](skills/flashcard/) · [第一次做卡](docs/flashcard.md) · [绯冠制作记录](docs/flashcard.md#演示记录) · [返回目录](#技能目录)

---

[添加新技能](CONTRIBUTING.md) · [分阶段制作手册](skills/live2d/references/runbook.md) · [返回安装](#快速安装)
