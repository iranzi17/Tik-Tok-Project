# Local pilot integration results — 2026-12-05

## Branch and preservation

- Working branch: `feature/kinyarwanda-episode-pilot`.
- Integrated supplied commit: `0c0b4523fb32059d4bbee7d6d7597be9c7a2ea43`.
- Original local revision retained as `codex/pre-kinyarwanda-20261205`.
- Existing untracked `.tmp.driveupload/` left untouched. No main merge or asset deletion.
- All 184 files in the pre-integration media/project snapshot remained hash-identical.
- Documentary voice runtime still imports its original OpenVoice classes with Torch 2.6.0+cpu.
  Neither documentary Python environment received speech-engine dependency changes.
- Integration changes are local working-tree changes, not a new published GitHub revision.

## Execution and checks

- Ruff passes, including the new scripts and adapter. Three original branch lint findings fixed.
- Complete pytest suite with `STUDIO_INTEGRATION=1`: **18 passed** in 207.24 seconds.
  This includes real FFmpeg rendering, imports, retry/cache invalidation and documentary regression tests.
- Additional focused adapter/dashboard rerun: **4 passed**.
- Actual Streamlit server launched at `http://127.0.0.1:8502`; health check returned OK.
- Actual `app.py`, through Streamlit AppTest, created a persisted episode, exported its technical
  pilot and successfully ran the local speech-generation action. No application errors were reported.
- Native browser automation could not capture browser state; the player launcher timed out.
  These failures are not presented as successful browser interaction or playback.
- FFprobe, full decode tests and an inspected frame verify the technical pilot's structure and label.
  Independent video playback review remains outstanding. No review approval was recorded automatically.

## Exact local output paths

Workspace root: `C:\Users\USER\Desktop\TIK TOK PROJECT`.

The technical pilot is:

```text
C:\Users\USER\Desktop\TIK TOK PROJECT\projects\mini_dramas\local-integration-technical-pilot-be9afd4d87\exports\fcbb71863459190a48b3ffe8fa162c4beec947277bd0a78e25ac6ba1d7e917f6\DRY_RUN_NOT_FOR_POSTING.mp4
```

It is **17.04 seconds, 1080×1920, H.264/AAC**, with silent flat-colour placeholders,
English subtitles and a visible `DRY RUN - NO LIP-SYNC` label. It contains no genuine
generated faces, acting or lip-sync. The same export directory holds `english.srt`,
`english.ass`, `caption.txt` and `credits.json`.

Genuine synthesized speech samples and audit files:

```text
C:\Users\USER\Desktop\TIK TOK PROJECT\projects\mini_dramas\tts_benchmark\kinya_flex\Aline_pilot.wav
C:\Users\USER\Desktop\TIK TOK PROJECT\projects\mini_dramas\tts_benchmark\kinya_flex\Aline_alt_pilot.wav
C:\Users\USER\Desktop\TIK TOK PROJECT\projects\mini_dramas\tts_benchmark\kinya_flex\Mugabo_pilot.wav
C:\Users\USER\Desktop\TIK TOK PROJECT\projects\mini_dramas\tts_benchmark\kinya_flex\metrics.json
C:\Users\USER\Desktop\TIK TOK PROJECT\projects\mini_dramas\tts_benchmark\kinya_flex\summary.json
C:\Users\USER\Desktop\TIK TOK PROJECT\projects\mini_dramas\tts_benchmark\kinya_flex\listening_review.csv
C:\Users\USER\Desktop\TIK TOK PROJECT\projects\mini_dramas\tts_benchmark\kinya_flex\listening_feedback.json
```

The CSV lists the exact path and text of all 27 benchmark WAVs. The application action also
created `projects\mini_dramas\local-integration-technical-pilot-be9afd4d87\assets\kinya-flex-A-voice0.wav`
with adjacent `.metrics.json` and `.credits.json` files. This sample was not automatically
imported, approved or used in the silent pilot.

The existing documentary final remains:

```text
C:\Users\USER\Desktop\TIK TOK PROJECT\projects\cosby_show_v2\outputs\cosby_show_v2_final.mp4
```

Local audit directory:

```text
C:\Users\USER\Desktop\TIK TOK PROJECT\.tools\kinyarwanda-integration\
```

It contains before/after preservation manifests, `pytest-final.xml`, application smoke logs,
audio decode checks, model-card snapshots, resolved dependency versions/licences/notices
and `local_execution_report.json`.

## Speech decisions and limits

See [native speech investigation](NATIVE_KINYARWANDA_TTS.md) for model pins, licensing,
CPU measurements and reproducible commands. Kinya-Flex generated all 27 requested cases,
but the user rejected both Aline pilot voices for pronunciation/Kinyarwanda tones.
No numeric pronunciation/MOS score was invented; perceived identity and emotion require
further listening. Fixed-seed repeat equality establishes determinism only.

The Kinya-Flex adapter implements the existing TTS interface in an isolated subprocess.
The application exposes it as an evaluation control and warns about the failed Aline review.
It is not promoted as an approved production voice. Cleared native-speaker recordings remain
the production fallback; actual pilot recordings still need to be supplied/imported.

Mbaza comparison is in progress in a second isolated environment. Wakanda's runtime benchmark
is not completed; its base model's non-commercial restriction and unspecified adaptation/dataset
rights exclude it from monetized production. No benchmark numbers are supplied for an unrun model.

No genuine lip-sync was generated or claimed. Sync's documented audio-driven/commercial
subscription offering is a researched candidate; no hosted job was submitted. Published licence
terms are distinguished from unresolved actor consent, third-voice provenance and missing source
licences. No paid API calls, subscriptions or purchases were made. No longer episode was generated.
