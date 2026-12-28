# scene

给视觉小说、短剧和漫剧制作带景深的场景。先看一段完整的运镜，再按遮挡和剧情决定拆哪里。路沿、电杆和投影可以分别修图，同时稳稳地落在一个接点上。

[镜头设计](references/art.md) · [接缝与联动](references/continuity.md) · [导入游戏](references/letsgal.md) · [验收](references/verify.md)

**已有镜头在移动时断开？** 把录屏和原画交给 `$scene`，指出大致时间或位置。例如“最后一幕沿轨道看向站房，横移时屋脚滑开。保留远处海湾的景深，给我同幅度的前后对照”。优先修现有镜头。可保留 PSD 开关、游戏编号和剧情引用。

## 三分钟看效果

安装包里有一条海边弯道，含 22 个环境层、7 个工作组和一份独立的原画对照。这个 1280 × 720 的轻量样例用于测试。4K 工程、用户立绘和模型权重均未打包。

在有 Python 3.10 以上版本的环境打开终端，切换到本技能的目录。以下命令只需标准库，输出目录可以换到工作区。

~~~sh
python scripts/scene.py check examples/bend
python scripts/scene.py continuity examples/bend --plan examples/bend/layout.json --strict --out review/bend-check.json
python scripts/scene.py preview examples/bend --out review/index.html --title 绣球花弯道
~~~

双击 `review/index.html`，用 Edge 或 Chrome 打开。

1. 移动鼠标或拖动画面。看左侧护栏和海岛的相对位置。
2. 点击「看补全」，电杆和栏杆让开后，路缘、石墙和屋顶仍完整。点「还原」回到之前的状态。若只想移开护栏，展开「沿街设施」，分别关闭「白漆护栏」和「转角护栏」，电杆会留在原地。
3. 点击「拆解」，把指针放到右侧图层上。单击眼睛控制显隐。双击图层或点「单看」查看透明边缘。右下的色块轮换网格、深色、浅色衬底。点「原画对照」再拖动分界线查看合成前后。
4. 暂停后拖时间轴，调不透明度或视差幅度。标有「联动幅度」的物件会与承托层一起移动。空格暂停，左右方向键换镜头，Esc 退出单看、拆解或放映。拖动时的调节保存在当前页面，刷新会还原。
5. 有人物和台词时可打开「人物」「对白」。有多个镜头时，底部出现切换条。同机位的光照版本可以保留指针位置与循环时刻。「连续放映」播放按原始参数编排的镜头。

## 只让环境动起来

仓库附有编译好的六秒风动。它能离线运行，播放需要支持 WebGL 2 的浏览器。移动指针观察景深，关掉视差看云层飘过、海面暗下来，再看枝叶如何从固定端摆动。关闭环境就能核对原画。

