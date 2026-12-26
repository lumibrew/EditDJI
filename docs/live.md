# 导出第一条 Live

[返回 EditDJI](../README.md) · [安装](start.md) · [剪辑手册](editing.md)

## 从 AI 自动选片开始

打开活动 → **AI 自动选片**。选择视频并填写秒数，或选择 **Live 图** 填写张数、**Live 三拼** 填写组数。无需逐条收藏。每组使用三条不同横屏素材，跨组也不复用。页面上限按候选数计算，离线、无法还原或效果不合格时实际数量可能减少。需要指定时刻可先保存手动选区。

可选「先找灵感」，按[创作指引](director.md)看四个网络视觉方向，再试听三首歌。都能换一组、自带参考或跳过。音乐只指导三秒内的动作节奏。选「直接制作」后点「复制给 AI 的指令」，把复制的指令粘贴给打开项目的助手。助手检查动作、表情和曝光，按远近景、色调及运动节奏搭配三拼，逐镜还原、匹配并按需防抖。只有勾选轻美颜后才能对已核实的人脸动手。单幅和三拼每份只交付一个 MP4，用户可在手机上转为实况照片。

## 先看少量候选

先按 [制作手册](editing.md#用选片台缓存初筛) 运行 scripts/shortlist.py。计划阶段只读缓存。初版加 --sheet，按原清单行号审阅。组内以每列的上中下为顺序。选定后用 --batch --picks 传回复核过的行号，防止重新排名覆盖选择。下面示例为两组三拼，行号须替换为本次的六个实际选择。

    python -X utf8 scripts/live.py live.json new-version --batch --picks 4 8 6 3 7 2

## 助手批量工作流

在「活动相册」或活动内点「AI 自动选片」，选择 Live 图，默认使用[智能原声](resources.md#现场声音)。可选「仅保留原声」或「静音」。三拼固定静音。播放器音量不改变导出设置。原片没有音轨就不添加音轨。命令行 --mute 可关闭单幅原声，清单 live.mute 为 true 时始终静音。核对有声输出与所选三秒同步。

用户在灵感对话里确认制作后，在本次新版本另存执行清单，仅将 task 设为 first-cut、creative.inspiration 设为 false。保留音频设置、原始行号、范围和手动选区。未确认前不运行导出。

读取 output.kind、count 和 seconds，保持 clips 范围和手动时间。使用下列命令生成候选行号或完成获准的批量输出。行号从 1 开始。plan 可使用 shortlist.py 文本摘要或 --suggest。先看缓存和相邻帧，检查自动建议，三拼依次为上中下。必要时改用 --rows 逐份制作，按最终决定保存行号和参数。合格数量不足时说明原因，不重复凑数或扩大范围。

    python -X utf8 scripts/live.py live.json new-version --suggest
    python -X utf8 scripts/live.py live.json new-version --batch

smart 根据技术还原后的中间帧估算明暗、高光、中性色和饱和度，自动防抖参考附近稳定分。复核运动和边缘，避免把有意运镜当抖动。未知色彩模式仅核实后才可添加 --assume-709。精修可用 --rows 1 2 3 --finish grade.json，JSON 数组每格一个对象。brightness、saturation、warmth 默认 0、1、0。自动模式下可用 stabilize 布尔值覆盖判断。仅 live.skin 为真时允许 face 数组，按最终防抖和裁切后的每格逐帧给 90 个 [横坐标比例,纵坐标比例,半径占短边比例]，遮挡或不确定填 null。复核每份 90 帧及完整解码。

**尺寸**　单幅按方向居中裁为 1920×1080 或 1080×1920，三拼无缝拼成 1080×1920。MP4 为 30 fps、90 帧。贴纸限 5 MB 以内、长边不超过 4096 像素的 PNG，三拼仅在中格浮动。

## 进阶用法 · 让助手或脚本批量处理

以下命令供需要复用清单的用户选择。网页直接下载时可跳过。

## 从网页拿到清单

1. 打开活动 → **Live 候选**。按「Live 适配优先」排序。优先选择时长足够、主体没有被切出画面的横屏素材。
2. 点击卡片循环预览。拖动 3 秒选区，检查中间帧后点收藏或更新选区。想准确控制三拼范围时先收藏三条，在「我的收藏」中确认顺序。
3. 点 **AI 自动选片**。素材范围选「当前结果」，选择 Live 图或 Live 三拼，按需填写数量并选择直接出片。下载选片清单，将文件复制到项目根目录并改名为 `live.json`。在同一份本地素材库中执行命令。
4. 在项目目录另开 PowerShell。可先看清单顺序。行号从 1 开始，按 JSON 中的顺序计算。

```powershell
(Get-Content .\live.json -Raw -Encoding UTF8 | ConvertFrom-Json).clips | Format-Table name, start, stop, camera, mode
```

## 单幅和三拼

```powershell
# 第 1 条，海岛蓝
.\.venv\Scripts\python.exe -X utf8 scripts/live.py live.json out/solo.mp4 --rows 1 --look island

# 第 3、1、2 条从上到下，拼成一张竖屏 Live
.\.venv\Scripts\python.exe -X utf8 scripts/live.py live.json out/triptych.mp4 --rows 3 1 2 --look island
```

单幅按源方向居中裁成 1920×1080 或 1080×1920。三拼需要三条横屏原片，分别居中裁为 1080×640，上下无缝拼接成 **1080×1920**。每格同时播放。请避免把主体放在左右边缘。输出 H.264 MP4，30 fps，90 帧。手机端转 Live 图时默认取中间帧。再次导出时请换文件名。

## 颜色、水印和小动效

![宫古岛街景同帧对比，依次为自然、海岛蓝、暖胶片](assets/looks.jpg)

- `--look natural` 保留还原后的自然色，默认使用。海水用 `island`，暖阳街景试 `amber`。也可用 `--look look01` 至 `--look look16` 试色。三拼共用一个风格。脚本读取清单里的素材 ID 和起点，**不会解析需求文字**，请显式传入想要的选项。
- Rec.709 可直接处理。Rec.2100 HLG 做 SDR 映射。D-Log、D-Log 2 按机型与模式匹配还原 LUT。补充文件可放在 `assets/luts/conversion/`，例如 `DJI Osmo Pocket 4P D-Log2 to Rec.709.cube`。同一机型和模式请只保留一份匹配文件。D-Log M 暂不支持自动套用。若元数据为「待确认」，仅在自行确认是 Rec.709 后加 `--assume-709`。
- `--watermarks` 按机型加水印，也可在参数后指定其他 PNG 目录。按机型移除开头的 DJI 和空格，再把剩余空格换成下划线，例如 `Osmo_Pocket_4P__dji_white.png`、`Osmo_Action_6__dji_white.png`。按每格宽度的 20% 等比缩放，底部居中，缺图时停止。
- `--sticker` 接受自备透明 PNG。左上角轻浮动、淡入淡出，三拼只加在中间一格。需要角色眨眼、坐上车座或跟随镜头时，交给 Agent 按[手绘方法](editing.md)另做。

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/live.py live.json out/postcard.mp4 --rows 1 2 3 --look amber --watermarks
```

## 怎么选三条

散步时试试「抬头、平视、低头」。上格放天空和楼顶，中格放路旁的树，下格用花瓣特写。让一格动得明显一点，另外两格保持平稳。

旅行时一个可复用的顺序是「看见海 → 靠近海 → 听见海」。上格用窗外机翼，中格给一辆停住的单车，下格让浪花入画。先看三个中间帧能否组成一张照片，再循环播放检查运动方向。避免三格同时大幅横摇。

若发现原片已被替换、离线或排除，先重新入库并下载新清单。原片、清单和导出目录都应留在本机。

![实拍 Live 示例](assets/live.jpg)
