<p align="right">
  <a href="https://raw.githubusercontent.com/SakitamAnler/Animation-Movie-Test-Skills/refs/heads/main/assets/summer.mp4">下载有声演示</a>　·　<a href="README.en.md" lang="en">English</a>
</p>

<h1 align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/summer-still.webp">
    <img src="assets/summer.webp" width="100%" alt="Animation Movie Test Skills · 指尖的夏天。来栖的双手和发片逐层展开，合拢后她眨眼微笑，画面切换到两张全息闪卡。">
  </picture>
</h1>

<a name="技能目录"></a>

## 快速安装

装好 Git 和 [Node.js 22.20+](https://github.com/vercel-labs/skills#quick-start) 后，在项目目录打开终端，运行以下命令。

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills -a codex
~~~

在同一项目新开 Codex 会话，附上素材，输入技能名和你的要求。

- [**`$live2d`**](#live2d)　让角色眨眼、转头、抬手，导出 VTube Studio 模型。
- [**`$flashcard`**](#flashcard)　把立绘或照片做成能倾斜、翻面的全息闪卡。
- [**`$expression`**](#expression)　给同一角色做表情差分，局部改嘴型，按需绑定眨眼与说话。[安装本分支版本](skills/expression/README.md#在-codex-里开始)

<details>
<summary>只安装一个技能</summary>

**Live2D 角色动画**

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills --skill live2d -a codex
~~~

**全息闪卡**

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills --skill flashcard -a codex
~~~

**立绘表情差分（本分支）**

上游安装命令只包含已合并的技能。单独安装本分支的 `expression`，请在目标项目目录运行一次。

~~~sh
git clone --depth 1 --branch feat/expression --filter=blob:none --sparse https://github.com/xiaobuhua/Animation-Movie-Test-Skills.git expression-src
git -C expression-src sparse-checkout set skills/expression
npx skills add ./expression-src --skill expression -a codex
~~~

</details>

<details>
<summary>第一次使用要准备什么？</summary>

上面的命令只安装技能。制作时需要 Python 3.10 或更高版本。把已有工具的路径发给 Codex，让它先检查还缺什么。

- **Live2D**　建模或导出视频时，从 [Live2D 官网下载 Cubism SDK for Web](https://www.live2d.com/zh-CHS/sdk/download/web/) 并解压。只拆图层可以跳过 SDK。从立绘或 PSD 建模还需要 THA4 源码和权重。已有 ComfyUI 时，可先[检查能否复用 Python 和 PyTorch](docs/install.md#复用-comfyui-和补齐-tha4)。
- **全息闪卡**　需要 [holo-card-3d 渲染器](skills/flashcard/README.md#运行环境) 和支持 WebGL 2 的浏览器。已有渲染器可以直接复用。
- **表情差分**　[静态制作](skills/expression/README.md#运行环境)需要 VN 组装器及对齐的脸部素材或已有图层。只在导出面部模型时另备 EasyVtuberLive2D 和官方 Web Core。

</details>

<a name="动作演示"></a>

## Live2D

<p align="center">
  <a href="docs/silver-r2.md"><img src="assets/live2d/silver-r2.webp" width="670" alt="来栖眨眼微笑，食指离开脸颊，另一只手轻轻张开。右侧同步放大两个手势。"></a>
</p>

附上立绘或分层 PSD，描述角色的动作。手边已有模型包，也可以直接[回放待机动作](docs/live2d.md#从现有模型开始)。

~~~text
$live2d 用这张立绘做五秒待机循环。
让她眨眼微笑，食指轻轻离开脸颊。
另一只手慢慢张开，最后回到原位。
检查手指有没有扯动刘海和衣领。
导出 VTube Studio 角色包和视频。
~~~

<p align="center">
  <a href="docs/live2d.md">制作教程</a> · <a href="docs/silver-r2.md">手势拆解</a> · <a href="docs/install.md">环境配置</a> · <a href="skills/live2d/">源码</a>
</p>

## Flashcard

<p align="center">
  <a href="skills/flashcard/README.md#试做星环"><img src="assets/flashcard/orbit.webp" width="38%" alt="星环卡片随角度倾斜，彩光沿着行星环移动。"></a>
  <a href="assets/flashcard/crimson-crown.html"><img src="assets/flashcard/crimson-crown.webp" width="38%" alt="绯冠卡片随角度倾斜，光线扫过王冠和彩窗。"></a>
</p>

选一张图，指定反光的位置和卡背图案。默认导出可离线试玩的网页、透明 WebP 和带背景的 GIF。

~~~text
$flashcard 把这张立绘做成双面闪卡。
保留原画，让光扫过王冠，别遮住眼睛。
卡背画一枚红宝石纹章。
给我能翻面的离线网页和透明动图。
~~~

<p align="center">
  <a href="docs/flashcard.md">制作教程</a> · <a href="skills/flashcard/README.md#试做星环">试做星环</a> · <a href="assets/flashcard/crimson-crown-turn.webp">翻面演示</a> · <a href="skills/flashcard/">源码</a>
</p>

<details>
<summary>在浏览器里试玩「绯冠」</summary>

打开[绯冠交互版](assets/flashcard/crimson-crown.html)，点 **Download raw file**。用浏览器打开下载的 HTML，拖动卡面调整角度，按 <kbd>F</kbd> 翻面，双击复位。

<p align="center">
  <img src="assets/flashcard/crimson-crown-turn.webp" width="280" alt="绯冠旋转一周，露出卡背的金色王冠与红宝石。">
</p>

</details>

## Expression

上传一张立绘或分层 PSD，保留原画，导出同一角色的透明表情 PNG 和分层 PSD。还可以让她眨眼、说话、切换表情。

<p align="center">
  <a href="https://raw.githack.com/xiaobuhua/Animation-Movie-Test-Skills/c349a3822efcf42f6dcc426f678d74f6505dfe67/assets/expression/Silver.html">
    <picture>
      <source media="(prefers-reduced-motion: reduce)" srcset="assets/expression/silver-still.webp">
      <img src="assets/expression/silver.webp" width="760" alt="银发少女从困倦切换到无奈，缓慢眨眼、张口说话，再依次展示微笑、闭眼和单眼眨眼。点击打开十种表情的交互演示。">
    </picture>
  </a>
</p>

<p align="center">
  <a href="https://raw.githack.com/xiaobuhua/Animation-Movie-Test-Skills/c349a3822efcf42f6dcc426f678d74f6505dfe67/assets/expression/Silver.html"><strong>▶ 试玩十种表情</strong></a>　·　<a href="assets/expression/Silver.html">下载离线版</a>　·　<a href="docs/expression.md">制作教程</a>　·　<a href="skills/expression/">源码</a>
</p>

点图打开交互版，按 <kbd>A</kbd> 看困倦，按 <kbd>S</kbd> 看无奈，再点「眨眼测试」或「说话测试」。在线版通过 raw.githack.com 加载，首次可能需要确认。离线版在 GitHub 点 **Download raw file**，用浏览器打开即可。

附图后只需在第一句调用技能，之后可以接着说。

> $expression 给这个角色制作六种表情，保留原画，导出透明 PNG 和分层 PSD。

> 再增加困倦和无奈两个表情。

> 困倦的嘴巴有点奇怪，给我几个版本看看。

> 我喜欢 A，做成可以眨眼、说话、切换表情的 Live2D。

---

[贡献技能](CONTRIBUTING.md) · [返回安装](#快速安装)
