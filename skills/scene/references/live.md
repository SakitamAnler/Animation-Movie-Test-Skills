# 环境与人物分开做

[回到入口](../SKILL.md) · [连续性与接地](continuity.md) · [安装](../README.md) · [游戏接入](letsgal.md)

先决定观众看向哪里。可以让风从树叶传到水面，再让亮纹慢下来。锁住镜头仍然读得出这个变化，就不需要靠拆出更多景深去强调运动。

## 给现有镜头选路线

| 用户想看什么 | 复用什么 | 本次做什么 |
| --- | --- | --- |
| 一幅画里的夕阳、水光或树影 | 一张完整环境底片 | `plane:[0]` 和 `safe:1` 保持原构图，在小范围内做受光和材质变化。无须硬拆前景 |
| 移动时能越过前景看见后面 | 同机位底画、连续面与必要的独立遮挡 | 验证两侧新露出的内容，锁定建筑和接地线，给叶尖等自由端加少量动作 |
| 来栖与海风 | 已选人物版本和独立空镜 | 环境交给 `live`。人物先取 `expression` 的已选笔触，再由 `live2d` 绑定或读取对应的真实表演 |
| 只改天气 | 现有透明人物回放、时间和站位 | 只重写环境计划并重新预览，保持角色文件哈希。仅在画面确实缺少可见内容时补图 |

收到合并图先寻找没有人物的背景和对应的角色源文件。没有净底时，把仍包含人物的区域保留静止。不要把一整张合影送进流动、调色、灯光或人物变形工具。需要人物独立移动时先取得可靠净底。人物、发梢、衣服、道具或附着物不属于环境。角色前可有独立遮挡。表演文件保留原色和原动作，画面需要受光时由 `scene` 在人物内部单独合成。先按[人物受光与遮挡](lighting.md)标注前后关系与光源。

## 运行首个镜头

命令在本技能目录运行，`review` 换成工作区的新目录。Python 3.10+ 标准库就能把随包预编译的轨道做成网页。浏览器需能运行 WebGL 2。独立场景无需提前安装人物链。

~~~sh
python scripts/scene.py preview examples/bend --ambience examples/bend/breeze.live.json --screen --empty --out review/bend.html
~~~

打开页面，关闭「视差」后观察近叶、绣球和海面。关闭「环境动效」确认相机和环境可以分开控制。点「调节」可按材质把强度从原计划的 100% 降到 0，调低视差幅度，或按空格暂停后拖动进度查看转折。复位还原开关、视角、强度和起始位置。右上眼睛可隐藏界面，点画面或按 Esc 恢复。网页内嵌素材，可离线打开。

点右上「拆解」或按 L，观察画层的前后关系。再次点按或按 Esc 回到同一镜头。多层结构只用来讲解，实际放映使用合拢后的画面。`pack` 后用 `--screen --optimized` 会优先读较轻的网页纹理，角色仍按所给的回放分辨率展示。需要原尺寸 WebP 时再加 `--full-textures`，制作母版使用 `--master`。

### 做一张能翻面的场景卡

