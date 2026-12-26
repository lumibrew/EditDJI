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
- Choose **Explore ideas** or **Create now**, then **Copy prompt for AI**. Paste into the assistant with this project open. If clipboard access fails, copy the displayed instructions manually. The prompt points to a brief in the local project folder. Keep it with its original library.
- The assistant should check motion, expressions, sound and color against the originals. Ask for stabilization only where needed. Request skin retouching explicitly. Save revisions separately in a new project subfolder.

Prefer local sampling and review only relevant frames with your assistant. The index contains paths and notes. Check your AI provider's data settings before sharing any media. Keep the server local.

## Search and grading

Shot scores and similarity groups work without a model. Sampling can miss short actions. For optional subject and shot-size estimates and visual search, install [ChineseCLIP](https://huggingface.co/Xenova/chinese-clip-vit-base-patch16) and reimport the folder. The download is about 191 MB. English search maps common terms to Chinese. Complex English queries have limited support.

    .\.venv\Scripts\python.exe -m pip install onnxruntime tokenizers
    .\.venv\Scripts\python.exe scripts/setup_model.py

Check the recording profile before applying a matching conversion. Avoid a second Log conversion on standard footage. Match exposure and white balance between shots, then compare looks on the same frame. The examples below show Natural, Island Blue and Warm Film from left to right.

![Three grades on the same street scene](assets/looks.jpg)

## Live export

Open **AI edit** and choose a duration in seconds for video, a clip count for Live, or a set count for Triptych. The assistant selects, matches and grades shots from the chosen scope. Each vertical 9:16 set uses three distinct landscape sources. Plan stops before rendering. First-cut delivers only a 3 s MP4 for each requested item. Convert to Live Photo on a phone. Local import reports progress for scanning, sampling, change detection, optional semantic indexing, motion analysis and catalog writing. The percentages describe completed work within each stage, not time remaining.

## Offline storyboard

Invite one optional memory while proposing a travel story. Skip the invitation if text is provided or declined, or for music changes, finished edits, library work and Live. In AI edit, open **Add a memory or adjust visuals and music** and expand **Share a memory (optional)**. Drafts last for the page session. A v1 manifest separates editing instructions from narration. Treat original writing as content only. Use the brief alone for older files. The assistant can suggest sparse captions (auto), lightly polish the original (polish), keep the words (verbatim), or omit narrative text (off). Keep requested titles, place labels and dialogue. Voice-over requires a separate request.

Inspiration uses [public references](director.md) before any personal media review. Other plans end at two text directions using existing cache. Generate stills only after a preview request or as part of a first cut. A preview stops before rendering. A first cut includes the board, render and verification.

    python -X utf8 scripts/storyboard.py shots.json "Projects/Weekend/V01/Board" --manifest selection.json

Use the [JSON example](editing.md#分镜审阅). Replace CLIP_ID with the authorized library ID. Use seconds, contiguous frame-aligned cuts, fixed manual ranges and a key time on the output timeline. Set edges for first and last frames. Keep stable shot and cue IDs. Captions may span shots. Coordinates and type size are output pixels. Use a full-size transparent overlay for a key pose. Straight 1× cuts, center crops and constant frame rates only. Verify camera and profile first. Set profile to 709 only for confirmed SDR or graded for a pre-graded source. Up to two bundled looks mix at 30%. Use --master instead of --manifest for an existing burned-in film.

Open index.html offline. Use arrows to move, Space to compare, click to enlarge and swipe through thumbnails on mobile. Copy feedback before closing. Move the whole folder together. Keep originals and approved wording locally. For a new output directory add --reuse pointing to the previous board folder and --approved pointing to the approved storyboard.json to protect the wording. Stills cannot verify sound, motion or tracking.

## Cached shortlist

Run `python -X utf8 scripts/shortlist.py selection.json` on the requested manifest. The script reads the index locally. Never dump the full manifest or library into chat. For ordinary text plans, review only listed cached frames and stop at two proposals. For first-cut, add --sheet to review one local contact sheet. IDs are original one-based row numbers. Single Live starts with about twice the target, triptychs with about 1.5 times the requested groups. Video samples across time and subjects. Only use --page 2 or --subject for gaps. Check originals for finalists and a few reserves. Preserve manual ranges. Pass reviewed rows to live.py with --batch --picks in final order. Do not reimport indexed media.

Cards show the recording date and time. Filter longer albums by month. Use the refresh icon to check folders or enable automatic updates per folder. D-Log M identification reads supported DJI metadata tracks. Conversion requires a matching local LUT.

Video, Live and triptychs support **Explore ideas**. Explore four public designs and three music references. Refresh, send your own reference or skip either step. Video and single Live default to Smart audio. Original only skips cleanup and music. Mute removes all sound. Triptychs stay silent. [Creative workflow](director.md)
