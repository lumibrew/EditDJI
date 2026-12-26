[简体中文](README.md) / **English**

# EditDJI

**An AI video editing agent for DJI footage.** Back from a trip with hundreds of clips? Let AI pick the shots, restore the colors and cut a vlog in the style of a photo or poster you love. You can also pick Live clips and build triptychs in batches.

![From footage to first cut](docs/assets/cover-en.jpg)

## What sets EditDJI apart

### 1. Analyze once, edit again and again

Cut a 60-second travel film today and pick nine Live clips tomorrow. Your assistant uses saved scores, groups of similar shots and favorites to narrow the search before reviewing the original footage. That saves time and tokens on repeat edits.

Keep footage in its original folder. Filter by month to browse longer trips. The shot browser can alert you when files are added or removed.

![Okinawa shot browser](docs/assets/desk-en.jpg)

![Editing workflow](docs/assets/workflow-en.jpg)

### 2. Built for DJI footage

Pocket portraits and drone shots of the ocean can look very different side by side. Your assistant checks the camera and color profile, then matches exposure and white balance using familiar details like white shirts, clouds and skin tones.

- **Color restoration**　Handle Rec.709, D-Log, D-Log M, D-Log 2 and HLG separately. For supported clips, read additional DJI metadata to identify the profile. D-Log M conversion requires a local LUT for your camera.
- **Stabilization and retouching**　Stabilize individual shots as needed. Optional retouching gently brightens and softens skin while keeping facial features intact.
- **Location sound**　Keep waves, footsteps and laughter. If a loudspeaker interrupts the scene, look for a cleaner moment nearby. Automatic detection of Mandarin announcements requires an optional local speech model.

### 3. Show the assistant a look you love

> I love the yellow lettering and the light in this Hong Kong street poster. Use it as a reference for a 45-second travel vlog.

The assistant looks at color, typography and composition, then finds shots that fit. A title might appear on a sunlit wall before a passing bus fills the frame and takes you to the next street.

No reference yet? Choose **Explore ideas**. A web-enabled assistant can find four public designs, then suggest three tracks to audition. Ask for another set or skip either step. Check usage rights before including a track in your film.

![Original reference poster and Hong Kong title design](docs/assets/style-en.jpg)

### 4. Compare grades on the same frame

Try Natural, Island Blue and Warm Film side by side. Prefer the water in Island Blue and the skin tones in Natural? Tell your assistant what to keep and it can adjust each shot to match.

![Grades on one frame](docs/assets/looks-en.jpg)

### 5. Turn a travel journal into a story

Start with where you went or a few lines you wrote along the way. Your assistant can keep your phrasing and pair it with moments from the trip.

The 60-second film *Miyako Blue, the Island and the Wind* opens with “I cleared a few days on my calendar.” A flight, the streets of Hirara, Miyako Shrine and Shimojishima lead to the final moment by the sea. The same trip also became a 20-second short, *Street Corner*.

![Travel story](docs/assets/storyboard-en.jpg)

### 6. Review the storyboard before rendering

> Replace shot three with the cyclist riding away. Hold the caption into the next shot. Keep everything else.

Ask for a storyboard to review high-resolution stills, shot order, color comparisons and caption timing locally. Give feedback shot by shot or skip ahead to a first cut.

![Storyboard review](docs/assets/board-en.jpg)

### 7. Give the details a purpose

Tuck a title into the empty space in a street scene or draw a line that follows a gesture. You can also specify a hand-drawn character.

In *Miyako Blue, the Island and the Wind*, a curious chickadee peers over the airplane wing, follows a bicycle and finally settles by the sea.

![Hand-drawn chickadee](docs/assets/handdrawn-en.jpg)

### 8. Pick nine Live clips and build three triptychs

Choose your own quantities. For single clips, the assistant looks for three steady seconds of natural motion. For triptychs it balances framing, color and movement across three landscape clips stacked in one vertical 9∶16 frame. Camera watermarks are optional.

Single clips use Smart audio by default and can be muted. Triptychs are silent. Each export is a single three-second MP4 that you can convert to a Live Photo on your phone.

![Live clips and triptychs](docs/assets/live-en.jpg)

![Choose nine Live clips](docs/assets/batch-en.jpg)

## Your first edit

Unzip the project and open the folder in Codex or Cursor, or start Claude Code or Gemini CLI there. Replace the path below and send this to your assistant.

> Read AGENTS.md, check the setup and import D:\Videos\Weekend. Cut a 30-second weekend vlog. Start with the busiest moment and slow down toward the end. Keep two moments of location sound. Render a first cut and check the picture and audio.

Requires Windows 11, Python 3.12–3.14, FFmpeg and FFprobe. Your AI assistant needs to read local files, view images and run commands.

## To choose shots yourself, open the shot browser

Double-click **Start EditDJI.cmd** → **Import folder** → **AI edit**. Choose a video duration or the number of Live clips or triptychs. Select **Explore ideas** or **Create now**, then click **Copy prompt for AI**. Paste it into the assistant with the project open. The browser does not automatically upload footage.

[Setup](docs/guide.en.md) · [AI assistants](docs/assistants.md) · [Editing guide](docs/editing.md) · [Live export](docs/guide.en.md#live-export)

## What's new

| Version or date | Highlights |
| --- | --- |
| [v1.8.0](https://github.com/lumibrew/EditDJI/releases/tag/v1.8.0) | Visual references, Smart audio, folder change alerts and storage management |
| 2026-12-18 | Cached shortlists, storyboard reviews and MP4-only batch Live exports |
| 2026-12-16 | Local shot browser, vlog editing and Live export |

[Full changelog](CHANGELOG.en.md) · [Download the latest release](https://github.com/lumibrew/EditDJI/releases/latest)
