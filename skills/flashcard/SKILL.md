---
name: flashcard
description: 把立绘、照片或分层素材制作成可倾斜、可翻面的 3D 全息闪卡、流麻卡或 SAR 收藏卡，交付离线交互 HTML、透明 WebP 和 GIF。适用于试做、检查环境、继续工程和返修。学习记忆卡、Anki 和背单词不适用。
---

# flashcard

## 接手

用户只需要说 `$flashcard`。先看本轮附件、明确要求和已选工程。按用户的语言交流，用成品和预览说明效果。

- 只有入口且没有素材或上下文时，直接说「发一张立绘或照片，我会保留原画，做一张可以拖动的全息闪卡。想先看效果，回复『试做星环』就行。」有图时直接制作。
- 只问环境时运行 `check`。说明能做什么、缺什么和可代办的下一步。首次配置或检查失败时读 [安装与复用](README.md#运行环境)。不要把环境报告原样发给用户。
- 想体验时，用 [星环原图](examples/orbit.png) 和 [配置](examples/orbit.json) 跑通下方流程。只要求预览就停在预览。
- 继续或返修时，优先找指定目录，否则在当前工程查找 `card_config.json` 和相邻的 `01_raw_layers/mid.*`。多张卡无法区分时只问要接着做哪张。已确认预览可直接导出。要改动时用 `--from-job` 生成新版。

## 看图再选工艺

保留原画，默认本地处理。除非另有要求，不重绘、不上传。把选择落实到工作区的一份 JSON，按需传给 `--config`。未指定字段用默认值，返修时只覆盖提供的顶层字段。

| 画面或诉求 | 处理方法 |
| --- | --- |
| 透明立绘、纯色背景 | 优先 `key_color: auto`。检查发丝、半透明饰品与边缘。可运行 `themes` 按构图选择 `--theme`。 |
| 完整插画、保留原背景 | 用 `{"key_color":"none","fallback_frame":"full_art_glass"}`。复杂背景保留在主体层，说明没有独立人物视差。 |
| 脸部反光太亮 | 先检查 `align_check.png` 的人脸框。必要时设置 `face_box` 为归一化的左、上、右、下四个坐标。尝试 `clean_tcg` 材质与 `soft_pastel` 灯光。 |
| 耳朵或道具被框挡住 | 区分原图裁切与卡框遮挡。非标准比例先试 `mid_fit: contain`。只需上半身越框时用 `{"breakout":{"enabled":true,"mode":"top"}}`。 |
| 想翻面、要自定义卡背 | 使用 `{"scene_tier":"legendary"}`，或传入 `--back` 自动启用。无背图时程序绘制卡背。翻面只在网页中生效。 |
| 已有多层图 | 见 [分层与主题](README.md#分层与主题)。使用提供的深度图，缺失时由渲染器估算。 |

## 制作与交付

以下路径相对技能目录。实际执行时用脚本的绝对路径和技能目录外的工程路径，使用 Python 3.10+。把占位路径替换成真实路径。

~~~sh
python scripts/flashcard.py check
python scripts/flashcard.py preview JOB --image IMAGE --config CONFIG
python scripts/flashcard.py export JOB
~~~

1. 预览前确认环境。命令失败时保留现场，修复原因后在新目录继续。若配置或素材有变，用 `preview NEW --from-job JOB --config PATCH`。更换主题用原始主体加 `--image` 重新开始，避免沿用旧框。
2. 查看 `03_processed/cutout_check.png`、`align_check.png`、`preview_composite.png` 和 `scene_meta.json` 的 `asset_lint.warnings`。核对正面与倾斜时主体、文字和卡框，处理白边、裁切和遮挡。用户要选方案时先展示预览，否则通过后继续。
3. 只要网页用 `export JOB --html-only`。完整导出会自检，也可用 `verify JOB` 复查。只有退出成功且 `technical_status` 为 `PASS` 才报告三件套通过。复看 `03_processed/qa_keyframes.png` 的首尾、亮部与透明边缘。能打开网页时实测互动，双面卡检查正面、侧边与背面。说明未验证项。
4. 先给 `output/holographic_card.html`、透明 WebP、带底 GIF 的可打开链接和工程目录。双面卡横拖或按 F 翻面，双击复位。动图仅正面循环，按实际验证值报告时长，别把网页目标帧率写成动图帧率。
