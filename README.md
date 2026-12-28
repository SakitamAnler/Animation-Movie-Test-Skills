<p align="right">
  <a href="https://raw.githubusercontent.com/SakitamAnler/Animation-Movie-Test-Skills/refs/heads/main/assets/summer.mp4">下载有声演示</a>　·　<a href="README.en.md" lang="en">English</a>
</p>

<h1 align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/summer-still.webp">
    <img src="assets/summer.webp" width="100%" alt="Animation Movie Test Skills · 指尖的夏天。来栖依次眨眼、开口，双手和发片展开再合拢。Live2D 表演转成全息闪卡，卡面展开为海边弯道，翻面下起阵雨。">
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
- [**`$expression`**](#expression)　给同一角色做表情差分，局部改嘴型，按需绑定眨眼与说话。
- [**`$scene`**](#scene)　让背景有风、有水光，移动视角时保持道路、建筑与人物的空间关系。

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

**立绘表情差分**

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills --skill expression -a codex
~~~

**视差场景**

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills --skill scene -a codex
~~~

</details>

<details>
<summary>第一次使用要准备什么？</summary>

上面的命令只安装技能。制作时需要 Python 3.10 或更高版本。把已有工具的路径发给 Codex，让它先检查还缺什么。

- **Live2D**　建模或导出视频时，从 [Live2D 官网下载 Cubism SDK for Web](https://www.live2d.com/zh-CHS/sdk/download/web/) 并解压。只拆图层可以跳过 SDK。从立绘或 PSD 建模还需要 THA4 源码和权重。已有 ComfyUI 时，可先[检查能否复用 Python 和 PyTorch](docs/install.md#复用-comfyui-和补齐-tha4)。
- **全息闪卡**　需要 [holo-card-3d 渲染器](skills/flashcard/README.md#运行环境) 和支持 WebGL 2 的浏览器。已有渲染器可以直接复用。
- **表情差分**　[静态制作](skills/expression/README.md#运行环境)需要 VN 组装器及对齐的脸部素材或已有图层。只在导出面部模型时另备 EasyVtuberLive2D 和官方 Web Core。
- **视差场景**　[在线试镜](https://sakitamanler.github.io/Animation-Movie-Test-Skills/scene/)需要 WebGL 2。画新背景可用本地 ComfyUI。基础分层不需要人物工具。自定义风、水、光影可复用 [live](https://github.com/vibe-motion/live)。见[环境与人物的接入步骤](skills/scene/references/live.md)。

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
  <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/flashcard/"><picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/flashcard/kurusu-five-layers-still.webp">
    <img src="assets/flashcard/kurusu-five-layers.webp" width="670" alt="点击试玩来栖闪卡。左侧成卡随光倾斜，右侧五层原画和菱格光膜合拢，翻出绣球花卡背。">
  </picture></a>
</p>

用一张立绘制作双面闪卡，导出离线网页、透明 WebP 和带背景的 GIF。点图试玩，横拖翻面，点「拆解」逐层查看。

~~~text
$flashcard 把这张立绘做成双面闪卡。
保留原画，让光扫过金边，别遮住眼睛。
卡背画一簇蓝色绣球花。
给我能翻面的离线网页和透明动图。
~~~

<p align="center">
  <a href="docs/flashcard.md">制作教程</a> · <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/flashcard/">在线试玩</a> · <a href="skills/flashcard/README.md#试做星环">试做星环</a> · <a href="assets/flashcard/crimson-crown-turn.webp">翻面演示</a> · <a href="skills/flashcard/">源码</a>
</p>

## Expression

<p align="center">
  <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/#1-blink"><picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/expression/smile-still.webp"><img src="assets/expression/smile.webp" width="30%" alt="来栖微笑着连眨两次眼睛，点击试玩微笑。"></picture></a>
  <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/#A-blink"><picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/expression/sleepy-still.webp"><img src="assets/expression/sleepy.webp" width="30%" alt="她困倦地垂下眼皮，嘴唇轻合，点击试玩困倦。"></picture></a>
  <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/#S-talk"><picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/expression/resigned-still.webp"><img src="assets/expression/resigned.webp" width="30%" alt="她无奈地开口说话，嘴角恢复到原位，点击试玩无奈。"></picture></a>
</p>

用一张立绘做出多种表情。点图试试来栖的微笑、困倦和无奈，左右眼和嘴型都能单独调。

~~~text
$expression 做六种表情。
保留原画，要有困倦和无奈。
困倦时眼皮低垂，嘴唇轻合。
导出透明 PNG 和分层 PSD。
~~~

<p align="center">
  <a href="docs/expression.md">制作教程</a> · <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/">在线试玩</a> · <a href="assets/expression/Silver.html">离线版</a> · <a href="skills/expression/">源码</a>
</p>

<details>
<summary>在本页观看十种表情的完整录屏</summary>

试试[闭左眼、微张嘴](https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/#A-0-100-50)，或点 [眨眼](https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/#A-blink)、[说话](https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/#S-talk) 或 [自动演示](https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/#1-auto) 直接进入对应动作。按 <kbd>9</kbd> 复位。

<p align="center">
  <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/#1-auto"><picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/expression/silver-still.webp?v=kurusu-r03"><img src="assets/expression/silver.webp?v=kurusu-r03" width="670" alt="来栖切换十种预设，分别闭左眼和右眼，再组合眉形、眼神与唇形。点击进入自动演示。"></picture></a>
</p>

</details>

## Scene

<p align="center">
  <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/scene/"><picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/scene/rain-still.webp">
    <img src="assets/scene/rain.webp" width="670" alt="来栖与阵雨。左边是屋檐下的来栖，右边七组图层依次合拢，翻面看清晨。点击拖动场景、调节云影与雨势。">
  </picture></a>
</p>

点图拖动弯道，翻面看同一处的清晨。点「拆解」看七组图层，在「调节」里拖动「人物受光」，看云影掠过来栖的银发。

~~~text
$scene 给这张临海的弯道下一场阵雨。
云慢慢移过海面，风吹动檐下的叶子，积水里泛起一圈圈涟漪。
保留来栖原有的表演。给我能翻面、拆层的场景卡和一段循环短片。
~~~

<p align="center">
  <a href="docs/scene.md">制作教程</a> · <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/scene/">在线试玩</a> · <a href="skills/scene/">源码</a>
</p>

---

[贡献技能](CONTRIBUTING.md) · [返回安装](#快速安装)
