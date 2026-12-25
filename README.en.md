<h1 align="center">
  <img src="assets/seaside-studio.png" width="100%" alt="Animation Movie Test Skills">
</h1>

<p align="center">
  <strong>Animation for Codex</strong> · <a href="#live2d">Demo</a> · <a href="#guides">Guides</a> · <a href="README.md" lang="zh-CN">简体中文</a>
</p>

## Quick start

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

[Skill](skills/live2d/) · [First session](skills/live2d/references/start.md) · [Dependencies](skills/live2d/references/dependencies.md) · [Motion example](skills/live2d/examples/full-scene.json)

## Guides

The detailed guides are in Chinese. Choose the one that matches your starting point.

- **Illustration** · [Separate the layers](docs/live2d.md#从立绘开始) and inspect the hair behind the fingers.
- **Layered PSD** · [Check the rig](docs/live2d.md#从分层文件开始) by moving the wrist independently of the collar.
- **Model ZIP** · [Render and package](docs/live2d.md#从现有模型开始) the idle motion, then replay the delivered ZIP.
- **Revision** · [Identify an unwanted movement](docs/live2d.md#返修时怎么说) and preserve the last approved version.

> **Before building or rendering**　Download the [Cubism SDK for Web](https://www.live2d.com/en/sdk/download/web/) from Live2D and tell Codex where you extracted it. Skip this step for PSD work.
>
> Building a rig from artwork also requires [THA4 source and five weights](skills/live2d/references/dependencies.md#只缺-tha4-怎么办). Existing models can skip THA4. You can [reuse ComfyUI's Python and PyTorch](docs/install.md#复用-comfyui-和补齐-tha4).

## FAQ

<details>
<summary>Which tools does the skill use?</summary>

You only invoke `$live2d`. [EasyVtuberLive2D](https://github.com/yuyuyzl/EasyVtuberLive2D) handles layers, compilation and model inspection. [live](https://github.com/vibe-motion/live) handles motion and rendering. See the [setup guide](docs/install.md) for project configuration and updates.

</details>

<details>
<summary>Why does the face move while the hands stay still?</summary>

Check the active idle file first. Test the wrist and finger controls separately. A missing motion curve calls for editing the animation. A missing mesh calls for revisiting the layers and rig. [See the Silver R2 checks](docs/silver-r2.md#排查手势缺失).

</details>

<details>
<summary>Can I download the demo character?</summary>

The repository includes the skill, scripts, sample configurations and an animated preview. Bring your own artwork or model, SDK and weights. Face tracking and plugin behavior need separate checks in VTube Studio.

</details>

---

[Contributing](CONTRIBUTING.md) · [Production guide](skills/live2d/references/runbook.md) · [Quick start](#quick-start)
