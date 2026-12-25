[合集首页](../README.md#flashcard) / 全息闪卡

# 从一张图做出能翻面的闪卡

<p align="center">
  <a href="../assets/flashcard/crimson-crown.webp"><img src="../assets/flashcard/crimson-crown.webp" width="45%" alt="绯冠正面左右倾斜，流光扫过金冠和红披风。"></a>
  <a href="../assets/flashcard/crimson-crown-turn.webp"><img src="../assets/flashcard/crimson-crown-turn.webp" width="45%" alt="卡片旋转一周，侧边闪过金光，背面是彩窗、王冠和红宝石纹章。"></a>
  <br>
  <sub><strong>绯冠</strong> · 左侧为正面流光 · 右侧为 360° 翻面 · <a href="../assets/flashcard/crimson-crown.html">离线交互版 HTML</a></sub>
</p>

[下载绯冠交互版](../assets/flashcard/crimson-crown.html)时，在 GitHub 选择 **Download raw file**。用支持 WebGL2 的浏览器打开下载的 HTML，横拖旋转、按 **F** 翻面、双击复位。点击「工艺」可以切换材质和灯光。

## 先试一张卡

在包含本模块的合集根目录安装。下方命令从当前检出版本读取技能。

~~~sh
npx skills add . --skill flashcard -a codex
~~~

新开 Codex 会话，输入 `$flashcard 先检查环境，然后试做星环，给我能翻面的网页和循环动图。` 已有渲染器可以直接告诉 Codex 路径。第一次配置见[运行环境](../skills/flashcard/README.md#运行环境)。

「星环」是模块自带的[离线测试样例](../assets/flashcard/orbit.webp)。做自己的角色卡时，直接附上立绘或已有卡面。

## 换成自己的图

附上原图，可以直接这样说。

~~~text
$flashcard 保留这张透明立绘，试一下哥特月夜。
让头饰越过上边框，别遮住眼睛。先给我看正面和倾斜预览。
~~~

想保留整幅插画就说「背景也保留」。要让人物和场景相对移动，最好提供透明人物和对应背景。已有卡背图可以一起发。只交一张正面图时，双面网页会生成装饰背纹。

## 继续调整

~~~text
$flashcard 继续上次工程，保留当前版本。
把光调柔和一些，标题只在网页上显示。用新版重新出三份文件。
~~~

如果首版出现白边，先看透明底检查图。轮廓本身有白边时调整抠图模式，只有倾斜时挡住头饰则检查卡框与前后层次。每版保存图层、配置、预览和成品，能单独打开前后两个版本对比。

## 演示记录

「绯冠」以一张金发、紫瞳、红披风的全身立绘为参考。用内置 imagegen 重绘半身卡面，让王冠对齐彩窗中心。再以卡面为参考，把王冠和胸前的红宝石做成卡背纹章。原始立绘没有随演示上传。

[渲染器](https://github.com/deepslit/holo-card-3d/tree/ade0286c1b8b9a62322ebcf38344e119028199e2) 把完整插画作为正面，使用 `full_art_glass` 窄边框、`crimson-gold` 配色和 `cosmos_waves` 全息纹理。用人脸区域限制高光，保留紫瞳细节。角色和彩窗在同一层，转动时能看到的是卡面反光、浮雕和卡片厚度。

| 演示 | 实际制作与检查 |
| --- | --- |
| 左侧正面 | 将 690 × 960 透明 WebP 缩至 345 × 480，保留 84 帧，每帧 60 毫秒，循环 5.04 秒。 |
| 右侧翻面 | 在 Chrome 离线加载双面 HTML，从 WebGL 画布逐帧取景。104 帧，每帧 50 毫秒，循环 5.2 秒。检查了正面、侧边、背面和回转。 |
| 离线网页 | 支持自由旋转和切换工艺。动图是预览，在网页中才能拖动。未测试手机陀螺仪。 |

默认导出的 WebP 和 GIF 只展示正面倾斜。右侧翻面动图单独从网页录制。
