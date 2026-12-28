<p align="right">
  <a href="https://raw.githubusercontent.com/SakitamAnler/Animation-Movie-Test-Skills/refs/heads/main/assets/summer.mp4">Download film with sound</a>　·　<a href="README.md" lang="zh-CN">简体中文</a>
</p>

<h1 align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/summer-still.webp">
    <img src="assets/summer.webp" width="100%" alt="Animation Movie Test Skills · Summer at Your Fingertips. Kurusu winks and speaks. Her hand and hair layers reassemble into a Live2D performance. A holographic card opens onto the coastal bend and flips from morning sunshine to rain.">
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
- [**`$scene`**](#scene)　Animate wind and reflections while keeping roads, buildings and characters in place as the camera moves.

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

**Character expressions**

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills --skill expression -a codex
~~~

**Parallax scenery**

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills --skill scene -a codex
~~~

</details>

<details>
<summary>What else do I need?</summary>

The command installs the skills only. All four use Python 3.10 or later. Give Codex the paths to your existing tools so it can check what’s missing.

- **Live2D**　For rigging or video rendering, [download Cubism SDK for Web](https://www.live2d.com/en/sdk/download/web/), unzip it and tell Codex where to find it. You can skip the SDK for layer separation. Building a model from artwork or a PSD also requires the THA4 source and weights. If you use ComfyUI, [check whether you can reuse its Python and PyTorch environment](docs/install.md#复用-comfyui-和补齐-tha4).
- **Flashcard**　You’ll need [holo-card-3d](skills/flashcard/README.md#运行环境) and a browser with WebGL 2 support. Codex can reuse an existing renderer.
- **Expression**　[Static exports](skills/expression/README.md#运行环境) use the VN tools and aligned artwork or existing layers. Only the optional face model requires EasyVtuberLive2D and official Web Core.
- **Scene**　The [interactive shot](https://sakitamanler.github.io/Animation-Movie-Test-Skills/scene/) needs WebGL 2. You can use ComfyUI for new art and [live](https://github.com/vibe-motion/live) to edit environmental motion. Background work has no character dependencies. See [how to combine the two passes](skills/scene/references/live.md).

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
  <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/flashcard/?lang=en"><picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/flashcard/kurusu-five-layers-still.webp">
    <img src="assets/flashcard/kurusu-five-layers.webp" width="670" alt="Try Kurusu’s card. The finished card tilts on the left. On the right, five art layers and a foil sheet come together and flip to reveal a hydrangea crest.">
  </picture></a>
</p>

Turn an illustration into a double-sided card with an offline viewer, a transparent WebP and a GIF with a background. Click the preview to try it, then drag sideways to flip the card or choose **Layers** to explore the artwork.

~~~text
$flashcard Make a foil card.
Keep the artwork on the front.
Let light sweep over the rim
without covering her eyes.
Put blue hydrangeas on the back.
Export an offline HTML card
and a transparent WebP loop.
~~~

<p align="center">
  <a href="docs/flashcard.md">Guide</a> · <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/flashcard/?lang=en">Try it</a> · <a href="skills/flashcard/README.md#试做星环">Try Aureole</a> · <a href="assets/flashcard/crimson-crown-turn.webp">Flip</a> · <a href="skills/flashcard/">Source</a>
</p>

## Expression

<p align="center">
  <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/?lang=en#1-blink"><picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/expression/smile-still.webp"><img src="assets/expression/smile.webp" width="30%" alt="Kurusu smiles and blinks twice. Open the smile preset."></picture></a>
  <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/?lang=en#A-blink"><picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/expression/sleepy-still.webp"><img src="assets/expression/sleepy.webp" width="30%" alt="Her eyelids slowly fall and her lips stay closed. Open the sleepy preset."></picture></a>
  <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/?lang=en#S-talk"><picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/expression/resigned-still.webp"><img src="assets/expression/resigned.webp" width="30%" alt="She speaks with a wry expression, then returns to rest. Open the resigned preset."></picture></a>
</p>

Turn one illustration into transparent PNGs and a layered PSD. Click a portrait to adjust Kurusu’s eyes and mouth independently.

~~~text
$expression Make six
expressions, including
sleepy and resigned.
Keep the original art.
For sleepy, use heavy
lids and closed lips.
Export transparent PNGs
and a layered PSD.
~~~

<p align="center">
  <a href="docs/expression.md">Guide</a> · <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/?lang=en">Try it</a> · <a href="assets/expression/Silver.html">Offline</a> · <a href="skills/expression/">Source</a>
</p>

<details>
<summary>Watch all ten expressions here</summary>

Try [a sleepy wink with parted lips](https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/?lang=en#A-0-100-50), [blink](https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/?lang=en#A-blink), [talk](https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/?lang=en#S-talk) or [play all ten](https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/?lang=en#1-auto). Press <kbd>9</kbd> to reset.

<p align="center">
  <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/expression/?lang=en#1-auto"><picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/expression/silver-still.webp?v=kurusu-r03"><img src="assets/expression/silver.webp?v=kurusu-r03" width="670" alt="Kurusu cycles through ten presets, winks on either side and mixes facial features. Click to open the automatic demo."></picture></a>
</p>

</details>

## Scene

<p align="center">
  <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/scene/"><picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/scene/rain-still.webp">
    <img src="assets/scene/rain.webp" width="670" alt="Kurusu shelters from a shower on the left. Seven groups of painted layers assemble on the right, then flip to morning. Click to try the scene.">
  </picture></a>
</p>

Drag the card, then flip it to see the same bend in the morning. Choose **Layers** to separate the seven groups. Move the **Relight** slider to see how cloud shadows fall across Kurusu’s silver hair.

~~~text
$scene Bring a passing shower to this bend above the sea.
Let the clouds drift across the bay, stir the leaves and draw rings in the puddles.
Keep Kurusu’s performance intact. Make a reversible scene card with layer controls and a loop.
~~~

<p align="center">
  <a href="docs/scene.md">Guide</a> · <a href="https://sakitamanler.github.io/Animation-Movie-Test-Skills/scene/">Interactive shot</a> · <a href="skills/scene/">Source</a>
</p>

---

[Contribute a skill](CONTRIBUTING.md) · [Back to setup](#quick-start)
