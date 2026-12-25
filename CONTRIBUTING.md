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

### 入口和依赖

- 让目录名、`SKILL.md` 的 `name` 和 `display_name` 一致。用户输入 `$名称` 即能开始。把用途写在 `short_description`，示例提示只点名这一个入口。
- 模块自行声明依赖，区分运行必需、按需安装、需用户自行取得的部分。下载外部工具时注明来源与测试版本。依赖和工作目录不要放进技能扫描路径。
- 给已有项目留出中途继续的入口。更新前保留用户已有配置和可用版本。新模块在 [技能目录](README.md#技能目录) 增加一行，链接到安装、教程和演示。

### 演示和边界

保留一份可复查的效果记录。例如 [Silver R2](docs/silver-r2.md) 写清了模型来源、实际回放、展示帧率、单项检查以及尚未覆盖的实机行为。公开仓库使用获准展示的精简素材，原始工程、用户聊天、访问令牌、SDK、模型和权重留在本地。新增许可证或改变素材授权范围请先与权利人确认。

### 提交前自检

在合集根目录使用 Python 3.10+。首条命令无需额外依赖，第二条只列出安装计划。

~~~sh
python tools/check_collection.py
python skills/live2d/install.py
python -m unittest discover -s skills/live2d/tests -v
~~~

最后一条需要 [模块依赖](skills/live2d/requirements.txt)。使用安装器新建环境时，换用 [配置中的 Python](docs/install.md#验证安装)。没有 Easy 和官方 Core 的机器会跳过实模集成测试。涉及动作、渲染或打包的更改还应回读一个有权使用的模型，分别检查待机、手势、发片与成片。提交前用 `git diff --cached --stat` 核对将要公开的内容。
