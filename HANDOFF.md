# Handoff: automated video pipeline for Bhartiya GehraRajya

Written 9 Dec 2026 at the end of the build session in Claude (cloud workspace). From here on, the work continues in **Claude Code on Arjun's personal Windows PC (WSL2 Ubuntu)**. Read this file first, then `README.md` and `CLAUDE.md`.

## 1. Goal

Every day, without manual work:
1. Pick the next topic from `topics.md`.
2. Research it and write narration scripts in **English and Hindi**.
3. Render an animated documentary-style explainer (about 5 min) in both languages, plus vertical **Shorts** cut from its chapters (not built yet).
4. Upload everything to YouTube as **private**.
5. Arjun reviews in YouTube Studio and makes videos public himself. **Nothing is ever made public automatically.**

The owner prefers **Zapier** for anything that should run on its own. Use Zapier for automation steps unless there's a concrete reason it can't do the job.

## 2. How it fits together

```
Windows Task Scheduler (daily)
  └─ wsl.exe … scripts/daily.sh
       └─ claude -p (headless Claude Code, follows CLAUDE.md)
            research → project folder → voice → stills check → render → mix
            └─ mix copies <name>.json then <name>.mp4 into VENGINE_PUBLISH_DIR
                 = C:\Users\<you>\My Drive\YouTube uploads  (Google Drive for desktop, Mirror files mode)
                      └─ Drive sync → Google Drive folder "YouTube uploads"
                           └─ Zapier workflow "Upload New Videos To YouTube" (live)
                                find matching .json → upload MP4 as private → email link
```

## 3. Accounts, IDs and links

No passwords or tokens are stored anywhere in this repo. Keep it that way.

| Thing | Value |
|---|---|
| YouTube channel | Bhartiya GehraRajya, `@bhartiyagehrarajya`, channel ID `UCHyheumN92ZRecFaS7fpr9w` (created 5 Dec 2026) |
| Google account | bhartiyagehrarajya@gmail.com (owns the channel and the Drive) |
| Drive upload folder | My Drive / **YouTube uploads**, ID `1iAyvfLOHKtAK3R_2elP2z7CIOuGmmpPB` |
| Zapier workflow | **Upload New Videos To YouTube**, ID `01a25aee-c20e-70b5-b9d5-4e319d457c0d`, private, enabled, trigger active. Editor: https://zapier.com/workflow/01a25aee-c20e-70b5-b9d5-4e319d457c0d. Source copy: `zapier/upload_new_videos_to_youtube.ts` |
| Zapier connections | Google Drive `bhartiyagehrarajya@gmail.com #2` (`0238993f-538f-8aba-9a8c-dd4d190079ae`, the default and the only one with full permissions; two older Drive connections can be deleted). YouTube (`02cd7ffe-7371-84e6-a4c7-10c1ce2bb697`). Email by Zapier (no auth) |
| GitHub | `arjunclaude-debug/video-engine`: this repo (currently **public**; owner may make it private). `arjunclaude-debug/Video-draft`: temporary hand-off repo used for cloud tests, **not needed any more** (branches `drop/test-1`, `drop/test-2` are empty and can be deleted) |
| Plan whiteboard | https://claude.ai/artifact/1fPKbd1YgcNug7yCVYZ4Jh (partly outdated: it still shows the sheet-based approval and the cloud scheduled task) |

Private test uploads already on the channel (review them, then publish or delete):
- After the Collision (English): https://www.youtube.com/watch?v=HosLgVYxiGg
- टक्कर के बाद (Hindi): https://www.youtube.com/watch?v=3rTXpNYkhVk (uploaded by the Zapier workflow's test run)

## 4. What exists and is verified

- **Engine** (`vengine/`): renders 1920×1080 30 fps scenes with Pillow and pipes them to ffmpeg; bilingual text (Inter, Noto Devanagari with Raqm shaping); relief map of South Asia with rivers, wind particles, clouds and rain; plate-tectonics globe through time; landscapes, plants, stylized animal silhouettes; bloom; music pad with ducking under the voice; loudness normalization. Verified: a fresh clone renders frames identical to the delivered videos except for slight text anti-aliasing (Inter v4.1 vs the version installed in the cloud workspace), and timings match exactly (EN 312.7 s, HI 344.0 s).
- **Voices** (`vengine/tts.py`): English = Kokoro `am_michael`, speed 1.06. Hindi = **AI4Bharat Indic-TTS FastPitch + HiFi-GAN, male**. Arjun rejected Kokoro's Hindi (`hm_omega`) for unnatural tone and poor continuity, and approved the AI4Bharat version. Each segment is trimmed and loudness-matched.
- **Render command** (`python -m vengine.render`): plan / voice / stills / render `--jobs N` (parallel scenes) / mix / all. `mix` writes the final MP4 plus a `.json` with title, description, tags and language, and copies both to `VENGINE_PUBLISH_DIR` if it is set (JSON first, MP4 second).
- **Example project** `projects/after_the_collision/`: the full reference for structure, timing and style.
- **Daily runner** `scripts/daily.sh` + `scripts/daily_prompt.md` (headless `claude -p`). **Not yet run on the PC.**
- **Zapier upload workflow:** live and tested end to end (skip path for `.json` files, plus a real upload of the Hindi video with its email).
- **Setup scripts:** `setup/fetch_assets.py` (fonts, Natural Earth, Kokoro, AI4Bharat: about 2 GB) and `setup/check.py`.
- **Archive** (`archive/`): code of all earlier videos, for reference only (see `archive/README.md`).

