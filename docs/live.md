# 导出第一条 Live

[返回 EditDJI](../README.zh-CN.md) · [安装](start.md) · [剪辑手册](editing.md)

## 在选片台完成导出

1. 打开活动，进 **Live 候选**，点一个镜头。拖动固定的 3 秒选区，检查中间帧。直接点 **导出 Live** 就会带上当前区间，无需先收藏。
2. 选 **单幅**，或选 **三拼** 并按上、中、下调整镜头。下拉框里选已占用的镜头会交换两格。左侧展示中间帧构图，调色、水印与贴纸在导出时应用。
3. 选颜色，按需勾选水印或添加透明 PNG。点 **下载 3 秒 MP4** 保存静音视频，或点 **下载 JPG** 保存完成调色的中间帧。文件在浏览器下载目录。把 MP4 转成手机 Live 图仍需手机端操作。

![无缝三拼和导出后的中间帧](assets/export.jpg)

**找不到想要的镜头？** 下拉框来自当前筛选结果。要给每格单独调整起点，先逐条拖动选区并点收藏或更新选区，然后进入「我的收藏 → 导出 Live」。三拼需要至少三条不同的横屏候选。若提示颜色待确认，请核对相机拍摄模式。

**尺寸**　单幅按方向居中裁为 1920×1080 或 1080×1920，三拼无缝拼成 1080×1920。MP4 为 30 fps、90 帧。贴纸限 5 MB 以内、长边不超过 4096 像素的 PNG，三拼仅在中格浮动。

## 进阶用法 · 让助手或脚本批量处理

以下命令供需要复用清单的用户选择。网页直接下载时可跳过。

## 从网页拿到清单

1. 打开活动 → **Live 候选**。按「Live 适配优先」排序。优先选择时长足够、主体没有被切出画面的横屏素材。
2. 点击卡片循环预览。拖动 3 秒选区，检查中间帧后点收藏或更新选区。想准确控制三拼范围时先收藏三条，在「我的收藏」中确认顺序。
3. 点 **AI 自动选片**。素材范围选「当前结果」，成片形式选「3 秒 Live 素材」。下载选片清单，将文件复制到项目根目录并改名为 `live.json`。在同一份本地素材库中执行命令。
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

单幅按源方向居中裁成 1920×1080 或 1080×1920。三拼需要三条横屏原片，分别居中裁为 1080×640，上下无缝拼接成 **1080×1920**。每格同时播放。请避免把主体放在左右边缘。输出静音 H.264 MP4，30 fps，90 帧。手机端转 Live 图时默认取中间帧。再次导出时请换文件名。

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
