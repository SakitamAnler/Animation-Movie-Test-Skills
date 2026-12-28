# 人物受光与遮挡

先在[来栖与阵雨](https://sakitamanler.github.io/Animation-Movie-Test-Skills/scene/)暂停。打开「调节」，把「人物受光」从 100% 拖到 0，再推回去。看银发亮边、面颊和深色衣料。继续播放，观察海面变暗后发梢怎样接住这片云影。再看[站台](https://sakitamanler.github.io/Animation-Movie-Test-Skills/scene/platform/)的暖色夕照，来光方向和地面反光会不同。

## 谁挡住谁

先画出远近关系，再考虑动效。来栖在屋檐下时，从远到近依次为海天、港镇与远雨、绣球、弯道与积水、屋檐外的近雨、来栖、近枝。雨离镜头较近，仍在来栖身后。前草只在实际重叠处遮挡衣摆。

1. 按远到近排列 `project.json` 的 `layers`。用 `occlusion.behind` 和 `occlusion.front` 声明必须处在指定一侧的层。脚本验证顺序，不会自动搬层。横移系数 `plane` 只表示位移。改完源列表，重新生成 PSD、网页纹理索引、演示页及拆解的 `sheets`，核对顺序一致。
2. 在人物层前后逐组隐藏，检查完整的净底。头发与指缝要能透出后雨，实心脸部和手掌要挡住它。若横杆穿过手心又被手指压住，应按接触处分前后两段，补画被遮处。用两端镜位和最大动作确认边缘。遮挡顺序随动作改变时，单一固定顺序不够，要拆镜头或在可切换遮罩的渲染器里处理。
3. `expression` 选表情与净脸，`live2d` 回读动作。把同宽高比的透明回放交给 `scene`。`live` 只处理环境图层。将光线曲线的一个数值传给人物合成，不向人物传雨纹、风场、场景像素或位移。人物自己的网格、笔触、眼神和时间不动。

## 配置一束光

把以下字段合并到已有的 `effect: "actor"` 人物层。示例数值适用于檐下的来栖。自己的场景要换成实际图层 ID、光源与人物画幅。请保留已有的站位、素材和其他字段。

~~~json
{
  "occlusion": {
    "behind": ["drops", "rain", "pools", "sea", "cloud", "house"],
    "front": ["shade", "close"]
  },
  "lighting": {
    "tone": ["#2d4765", 0.23, "#b0e2ff"],
    "direction": [-0.86, -0.51],
    "rimStrength": 0.43,
    "rimFade": [0.50, 0.96],
    "bounce": ["#80bad1", 0.107],
    "protect": [
      [0.423, 0.284, 0.145, 0.130, 0.55],
      [0.266, 0.375, 0.090, 0.094, 0.40],
      [0.860, 0.898, 0.100, 0.080, 0.20]
    ],
    "driver": {"target": "sea", "type": "shade", "strength": 0.265, "delay": 0.035}
  }
}
~~~

- **先校静态光。** 暂时省略 `driver`，确定环境底色、强度与可选的轮廓光色。已有 `rig.tone` 和 `rig.rimFade` 在换入表演时保留，显式 `lighting` 字段逐项覆盖。没有色调配置就保持原色。需要已有调色也完全关闭时，写 `"lighting": false`。这组配置在 `--screen --live2d` 人物回放中生效，原始角色文件和 PSD 站位图保持独立。
- **再看光向。** 人物局部坐标向右、向下为正，示例从左上来光。`rimFade` 是沿画布从上到下的衰减起止位置。`rimStrength` 需要配合第三个色值。`bounce` 给角色下方少量环境反光。亮边沿当帧透明度向内计算，不描画眼睛嘴巴的内部线条。白衣和银发先检查高光是否丢失层次。
- **保护表情。** `protect` 最多八个柔边椭圆。依次写中心横纵坐标、横纵半径、减弱比例，均按完整人物画布的 0 到 1 计。重合处取较强保护。需要手绘时再加 `"mask": "cast/receive.png"`，相对场景工程目录，尺寸严格等于 `actor.json` 的 `canvas`。白色接光，黑色或透明禁止，灰阶按红通道乘透明度参与。预览与母版的回放画布不同就分别配套蒙版。保护区与手绘图固定在人物画布上，外轮廓来自实时透明帧。大幅转头或手部跨区时，应逐帧检查，必要时分段重画。
- **最后连环境。** `driver` 要匹配已编译环境中唯一一条同名 `target` 和 `type`。可取 `shade`、`cloud` 的暗部变化或 `light` 的亮部变化。强度和延迟在 0 到 1 之间，延迟是整个循环的比例。8 秒里的 0.035 约为 0.28 秒。调整人物受光只影响人物，关掉环境则一并回到原色。原画的静态雨色仍在。
- **换暖光的例子。** 站台保留原有 `rig.tone` 的 `["#433555", 0.32, "#ffcd9e"]`，从右上方照入。水面 `light` 驱动暖色变化，方向 `[0.9, -0.44]`，反光 `["#f5aa76", 0.135]`，驱动强度 0.24，延迟 0.01。暖光在发缘渐隐，手掌和脸保持原有肤色层次。

## 如何验收

先按[接入人物的步骤](live.md#人物从哪里接入)制作回放和环境轨道。以下命令在技能目录内运行，换成自己的路径。须使用新输出名。浏览器测试依赖见 [README](../README.md)。

~~~sh
python scripts/scene.py preview review/scene --screen --optimized --ambience review/sky.live.json --live2d review/actor/actor.json --out review/screen.html
node scripts/screen-check.cjs review/screen.html review/report.json review/zones.json
node scripts/light-proof.cjs review/screen.html review/compare.html 3.43 1920
~~~

`zones.json` 可按下面的雨景区域起步。检查区域使用**报告画幅**的像素，不使用人物局部坐标。换人物或取景后重新选点。有前景实际经过人物才要求 `requireOverlap`。没有重叠的镜头可去掉这一项，并说明该镜位无法验证遮挡。

~~~json
{
  "width": 1280,
  "phases": [0, 0.1, 0.24, 0.39, 0.5, 0.72, 0.9],
  "requireLighting": true,
  "requireOverlap": true,
  "areas": [{"name": "面颊", "test": "protected", "rect": [851, 273, 49, 33]}]
}
~~~

1. 在同一时刻切换人物受光和环境。看报告的 `receiver`。人物透明度差 `alphaPeak`、关闭受光后的原色差 `bypass` 都应为零。`protected` 用关闭受光的画面检查人物内部，选区避开会移动的前景。眼睛、发缝和手指要另外放大看。
2. 比较完全透明处、完全不透明的前景和完全不透明的人物。`lightLeak`、`frontLeak`、`rearLeak` 容许每通道 1 个 8 位色阶的舍入差。`occluded` 是单次采样中前景与人物重叠的最大像素数。少量半透明边缘交叠也会计数，必须查看实际位置。
3. 锁定人物演出，单独播放光线。配置了非零驱动时，`temporal` 和 `driverPeak` 都要有变化。确保变化来自该光源，镜头和模型不会跟着光移动。
4. 最后打开 `compare.html`。拖动「受光」「遮挡」「蒙版」的分界线，查看画面中谁挡住谁。动态光另看「光线变化」。选择一帧前景覆盖明显的时刻导出，再查镜头两端与表演峰值。报告只覆盖指定画幅和采样时间。网页验收无法代替目标游戏里的同场回读。
