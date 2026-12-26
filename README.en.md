<p align="right">
  <a href="https://raw.githubusercontent.com/SakitamAnler/Animation-Movie-Test-Skills/refs/heads/main/assets/summer.mp4">Download film with sound</a>　·　<a href="README.md" lang="zh-CN">简体中文</a>
</p>

<h1 align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/summer-still.webp">
    <img src="assets/summer.webp" width="100%" alt="Animation Movie Test Skills · Summer at Your Fingertips. Kurusu’s hands and hair separate into layers and reassemble. She blinks and smiles before two holographic cards appear.">
  </picture>
</h1>

<a name="skill-directory"></a>

## Quick start

Run this command in your project folder with Git and [Node.js 22.20+](https://github.com/vercel-labs/skills#quick-start).

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills -a codex
~~~

Start a new Codex session in the same project, attach your artwork and choose a skill.

- [**`$live2d`**](#live2d)　Animate a character for VTube Studio with blinks, head turns and hand gestures.
- [**`$flashcard`**](#flashcard)　Turn an illustration or photo into a holographic card you can tilt and flip.
- [**`$expression`**](#expression)　Make expression sets, refine a mouth and optionally rig blinks and speech.

<details>
<summary>Install just one skill</summary>

**Live2D animation**

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills --skill live2d -a codex
~~~

**Holographic cards**

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills --skill flashcard -a codex
~~~

**Character expressions (this branch)**

The upstream command includes merged skills only. Run these commands once in the target project to install `expression` from this branch.

~~~sh
git clone --depth 1 --branch feat/expression --filter=blob:none --sparse https://github.com/xiaobuhua/Animation-Movie-Test-Skills.git expression-src
git -C expression-src sparse-checkout set skills/expression
npx skills add ./expression-src --skill expression -a codex
~~~

</details>

<details>
<summary>What else do I need?</summary>

The command installs the skills only. All three use Python 3.10 or later. Give Codex the paths to your existing tools so it can check what’s missing.

- **Live2D**　For rigging or video rendering, [download Cubism SDK for Web](https://www.live2d.com/en/sdk/download/web/), unzip it and tell Codex where to find it. You can skip the SDK for layer separation. Building a model from artwork or a PSD also requires the THA4 source and weights. If you use ComfyUI, [check whether you can reuse its Python and PyTorch environment](docs/install.md#复用-comfyui-和补齐-tha4).
- **Flashcard**　You’ll need [holo-card-3d](skills/flashcard/README.md#运行环境) and a browser with WebGL 2 support. Codex can reuse an existing renderer.
- **Expression**　[Static exports](skills/expression/README.md#运行环境) use the VN tools and aligned artwork or existing layers. Only the optional face model requires EasyVtuberLive2D and official Web Core.

</details>

## Live2D

<p align="center">
  <a href="docs/silver-r2.md"><img src="assets/live2d/silver-r2.webp" width="670" alt="Kurusu blinks and smiles. Two close-ups show her index finger lifting from her cheek and her other hand opening."></a>
</p>

Start with an illustration or a layered PSD and describe the movement. Already have a model ZIP? [Render its idle animation](docs/live2d.md#从现有模型开始).

~~~text
$live2d Make a 5-second loop.
Have her blink and smile.
Lift her finger off her cheek
without tugging on her bangs.
Open her other hand, then
return to the starting pose.
Export a VTube Studio model ZIP
and a video of the loop.
~~~

<p align="center">
  <a href="docs/live2d.md">Guide</a> · <a href="docs/silver-r2.md">Gestures</a> · <a href="docs/install.md">Setup</a> · <a href="skills/live2d/">Source</a>
</p>

## Flashcard

<p align="center">
  <a href="skills/flashcard/README.md#试做星环"><img src="assets/flashcard/orbit.webp" width="38%" alt="The Aureole card tilts as light travels around the planet’s rings."></a>
  <a href="assets/flashcard/crimson-crown.html"><img src="assets/flashcard/crimson-crown.webp" width="38%" alt="Light moves across the crown and stained glass on the Crimson Crown card."></a>
</p>

Describe where the light should fall and what to put on the back. By default, you get an interactive offline page, a transparent animated WebP and a GIF with a background.

~~~text
$flashcard Make a foil card.
Keep the artwork on the front.
Let light sweep over the crown
without covering her eyes.
Put a ruby crest on the back.
Export an offline HTML card
and a transparent WebP loop.
~~~

<p align="center">
  <a href="docs/flashcard.md">Guide</a> · <a href="skills/flashcard/README.md#试做星环">Try Aureole</a> · <a href="assets/flashcard/crimson-crown-turn.webp">Flip</a> · <a href="skills/flashcard/">Source</a>
</p>

<details>
<summary>Try Crimson Crown in your browser</summary>

Open the [interactive card file](assets/flashcard/crimson-crown.html) and click **Download raw file**. Open the downloaded HTML in your browser. Drag to tilt, press <kbd>F</kbd> to flip and double-click to reset.

<p align="center">
  <img src="assets/flashcard/crimson-crown-turn.webp" width="280" alt="A full turn reveals the gold crown and ruby on the back of the card.">
</p>

</details>

## Expression

<p align="center">
  <a href="https://xiaobuhua.github.io/Animation-Movie-Test-Skills/?lang=en#1-blink"><picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/expression/smile-still.webp">
    <img src="assets/expression/smile.webp" width="30%" alt="Silver smiles and blinks twice. Open the smile preset.">
  </picture></a>
  <a href="https://xiaobuhua.github.io/Animation-Movie-Test-Skills/?lang=en#A-blink"><picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/expression/sleepy-still.webp">
    <img src="assets/expression/sleepy.webp" width="30%" alt="Her eyelids slowly fall and her lips stay closed. Open the sleepy preset.">
  </picture></a>
  <a href="https://xiaobuhua.github.io/Animation-Movie-Test-Skills/?lang=en#S-talk"><picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/expression/resigned-still.webp">
    <img src="assets/expression/resigned.webp" width="30%" alt="She speaks with a wry expression, then returns to rest. Open the resigned preset.">
  </picture></a>
</p>

Make a set of expressions from an illustration or layered PSD while keeping the original pose. Click a portrait to try Smile, Sleepy or Resigned.

~~~text
$expression Make six expressions for this character.
Include a smile, a wink, joy, surprise, sleepiness and resignation.
For the sleepy look, lower the eyelids and keep the lips together.
Keep the original art. Export transparent PNGs and a layered PSD.
~~~

<p align="center">
  <a href="docs/expression.md">Guide</a> · <a href="https://xiaobuhua.github.io/Animation-Movie-Test-Skills/?lang=en">Try all ten expressions</a> · <a href="assets/expression/Silver.html">Offline player</a> · <a href="skills/expression/">Source</a>
</p>

<details>
<summary>Watch all ten expressions in this README</summary>

Open the player to [blink](https://xiaobuhua.github.io/Animation-Movie-Test-Skills/?lang=en#A-blink), [talk](https://xiaobuhua.github.io/Animation-Movie-Test-Skills/?lang=en#S-talk) or [play all ten](https://xiaobuhua.github.io/Animation-Movie-Test-Skills/?lang=en#1-auto). Press <kbd>9</kbd> to reset.

<p align="center">
  <a href="https://xiaobuhua.github.io/Animation-Movie-Test-Skills/?lang=en#1-auto"><picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/expression/silver-still.webp">
    <img src="assets/expression/silver.webp" width="670" alt="A recording of all ten expressions. Click to open the automatic demo.">
  </picture></a>
</p>

</details>

---

[Contribute a skill](CONTRIBUTING.md) · [Back to setup](#quick-start)