## 5. Next tasks, in order

### 5.1 Set up the PC (with Arjun)
1. WSL2 Ubuntu → follow README "Setup" → `python setup/check.py` must be all OK.
2. Smoke test: `python -m vengine.render projects/after_the_collision en stills rise:15 monsoon:20`, view the PNGs; then `render --jobs <cores-1>` and `mix` for `en`, compare length (312.7 s). Note render time per language: it decides how much daily volume is realistic.
3. Hindi voice test: `voice` for `hi` on a copy of the project with an empty `out/.../hi/vo` folder; listen to one segment. Coqui-TTS is installed from `requirements.txt`. If a GPU is present, check that torch sees it (`torch.cuda.is_available()`).

### 5.2 Daily run
1. Google Drive for desktop in **Mirror files** mode; confirm `/mnt/c/Users/<you>/My Drive/YouTube uploads` exists in WSL.
2. `scripts/settings.env` from the example; install Claude Code in WSL and sign in.
3. Run `scripts/daily.sh` by hand on a short test topic; read `logs/<date>.log`; confirm the Zapier workflow picks the files up (check its runs in the editor) and the email arrives.
4. Create the Task Scheduler task (README "Daily run on your PC"). Make sure git push works non-interactively (SSH key or credential helper).

### 5.3 Shorts (vertical 9:16), not built
- Requirement from Arjun: every topic in English and Hindi, **long form plus each chapter as a Short**, all on the same channel.
- Each scene of a project is one chapter. A Short = that scene's narration and visuals re-laid out at **1080×1920**, ending with a "full video on the channel" card.
- The engine assumes `W, H = 1920, 1080` in many places (`vengine/core.py`, `lib.py`, scene code). Plan: make canvas size a parameter, add vertical layout variants of the helpers (titles at top, subject centred, larger text), and give `scenes.py` an `orientation` argument or a separate `shorts.py` per project. Don't crop the 16:9 frame: maps and text get cut.
- Output: `<file_name> - Short <n>.mp4` + matching `.json` (title ≤ 100 chars; description links the long video once it's known, otherwise the channel). The Zapier workflow handles them unchanged.
- Start with a few Shorts per day: see the volume note below.

### 5.4 Decisions waiting for Arjun
- **Drive storage:** about 65 MB per long video. At full daily volume, the free 15 GB fills in roughly two weeks. Options: add a step to the Zapier workflow that deletes the MP4 (or moves it to a "Done" folder) after a successful upload. Ask before adding a delete.
- **Email limit:** Email by Zapier allows 5 emails a day on free Zapier plans and 10 an hour on paid ones. Consider a single daily digest instead, or Gmail if Arjun connects it.
- **Volume:** 2 long videos plus up to 16 Shorts a day may hit YouTube's per-channel daily upload limits on a new channel. Ramp up gradually.

## 6. Hard-won lessons (read before changing anything)

- **Devanagari:** always render with Raqm; variable-font axes are `[weight, width]` (getting this backwards makes text thin); **never letter-space Devanagari** (it breaks the shaping); `put()` already ignores `track` in Hindi.
- **Hindi narration:** numbers as words; avoid commas in the middle of a clause (the AI4Bharat voice pauses at each one); the model's vocabulary lacks `।` (`tts.py` replaces it with `.`); link scenes with connecting phrases. The first Hindi script (`archive/after_the_collision_original/script_hi_v1.py`) is the example of what *not* to do.
- **The AI4Bharat config** ships with a training-machine path for `speakers_file`; `tts.py` rewrites it on first use.
- **Glows:** `F.gdot` is additive bloom and washes out frames if large; use `glow_disc`/`sun` for suns, lava and haze, drawn before the foreground.
- **Look before rendering:** render stills at the busiest moment of each scene in both languages and view them. Most defects were caught this way (overlapping labels, text running off screen, glare, map labels behind titles).
- **Timing:** scene length = voiced segments + gaps; on-screen events key off `S[i]`/`E[i]`. Always voice before rendering.
- **Uploads:** the Zapier workflow forces `privacy_status: private`, `made_for_kids: false`, `notify_subscribers: false` and category Education. Keep it that way. Changes go through Zapier MCP drafts: edit, test run, publish. Never edit the live workflow untested.
- **Content:** sourced and neutral on politics, religion and conflict; mark debated dates; no copyrighted characters, logos or lyrics; stylized silhouettes only, no real people's likenesses. Earlier requests to animate a copyrighted film ending or to satirize a real named person were declined; a fully fictional satire was made instead.
- **Corporate network:** don't run this on the Genpact laptop (Zscaler breaks the downloads; and it's a personal channel).

## 7. Prompt to start Claude Code with

> Read HANDOFF.md, README.md and CLAUDE.md in this repo. We're continuing the automated YouTube pipeline. Start with section 5.1: walk me through setting up this PC, run setup/check.py and the smoke test, and tell me the render time per language. Don't publish or make anything public.
