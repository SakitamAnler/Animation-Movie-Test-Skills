# 项目文件与坐标

单幅完整空镜可以只有一层。保留原始构图用 `safe:1`、`plane:[0]`。导出计划允许只有一张底片。需要固定相机时设 `amplitude:0`。没有第二个物件时，无须透明占位图、假深度或接缝。材质变化可以使用 [局部环境轨道](live.md)。

## 同一面上的不同物件

绘制顺序决定遮挡，`group` 管工作目录，`parent` 与 `requires` 管显隐依赖。需要同一套相机变换时给多个层写相同的 `motionGroup`。同组物件可以在不同的 PSD 目录，且不必互相关闭。沿连续结构在工程顶层写 `joins`，有可靠原画对照时写 `protectedRegions`。确实需要和承托面相对移动的子层写 `motionReason`。字段、单位和校验命令见 [连续性手册](continuity.md)，可对照 [弯道清单](../examples/bend/project.json)。

## 两种输入

`recipe.json` 记录从原始材料制作图层的方法。`project.json` 描述实际渲染的层。已有 PNG 层时可直接写后者。内置 `examples/bend` 同时包含两份可执行清单。输入都是 UTF-8 JSON。各路径相对清单所在目录，用正斜线，保留工作区边界。

### 组装

把同一个清单的所有素材放在专门的输入目录。下面是说明遮挡关系的示意片段。实际使用时请提供匹配原画的 PNG 和蒙版。

~~~json
{
  "schema": 1, "id": "room", "title": "琴房的信", "canvas": [4096,2304],
  "safe": 0.93, "duration": 16, "reference": "original.png", "peel": ["letter"],
  "layers": [
    {
      "id": "desk", "name": "清空的桌面", "group": "课桌",
      "source": "original.png", "plane": [40],
      "repairs": [
        {"source":"clean-patch.png", "at":[450,1470],
         "mask":{"source":"patch-area.png","channel":"gray","feather":3}}
      ]
    },
    {
      "id": "letter", "name":"信封", "group":"桌上物件", "source":"original.png",
      "mask":{"source":"envelope-alpha.png","channel":"gray"},
      "plane":[40], "parent":"desk", "contacts":[[730,1675]]
    }
  ]
}
~~~

`python scripts/scene.py assemble source/recipe.json --out shot-v02` 会新建原位全尺寸 PNG、`project.json`、源文件摘要与初步检查。保留原始输入才能重复组装。只有在修补区已经盖住整个物件及残留时，上面的底层才合格。未给遮挡补片时优先使用已补好的干净背景。

- `source` 支持 PNG、WebP 和已校正朝向的 JPEG。工作层输出为 RGBA PNG。`at` 是局部源的左上角像素坐标。局部图必须登记原位，大小取自文件。切勿把裁切片拉到设计宽高。
- `mask` 在局部源坐标工作，尺寸要一致。默认 `gray` 白保留、黑删除，透明背景蒙版请显式用 `alpha`。可用 `red/green/blue`。反向用 `invert:true`。`feather` 为高斯半径，省略时保留原始过渡。已有半透明边缘时避免重复柔化。
- 蒙版也可以用 `{"path":"M0 0 H108 Q126 80 56 170 L0 170Z"}`。路径支持曲线，复合路径按奇偶填充，可镂空。只用于已判定的物件边缘。图和路径二选一。
- `opacity` 为 0 到 1。可选 `edge:{"shrink":0.12,"reach":2,"amount":0.5}`，适用于明确有浅底污染的边缘。`reach` 为 1 至 6 的整数像素，另外两项范围 0 至 1。先比较原图，再决定启用。
- `repairs` 按数组顺序覆盖到本物件，支持同样的 source、at、mask、edge 和 opacity。用来接被挡区域。应独立移动的补画要另起工作层。
- 保留原稿的 `reference` 为全幅 PNG。导出时成为隐藏的原画组，锁定原画像素。原画对照不会渲染到交互画面。

### 已分层

