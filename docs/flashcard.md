[合集首页](../README.md#flashcard) / 全息闪卡

# 用自己的立绘做一张闪卡

首页左边是来栖的成卡，右边把它拆成了三层。远处的林荫路是**背景**，中间是**透明人物**，最前面的金边、绣球花和名字都在**卡框**上。分开这三层后，倾斜卡片时，人物和路边的树就能错开一点。

## 先试一张卡

已安装合集可以直接跳到[换成自己的图](#换成自己的图)。只安装闪卡技能时，在项目目录运行下面的命令。

~~~sh
npx skills add SakitamAnler/Animation-Movie-Test-Skills --skill flashcard -a codex
~~~

新开一个 Codex 会话。手边没有素材时，可以先用内置的[星环样例](../assets/flashcard/orbit.webp)。

~~~text
$flashcard 检查环境，试做星环。
给我能翻面的离线网页和循环动图。
~~~

已有 holo-card-3d 渲染器时，把路径一起发给 Codex。首次配置见[运行环境](../skills/flashcard/README.md#运行环境)。

## 换成自己的图

有分层素材时，附上透明人物、背景和卡框。想保留现有构图，可以这样说。

~~~text
$flashcard 把这三张图做成一张闪卡。
保留人物的位置，卡框和名字放在最前面。
倾斜时让背景轻轻移动，反光别盖住眼睛。
先看正面和倾斜预览。
~~~

只有一张完整插画也能做。想保留整幅画就说「背景也保留，只加卡面反光」。这样人物和背景会一起移动。有自定义卡背时一起附上，没有卡背也可以让双面网页生成装饰背纹。

## 继续调整

先看正面有没有白边，再看倾斜时卡框是否挡住人物。把要保留和要修改的地方一起告诉 Codex。

~~~text
$flashcard 保留上一版，把反光调柔和一点。
导出能翻面的离线网页、透明 WebP 和带背景的 GIF。
~~~

用浏览器打开下载的 HTML，横拖旋转，按 <kbd>F</kbd> 翻面，双击复位。默认导出的动图展示正面倾斜。

## 做一段首页同款拆解

保留分开的三张素材，再单独制作展示动画。

~~~text
左边保留成卡，让光轻轻扫过金边。
右边把同一张卡的背景、人物和卡框分开，
沿前后方向合拢再展开。
自动循环，画面里不要鼠标。
~~~

## 演示记录

**来栖 · 通学路**　从成卡工程读取背景、透明人物和前框，保留原有位置与比例。左侧成卡轻微倾斜，右侧三层沿纵深合拢再展开。循环 6.6 秒，共 132 帧。开启减少动态效果时显示三层展开的静帧。

<details>
<summary>绯冠的卡面、翻面和离线交互</summary>

「绯冠」以一张金发、紫瞳、红披风的全身立绘为参考。用内置 imagegen 重绘半身卡面，让王冠对齐彩窗中心。再以卡面为参考，把王冠和胸前的红宝石做成卡背纹章。原始立绘没有随演示上传。

[渲染器](https://github.com/deepslit/holo-card-3d/tree/ade0286c1b8b9a62322ebcf38344e119028199e2) 把完整插画作为正面，使用 `full_art_glass` 窄边框、`crimson-gold` 配色和 `cosmos_waves` 全息纹理。用人脸区域限制高光，保留紫瞳细节。角色和彩窗在同一层，转动时能看到的是卡面反光、浮雕和卡片厚度。

| 演示 | 实际制作与检查 |
| --- | --- |
| 左侧正面 | 将 690 × 960 透明 WebP 缩至 345 × 480，保留 84 帧，每帧 60 毫秒，循环 5.04 秒。 |
| 右侧翻面 | 在 Chrome 离线加载双面 HTML，从 WebGL 画布逐帧取景。104 帧，每帧 50 毫秒，循环 5.2 秒。检查了正面、侧边、背面和回转。 |
| 离线网页 | 支持自由旋转和切换工艺。动图是预览，在网页中才能拖动。未测试手机陀螺仪。 |

默认导出的 WebP 和 GIF 只展示正面倾斜。右侧翻面动图单独从网页录制。

<p align="center">
  <a href="../assets/flashcard/crimson-crown.webp"><img src="../assets/flashcard/crimson-crown.webp" width="45%" alt="绯冠正面左右倾斜，流光扫过金冠和红披风。"></a>
  <a href="../assets/flashcard/crimson-crown-turn.webp"><img src="../assets/flashcard/crimson-crown-turn.webp" width="45%" alt="卡片旋转一周，侧边闪过金光，背面是彩窗、王冠和红宝石纹章。"></a>
  <br>
  <sub><strong>绯冠</strong> · 左侧为正面流光 · 右侧为 360° 翻面</sub>
</p>

打开[绯冠交互版](../assets/flashcard/crimson-crown.html)，在 GitHub 点 **Download raw file**，再用支持 WebGL 2 的浏览器打开下载的 HTML。

</details>
