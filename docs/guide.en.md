# EditDJI guide

[English home](../README.en.md) · [Chinese guide](start.md)

## Start with an idea

Open the extracted project folder in Codex or Cursor, or start Claude Code or Gemini CLI from that directory. Ask the assistant to read [AGENTS.md](../AGENTS.md). Give it read access to the footage and permission to run local editing tools and save new files in the project.

> Import D:\Videos\Week, choose the shots yourself and plan a 30-second diary around the sounds of making breakfast. Give me two ideas before rendering.

For a direct edit, ask for a checked first cut instead. The assistant builds a timeline and runs local tools. The browser has no built-in generative model. A chat-only assistant can suggest a story from material you share but cannot access a local path.

## Setup

On Windows 11 install [Python](https://www.python.org/downloads/windows/) 3.12–3.14 and [FFmpeg](https://ffmpeg.org/download.html) with FFprobe, libx264, zscale, tonemap and lut3d. Check that python, ffmpeg and ffprobe are on PATH in a new terminal. Run **Start EditDJI.cmd**. The launcher prepares an isolated environment and downloads missing Python dependencies. Keep its console open. Restart an older running server after updates.

For a manual setup or assistant-led import, run these commands in PowerShell from the project folder. Replace the sample path.

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -X utf8 scripts/import_media.py "D:\Videos\Week"
    .\.venv\Scripts\python.exe -X utf8 scripts/verify.py

The optional browser runs locally at [127.0.0.1](http://127.0.0.1:18761/). Start it with the launcher or this command.

    .\.venv\Scripts\python.exe -X utf8 scripts/server.py --open

## Direct the edit

- **Import folder** builds a reusable local index. Open one or more albums. The sidebar language switch changes interface labels and generated prompts. Album names, file names and notes stay as written.
- **AI edit** uses the selected albums by default, even if a filter hides some shots. Excluded items and clips without usable frames are skipped. Choose filtered results or favorites to restrict the list. Manual time ranges take priority over automatic suggestions.
- Choose **Review a plan first** or **Render a first cut**, then **Copy AI prompt**. Paste into the assistant with this project open. If clipboard access fails, copy the displayed instructions manually. The prompt points to a brief in the local project folder. Keep it with its original library.
- The assistant should check motion, expressions, sound and color against the originals. Ask for stabilization only where needed. Request skin retouching explicitly. Save revisions separately in a new project subfolder.

Prefer local sampling and review only relevant frames with your assistant. The index contains paths and notes. Check your AI provider's data settings before sharing any media. Keep the server local.

## Search and grading

Shot scores and similarity groups work without a model. Sampling can miss short actions. For optional subject and shot-size estimates and visual search, install [ChineseCLIP](https://huggingface.co/Xenova/chinese-clip-vit-base-patch16) and reimport the folder. The download is about 191 MB. English search maps common terms to Chinese. Complex English queries have limited support.

    .\.venv\Scripts\python.exe -m pip install onnxruntime tokenizers
    .\.venv\Scripts\python.exe scripts/setup_model.py

Check the recording profile before applying a matching conversion. Avoid a second Log conversion on standard footage. Match exposure and white balance between shots, then compare looks on the same frame. The examples below show Natural, Island Blue and Warm Film from left to right.

![Three grades on the same street scene](assets/looks.jpg)

## Live export

Open a candidate and choose **Export Live**. Check the middle frame, choose one clip or three stacked shots, select a grade and optionally enable a camera watermark. Download the silent three-second MP4 or its center-frame JPG. A triptych fills a vertical 9:16 frame without borders. Convert the MP4 to a Live Photo on your phone.
