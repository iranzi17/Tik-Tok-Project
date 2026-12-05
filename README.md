# AI TikTok Video Studio

A complete 33.63-second review cut (stored locally, excluded from this source repository) of **The Cosby Show: Behind the Laughter** is available at `projects/cosby_show_v2/outputs/cosby_show_v2_final.mp4`. It uses five filmed stock sources, four authentic photographs, the creator's approved personal AI voice and licensed music. No synthetic historical footage or original series clips are used. The first cut is READY_FOR_REVIEW; it has not been approved for publication.

## Windows setup

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python studio.py documentary
.\.venv\Scripts\python -m streamlit run app.py --server.address 127.0.0.1
```

The documentary command reuses downloaded assets and existing narration. It does not spend credits or make API calls. The dashboard previews/downloads the MP4, exposes the quality report, and records local approval or rejection. Publishing remains manual.

FFmpeg comes from imageio-ffmpeg; ffprobe uses `.tools/ffprobe.exe`, PATH, an FFPROBE environment override or the static-ffmpeg fallback. A fresh machine may download the tools. Binaries, large media and private voice references are ignored by Git. This PC has an Intel i7-1255U CPU, Intel UHD integrated graphics and about 8 GB RAM. CUDA is not required for the demonstrated pipeline. Allow several GB of storage for tools, model weights, media and intermediate renders.

## Deliverables

Under `projects/cosby_show_v2/outputs/`:

- `cosby_show_v2_final.mp4`: 1080x1920, 30 fps, H.264/yuv420p, 48 kHz stereo AAC, faststart, 33.633333 seconds.
- `cosby_show_v2_narration.wav` and `.mp3`: separate synthetic personal narration; 33.619063 seconds.
- `cosby_show_v2_subtitles.srt` and `.ass`: phrase captions based on actual generated audio sample counts.
- `cosby_show_v2_storyboard.json`, `cosby_show_v2_quality_report.json`, `asset_rights_manifest.json`.
- `CREDITS.md` and `tiktok_caption_with_credits.txt`: retain the required credits/license links when posting.
- `review_contact_sheet.png` and extracted frame PNGs for visual inspection.

Full source claims and URLs are in `projects/cosby_show_v2/sources/research_sources.json`. Asset URLs, authors, licenses, changes and SHA256 hashes are in the rights manifest. The Warner photograph retains CC BY-SA 2.0; it is displayed intact as an inset and retains its license separately from the other components. Portraits have not been turned into synthetic historical video. The contemporary Brooklyn/store clip and a tiny 1970 Cosby portrait were downloaded and rejected for this cut.

## Personal voice

See [VOICE_SETUP.md](docs/VOICE_SETUP.md). The user supplied an own-voice sample and approved a generated test. Local OpenVoice V1 English base speech plus V2 tone conversion produces reusable synthetic narration on CPU. Private reference audio, embeddings and settings remain local under `assets/voice_samples/personal/`; they are not committed or uploaded. The isolated environment is `.venv-voice`.

```powershell
.\.venv-voice\Scripts\python -X utf8 src/voice/documentary_batch.py projects/cosby_show_v2/script/narration_plan.json
.\.venv\Scripts\python -m src.voice.assemble_narration projects/cosby_show_v2/audio/narration_chunks.json
```

Speech chunks are cached and caption boundaries use their measured sample counts, with explicit pauses. Names need pronunciation handling; unknown dictionary words fail clearly. Full word-level forced alignment is not implemented. The initial personal voice sample is approved; full documentary pronunciation and subjective mix review remain pending.

## Tests and technical validation

```powershell
.\.venv\Scripts\python -m ruff check .
.\.venv\Scripts\python -m pytest -q
$env:STUDIO_INTEGRATION='1'
.\.venv\Scripts\python -m pytest -q
```

Latest local run: nine tests passed with the real seven-scene FFmpeg integration enabled. Ordinary CI skips this opt-in media test and uses no paid services or cloning weights. The GitHub Actions workflow runs lint and ordinary tests on pushes and pull requests. See the repository Actions tab for the latest hosted result.

The final MP4 passed ffprobe checks and a full decode. Analysis measured -15.9 integrated LUFS and -3.2 dBFS true peak, without black/freeze/long-silence flags. Extracted frames were visually reviewed. These are technical checks, not proof that every editorial dimension reaches 8/10; the report explains remaining generic-footage and listening-review limitations.

The separate `studio.py smoke` command creates labeled procedural test patterns and tones. They are separate from the actual documentary and are never presented as cinematic production footage.

## Other providers and project reuse

`VideoProvider` and `ImportedVideo` isolate footage acquisition and enforce clearance fields. The generic `studio.py render --manifest ...` path remains available for seven prepared scene clips, cleared narration/music and reviewed phrase captions. The sourced documentary uses `src/rendering/editorial.py` for portrait insets and the three-shot history section. No paid video adapter is enabled. [PROVIDERS.md](docs/PROVIDERS.md) records availability/licensing findings and unavailable integrations. OpenAI backend script assistance, automatic online research and FastAPI services remain unimplemented. No TikTok publishing automation exists.

Source repository: https://github.com/iranzi17/Tik-Tok-Project . Generated videos/audio, licensed media, model weights, voice references and private settings are intentionally kept outside Git. External service charges for the delivered cut: $0.

## Fresh checkout

```powershell
git clone https://github.com/iranzi17/Tik-Tok-Project.git
cd Tik-Tok-Project
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m pytest -q
```

The code, research, storyboard, captions, rights manifest and review reports are included. The finished MP4, narration, licensed media, model binaries and personal voice profile remain local. Rendering the existing cut requires restoring those local files; the dashboard and ordinary tests work without them. Source URLs and SHA256 hashes for the licensed assets are recorded in the project rights manifest. Never commit voice recordings or embeddings to this public repository.