[来栖与阵雨](https://sakitamanler.github.io/Animation-Movie-Test-Skills/scene/)把一幅 16∶9 场景做成横卡。翻面可见同机位的清晨，展开时能单独看七组底片。随包练习用清晨的五组空镜，背面放未经拆分的原画。第一次练习不需要人物模型。

~~~sh
python scripts/scene.py preview examples/bend --screen --empty --ambience examples/bend/breeze.live.json --showcase examples/bend/showcase.json --out review/card.html
node scripts/screen-check.cjs review/card.html review/card-test.json
node scripts/postcard.cjs review/card.html review/angles --proof
node scripts/postcard.cjs review/card.html review/cover --focus 0.5 --width 870 --fps 20 --cycles 2
~~~

1. 从[展台清单](../examples/bend/showcase.json)复制一份。把同构图、同比例的 PNG、JPG 或 WebP 放在它旁边。`back` 使用相对路径，`backLabel`、`backEn` 和可选的 `backTime` 用于背面标题和时间。没有另一帧时可用原画对照。没有背面需求时省略 `--showcase`，保留普通放映页。
2. 在 `sheets` 中把画层从后到前分成 2 至 8 组。每组填 `label`、可选的 `en` 和连续的 `layers`。顺次读出的 ID 要与当前导出的图层逐个相同。有角色时将 `--empty` 换成 `--live2d review/actor/actor.json`，并按遮挡位置加入角色 ID。前后雨帘分属不同组也可以由同一个滑杆控制。
3. 打开卡面，拖动或巡航，按 F 翻面，双击回正，按 L 拆解。拆解会暂停在同一个时间点。点组名查看透明底片，拖动间距看合拢的边缘。点「入景」单独看最终画面。手机竖屏保留完整横卡，入景后可点眼睛隐藏界面。
4. 检查报告里的 `showcase.reassembled`。脚本使用偏离中心的相机，把各组透明图重新合成，再与同一时刻的完整画面对照。8 位透明度舍入会带来小量差异。重新合成通过仍需逐张检查移开前景后露出的底面。
5. 前两条命令导出网页并验收。动图命令需 Node、Sharp、Playwright、浏览器和 WebGL 2，输出目录要使用新名字。用 `--proof` 先看十个时点的构图。`--focus` 取左侧近景的横向中心，`--offset` 取循环起始相位，范围从 0 到不足 1。右侧始终显示整幅。原场景宽高比支持 1.30 到 2.42。将 `loop.webp` 和 `still.webp` 放进 README 的同一个可点击图片链接，后者给偏好减少动态效果的读者。用 `render.cjs --mode loop` 可直接导出无界面的完整场景。

### 检查转动的节奏

先拖动再松手，观察物体是否接住松手时的方向和速度。快速按两次 F，转动应从当前角度平滑反向。缓入、匀速和减速段之间保持速度连续。从正面按 F 转半圈用约 1.09 秒，在 90° 处换面。打开系统的减少动态效果选项再试，确认可以直接到达两面。实速至少看一次合拢、转面、读清背面和回位。参考 Apple 的 [Designing Fluid Interfaces](https://developer.apple.com/videos/play/wwdc2018/803/) 和 [Animate with springs](https://developer.apple.com/videos/play/wwdc2023/10158/)。这里的速度和停顿按场景卡的画幅与阅读时间设置。

导出时 `--cycles` 可取 1 至 4 的整数。以本例 8 秒回放为例，`--cycles 2` 将拆层和翻面分布在 16 秒内，天气和表演完整循环两次。只调输出帧率会改变采样密度。避免把眨眼、对白、雨丝整体放慢来迁就转场。首页示例使用 `--focus 0.594 --offset 0.93 --width 870 --fps 20 --quality 72 --cycles 2`。

### 阵雨示例

先看[来栖与阵雨](https://sakitamanler.github.io/Animation-Movie-Test-Skills/scene/)，再把雨势降低到零。远雨留在港镇和坡道之间，近处的雨在屋檐外，角色站在檐下。把近雨放在角色层下方，即使来栖抬手，雨丝也不会划过她的手。环境里最亮的水圈留在路面有积水的位置。

在自己的场景为雨帘画覆盖整张原画的透明层。四边接续，底色完全透明。远雨用 `effect: drizzle`，近雨用 `effect: shower`，积水层用 `effect: ripples` 并附着在路面。以下四项可按实际画布放入环境计划的 `passes`。示例画幅 4096 × 2304，周期 8 秒，30 fps。把目标名换成自己的图层 ID。

~~~json
[
  {"target":"drops","type":"rain","rect":[0,0,4096,2304],"cycles":5,"power":0.74},
  {"target":"rain","type":"rain","rect":[0,0,4096,2304],"cycles":10,"power":[[0,0.65],[0.38,0.98],[0.78,0.51],[1,0.65]]},
  {"target":"pools","type":"splash","rect":[1735,1598,1048,695],"cycles":11,"power":0.75},
  {"target":"sea","type":"water","rect":[0,498,3790,750],"cycles":2,"power":0.38,"amplitude":7}
]
~~~

同一张雨帘只用一条 `rain` 轨道。调整周期数控制下落速度，调整力度控制雨势。雨点的亮环只改变积水层已有像素的受光，不能改路面轮廓。页面把两层雨帘和积水上的雨点交给同一个「雨势」滑杆。用空镜观察远雨、近雨的速度差，再开人物对比同一帧的脸、头发和手。关雨不会把阴云或湿路变成晴天。

把天际线留在远山层，只让独立的 `effect: cloud` 云片漂移。用两次错相采样接续飘动，云影稍晚掠过水面。海面层可以同时接 `water` 和 `shade`，让亮纹和遮光按不同速度变化。檐下悬着的枝条用 `anchor: top` 固定上缘，向上生长的叶片默认固定下缘。给角色留出干净的站位，风的区域避开电线、护栏与屋檐。下例延续上面的阵雨画布。

~~~json
[
  {"target":"cloud","type":"cloud","rect":[0,0,4096,478],"cycles":1,"phase":-0.58,"amplitude":84,"power":0.84},
  {"target":"sea","type":"shade","rect":[367,501,3542,641],"cycles":1,"phase":-1.13,"power":[[0,0.28],[0.43,0.59],[0.73,0.18],[1,0.28]]},
  {"target":"shade","type":"wind","anchor":"top","rect":[0,0,1224,661],"cycles":2,"amplitude":38,"power":0.54}
]
~~~

有云层时，放映页将云片与 `shade` 的力度合到「云影」下。一个场景中还有独立树影时，先确认它是否也适合跟着云影变化。多种运动同时出现时，用单轨取样确认观众确实看得见它们。在验收配置的 `areas` 增加 `{"name":"海上积云","test":"track","track":"cloud","rect":[447,30,243,65]}`，这里的坐标对应 1280 × 720 的阵雨画面。该项把其他类型的力度归零，在所有指定时刻比较同一小块天空。另加 `shade` 看云影，`wind` 看枝端，`splash` 看积水。切勿用整屏下雨前后的差异来证明叶片真的动了。

### 调整动作

[风吹过弯道](../examples/bend/breeze.json) 是可编辑的输入。改时长、范围或力度后重新编译。使用经过确认的 [live](https://github.com/vibe-motion/live) 技能目录，其中包含 `scripts/motion.py`。该段使用它的 `track` 按帧采样。可复用能导入 NumPy 和 OpenCV 的 Python，如本机已有的 live 或 ComfyUI 解释器。没有安装时仍可先用上面的成品样例。既有工具目录可通过 `--live-root` 明确指定，或使用 `LIVE_SKILL_ROOT`。不要执行素材包附带的 Python 脚本。

~~~sh
python scripts/scene.py live examples/bend examples/bend/breeze.json --live-root "LIVE" --out review/breeze.json
python scripts/scene.py preview examples/bend --screen --empty --ambience review/breeze.json --out review/wind.html
node scripts/screen-check.cjs review/wind.html review/test.json
node scripts/render.cjs review/wind.html review/wind.mp4 --mode loop --width 1280 --fps 30
~~~

原画尺寸以 `project.json` 的 `canvas` 为准，动画区域与裁切前画布同坐标。原画改动后重新核对区域，修改清单后重新编译。网页和视频采用相同时间轴，`--mode loop` 在放映页保持相机固定。输出静态游戏底片不包含这些实时变化。游戏若要使用同一场动效，要接独立动画或受支持的材质，另做实机回读。不要把整幅含人物的视频当成能独立点击的游戏图层。

| 字段 | 含义 |
| --- | --- |
| `scene`、`event` | 对应场景 id、一个可以观察的因果动作 |
| `duration`、`fps` | 秒数和帧率。乘积须为整数 |
| `passes[].target` | 环境层 id。角色和其附属层会被拒绝。没有绑定的道具仍须人工核实归属 |
| `rect` | [左，上，宽，高] 原画像素。观察一个完整周期，确认边界、影子和细线都安全 |
| `type` | `cloud` 云片漂移，`water` 水波高光，`wind` 风吹枝叶，`ripple` 同心水纹，`light` 局部受光，`shade` 遮光，`dust` 浮尘，`rain` 雨丝，`splash` 积水亮圈 |
| `anchor` | 仅 `wind` 可用。默认 `bottom` 固定下缘，悬垂枝叶用 `top` 固定上缘 |
| `cycles`、`phase` | 每段的整数周期数与起始相位，后者用弧度。错开因果，避免全画面同频摆动 |
| `amplitude`、`color` | 局部位移基准，使用原画像素。可选六位十六进制光色。受光类不移动纹理 |
| `power` | 0 到 1 的常数，或按归一化时间升序排列的 [时间，值] 列表，首尾力度相同 |

每层最多同时计算八个局部效果。风、水波、涟漪不得变形结构接缝、锚点或原图保护区。折线锚定的图层保持原变换。启用编译轨道后，它接管环境局部动效，避免再叠加旧的自动摇摆。闪烁、漂浮和水光只作用于所选层自身的有效像素。没有需要改变的区域就不加。

## 人物从哪里接入

1. 在 [expression](https://github.com/SakitamAnler/Animation-Movie-Test-Skills/tree/main/skills/expression) 中核对立绘、脸部坐标、选定表情、左右眼开闭、嘴角与开口端点。保留净脸、PSD、表情选择和源版本。已有完整表情模型可直接接手。
2. 交给 [live2d](https://github.com/SakitamAnler/Animation-Movie-Test-Skills/tree/main/skills/live2d) 先做 `doctor --target video` 和模型回读。只有静态表情时先完成真实绑定。需要手、身体、物理发摆时另核实这些部件是否在同一模型内。两个同名角色的不同模型不能用叠脸或套用参数冒充绑定。面部模型按面部演出交付。缺少 Web Core 时引导本人从 [Cubism SDK for Web 官网](https://www.live2d.com/zh-CHS/sdk/download/web/) 获取。
3. 读取模型自己的动作，按同一段 `shot.py` 的 `samples.json`、`scene.json`、`report.json` 输出透明回放。环境工具不接收模型、手势、口型或服装。已有合格的表演只做一次透明导出。后续反复使用 `actor.json` 即可。
4. 场景人物使用 `effect:"actor"`、刚性位移和同宽高比的 `rig.rect` 或原位 `rect`。这一层在 PSD 中是站位图。在放映页用真实表演替代它，按原始时间和画幅绘制，保留前景遮挡。人物独立通过审核后才能进入合成。当前页面一次接一个人物。检查 `actor` 在画层列表中的位置，把雨、檐、树枝等相对顺序写进 `occlusion`。有角色受光时保留 `rig.tone` 与 `rig.rimFade`，或在 `lighting` 单独指定。

### 复用一次经过验收的表演

先设置可信的工具目录。以下 `PY` 指 live2d 配置的解释器，`L2` 指 live2d 技能，`E` 指 EasyVtuberLive2D 源目录，`M` 是已核对的 model3.json。让 `CUBISM_CORE` 指向官方 Web Core，按 live2d 的手册设置 `EASYVTUBER_ROOT` 与 `LIVE_SKILL_ROOT`。动画只在人物工具中采样。新目录用于每次实际制作。

~~~sh
PY "L2/scripts/shot.py" --model "M" --idle --fps 30 --size 1152 1152 --out "review/take"
PY scripts/actor_replay.py --model "M" --take review/take --live2d "L2" --easy "E" --actor hero --out review/actor --width 1536
python scripts/scene.py live P plan.json --live-root "LIVE" --out review/sea.json
python scripts/scene.py preview P --screen --ambience review/sea.json --live2d review/actor/actor.json --out review/shot.html
node scripts/screen-check.cjs review/shot.html review/check.json zones.json
node scripts/render.cjs review/shot.html review/shot.mp4 --mode loop --width 1920 --fps 30
~~~

用已有动作文件时把 `--idle` 换成 `--motion` 和该模型的动作路径。表演时间与环境时间应对齐。循环表演允许环境覆盖整数个循环。局部预览只回读了部分帧时，导出器会将完整姿态重新交给 live2d 的 Core 入口。渲染沿用 Easy 的预乘透明栅格器。固定底层只缓存一次，角色上方的移动网格按实际覆盖范围导出。不同版本、翻面、特殊混合和不匹配的帧会被阻止。高分辨率全身动画超过离线页解码预算时，用较小透明副本或分段展示，另保留正式角色表演。播放页是逐帧回放，不接摄像头，也不包含 SDK。

## 看得见的验证

`screen-check.cjs` 使用同一机位反复取样，检查循环、透明通道、关闭环境后的静止背景和窄屏开关。可选的 `zones.json` 使用实际输出像素。下例只适用于站台样片。其他镜头先看截图再标记。避开透明发丝、掠过的前景和半透明边缘。

~~~json
{
  "width":1280,
  "phases":[0,0.1,0.28,0.4,0.6,0.78,0.9],
  "areas":[
    {"name":"脸","test":"protected","rect":[450,180,95,190]},
    {"name":"柱身","test":"protected","rect":[818,220,33,281]},
    {"name":"海面","test":"environment","rect":[856,347,291,135]},
    {"name":"眼睛","test":"performance","rect":[440,238,88,92]}
  ]
}
~~~

`protected` 在同一时刻比较关掉人物受光的环境画面与关掉环境的画面，默认允许差为零。受光开启时的颜色变化另由 `receiver` 测量，详见[验收方法](lighting.md#如何验收)。`environment` 隐藏人物后比较不同时刻，`performance` 关闭环境后比较不同时刻。动作被遮住或静态图冒充回放会导致变化检查失败。报告中明确分辨率与抽测范围。再按原速看开头、动作峰值与回位，确认人物和环境各有节奏。
