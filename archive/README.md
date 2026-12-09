# Archive: code of the earlier videos

Reference only. These scripts were written one video at a time in a cloud workspace and still contain absolute paths such as `/home/claude/...` and `/usr/share/fonts/...`. They do not run as they are. Their reusable parts already live in `vengine/`. Read them when a new video needs something they did, then port it into `vengine/` with paths from `vengine/paths.py`.

| Folder | Video | Notes |
|---|---|---|
| `indias_great_journey_part1/` | India's Great Journey (5:13, English narration) | Globe engine origin (`globe.py`, `tracks.py`), scene code in `video.py`: Pangaea, breakup, Deccan, Tethys cross-section (`xsection`), Everest. `pad.py` = music. |
| `part1_narration/` | Narration for Part 1 | Kokoro, segment timing (`durations.json`). |
| `after_the_collision_original/` | After the Collision (EN 5:13, HI 5:44) | Pre-package version of `projects/after_the_collision`. `script_hi_v1.py` = first Hindi script (replaced: choppy, too many commas). |
| `hindi_voice_setup/` | – | How the AI4Bharat Hindi voice was installed and first run (`say.py`, `tts_hi2.py`). |
| `vedas_and_cosmos/` | The Vedas and the Cosmos (4:58, English) | Origin of `vengine/core.py` (bloom, starfield, Cinzel/Cormorant fonts). |
| `pahalgam_to_sindoor_en/` | Pahalgam to Sindoor (5:33, English, neutral) | `mapviz.py`: flat map with camera moves, LoC, markers, clocks, date cards. |
| `pahalgam_to_sindoor_hi/` | Pahalgam se Operation Sindoor (6:14, Hindi, India's official account) | India-POV borders from Natural Earth 10m `ne_10m_admin_0_countries_ind` (needs `pyshp`). Hindi uses Kokoro `hm_omega`, now replaced by AI4Bharat. |
| `south_delhi_night_drive/` | South Delhi Night Drive (60 s) | Pseudo-3D road drive with a minimap HUD. |
| `linkedin_explainers_and_satire/` | MJE and BSR automation explainers (4:5, LinkedIn), The Karaoke Files (fictional satire) | Flat motion-graphics style. |
