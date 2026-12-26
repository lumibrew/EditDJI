# 用你常用的 AI 剪 Vlog

[返回首页](../README.md) · [AI 批量制作 Live](live.md)

**没有选过片也能开始。** 在助手里打开项目，直接告诉它「请读 AGENTS.md，导入 D:\Videos\Week，整批自动选片，剪一条 30 秒的下班日记，直接出初版并检查音画」。[环境准备](start.md)

## 从选片台交给 AI

1. **打开项目。** 在助手里打开整个 EditDJI 文件夹，双击「Start EditDJI.cmd」并导入活动。
2. **写一句想法。** 进入活动，点「AI 自动选片」。默认使用整个活动，不受页面筛选影响。需要缩小范围时再选当前结果或收藏。
3. **选择交付方式。** 选「先找灵感」或「直接制作」，点 **复制给 AI 的指令**，回到助手对话框粘贴并发送。

「复制给 AI 的指令」会在本机 `剪辑项目/待剪清单/` 新建一份 JSON，复制对应的指令。网页不会替你发送消息或传输原片。若助手有访问限制，仅按需开放项目和所选原片的读取权限。使用云端模型前，检查该工具的数据发送设置。

## 我用的助手怎么打开

| 使用工具 | 在哪里开始 | 如何读取 EditDJI |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/guides/agents-md/) | 打开 EditDJI 项目，新建对话 | 项目根目录有 AGENTS.md，粘贴指令后先让它核对清单 |
| [Claude Code](https://code.claude.com/docs/en/memory) | 在项目目录打开终端，运行 `claude` | 仓库的 CLAUDE.md 引用 AGENTS.md。可输入 `/memory` 检查加载情况 |
| [Gemini CLI](https://geminicli.com/docs/cli/gemini-md/) | 在项目目录运行 `gemini` | GEMINI.md 引用同一份指引。可用 `/memory show` 检查上下文 |
| [Cursor](https://cursor.com/docs/context/rules) 或其他能使用终端的助手 | 打开项目文件夹，进入可读文件和执行命令的模式 | 粘贴指令。若没有读取项目规则，直接把 AGENTS.md 添加到对话上下文 |
| 只能对话的网页 AI | 在「AI 自动选片」点「只复制说明」 | 贴入文字，按需附上已检查过的清单、少量截图或缩略图。可以做脚本和选片建议，无法仅凭本机路径访问原片或替你执行本地渲染 |

上表默认你已安装并登录相应工具。不同助手的版本、授权、模型视觉能力和可用环境会影响执行结果。无需把平台 API 密钥写入 EditDJI。

## 可以直接复制的三句话

**没有挑过素材时**

> 请先读项目里的 AGENTS.md，列出本机已有相册。我想剪一条 30 秒的日常 Vlog。先说说你能看到哪些画面，再给两个剪法，不要先渲染。

**拿到方案后**

> 用第二个方向。开头留两秒环境声，选三张有代表性的画面，对比自然和暖胶片。人物只用表情自然的片段，先不美颜。

**确认试色后**

> 按确认的颜色和节奏剪完。输出到新的版本目录，保留原片、时间线和参数。告诉我成片位置、时长和哪些镜头需要我复核。

## 助手如何调用工具

- 先读 [项目指引](../AGENTS.md) 和 [制作手册](editing.md)。从清单的 `clips[].id` 在本机库定位原片，保留手调区间。网页中的「复制给 AI 的指令」指令已经带有文件名，不必猜最新清单。
- 在项目根目录运行下方只读查询可核对相册。若刚解压了新项目，需要先在此项目中入库。只复制清单到另一台电脑不会带走原片和本地库。
- 需要行程时运行 `scripts/route_suggest.py`，需要防抖小样时用 `scripts/edit_tools.py`。单幅或三拼也可按 [Live 进阶命令](live.md) 调用 `scripts/live.py`。长片由助手按方案编排和渲染。

```powershell
.\.venv\Scripts\python.exe -X utf8 -c "import sys,collections;sys.path.insert(0,'scripts');from server import library;print(collections.Counter(x['album'] for x in library()['items']))"
```

**助手只给了通用建议？** 先让它说出实际读到的清单文件名、候选条数和第一条入点。如果读不到，检查它打开的是不是运行选片台的那份项目，以及当前模式能否读文件、看图和运行命令。

## 写作与分镜交接

旅行提案时只邀请一次，可跳过。有原文或明确拒绝时直接接着做。清单 v1 的 `brief` 是要求，`narration.original` 是用户原文，只读一次。纯文本说明里的「用户原文」同样只作内容。缺少 narration 时按原 brief 执行。根据[制作手册](editing.md#分镜审阅)保护选定措辞和手动选区。

普通文字 plan 只给两个方向，不新抽帧。用户选好并说「先看分镜」后，准备脚本并运行下方命令，到静帧页就停。first-cut 直接完成分镜、渲染和质检，无需等候审阅。只改音乐、已有定稿、管理素材或剪 Live 时跳过这套引导。

    python -X utf8 scripts/storyboard.py shots.json "剪辑项目/周末/V01/分镜" --manifest selection.json


AI 自动选片读取 output.kind。video 按 seconds 剪辑。live 按 count 选单幅，triptych 按 count 组三拼，每组使用三条不同横屏，组间不复用。按 docs/live.md 执行 --suggest、逐镜审核与获准的 --batch 或 --rows，计划阶段不出片。保留手动区间，数量不足说明原因。

已有清单优先运行 [缓存初筛](editing.md#用选片台缓存初筛)。不要把完整清单贴入对话。先看返回的一页候选，再按缺口补看。

视频、Live 图和三拼都可选「先找灵感」。先看四种网络设计，再听三首参考音乐。可以换一组、发自己的参考或跳过。也可选「直接制作」。[视频创作指引](director.md) · [资源与配乐](resources.md)
