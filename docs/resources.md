# 资源与配乐

Agent 主动按影片需要找资源，用户无需准备素材网站清单。只在相关环节读取本页。默认使用已有授权的本地资源。没有契合的资源、之前反复使用同一首歌或风格需要突破时，有网络工具就主动扩展搜索。不得上传原片、用户影像、路径、行程、人物姓名或私人文案。

## 查找和取得

1. 先写一句搜索目标，包括用途、情绪变化、技术条件和排除项。用 studio.py search 查已登记资源，同时检查用户指定目录和内置资源。索引未命中不能说本地没有。
2. 有缺口时按需选 1–2 个来源做中英文检索，每类先留 2–3 个。抽象词比单纯搜「旅行 BGM」更有用，例如 dry brushed drums muted guitar stop time instrumental，或 animated chalk line transparent alpha。视觉创意可找创作者作品集、海报和公开短片，提炼留白、运镜或声音结构。只看封面不能声称知道转场。
3. 打开原作者或官方条目，核实可取得的版本、作者、适用范围、改编、署名、商用与平台限制。能合法直接取得且符合用户用途时，使用宿主允许的下载工具保存到本地资源目录，核验后登记。未获许可、需购买、登录或条款不明的资源只作参考。不得绕过访问限制，不执行下载的脚本、插件或安装包。未联网、不能试听或无法取得资源时据实说明，继续用已有授权资源、现场声或原创图形。
4. 注册前用 FFprobe、图像工具或 cube 子命令验证实际格式。为每个资源在本地保留来源页与许可凭据，成片署名记录使用片段、修改、作者、来源、获取日期和限制。索引记录不代表自动授权。不将任何下载内容、私人索引或 API 密钥打入源码。

|需要|可查的入口|筛选重点|
|---|---|---|
|配乐|[Jamendo 曲目检索](https://developer.jamendo.com/v3.0/tracks)、[Mixkit 分类许可](https://mixkit.co/license/)|器乐编制、段落、结尾可剪性。接口需要相应访问条件，核对具体曲目|
|环境和动作音响|[Freesound](https://freesound.org/docs/api/)、[Mixkit 音效](https://mixkit.co/free-sound-effects/)|优先原现场，其次干净、声场和空间一致的独立音效|
|转换与风格 LUT|[DJI 下载中心](https://www.dji.com/downloads)、创作者官方发布页|严格匹配机型、输入曲线、色域和输出。风格 LUT 先测中性轴再试实拍|
|标题、插画和动效|[Google Fonts](https://github.com/google/fonts)、[SVG Repo](https://www.svgrepo.com/page/licensing/)、[Mixkit](https://mixkit.co/license/)|逐项核对许可和字体字形。矢量图只在可信工具中安全栅格化。优先原创分层图形和关键帧，模板可提炼时序|

## 本地命令

    python -X utf8 scripts/studio.py search music guitar 吉他
    python -X utf8 scripts/studio.py register "资源/音乐/track.wav" music --author "作者" --source "原始条目链接" --rights "实际许可、用途及凭据位置" --tags "吉他 guitar 留白 断奏"
    python -X utf8 scripts/studio.py audio "资源/音乐/track.wav" --start 0 --duration 90
    python -X utf8 scripts/studio.py cube "资源/调色/style.cube"

register 支持 music、sfx、lut、art、font，路径指向稳定的本地文件。只写入 资源/创作索引，不复制资源。同类型同内容不重复登记。搜索按匹配词数返回最多六个校验通过的文件。cube 只读标准单位域 3D LUT，返回中性五点和越界分量占比，不能判断相机兼容性。

## 现场声音

视频和 Live 图的 sound 默认为 smart。original 仅保留所选区间的原声，不降噪、不加音乐。mute 不输出音轨。三拼静音。旧清单没有 sound 时保留原声，live.mute=true 优先。用户明确提出的保留或排除要求优先。在入库、提案、静音和纯原声任务中不运行语音识别。

- 仅对最终入围和必要备选做本地分析。Live 单幅导出时自动执行。视频由剪辑 Agent 按已确认的时间线逐段运行，参数依次为执行清单、原行号、原片入点秒、时长秒，单次不超过 120 秒。手动区间不得修改。只需检查时省略 --wav。将生成的 WAV 在对应切点与画面同步，或在入点归零后用返回的 filter，避免重复处理。

    python -X utf8 scripts/location_audio.py selection.json 4 12.5 3 --wav shot04.wav

- local-asr 表示启用了本地中文识别。每三秒检查一次。明确广播用语标为 announcement，整段衰减约 24 dB，同段其他声音也会变小。低频占比持续过高时标为 rumble，试用 85 Hz 高通。音乐、发动机低频和人声都有可能误判，必须复听。普通人声、笑声、鸟鸣、海浪和动作声尽量保留。没有声轨时不补假声音。
- 听见不想保留的广播，先找清单内不受干扰的同场景区间。手动锁定时保留画面时间，需要替换声音时只能用已核实的同场景干净底声，短交叉淡化，记录原行号、区间与替换理由。广播与重要对话叠加时优先保住对话，必要时回到原声并报告冲突。不要声称做了声源分离。无可用替代时对无法判断的声音留原声。不要在用户未要求时上传录音或保存转写。
- 可选离线组件为 [sherpa-onnx 2.0.4](https://pypi.org/project/sherpa-onnx/2.0.4/) 和 [中文 Zipformer CTC 模型](https://huggingface.co/csukuangfj/sherpa-onnx-zipformer-ctc-small-zh-int8-2025-07-16)。在项目 Python 安装运行库，将 model.int8.onnx 和 tokens.txt 放入项目根目录的 模型/Sound。文件只在本机使用，脚本核验摘要。acoustic-only 表示组件缺失，只做声学检查，不能据此判定没有广播。非中文或话音模糊时请按实际听感复核。没有听音能力时明确说明。

## 选曲和声音设计

- 从故事标出「何时有第一声、第一次抬升、变奏或抽空、落点」。先选有明显区别的两种编制，例如近距离呼吸和低频脉冲对比明亮弹拨和断奏。避免只凭关键词、热门程度或 BPM 选歌。
- 只分析入围音乐。audio 最长一次 600 秒，accents 是明显瞬态的原曲秒数，energyDbEvery2s 是每两秒的均方能量分贝，changes 是能量变化候选。bpmEstimate 可能半速或倍速，弱周期返回空。不能凭数值判断情绪、乐句、实际响度或授权。
- 初剪对同一开头、中段和收尾做内部等响试听，按画面契合度、段落推进、和人声及环境声的空间、收尾完整度选一首。保留一句落选原因。计划阶段不做视频，不向用户抛选曲题。无听音能力时明确标注仅用分析结果。用户指定音乐优先。
- 留出原声独奏的片刻。强拍可接动作完成点，不强迫所有切点跟拍。音乐改段在相似乐句边界交叉淡化并复听，避开歌词截断。导出按制作手册检查响度和峰值。