想把成品放上首页，可以[打开来栖与阵雨](https://sakitamanler.github.io/Animation-Movie-Test-Skills/scene/)翻面看同一地点的清晨。用[横卡教程](references/live.md#做一张能翻面的场景卡)把弯道做成独立网页和双栏动图，左侧播放成品，右侧展开透明图层。展台分组仅影响演示，保留 PSD 的原始分组与游戏景深。

~~~sh
python scripts/scene.py preview examples/bend --ambience examples/bend/breeze.live.json --screen --empty --out review/wind.html
~~~

需要改风、水、光等运动时，复用本地 [live](https://github.com/vibe-motion/live) 和能导入 NumPy、OpenCV 的 Python。人物先用 [expression](https://github.com/SakitamAnler/Animation-Movie-Test-Skills/tree/main/skills/expression) 确认眉眼与嘴型，再用 [live2d](https://github.com/SakitamAnler/Animation-Movie-Test-Skills/tree/main/skills/live2d) 回读实际模型。环境和表演分别输出，项目以站位、遮挡与时间对齐。详见 [可复用的操作步骤](references/live.md)。

来栖站在檐下时，雨落在身后，近草挡住衣摆，云影会改变银发和衣料的亮度。先暂停，拖动「调节」里的「人物受光」，再关闭前景看遮挡。要把这种效果用到自己的场景，请看 [角色蒙版、前后关系和逐帧核验](references/lighting.md)。

## 在 Codex 使用

解压独立包后，可在技能目录运行 `python install.py --user` 安装到当前用户的 Codex 技能目录。已有同名版本会保留，先确认备份再更新。已通过技能安装器装好时无需重复复制。新建会话输入 `$scene`。若列表未刷新，完全退出并重启 Codex。

~~~text
$scene 做一条夏天放学回家的坡道，右侧要能站人，下方留给对白。
用我本地的 ComfyUI，先对比晴天、雨后和傍晚，再细做晴天。
移走护栏后要能看到完整路面。给我分组 PSD、能开关图层的网页和无人物循环视频。
~~~

~~~text
$scene 继续这个 project.json。关掉钢琴后花瓶不能悬空，后面的地板还要接得上。
保留窗外构图，修完给我开关对照和极限运镜。
~~~

## 运行环境

先运行 `python install.py`。默认只检查版本、工具和可复用模块。制作的各步可单独使用。

| 需要完成的工作 | 用到的工具 |
| --- | --- |
| 样例、清单检查、普通离线网页 | [Python](https://www.python.org/downloads/) 3.10 以上，使用标准库 |
| 生成和重绘 | 用户本机运行的 [ComfyUI](https://github.com/Comfy-Org/ComfyUI) 与对应工作流、节点和权重。已有图层可跳过 |
| 初始组装、透明度检查、压缩网页、分组 PSD | [Node.js](https://nodejs.org/) 22.12 以上，sharp、@napi-rs/canvas、ag-psd |
| 独立回读 PSD | Python 中的 [psd-tools](https://pypi.org/project/psd-tools/)、Pillow、NumPy |
| 交互回归和 MP4 | playwright-core、本机 Edge 或 Chrome。视频还需含 libx264 的 [FFmpeg](https://ffmpeg.org/download.html) |

在 Windows 上实测 Python 3.11、Node.js 26、sharp 0.35.6、@napi-rs/canvas 1.2.1、ag-psd 34.3.0、playwright-core 1.66.1、psd-tools 1.28.0、FFmpeg 9.0.2。脚本不会安装浏览器、显卡驱动、模型、THA4 或 Cubism SDK。

优先复用已有模块。各选项可以分开运行。下例的目录换成真实路径。

~~~powershell
python install.py --reuse 'D:\art\node_modules' --browser-modules 'D:\browser\node_modules' --ffmpeg 'D:\tools\ffmpeg.exe'
~~~

没有 Node 模块且同意联网安装时运行 `python install.py --install-deps`。只在用户缓存目录安装固定版本。若需要独立 PSD 回读，优先复用已有 Python，缺包时在单独虚拟环境执行 `python -m pip install -r requirements.txt`。不要直接向 ComfyUI 的环境安装其它项目依赖。

环境路径缓存在 `~/.cache/gal-scene`。通过 `SCENE_CACHE` 可改位置。如果检查识别了 Python 自带的 FFmpeg，运行 `python install.py --strict` 可把该编码器路径登记给 Node。临时指定 `SCENE_NODE_MODULES`、`SCENE_BROWSER_MODULES`、`SCENE_BROWSER`、`SCENE_FFMPEG` 也可。Windows 默认查找 Edge，其它系统默认 Chrome。渲染命令可用 `--browser` 指定可执行文件。

## 从样例跑完整交付

下例用独立目录重建原位图层，第二次运行请换新目录。网页用内置静态资源，可以直接带到另一台机器。多镜头教程见 [工程格式](references/format.md)。

~~~sh
python scripts/scene.py assemble examples/bend/recipe.json --out review/bend
python scripts/scene.py pack review/bend
python scripts/scene.py psd review/bend
python scripts/verify_psd.py review/bend
python scripts/scene.py preview review/bend --optimized --out review/album.html --title 绣球花弯道
node scripts/audit.cjs review/album.html review/checks
python scripts/scene.py preview review/bend --master --out review/master.html
node scripts/native-check.cjs review/checks-origin review/master.html
node scripts/render.cjs review/album.html review/bend.mp4 --width 1280 --mode loop --fps 30
node scripts/render.cjs review/album.html review/parts.mp4 --width 1280 --mode layers --fps 30
~~~

- `review/bend/scene.psd` 是分组源文件，`layers/` 保留原位 PNG，`neutral.png` 是默认合成。
- `checks/plates.png` 是分层索引，`checks/psd-tree.json` 和 `checks/psd-pixels.json` 记下图组及回读结果。
- `review/checks/browser.json` 记录交互、移动极限与像素抽查。它无法判断被挡住的墙画得是否合理，需要人工看关层图。

## 直接点画面查遮挡

~~~sh
python scripts/scene.py preview examples/bend --inspect --out review/inspect.html
node scripts/inspect-check.cjs review/inspect.html review/layer-tests
node scripts/maps.cjs review/maps review/inspect.html
~~~

第一条只用 Python。打开 `review/inspect.html`，点护栏与屋顶交叠的地方，下面会列出从近到远的图层。选择一层，拖动白线对照开启和关闭。用「移开前层」确认栏杆背后还有完整的画面。双侧可同步放大到 4 倍。查看独立层时用深色、浅色和方格底轮换。

第二条需要浏览器和 Node 依赖。它会在同一视点逐层开关，记录[像素变化、透明缺口和移开前层后的结果](references/verify.md#按原画坐标查遮挡)。对照光影可使用[独立投影工具](references/layers.md#把同一块路面上的树影分出来)。

切到「分区图」看每个色块对应哪个真实图层，切到「位移图」检查坡道上同一物件的不同位置。点画面查看各层水平位移，点「接触点」逐个比较柱脚与地面。相同颜色可能代表同速，分区图才区分独立物件。

第三条命令导出两张原画尺寸的 PNG 和一份 `maps.json`。每景用一份 `--inspect` 页面，按原图生成，不加 `--optimized`。数据来自已经绑定的位移参数，不能当作实测物距或单目深度估计。详见[位移和接触点](references/verify.md#解释分区图和位移图)。

## 试读一段对白

~~~sh
python scripts/scene.py preview examples/bend --story examples/bend/story.json --title 绣球花弯道 --out review/read.html
~~~

双击 `review/read.html`，点「开始阅读」走不同选项，或点「只看风景」移动镜头。按 H 隐藏界面。参考[试读和分支短片](references/reading.md)设置台词、人物位置、横竖屏取景和导出路线。

## 交给游戏编辑器

~~~sh
python scripts/scene.py planes examples/bend examples/bend/layout.json --out review/runtime
python scripts/scene.py align review/runtime --out review/试配.html
~~~

将 22 个环境层整理成 13 张可用于整层视差的底片，保留原工程。打开 `review/试配.html`，关闭路面观察栏杆与电杆，点击「巡看四角」，调整视差幅度和距离。保存的 JSON 可以再次传给 `planes`。试配页通过相对路径读取图片，分享给别人时请连同 `runtime` 文件夹一起压缩。

演员与演示界面不会出现在图中。[分层计划和 LetsGal Studio 操作](references/letsgal.md)说明如何在编辑器里校正距离和开关鼠标视差。导出不会改动任何游戏项目。

## 制作手册

[选美术方向](references/art.md) · [ComfyUI 本地流程](references/comfy.md) · [遮挡与补全](references/layers.md) · [参数与文件](references/format.md) · [验收与排错](references/verify.md)

此工具集由创作者或代理制定拆分方案，再由脚本执行校验和导出。它可以在有限范围内模拟景深。转身看到建筑背面、绕物一周或大角度换透视，需要新增原画或三维场景。