`project.json` 使用 `file` 指向实际 PNG，代替 recipe 中的 `source / at / mask / repairs` 等制作参数。其他关键属性沿用。整幅层省略 `rect`，裁切层使用 `[x,y,w,h]`，宽高必须等于文件自身的宽高。WebP 仅用于 `pack` 压缩的观看缓存。

~~~json
{
  "schema":1, "id":"window", "title":"窗边", "canvas":[1920,1080],
  "time":"16:20", "duration":14, "screenTime":7, "safe":0.92,
  "peel":["curtain"],
  "layers":[
    {"id":"bay","group":"窗外","name":"海湾","file":"bay.png","plane":[2]},
    {"id":"frame","group":"室内","name":"窗框","file":"frame.png","plane":[26]},
    {"id":"curtain","group":"室内","name":"左侧纱帘","file":"drape.png",
     "rect":[60,0,420,1000],"plane":[26],"parent":"frame","effect":"drape"}
  ]
}
~~~

第一张工作层覆盖全幅且完全不透明。每层文件独立，id 从英文字母或数字起，后续可加下划线或短横线。避免 Windows 保留名和仅大小写不同的 id。同组连续、由后往前。`visible:false` 表示默认隐藏。`parent` 可以指向绘制顺序更后的物件。开启子层会一并开启它需要的承托层，关闭父层会隐藏其全部依赖。PSD 中用图组及初始显隐，跨组显隐联动由播放器执行。

`peel` 填入用户最想挪走的几个前景 id。自动继承其依赖，并在“看补全”时关闭人物。还原时回到进入前的显隐组合。`duration` 控制场景循环秒数。`screenTime` 控制连续放映的镜头秒数。`time` 仅作镜头时刻标签。每个镜头使用独立 id。

## 深度参数

设原画宽高 W、H，物件像素位置 x、y。`plane:[d]` 表示等深平面，单向横移最多 d 个原图像素。`plane:[d,u,v]` 表示逐位置变化的平面。

~~~text
位移量 D = d + u × x / W + v × y / H
水平位移 = 指针横向值 × D
垂直位移 = 指针纵向值 × 0.34 × D
~~~

指针值限制在 −1 到 1。若采用 `pins:[[0,d0],[x1,d1],[W,d2]]`，位移按各列分段插值，优先于 plane。x 严格递增，首尾为 0、W，不能产生翻面。`contacts` 以原画坐标列出受力点。默认幅度下与 parent 相差超过 1.25 个原图像素会报错。

以 4096 × 2304 的弯道为例，路面为 `[-50,0,104]`。柱脚在 (1252,1980)，代入得到 39.375 px，电杆使用 `[39.4]`。白栏杆跨越十个落地点，每个落地点用路面的 D 值。这样杆脚与路面同步，立柱保持竖直。改变画布时按比例同步缩放像素、锚点、坐标和位移量。手动调单层视差幅度后需重新核对。

`safe` 为默认可见画幅比例。例如 0.928 给 4096 宽画面每侧留下约 147 px 的行程。上限还受竖向余量、风摆、推镜和物件真实外边界影响。行程再大要补画，避免复制边缘或反射拼接来遮丑。

## 动效与人物

- `effect` 可选 `cloud`、`leaves`、`bloom`、`near`、`branch`、`drape`、`water`、`reflection`、`dust`、`actor`。例如 `water:[0.46,0.21,0.29,0.24]` 设置归一化的水面闪光矩形。把它限制在无遮挡水域，逐帧确认不会落到山上。
- 可控人物用独立 PNG，设为 `effect:"actor"`，配 `visible:false` 可默认空镜，在镜头根节点加 `line`。本播放器每镜支持一位可切换的主角色，静态配角可用普通层。人物层放在实际遮挡者后面。连续放映默认只在首镜短暂显示人物和台词，场景预览可逐镜手动切换。
- 可选 `rig:{"file":"cast/face.json","rect":[1200,95,2150,2150],"tone":["#433555",0.28,"#ffcd9e"]}`。rect 为人物原图所在画布位置，允许超出取景。tone 对整体叠加环境色和可选轮廓光。普通 PNG 无需提供 rig。
- `face.json` 中 `base` 是已清空五官的角色 PNG 数据 URI，`crop` 是该图上的脸部矩形，`tiles` 每项是 `[x,y,图块数据URI]`，在脸部局部 1024 × 1024 坐标登记。`open` 是由闭到开的双眼图块索引对序列，`brow` 为眉毛索引，`mouth` 是由闭到开的嘴形索引。先核对中性表情、眼序和嘴序。浏览器眨眼和口型为演示节奏，没有语音同步。
- `--studies art.json` 可附美术选稿。内容为数组，每项含 `file`、`title` 和 `note`，路径相对选稿清单。不要把选稿图计入分层数量。

