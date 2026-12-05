# Kinyarwanda mini-drama pilot (offline integration candidate)

## Start on Windows

From the existing checkout, inspect `git status --short --branch`. Apply the supplied patch only after `git apply --check` succeeds and create a new branch. Never commit private media or push until authorized. The entire `projects/mini_dramas/` directory is ignored. Existing documentary code and project files are not changed by this patch; only a selector/import is added to `app.py`.

```powershell
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m ruff check .
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m streamlit run app.py --server.address 127.0.0.1
```

Choose Project > New Episode > Generate episode draft. The default flood premise has a curated bilingual script; other briefs get editable hook/script templates, not LLM generation. CSV headers: topic, search phrase, region, date, source link (underscores also accepted). The evidence is stored separately. Save edits before rendering. Dry run is default; click Export episode draft for a silent 17-second labeled technical preview. No paid provider exists and the spending cap is recorded for future integration only.

For an imported-media pilot: save settings with dry run disabled; import cleared WAV/MP3/M4A for audio_a and audio_b, and MP4/MOV for video_a, video_reaction and video_b. Record source, commercial usage permission and AI disclosure. Upload optional face/performance references. Speaker clips must already be lip-synced against the exact audio, long enough to play it without acceleration. The reaction is silent and 3 seconds. Actual combined duration must be 15–20 seconds. The English translation is editable, timing defaults to actual line duration and can be manually overridden. Confirm natural speech, identity, wardrobe, lip-sync, rights and all media before recording manual approval. Dry-run approval is technical only.

Each episode is stored under `projects/mini_dramas/<slug>-<id>/`; `state.json`, `assets/`, `cache/`, and `exports/<content-fingerprint>/` are isolated. Retry one shot without resetting the other shot caches. Export names are `DRY_RUN_NOT_FOR_POSTING.mp4` or `episode_draft.mp4`, `english.srt`, `caption.txt`, `credits.json`. A content or file hash change invalidates approval. No publishing action exists.

## Validation and remaining work

The code was tested in a partial local reconstruction containing the exact fetched shared media and captions helper implementations. Five pytest tests passed; Streamlit test was skipped because Streamlit was unavailable; Ruff was not installed. Full original repository tests, real Windows checkout integration and existing Cosby media byte-for-byte comparison must be run on the original machine. The isolation test used a sentinel. The dry run was decoded successfully and measured 1080x1920, 30 fps, 17.04 s. A separate import test used generated tones and test-pattern video, not human recordings or lip-sync. Character profiles have stable fictional names/wardrobe descriptors; actual reference media is imported per episode, not yet shared through a character library. Adapter protocols are defined, but no TTS or video provider is enabled, and commercial licensing or Kinyarwanda pronunciation has not been verified. General trend-to-script generation and paid-call accounting/authorization are not implemented. Keep live providers disabled until the provider and approved costs are confirmed. Stop at the pilot; no 60–90 second production.
