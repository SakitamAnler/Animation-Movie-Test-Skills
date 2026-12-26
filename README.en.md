<h1 align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/summer-still.webp">
    <img src="assets/summer.webp" width="100%" alt="Animation Movie Test Skills · Summer at Your Fingertips. Kurusu’s hands and hair separate into layers and reassemble. She blinks and smiles before two holographic cards appear.">
  </picture>
</h1>

<p align="center">
  <strong>Codex Animation</strong> · <a href="#skill-directory">Skills</a> · <a href="#quick-start">Install</a> · <a href="README.md" lang="zh-CN">中文</a>
  <br>
  <sub><a href="https://raw.githubusercontent.com/SakitamAnler/Animation-Movie-Test-Skills/refs/heads/main/assets/summer.mp4" title="Summer at Your Fingertips">Download film with sound</a> · 28 s · 60 fps · 9.4 MB</sub>
</p>

## Skill directory

| Skill and demo | Input | Output | Links |
| --- | --- | --- | --- |
| [`$live2d`](#live2d) | Illustration, layered PSD or model ZIP | VTube Studio model and demo video | [Guide](docs/live2d.md) · [Source](skills/live2d/) |
| [`$flashcard`](#flashcard) | Illustration or photo | Interactive holo card, transparent WebP and GIF | [Guide](docs/flashcard.md) · [Source](skills/flashcard/) |

## Quick start

**Holo cards** · Run this in your target project. In a new session, ask Codex to [check the renderer](skills/flashcard/README.md#运行环境).

~~~sh
npx skills add xiaobuhua/Animation-Movie-Test-Skills --skill flashcard -a codex
~~~

**Live2D** · Run this in your target project.

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills --skill live2d -a codex
~~~

Run the command in your project with Git and [Node.js 22.20+](https://github.com/vercel-labs/skills#quick-start). Start a new Codex session in the same project. The command installs the skill. Ask Codex to check which tools your task still needs.

~~~text
$live2d Check my setup for a video
using an existing model. Reuse
local tools where possible.
~~~

## live2d

Build a VTube Studio model and a demo video from a character illustration or a layered PSD. If you have a model ZIP, start with its idle animation.

<p align="center">
  <a href="docs/silver-r2.md"><img src="assets/live2d/silver-r2.webp" width="670" alt="Silver R2 in a five-second loop. The close-ups show a finger lifting away from the cheek and the other hand opening."></a>
  <br>
  <sub><strong>Silver R2</strong> · 5 s loop · <a href="docs/silver-r2.md">Frame notes</a> · <a href="assets/live2d/silver-r2.gif">GIF</a></sub>
</p>

Watch the fingertip lift in the upper right, then the other hand open below it. All three views come from the same offline Cubism Core playback of an existing model.

Attach your full model ZIP and try this prompt.

~~~text
$live2d Loop the current idle.
Check that the bangs stay put
when the finger leaves the cheek.
Check the other hand as it opens.
Send the VTube Studio ZIP and
a video rendered from that ZIP.
~~~

[Skill](skills/live2d/) · [First session](skills/live2d/references/start.md) · [Dependencies](skills/live2d/references/dependencies.md) · [Motion example](skills/live2d/examples/full-scene.json) · [Back to directory](#skill-directory)

## flashcard

Turn an illustration or photo into an offline interactive holographic card, a transparent animated WebP and a GIF with a backdrop.

<p align="center">
  <a href="assets/flashcard/crimson-crown.webp"><img src="assets/flashcard/crimson-crown.webp" width="45%" alt="Light sweeps across the crown and scarlet cloak as the portrait tilts."></a>
  <a href="assets/flashcard/crimson-crown-turn.webp"><img src="assets/flashcard/crimson-crown-turn.webp" width="45%" alt="The card turns through 360 degrees to reveal a ruby, a crown and a stained-glass rose on the reverse."></a>
  <br>
  <sub><strong>The Crimson Crown</strong> · Foil highlights on the left · 360° turn on the right · <a href="assets/flashcard/crimson-crown.html">Interactive HTML</a></sub>
</p>

~~~text
$flashcard Use this character as a reference for a waist-up portrait against stained glass.
Put the crown and ruby on the back. Include the interactive card and a transparent animation.
~~~

Open the [interactive HTML file](assets/flashcard/crimson-crown.html), select **Download raw file** and open the downloaded file in a browser. Drag to rotate, press **F** to flip and double-click to reset.

[Module](skills/flashcard/) · [Walkthrough in Chinese](docs/flashcard.md) · [Renderer](https://github.com/deepslit/holo-card-3d) · [Back to directory](#skill-directory)

---

[Contributing](CONTRIBUTING.md) · [Production guide](skills/live2d/references/runbook.md) · [Quick start](#quick-start)
