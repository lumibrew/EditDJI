**English** / [Simplified Chinese](README.zh-CN.md)

# EditDJI

**Give your AI assistant a folder of DJI footage and a story idea. It can pick the shots, build a sequence and render a first cut.** Index the footage locally once, then reuse it for a weekend vlog, a travel diary or a completely different cut.

![Share a folder and an idea, index locally once, let AI edit, then review or tell another story](docs/assets/cover-en.jpg)

## What happens to a full memory card?

| Editing problem | How EditDJI helps |
| --- | --- |
| A dozen takes of the same scene | Local sampling, shot scores and similar-shot groups help your assistant shortlist takes. It can check motion and expressions in the originals before you watch a single clip. |
| A new idea for yesterday’s footage | Reuse the index, favorites and saved time ranges. Your assistant can find a different moment in a long take without sending the entire library to a model again. |
| Flat Log footage mixed with bright skies and dark streets | Check the camera and color profile, restore selected shots and match exposure, white balance and skin tones. Compare Natural, Island Blue and Warm Film on the same frame. |
| A sequence that feels like a camera roll | Connect everyday moments through sound and motion. For trips, use timestamps, landmarks and optional itinerary notes to suggest a route. Uncertain locations stay unconfirmed. |

## Get a first cut with one prompt

Download and unzip the project. Open the folder in Codex or Cursor, or start Claude Code or Gemini CLI there. Replace the path below and send the prompt. **You can skip the shot browser entirely.**

> Read AGENTS.md, check the setup and import D:\Videos\Weekend. Choose shots from the whole folder for a 30-second weekend vlog. Start at the busiest moment and let the pace slow down. Keep two moments of location sound. Render a first cut and check the picture and audio.

Use Windows 11, Python 3.12–3.14, FFmpeg and FFprobe. Bring an AI assistant that can read local files, inspect images and run commands. For a preview of the direction, end with “Suggest two treatments and wait before rendering.”

[Setup and editing guide](docs/guide.en.md) · [Agent instructions](AGENTS.md) · [Chinese guide](docs/start.md)

## One Okinawa trip, two different cuts

**60 seconds · Island Wind**

“Start with footsteps in town. Bring in the wind before we see the sea. End on a long shot without narration.”

**20 seconds · Street Corners**

“Use the same album. Stay on the streets this time. Cut between spinning wheels, people turning and passing signs. Match the final movement to the opening shot.”

Reuse the same index and save each timeline separately. Ask for stabilization on shaky shots, light retouching by request, a camera-specific watermark or a hand-drawn accent at a turning point.

## Want to steer the edit?

Run **Start EditDJI.cmd** → **Import folder** → **AI edit**. By default your assistant gets the entire album, minus excluded clips. Limit it to filtered results or favorites if you like. Choose a plan or a first cut.

**Copy AI prompt** saves a local brief and copies instructions to paste into your assistant. The browser sends nothing automatically. Switch between English and Chinese in the sidebar.

![The Okinawa library with subject filters, shot scores, similar shots and favorites](docs/assets/desk-en.jpg)

You can also [export a graded 3-second clip or a seamless vertical triptych](docs/guide.en.md#live-export) with a camera watermark and convert it to a Live Photo on your phone.
