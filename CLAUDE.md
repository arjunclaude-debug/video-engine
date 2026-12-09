# Making a video with this repo

You are producing a documentary-style animated explainer for the YouTube channel Bhartiya GehraRajya, in English and Hindi. `projects/after_the_collision/` is the reference: read its `scenes.py` and both scripts before writing a new project, and reuse its helpers rather than inventing new ones.

## Steps

1. **Topic.** Take the first unchecked line in `topics.md`. Mark it `[~]` while working and `[x]` when published.
2. **Research.** At least 8 web searches from different angles. Every number, date and name in the script must come from a source you read in this run. Note where scientists or historians disagree, and say so in the narration ("though this is still debated"). Keep a list of the main sources for the description and end card.
3. **Project folder.** `projects/<slug>/` with:
   - `project.json`: slug, `youtube.en` and `youtube.hi` (file_name, title, description with sources and a line saying dates are approximate where relevant, tags).
   - `script_en.py` and `script_hi.py`: `SCENES = [(scene_name, [segment, ...]), ...]`. Both languages have the same scenes and the same number of segments per scene. About 5 minutes of English (roughly 650–750 words).
   - `scenes.py`: `SCENE_FN[name] = fn(t, S, E, dur) -> PIL.Image` for every scene, plus `end` (sources card). `S[i]`/`E[i]` are when segment i is spoken, so time on-screen events to them.
4. **Voice:** `python -m vengine.render projects/<slug> en voice` and the same with `hi`. Then `plan` for both.
5. **Look before rendering.** Save stills at the busiest moment of every scene in both languages and view them. Fix overlapping text, labels off screen, glare, empty frames. Repeat until clean.
6. **Render and mix:** `render --jobs N` then `mix` for each language. Check four frames of each final video and its length.
7. **Publish:** with `VENGINE_PUBLISH_DIR` set, `mix` copies the MP4 and JSON there; Zapier uploads them as private. Never set videos public yourself.

## Hindi rules

- Write natural spoken Hindi with linking phrases between scenes (आइए देखते हैं, इसी दौरान, इसके बाद). Avoid commas in the middle of a clause: the voice pauses at every one.
- In narration, write numbers as words (पाँच करोड़, उन्नीस सौ बयासी). On-screen text may use digits.
- Never letter-space Devanagari text (`put` already ignores `track` in Hindi). Fonts use axis order [weight, width].
- Scientific names can stay in Latin script in on-screen labels.

## Visual rules

- Draw shapes through `AA` layers (anti-aliased). For a sun, lava or haze use `sun`/`glow_disc`; keep `F.gdot` (bloom) small, or it washes out the frame.
- Put a `left_shade` behind left-side titles; keep the main subject right of x≈900 on map scenes.
- Keep a new scene's text inside 1920×1080 with 100 px margins, and no more than one kicker + title + subtitle + 2–3 tags on screen at once.
- Animals and people are stylized silhouettes. Never draw copyrighted characters, logos or real people's likenesses.

## Content rules

- Neutral and sourced on politics, religion and conflicts; give the official position only as "according to ..." and say when claims are disputed.
- No song lyrics, no copied text from articles.
- Title and description must match what the video actually says.
