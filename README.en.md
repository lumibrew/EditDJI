**English** / [Simplified Chinese](README.md)

# EditDJI

**A video editing agent for DJI footage.** Give the AI a whole batch of footage and a one-line idea, and it picks the shots, builds the story and renders a first cut. The footage is analyzed locally once, and after that you can keep selecting, grading and editing. It scores and groups shots, handles DJI footage with color conversion, stabilization, retouching and camera watermarks, can suggest places and design storylines for travel footage, adds emotion to the frame with hand-drawn characters, and exports Live clips and Live triptychs.

![Share a folder and an idea → index locally once → AI edits → review the first cut, then tell another story](docs/assets/cover-en.jpg)

## What sets it apart from other editing agents

### 1. Analyze a large batch once, then keep editing it over time

After local frame sampling, shots are scored automatically and similar frames are grouped together. The shot browser can filter by subject, shot size, camera and color profile, compare similar shots and favorite moments in time. The index, favorites and manual marks are kept, so the next time you have a different idea for the same footage, it does not need to be analyzed again.

![The Okinawa shot browser: 186 clips, with filters for subject, shot size and camera, visual scores, similar-shot grouping and favorites](docs/assets/desk-en.jpg)

![Analyze once, keep telling new stories: camera originals → local library (sample frames, score, group) → shot browser, then hand off to the editing agent or export directly; selections and favorites can be reused](docs/assets/workflow-en.jpg)

### 2. Professional handling tailored to DJI footage

- **Color conversion**: Footage is first grouped by camera and color profile. Rec.709 is processed directly. Confirmed D-Log and D-Log 2 use only the matching conversion LUT, and HLG gets its own tone mapping. If the profile cannot be confirmed, the original color is kept as a reference and flagged.
- **Shot matching**: Choose recurring reference points such as white clothing, clouds or skin tones. Exposure and white balance are matched first, then contrast and local color are adjusted.
- **Stabilization**: Decided shot by shot. Fixed buildings, streets and handheld portraits can be tried one shot at a time. Rippling water, moving boats and fast tracking shots are easy to misjudge, so the horizon and frame edges are compared before deciding.
- **Retouching**: Off by default. It is turned on only after you agree, and a side-by-side comparison is made on the same frame first. The light setting only brightens and softens slightly and does not change face shape.
- **Watermarks**: The matching camera watermark is selected for each camera model and added as needed.

### 3. Built-in color presets for a more cinematic look

Natural, Island Blue and Warm Film can be compared on the same frame: Natural keeps the difference between sun and cloud, Island separates the shallows from the open sea, and the warm look suits street scenes. Style presets from look01 to look16 are also available to try. Style LUTs are applied after color conversion and are never used in place of it.

![The same street scene graded with Natural, Island Blue and Warm Film](docs/assets/looks-en.jpg)

### 4. Suggest places for travel footage and design the storyline around them

For travel footage, shooting times, landmarks and an optional itinerary are used to suggest places and map out the route. Places without enough evidence are written as candidates or general names and marked as unconfirmed, rather than inventing an itinerary from a similar-looking beach. Shots are not arranged as a chronological log; their order is redesigned around the story.

Below is the 60-second film *Miyako Blue, the Island and the Wind*, edited with EditDJI. It opens with “I cleared a few days on my calendar,” moves through the plane, the streets of Hirara, Miyako Shrine and Shimojishima, and ends by the sea: “I only caught the low tide.” Each place is labeled in the frames.

![Storyline and place labels in *Miyako Blue, the Island and the Wind*](docs/assets/storyboard-en.jpg)

The same trip can be cut into a different story, such as the 20-second *Street Corners*. [See the island editing case study](docs/island.md)

### 5. Hand-drawn characters that express emotion and make the footage more playful

Where there is a clear emotion and some empty space in the frame, a hand-drawn animal or person can be added, using expressions, gestures and small details such as wind lines to show how the moment feels. The editing guide lists matching expressions and lines for moods such as “discovering something new,” “relaxing in the wind” and “slowing down.” In the sample film, the hand-drawn chickadee appears on the airplane wing, beside a bicycle on Shimojishima and at the beach at the end, matching curiosity, happiness and quiet. If there is no suitable spot, or you just want clean live-action footage, it stays purely live action.

![In the sample film *Miyako Blue, the Island and the Wind*, a hand-drawn chickadee appears on the airplane wing, beside a bicycle on Shimojishima and at the beach at the end](docs/assets/handdrawn-en.jpg)

### 6. Automatically pick Live shots and export styled Live clips and Live triptychs

Shots are filtered by their Live suitability score, and each clip is exported as 3 seconds. Exports can include color grading, a camera watermark and stickers; a triptych joins three landscape clips seamlessly into a 9:16 vertical video. The export is an MP4; turning it into a Live Photo still has to be done on your phone.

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
