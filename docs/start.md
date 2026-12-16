# 安装和使用选片台

[返回 EditDJI](../README.zh-CN.md) · [导出 Live](live.md)

## 快速开始

直接把文件夹路径和想法发给[本地助手](assistants.md)即可自动选片。想浏览或干预选片时再打开网页。侧栏可以切换中英文。

当前面向 Windows 11。需要 Python 3.12–3.14、FFmpeg 和 FFprobe。命令行应能直接运行 python、ffmpeg、ffprobe。FFmpeg 需包含 libx264、zscale、tonemap、lut3d。可使用 CPU，短预览优先尝试 NVIDIA 硬件解码。

**推荐方式**　从 GitHub 选择 Code → Download ZIP，解压后双击「Start EditDJI.cmd」。首次运行会准备 Python 环境并在缺少依赖时联网安装 NumPy 和 Pillow。启动后保留终端窗口，在页面点「导入活动」。完成后进入 [Live 导出](live.md) 或 [AI 剪辑](assistants.md)。

如果窗口提示缺少工具，请先安装 [Python](https://www.python.org/downloads/windows/) 和 [FFmpeg](https://ffmpeg.org/download.html)，将 Python 和 FFmpeg 的 bin 目录加入 PATH。重新打开终端检查 `python --version`、`ffmpeg -version`、`ffprobe -version`。如果页面仍是旧版，请先关闭之前启动的选片台，再从新目录启动并刷新。

### 可选的手动安装

在项目目录执行以下 PowerShell 命令。

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -X utf8 scripts/server.py --open

双击「Start EditDJI.cmd」也可启动。将活动目录拖到「Import Folder.cmd」，完成后刷新页面。两个入口优先选用已安装项目依赖的虚拟环境。也可以直接执行命令。

    .\.venv\Scripts\python.exe -X utf8 scripts/import_media.py "D:\Videos\Trip"
    .\.venv\Scripts\python.exe -X utf8 scripts/verify.py

服务仅绑定 [本机地址](http://127.0.0.1:18761/)。关闭运行终端即可停止。请勿将其转发到公网。

## 从一堆原片到选片表

1. 在活动相册点「导入活动」，通过 Windows 文件夹窗口选择或粘贴本机完整路径。也支持拖到入库脚本。自动识别拍摄时间、相机、色彩、分辨率和帧率，按文件哈希复用分析结果。
2. 点击相册进入活动，或在工作台上方切换活动范围，支持多选。浏览采样帧，按拍摄日期、主体、景别和设备筛选。启用中文模型后，可输入「从飞机舷窗看云海」再点画面搜索。
3. 进入 Live 候选，点卡片默认静音循环 3 秒。拖动固定选区，松手核对中间帧，点收藏或更新选区保存。同一原片默认保留一处，可改选。
4. 在我的收藏中导出 CSV。原始文件、备注和时间码都保存在本机。也可以点「AI 自动选片 → 交给 AI」把选片交给助手，或点「导出 Live」直接保存 MP4 或 JPG。手机 Live 图转换由用户在手机上完成。

普通模式可播放完整时长的低清预览，首次打开长片需要等待本地解码。Live 里的「查看前后画面」只用于检查上下文。折叠相似会按当前排序保留每组一张卡片，点数量标志可并排对比。查找相似镜头以当前采样帧为起点，按颜色、构图相似度重新排列候选。

每个活动名称取原片所在的直接父文件夹名，同名文件夹会显示在同一个活动里。相同内容的文件按哈希去重。原片离线、缺少索引等问题集中显示在异常文件里。按钮悬停或键盘聚焦可查看操作提示。

## 启用中文检索、主体和景别估计

基础版可直接浏览、查找相似构图、计算参考分和预览。开启可选模型需要在上面的虚拟环境内执行以下命令，首次下载约 191 MB。模型来源为 [Xenova ChineseCLIP ViT-B/16](https://huggingface.co/Xenova/chinese-clip-vit-base-patch16)。使用前请核对原模型及转换版本的许可条件。

    .\.venv\Scripts\python.exe -m pip install onnxruntime tokenizers
    .\.venv\Scripts\python.exe scripts/setup_model.py

之后重新导入目录并刷新。下载脚本校验模型及分词器的 SHA-256。运行时不上传素材。使用自动下载以外的模型需要适配输入、维度和缓存版本。

## 怎么理解分析结果

- 按约 4 秒一次、每条最多 24 个基础采样点取样。相邻帧差异明显时补帧。短暂动作可能漏掉。景别和主体是中文图文模型在有限类别中的估计，可在详情页修正。
- 美学参考分基于画面平衡、颜色、反差和曝光。技术分基于边缘细节与曝光。纹理丰富未必对焦准确，人物表情和情绪仍需自行判断。
- Live 候选用每秒 4 次的低分辨率亮度采样估计变化，综合画面分排序。建议区间始终为 3 秒，播放时会先生成一个临时低清 MP4，读入内存后自动删除临时文件。默认以区间中间帧作为手机端封面。平稳度会受主体运动和光线变化影响。
- 图文向量用于按主体和活动分组，合并相似只改变显示。只看空镜按人物标签和采样帧排除，无法保证没有人脸，分享前请检查画面。
- 拍摄模式缺失时不自动套用 Log LUT。HLG 映射仅供 SDR 预览。可在「assets/luts/conversion」提供自己的 DJI 还原文件，命名以相机和模式开头，例如 DJI Osmo Pocket 4P D-Log2 to Rec.709.cube。

## 本地数据与发布

本地数据在「数据库」和「缓存」。请关闭服务后备份数据库和原片。项目支持增量导入，原文件大小及修改时间未变化时跳过重分析。记录的拍摄时间优先来自相机文件名，未做时区推断。

默认 Git 忽略规则仅允许源码、入口、依赖清单、说明、指定的展示图和资源清单中的文件。不要提交私人截图、数据库、清单外的资源、模型、日志或带路径及备注的导出表。

## 打包源码

在项目根目录运行 `python -X utf8 scripts/package_source.py`，需要 Git、FFmpeg（含 libvidstab）和已安装的基础依赖。脚本按公开清单生成 EditDJI-source.zip，在临时目录验证合成素材和发布范围。