## 位置、联动与核查

`parent` 表示主要承托物，`requires` 数组补充其他必须可见的物件。只有全部可见时子层才显示。引用可以向前或向后，禁止缺失、自指、重复或循环。第一张底片始终独立。下面是样例中浪花的关系，位移量示范采用 4096 宽画布。

~~~json
{
  "id": "foam", "name": "近岸浪花", "group": "港镇",
  "plane": [9], "file": "layers/foam.png",
  "parent": "town", "requires": ["sea"]
}
~~~

- 收起一个组时保留每层的开关选择。如果海面本来已经关闭，关开港镇后海面仍保持关闭，再开海面可以找回浪花。
- 子层继承父层的幅度系数，`requires` 只参与显隐及淡出。已登记接点的物件、等深同锚点的物件与 `follow:true` 的附件共用主要承托物的幅度滑块。每层使用自己的 `plane`、`pins` 计算位移。悬空投影或连接两种深度的斜撑要另外核对。
- `reference` 只用于隐藏的 PSD 图组与网页「原画对照」。普通版对照使用原件，`--optimized` 使用最长宽度 1920 的审片图，`--master` 供单镜头高分辨率渲染，省略对照。对照时固定中间机位、停止风摆和表情，右半可保留用户当前的关层状态。原画与分层构图有变化时记录实际改动。
- `probes` 是独立撤层检查的数组。每一项设置唯一 `id`，`hide` 列出主动隐藏层，`absent` 列出应随之消失的层，`keep` 列出应保留的层。任一预期不成立即停止验收。对同一张画要分别测试单关、联动与整组移开。

~~~json
{
  "probes": [
    {"id":"rails","hide":["rail","distant-rail"],"keep":["post","asphalt"]},
    {"id":"road","hide":["asphalt"],"absent":["rail","distant-rail","post"],"keep":["hedge"]},
    {"id":"water","hide":["sea"],"absent":["island","reflection","foam"],"keep":["town"]}
  ]
}
~~~

## 同一个地点的光照变化

同一地点的几张原画先核对地平线、建筑角点、路缘与角色眼位。复用同一组几何和锚点，独立处理天色、玻璃、反光和路面。不要只改整图色温。每版使用不同 `id`，相同 `track`、`duration`、`safe`、画布尺寸与对应物件的 id。另设 `screenTime` 决定每版占几秒。

同机位手动换镜头保留指针、时刻和共同层的调节。一个画册内所有镜头的 `track` 非空且相同、循环时长一致时，连续放映画面共用一条相机轨迹，换光时以 1.4 秒过渡。初始隐藏的人物保持隐藏。混合不同地点时按各自机位放映。

| 动效 | 准备 | 复核 |
| --- | --- | --- |
| `drizzle`、`shower` | 透明、能上下左右平铺的雨丝，分别放在立绘之后和之前 | 一周期分别向左 1 和 2 个画宽，向下 10 和 19 个画高。雨丝斜率要和速度匹配，不能有出框接缝 |
| `ripples` | 在积水层内用 `water:[x,y,w,h]` 指定可出现水圈的归一化矩形，范围内应全为湿面 | 水圈跟地面共用位移，别压到台阶或裙边 |
| `signal` | 独立灯光，`parent` 指向灯塔 | 每周期三次脉冲，关掉塔后不能留下亮点 |
| `rig.rimFade` | 可选两项归一化高度，例如 `[0.38,0.72]` | 从第一项到第二项把发缘光淡到透明，避免暗面衣袖被整圈勾白 |
