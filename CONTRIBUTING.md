[合集首页](README.md) / 维护指南

# 给合集添加一个技能

一个模块围绕一件能独立交付的作品组织。先选一项真实任务做完，留下用户能看到的结果和可复现的检查，再补入口与教程。

~~~text
skills/<name>/          独立安装的模块
  SKILL.md              触发条件、执行顺序、异常处理与完成标准
  agents/openai.yaml    Codex 选择器中的短名称与中文说明
  scripts/              可重复执行的工作
  references/           各制作阶段按需阅读的细节
  examples/             脱敏配置与输入示例
  tests/                可离线执行的回归测试
docs/                   从用户任务出发的教程和案例
assets/<name>/          获准公开的演示素材
tools/                  合集级检查
~~~

## 入口和依赖

- 让目录名、`SKILL.md` 的 `name` 和 `display_name` 一致。用户输入 `$名称` 即能开始。把用途写在 `short_description`，示例提示只点名这一个入口。
- 模块自行声明依赖，区分运行必需、按需安装、需用户自行取得的部分。下载外部工具时注明来源与测试版本。依赖和工作目录不要放进技能扫描路径。
- 给已有项目留出中途继续的入口。更新前保留用户已有配置和可用版本。
- 在[中文首页](README.md#live2d)和[英文首页](README.en.md#live2d)同步登记技能，使用相同的章节顺序、演示素材和交付范围。

## 首页排版

技能目录每项只写一个技能名链接和一句用途，链接指向当前页的同名小节。安装命令和依赖放进「只安装一个技能」「第一次使用要准备什么？」两个折叠区。分支说明、版本和下载地址不要跟在目录项后面。

新小节沿用 [Live2D](README.md#live2d)、[Flashcard](README.md#flashcard) 和 [Expression](README.md#expression) 的顺序。

1. **标题**　使用二级标题和技能展示名，保持中英文锚点一致。
2. **作品**　标题下先放居中的实际演示。单张横图可参考 670 像素宽，两张或三张并排可分别用 38% 或 30%。同组图片保持等高、同一裁切比例，给图间留白。优先让读者看清作品，避免在小图上堆文字和工具面板。
3. **简介**　用一两句写清用户给什么、能拿到什么。必要时加一句怎么点图试玩。
4. **调用示例**　用一个标记为 `text` 的围栏代码块。第一行以 `$技能名` 开头，每行一个短要求。复制整块后应能一次发给 Codex。选稿、追问和多轮返修写进教程。
5. **链接**　代码块下放一行居中链接，用 ` · ` 分隔。制作教程在前，源码在后，试玩、下载或环境配置放中间。操作说明、备用入口和完整录屏按需放入末尾的 `<details>`。

### 可以复制的模板

用实际技能名、相对路径和成品描述替换占位内容。英文首页沿用相同结构。

````markdown
## SkillName

<p align="center">
  <a href="docs/name.md"><img src="assets/name/demo.webp" width="670" alt="描述作品的动作和变化。"></a>
</p>

用一两句话说明输入素材和默认交付物。

~~~text
$name 用这份素材完成一件具体作品。
说明需要保留的细节和想看到的效果。
写出希望拿到的文件。
~~~

<p align="center">
  <a href="docs/name.md">制作教程</a> · <a href="assets/name/demo.webp">完整演示</a> · <a href="skills/name/">源码</a>
</p>
````

### 交互和视觉检查

- [GitHub 会过滤 README 内的脚本](https://github.com/github/markup#github-markup)。本页用动图与[折叠区](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/organizing-information-with-collapsed-sections)展示。录屏要标明，避免把截图里的按钮当成实际控件。
- 在线试玩链接直接打开获准发布的交互页。多张预览分别指向对应状态，同时保留文字入口。只有离线 HTML 时，标明下载后用浏览器打开。不要把源文件查看页标成在线试玩。
- 发布前比较两种语言的桌面和手机排版、深浅配色、动图首尾和减少动态效果时的静帧。每张图写明动作和点击目的。检查并排图是否错行、文字是否挤压、代码块能否整体复制。
- 在未登录的浏览器从实际 GitHub 页面点图和链接。确认无需登录、没有额外的中转确认页，目标状态、核心操作和复位能正常使用。更新演示时同步检查在线和离线入口。

## 演示和边界

保留一份可复查的效果记录。例如 [Silver R2](docs/silver-r2.md) 写清了模型来源、实际回放、展示帧率、单项检查以及尚未覆盖的实机行为。公开仓库使用获准展示的精简素材，原始工程、用户聊天、访问令牌、SDK、模型和权重留在本地。新增许可证或改变素材授权范围请先与权利人确认。

首页优先使用体积较小的演示，另附原版入口。转换格式后记录关键动作和实际播放时长。

## 提交前自检

在合集根目录使用 Python 3.10+。首条命令无需额外依赖，第二条只列出安装计划。

~~~sh
python tools/check_collection.py
python skills/live2d/install.py
python -m unittest discover -s skills/live2d/tests -v
~~~

最后一条需要 [模块依赖](skills/live2d/requirements.txt)。使用安装器新建环境时，换用 [配置中的 Python](docs/install.md#验证安装)。没有 Easy 和官方 Core 的机器会跳过实模集成测试。涉及动作、渲染或打包的更改还应回读一个有权使用的模型，分别检查待机、手势、发片与成片。提交前用 `git diff --cached --stat` 核对将要公开的内容。
