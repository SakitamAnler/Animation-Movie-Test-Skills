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

收到合并图先寻找没有人物的背景和对应的角色源文件。没有净底时，把仍包含人物的区域保留静止。不要把一整张合影送进流动、调色、灯光或人物变形工具。需要人物独立移动时先取得可靠净底。人物、发梢、衣服、道具或附着物不属于环境。角色前可有独立遮挡，身体颜色和表情保持原样。

## 运行首个镜头

命令在本技能目录运行，`review` 换成工作区的新目录。Python 3.10+ 标准库就能把随包预编译的轨道做成网页。浏览器需能运行 WebGL 2。独立场景无需提前安装人物链。

~~~sh
python scripts/scene.py preview examples/bend --ambience examples/bend/breeze.live.json --screen --empty --out review/bend.html
~~~

打开页面，关闭「视差」后观察近叶、绣球和海面。关闭「环境动效」确认相机和环境可以分开控制。点「调节」可按材质把强度从原计划的 100% 降到 0，调低视差幅度，或按空格暂停后拖动进度查看转折。复位还原开关、视角、强度和起始位置。右上眼睛可隐藏界面，点画面或按 Esc 恢复。网页内嵌素材，可离线打开。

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
| `type` | `water` 做透视压缩的水波高光，`wind` 固定下缘吹动上端，`ripple` 做同心水纹，`light` 用局部受光，`shade` 做遮光，`dust` 做零星浮尘 |
| `cycles`、`phase` | 每段的整数周期数与起始相位，后者用弧度。错开因果，避免全画面同频摆动 |
| `amplitude`、`color` | 局部位移基准，使用原画像素。可选六位十六进制光色。受光类不移动纹理 |
| `power` | 0 到 1 的常数，或按归一化时间升序排列的 [时间，值] 列表，首尾力度相同 |

每层最多同时计算八个局部效果。风、水波、涟漪不得变形结构接缝、锚点或原图保护区。折线锚定的图层保持原变换。启用编译轨道后，它接管环境局部动效，避免再叠加旧的自动摇摆。闪烁、漂浮和水光只作用于所选层自身的有效像素。没有需要改变的区域就不加。

## 人物从哪里接入

1. 在 [expression](https://github.com/SakitamAnler/Animation-Movie-Test-Skills/tree/main/skills/expression) 中核对立绘、脸部坐标、选定表情、左右眼开闭、嘴角与开口端点。保留净脸、PSD、表情选择和源版本。已有完整表情模型可直接接手。
2. 交给 [live2d](https://github.com/SakitamAnler/Animation-Movie-Test-Skills/tree/main/skills/live2d) 先做 `doctor --target video` 和模型回读。只有静态表情时先完成真实绑定。需要手、身体、物理发摆时另核实这些部件是否在同一模型内。两个同名角色的不同模型不能用叠脸或套用参数冒充绑定。面部模型按面部演出交付。缺少 Web Core 时引导本人从 [Cubism SDK for Web 官网](https://www.live2d.com/zh-CHS/sdk/download/web/) 获取。
3. 读取模型自己的动作，按同一段 `shot.py` 的 `samples.json`、`scene.json`、`report.json` 输出透明回放。环境工具不接收模型、手势、口型或服装。已有合格的表演只做一次透明导出。后续反复使用 `actor.json` 即可。
4. 场景人物使用 `effect:"actor"`、刚性位移和同宽高比的 `rig.rect` 或原位 `rect`。这一层在 PSD 中是站位图。在放映页用真实表演替代它，按原始时间和画幅绘制，保留前景遮挡。人物独立通过审核后才能进入合成。当前页面一次接一个人物。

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

`protected` 在同一时刻比较环境开关前后，默认允许差为零。`environment` 隐藏人物后比较不同时刻，`performance` 关闭环境后比较不同时刻。动作被遮住或静态图冒充回放会导致变化检查失败。报告中明确分辨率与抽测范围。再按原速看开头、动作峰值与回位，确认人物和环境各有节奏。
