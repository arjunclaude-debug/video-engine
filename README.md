# video-engine

Animated explainer videos for the **Bhartiya GehraRajya** YouTube channel, rendered frame by frame with Python (Pillow) and ffmpeg, and narrated in **English** (Kokoro, `am_michael`) and **Hindi** (AI4Bharat Indic-TTS, male voice).

Each topic becomes a *project*: a narration script per language plus a `scenes.py` that draws every frame. The engine times every scene to its narration, renders the scenes, mixes the voice over a soft music pad that ducks under speech, and writes the final MP4 with a metadata file ready for upload.

`projects/after_the_collision/` is a complete working example. It produced the 5:13 English and 5:44 Hindi versions of *After the Collision*.

## Setup (Windows: use WSL2)

On Windows, run the engine inside **WSL2 Ubuntu**. Hindi text needs Pillow's Raqm text shaping, which works out of the box on Linux but needs extra DLLs on native Windows.

```bash
# in Ubuntu (WSL2)
sudo apt update && sudo apt install -y python3-venv ffmpeg git
git clone https://github.com/arjunclaude-debug/video-engine && cd video-engine
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # includes PyTorch for the Hindi voice (large)
python setup/fetch_assets.py             # fonts, maps, voice models: about 2 GB
python setup/check.py                    # every line should say OK
```

If your network inspects HTTPS traffic (a corporate proxy such as Zscaler), downloads will fail until its root certificate is trusted. Use a personal machine instead.

## Make a video

```bash
P=projects/after_the_collision
python -m vengine.render $P en plan                 # scene lengths
python -m vengine.render $P en voice                # narration, cached per segment
python -m vengine.render $P en stills rise:15       # look at a frame before rendering
python -m vengine.render $P en render --jobs 6      # one MP4 per scene, in parallel
python -m vengine.render $P en mix                  # final MP4 + upload metadata JSON
python -m vengine.render $P hi all --jobs 6         # voice + render + mix, Hindi
```

Output goes to `out/<slug>/<lang>/`. Set `VENGINE_PUBLISH_DIR` to a folder (for example one synced by Google Drive for desktop) and `mix` also copies the final MP4 and its JSON there, for Zapier to pick up.

## Daily run on your PC

1. **Google Drive for desktop:** install it, choose **Mirror files**, and create a folder `My Drive/YouTube uploads`. Zapier watches this folder.
2. **Claude Code in WSL:** `npm install -g @anthropic-ai/claude-code`, then run `claude` once in the repo folder to sign in.
3. **Settings:** `cp scripts/settings.example.env scripts/settings.env` and put your Windows user name in the folder path.
4. **Try it by hand:** `scripts/daily.sh`, then read `logs/<today>.log`.
5. **Task Scheduler** (Windows): Create Task → Trigger *Daily* at a time the PC is usually on → Action *Start a program* `wsl.exe` with arguments `-d Ubuntu -- bash -lc "~/video-engine/scripts/daily.sh"` → Conditions: tick *Wake the computer to run this task* → Settings: *Run task as soon as possible after a scheduled start is missed*. Choose *Run only when user is logged on*: WSL may not start otherwise.

The run takes the first unchecked topic in `topics.md`, makes both languages, copies the finals to the Drive folder, then commits the project and pushes. Keep `topics.md` stocked.

## Layout

| Path | What it is |
|---|---|
| `vengine/lib.py` | Drawing kit: bilingual text, anti-aliased shapes, skies, ridges, mist, plants, animal silhouettes, the South Asia relief map, rivers, wind and rain |
| `vengine/globe.py`, `tracks.py`, `globeviz.py` | Orthographic globe with continents moving through time (plate tectonics) |
| `vengine/core.py` | Frame with bloom, starfield, text sprites |
| `vengine/tts.py` | English and Hindi narrators, loudness-matched |
| `vengine/render.py` | Command line: plan, voice, stills, render, mix |
| `vengine/music.py` | Ambient music pad |
| `projects/<slug>/` | `project.json` (YouTube titles and descriptions), `script_en.py`, `script_hi.py`, `scenes.py` |
| `setup/` | Asset download and environment check |
| `CLAUDE.md` | The runbook Claude Code follows to make a new video |

## Pipeline

1. Claude Code researches the next topic in `topics.md`, writes both scripts and the scenes, checks stills, renders and mixes.
2. The finished MP4 and JSON land in the publish folder.
3. A Zapier workflow uploads each new video to YouTube as **private**, using the title, description and tags from the JSON.
4. You review it in YouTube Studio and switch it to Public.

Still to build: vertical Shorts (9:16) layouts, the daily scheduled run, and the Zapier workflow.

## Credits

Fonts: Inter, Noto Sans/Serif Devanagari, Cinzel, Cormorant Garamond (SIL Open Font License). Maps: Natural Earth (public domain). English voice: Kokoro-82M via kokoro-onnx. Hindi voice: AI4Bharat Indic-TTS. Check each model's license terms before monetizing the channel.
