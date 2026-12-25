# flashcard

<p align="center">
  <a href="../../assets/flashcard/crimson-crown.webp"><img src="../../assets/flashcard/crimson-crown.webp" width="45%" alt="绯冠正面左右倾斜，流光扫过金冠和红披风。"></a>
  <a href="../../assets/flashcard/crimson-crown-turn.webp"><img src="../../assets/flashcard/crimson-crown-turn.webp" width="45%" alt="卡片旋转一周，侧边闪过金光，背面是彩窗、王冠和红宝石纹章。"></a>
  <br>
  <sub><strong>绯冠</strong> · 左侧为正面流光 · 右侧为 360° 翻面 · <a href="../../assets/flashcard/crimson-crown.html">离线交互版 HTML</a></sub>
</p>

[打开绯冠交互版](../../assets/flashcard/crimson-crown.html)，在 GitHub 点 **Download raw file**，用浏览器打开下载的文件。横拖旋转，按 **F** 翻面，双击复位。[查看制作记录](../../docs/flashcard.md#演示记录)

发一张 PNG、JPEG 或 WebP 给 Codex，输入 `$flashcard`。想试做同款，可附上角色图和下面的要求。默认制作离线网页、透明 WebP 和带背景的 GIF。仅需交互版时说「只出网页」。

~~~text
$flashcard 参考这张立绘重新画一张半身卡面，背景用深色彩窗。
卡背用角色的王冠和红宝石做纹章，给我能翻面的网页和透明动图。
~~~

如果想直接使用原画，可以说「保留原图，只做闪卡效果」。没有素材时也可以[试做星环](#试做星环)。

## 运行环境

本模块负责接图、检查预览、版本管理和验收。全息材质、抠图、深度、主题及动画由 [deepslit/holo-card-3d 2.6.0](https://github.com/deepslit/holo-card-3d/tree/ade0286c1b8b9a62322ebcf38344e119028199e2) 提供。外部渲染器使用 [MIT 许可](https://github.com/deepslit/holo-card-3d/blob/ade0286c1b8b9a62322ebcf38344e119028199e2/LICENSE)。生成的 HTML 带原版权和许可声明。

以下命令在技能目录执行，工程放在目录外。需要 Python 3.10+。裸跑安装器只显示计划和已有配置。

~~~sh
python install.py
python scripts/flashcard.py check
~~~

首次配置选一种即可。

- **已有渲染器**　使用已装好 NumPy、Pillow（含动画 WebP 支持）、OpenCV 的 Python 执行 `python install.py --reuse PATH`。PATH 为可信的完整源码目录。仅本次使用可把 `--engine PATH` 放在子命令前，例如 `python scripts/flashcard.py --engine PATH check`。
- **新环境**　取得下载授权后用 `python install.py --install`。需要 Git 和可创建 venv 的 Python，下载固定提交及其 requirements.txt 指定的依赖。安装目录为 `~/.cache/flashcard/`。两种配置方式都在环境检查成功后写入该目录的 `runtime.json`，只记录解释器与渲染器路径。

渲染阶段在本地完成，网页需要 WebGL2。无须提供 API 密钥或启动服务器。若网页提示 WebGL2 不可用，先用动图查看效果，再换支持 WebGL2 的浏览器。

## 试做星环

~~~sh
python scripts/flashcard.py preview ~/flashcard-jobs/orbit-v1 --image examples/orbit.png --config examples/orbit.json
python scripts/flashcard.py export ~/flashcard-jobs/orbit-v1
python scripts/flashcard.py verify ~/flashcard-jobs/orbit-v1
~~~

在不展开 `~` 的终端中换成绝对路径。预览看 `03_processed/preview_composite.png`，成品在 `output/`。内存不足可给 export 加 `--workers 1`。仅需网页时加 `--html-only`，跳过动画与三件套校验。

## 分层与主题

- `preview JOB --image IMAGE` 从单图开始。加 `--title 标题`、`--bg 背景图`、`--fg 边框`、`--mid-depth 灰度深度图` 或 `--back 卡背`。近景 `--near` 和远景 `--far` 要与主体共享等大的 3∶4 透明画布。自定义边框与主体共用抠图模式，图层类型不同时用 auto。
- `python scripts/flashcard.py themes` 列出本地主题。新建时用 `--theme gothic_moon` 等搭配背景与边框，已有的自定义层优先。主题适合透明主体，完整不透明插画会遮挡新背景。
- `--config FILE` 接收 JSON 对象，字段见 [示例](examples/orbit.json) 和 [渲染器配置](https://github.com/deepslit/holo-card-3d/blob/ade0286c1b8b9a62322ebcf38344e119028199e2/assets/card_config.example.json)。默认标题只在网页显示。要把标题刻上卡面用 `{"label_mode":"on_card"}`，检查中英文是否缺字。

## 继续和返修

~~~sh
python scripts/flashcard.py preview ~/flashcard-jobs/orbit-v2 --from-job ~/flashcard-jobs/orbit-v1 --title "行星图鉴 VI"
~~~

新目录继承原始图层和配置，不带旧成品及中间文件。可以加 `--config` 覆盖部分顶层字段，嵌套对象整个替换。已导出、预览失效或导出中断时也用这种方法另起版本。确认新版预览后再导出。

本机离线测试运行 `python -m unittest discover -s tests -v`。设置环境变量 `FLASHCARD_INTEGRATION=1` 可在已配置渲染器的机器上另跑一次真实预览和网页导出。
