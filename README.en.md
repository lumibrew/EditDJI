**English** / [Simplified Chinese](README.md)

# EditDJI

**A video editing agent for DJI footage.** It's an AI tool that edits videos for you: give it your footage, and it picks, grades and finishes the cut. Footage from one trip is analyzed once. After that, you can cut Live clips or try other styles without analyzing it again. Color is restored automatically for each camera model and color profile. It comes with cinematic color presets you can apply directly for a polished look. It works out the route from the places and times in the frames and turns it into a travel story. You can also add hand-drawn characters to make the video warmer and more fun. It picks the best-looking Live clips and puts together the triptych that matches best.

![Share a folder and an idea → index locally once → AI edits → review the first cut, then tell another story](docs/assets/cover-en.jpg)

## What sets it apart from other editing agents

### 1. Analyze once, edit as many times as you like

Footage from one trip is analyzed locally once. After that, you can cut Live clips or try other styles without analyzing it again.

During analysis, each shot is scored and similar frames are grouped together. The shot browser can filter by subject, shot size, camera and color profile, compare similar shots and favorite moments in time. The index, favorites and manual marks are saved for next time.

![The Okinawa shot browser: 186 clips, with filters for subject, shot size and camera, visual scores, similar-shot grouping and favorites](docs/assets/desk-en.jpg)

![Analyze once, keep telling new stories: camera originals → local library (sample frames, score, group) → shot browser, then hand off to the editing agent or export directly; selections and favorites can be reused](docs/assets/workflow-en.jpg)

### 2. Understands DJI footage

- **Color conversion**: Color is restored automatically for each camera model and color profile. Rec.709 is processed directly, D-Log and D-Log 2 use their matching conversion LUTs, and HLG gets its own tone mapping.
- **Shot matching**: Choose recurring reference points such as white clothing, clouds or skin tones. Exposure and white balance are matched first, then contrast and local color are adjusted.
- **Stabilization**: Applied shot by shot to steady shots of fixed buildings, streets and handheld portraits.
- **Retouching**: Turned on when you want it, with a side-by-side comparison on the same frame first. The light setting only brightens and softens slightly and does not change face shape.
- **Watermarks**: The matching camera watermark is selected for each camera model and added as needed.

### 3. Built-in cinematic color presets

It comes with cinematic color presets you can apply directly for a polished look. Different presets can be compared on the same frame. The image below shows Natural, Island Blue and Warm Film: Natural keeps the difference between sun and cloud, Island separates the shallows from the open sea, and the warm look suits street scenes. Style presets from look01 to look16 are also available to try. Style presets are applied after color conversion.

![The same street scene graded with Natural, Island Blue and Warm Film](docs/assets/looks-en.jpg)

### 4. Travel stories

It works out the route from the places and times in the frames and turns it into a travel story. Shots are arranged to follow the story, not the order they were shot in.

Below is the 60-second film *Miyako Blue, the Island and the Wind*, edited with EditDJI. It opens with “I cleared a few days on my calendar,” moves through the plane, the streets of Hirara, Miyako Shrine and Shimojishima, and ends by the sea: “I only caught the low tide.” Each place is labeled in the frames.

![Storyline and place labels in *Miyako Blue, the Island and the Wind*](docs/assets/storyboard-en.jpg)

The same trip can be cut into a different story, such as the 20-second *Street Corners*. [See the island editing case study](docs/island.md)

### 5. Hand-drawn emotion

You can also add hand-drawn characters to make the video warmer and more fun. Hand-drawn expressions, gestures and wind lines show how a moment feels. In the sample film, the hand-drawn chickadee appears on the airplane wing, beside a bicycle on Shimojishima and at the beach at the end, matching curiosity, happiness and quiet.

![In the sample film *Miyako Blue, the Island and the Wind*, a hand-drawn chickadee appears on the airplane wing, beside a bicycle on Shimojishima and at the beach at the end](docs/assets/handdrawn-en.jpg)

### 6. Automatic Live

It picks the best-looking Live clips automatically, each exported as 3 seconds, and puts together the triptych that matches best. On export, you can ask it to add a watermark. Color grading and stickers can also be added. A triptych joins three landscape clips seamlessly into a 9:16 vertical video. The export is an MP4. Turning it into a Live Photo still has to be done on your phone.

![Live clips with color grading, watermarks and stickers, and a vertical triptych](docs/assets/live-en.jpg)

![Export Live: choose single or triptych, color grading, a camera-matched watermark and floating stickers, then download a 3-second MP4](docs/assets/export-en.jpg)

## For your first edit, just say one sentence

Download and unzip the project. Open the whole folder in Codex or Cursor, or start Claude Code or Gemini CLI in it. Replace the path below with your footage folder and send it to your assistant. **You don't need to open the shot browser first.**

> Read AGENTS.md, check the setup and import D:\Videos\Weekend. Choose shots from the whole folder for a 30-second weekend vlog. Start at the busiest moment and let the pace slow down. Keep two moments of location sound. Render a first cut and check the picture and audio.

Requires Windows 11, Python 3.12–3.14, FFmpeg and FFprobe. Automatic editing is carried out by the AI assistant you use, which needs to be able to read local files, view images and run commands. If you only want to see ideas first, replace the last sentence with “Suggest two treatments first and don't render yet.”

[Setup and troubleshooting](docs/guide.en.md) · [Using different AI assistants](docs/assistants.md) · [Editing guide](docs/editing.md) · [Live export](docs/guide.en.md#live-export)

## When you want to take part, open the shot browser

Double-click **Start EditDJI.cmd** → **Import folder** → **AI edit**. By default the assistant gets the whole album, and excluded clips are skipped. If you want to limit the scope, choose the current results or favorites. You can review a plan first or render a first cut directly.

Clicking **Copy AI prompt** saves a brief locally and copies the instructions. Paste them into the assistant that has the project open. The web page does not send any footage out automatically. You can switch between Chinese and English in the sidebar.

The shot browser also works on its own. [Export 3-second Live clips or seamless triptychs with color grading and camera watermarks](docs/guide.en.md#live-export), then convert them to Live Photos on your phone.
