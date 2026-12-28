# 把场景放进一段可点读的对白

用几句可替换的台词检查人物站位、时间变化和选项位置。同一份分层还能直接输出横屏与竖屏短片。试读页可以单独运行，不会打开或修改游戏编辑器。

## 从自带的弯道开始

在技能目录运行。工作区内可以指定其他输出路径。

~~~sh
python scripts/scene.py preview examples/bend --story examples/bend/story.json --title 绣球花弯道 --out review/read.html
~~~

双击 `review/read.html`。点「只看风景」按顺序查看背景，左右方向键可切换。点「开始阅读」，单击画面补完当前句，再单击推进。← 回看，H 或右键隐藏界面，单击复原。数字键 1 到 3 选择分支，自动阅读在选项处暂停。按 Esc 回到标题。试读仅保留当前会话的阅读历史，刷新会重新开始。

## 同一份图做成多镜头

在工作区准备每一镜的 `project.json`、原位 PNG 和可选的人物表情资料。检查全部镜头使用相同画幅。下面假设已有首页弯道、琴房与夜景，三个场景 id 分别为 `bend`、`music`、`night`。

~~~sh
python scripts/scene.py pack shots/bend shots/music shots/night
python scripts/scene.py preview shots/bend shots/music shots/night --story story.json --title 潮声来信 --optimized --out review/read.html
node scripts/read-check.cjs review/read.html review/reading
~~~

示例清单，各 id 须与工程对应，人物需先在该镜头中登记。不需要人物时删掉 `actor` 并根据语境保留说话人。将下面内容保存到工作区 `story.json`。

~~~json
{
  "cover":"bend",
  "kicker":"六月的第一封信",
  "ending":"明年夏天见",
  "cues":[
    {"id":"road","scene":"bend","text":"放学后，海风转了方向。","camera":[-0.2,0,0.02],"portrait":[0.47,0.53]},
    {"id":"ask","scene":"music","actor":true,"speaker":"来栖","text":"第一句，交给你写。","optionsSide":"right","choices":[
      {"text":"把信收好","goto":"keep"},
      {"text":"再看一眼","goto":"read"}
    ]},
    {"id":"keep","scene":"music","text":"信落进了书包最里面一层。","hide":["letter"],"next":"end"},
    {"id":"read","scene":"music","text":"信上写的是一年后的日期。","captionPosition":"top","portrait":[0.18,0.22]},
    {"id":"end","scene":"night","text":"灯塔刚好亮了一下。","seconds":6}
  ]
}
~~~

- `cover` 填标题背景的场景 id。`kicker` 是可省略的小字。`ending` 建议不超过六个汉字。
- `cues` 以出现顺序排列。每段 `id` 唯一，`scene` 指向实际镜头。正文最多 76 个字符，建议每页一到两句，长对话分开。相同机位换光时保持画幅与消失点。
- `actor:true` 打开已登记的主角。仅当 `speaker` 与人物层的 `name` 相同时才播出演示口型。人物眨眼与口型依赖可用的表情图块。普通透明 PNG 只能静态出场并随镜头移动。
- `hide` 和 `show` 使用层 id，只在本段生效。信被拿走时隐藏信件，并检查桌面纹理与接触影。下一段如需继续隐藏也要登记。不能隐藏底片，人物统一用 `actor`。
- `camera:[x,y,push]` 控制横移、竖移和额外推近，前两项在 −1 到 1 之间，推近为 0 至 0.25。移动方向由各层深度共同决定。`seconds` 控制阅读与成片停留时间，默认 5 秒，遇到长句播放器会留够读完的时间。
- `choices` 设置两到三个选项，`goto` 指向后面的段落。`next` 可跳过另一个分支或用 `null` 结束。没有指定则顺序推进。校验会拒绝回路、断路、不可达页面和不存在的镜头。
- `optionsSide` 可选 `left`、`right`、`center`。角色眼位可用时自动让开人物。`captionPosition:"top"` 用于桌面信件、画面下方的道具等镜头。竖屏网页会把正文移至画外，短片可用独立取景轨迹。

## 横屏、竖屏和分支

~~~sh
node scripts/render.cjs review/read.html review/summer.mp4 --mode story --route 1 --width 1920 --fps 30
python scripts/scene.py preview shots/bend shots/music shots/night --story story.json --title 潮声来信 --optimized --full-textures --out review/vertical-source.html
node scripts/render.cjs review/vertical-source.html review/vertical.mp4 --mode story --route 2 --portrait --width 1080 --fps 30
~~~

横屏影片按 16∶9 等横向原画比例输出，`--portrait` 按 9∶16 输出。`--route 2,1` 表示第一个分歧走第二项，下一个分歧走第一项。未指定的分歧默认第一项。不同分支单独导出，片中不带操作按钮或选择菜单。成片包括片头、场景、对白和收尾，默认无声。

`portrait:[0.18,0.22]` 指定本段竖屏镜头中心沿原画宽度从 18% 移至 22%。例如信封在左下时，把镜头放到桌边，字幕放上方。人物说话时先看眼位和手势。两个主体无法同框时切镜头，不要压扁画面。默认优先使用人物眼位或场景 `focus`，否则居中。用 `--full-textures` 读取原画分辨率的 WebP 层，避免从轻量网页做大幅裁切。

## 检查

`read-check.cjs` 依次打开风景、阅读、前一句、隐藏、选项和结尾，并在浏览器模拟触摸和减少动态。它输出 `reading.json`、每句话的画面和窄屏选项。六种视口检查正文与选项的边界及相互重叠。人工检查人物脸、手和道具是否被压住，竖版取景还要另看导出的视频。

这套清单只负责审片和简短试读。引擎里的存档、分支变量、音轨与正式演出按目标项目的接口实现。设计验证阶段不会猜测或改写正在打开的工程。
