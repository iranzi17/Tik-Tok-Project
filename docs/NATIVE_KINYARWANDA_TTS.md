# Native Kinyarwanda speech evaluation

This work extends `feature/kinyarwanda-episode-pilot`. It does not change the documentary
voice environment or enable paid providers. Generated speech and silent video placeholders
are different deliverables. No pronunciation or lip-sync approval follows from passing tests.

**Listening decision (2026-12-05):** the user rejected both Aline voices as not ready,
specifically because of pronunciation or Kinyarwanda tones. Neither has production approval.
There is no explicit verdict on Mugabo yet. Native-speaker recordings remain the production
fallback. The adapter stays available for evaluation; technical inference success is not
speech-quality validation. No arbitrary speed adjustment is presented as a pronunciation fix.

## Reproduce the isolated Kinya-Flex setup (Windows, Python 3.12)

```powershell
python -m venv .venv-kinyarwanda
.\.venv-kinyarwanda\Scripts\python -m pip install torch==2.7.1 torchaudio==2.7.1 --index-url https://download.pytorch.org/whl/cpu
.\.venv-kinyarwanda\Scripts\python -m pip install -r requirements-kinyarwanda.txt
.\.venv\Scripts\python -m scripts.setup_kinya_flex
.\.venv\Scripts\python -m scripts.benchmark_kinyarwanda
```

Downloads are free public model/source files, not hosted inference calls. The setup pins
DeepKIN commit `c28db6bfb6b80666583717c87e8edaa2a8f384d5` and model revision
`b4442362fba265bfa4da47420b405d78e5239a99`. Checkpoint size: 1,111,271,099 bytes;
expected SHA256: `e7fcd3d65046405a327a8d1ec73e7b66209eec903ba5219aaf6afc2a4ba8b041`.
Models, isolated environments and generated media stay outside Git.

The worker uses the upstream inference architecture and strict tensor-state loading,
`weights_only=True`, memory mapping, the published normalized tokenization with blank
insertion, noise scale 0.667 and speed 1.0. It omits training discriminators and optimizers.
It does not replace missing inference operations with stubs. CPU inference uses four threads.

## Model and licence review

| Candidate | Published conditions | Production decision |
| --- | --- | --- |
| [C4IR-RW/Kinya-Flex](https://huggingface.co/C4IR-RW/kinya-flex-tts) | CC BY 4.0; attribute C4IR Rwanda and KiNLP. Three speaker IDs: female 0/1, male 2. [DeepKIN implementation](https://github.com/c4ir-rw/ac-ai-models/tree/c28db6bfb6b80666583717c87e8edaa2a8f384d5/DeepKIN-AgAI) is MIT, copyright KINLP R&D Ltd. | Preferred local evaluation candidate; listening review still required. Published copyright licences permit commercial use with notices/attribution. |
| [Mbaza model](https://huggingface.co/mbazaNLP/kinyarwanda-tts-model) | Card states Mozilla Public License 2.0. [Dataset](https://huggingface.co/datasets/mbazaNLP/kinyarwanda-tts-dataset) is CC BY 4.0, a single female actor, 3,992 clips; data access requires accepting publisher conditions. FastPitch + WaveGlow weights total about 1.61 GB. | Not a two-character voice solution. No male voice documented. Runtime and underlying checkpoint provenance need separate validation. Card reports tonal limitations; its MOS 3/5 is the publisher's result, not our listening score. |
| [WakandaAI XTTS adaptation](https://huggingface.co/WakandaAI/xtts-v2-kinyarwanda) | No explicit adaptation licence in card. Derived from Coqui XTTS v2; [base CPML](https://huggingface.co/coqui/XTTS-v2/blob/main/LICENSE.txt) restricts model and outputs to non-commercial use. Card identifies Common Voice but not its precise release/subset or speaker consents. Patched TTS implementation required. | Excluded from monetized production without an applicable separate commercial licence and adaptation rights. Bundled reference voice is not automatically cleared for cloning. |

[Kinya-Flex's dataset](https://huggingface.co/datasets/C4IR-RW/kinya-ag-tts) is published
under CC BY 4.0, with the same attribution. Its card describes two actors while the model
describes three speaker IDs. The public cards do not establish the third voice's provenance
or provide individual performer releases. This is a remaining rights/provenance question,
not evidence of a non-commercial restriction. Do not describe it as fully independently cleared.

CC BY 4.0 requires credit, a licence link and indication of modifications when applicable;
it does not independently grant personality/publicity rights. MIT/BSD dependency notices
must accompany redistributed software. MPL file-level source obligations apply if modified
covered source is distributed; MPL is not a non-commercial licence.

The Mbaza reference server pins Python 3.8-era Torch 1.10.2 / NumPy 1.21 / SciPy 1.8.
Those pins do not install unchanged on this Python 3.12 environment. Its server repository
does not expose a top-level licence in the inspected tree. NVIDIA's
[WaveGlow code licence](https://github.com/NVIDIA/waveglow/blob/master/LICENSE) is BSD-3-Clause;
that alone does not independently establish every redistributed checkpoint's provenance.
Do not install that legacy server into either documentary environment.

The local comparison instead uses a separate `.venv-mbaza`, reading the new native CPU
dependencies through a `.pth` file and installing its additional dependencies locally.
It does not alter `.venv`, `.venv-voice` or `.venv-kinyarwanda` packages. NVIDIA FastPitch
source is pinned to `a43ffd01cb002b23a98c97c3c5a231e24a57fa71`; publisher text overrides
are pinned to Mbaza server commit `161c350f7621e7cfcc915db807c0bffab97bf1e8`.
The source contains both BSD and Apache-2.0 notices, which are retained in the cache.
Two cached-source `librosa.util.pad_center` calls use the modern keyword-only `size=`
argument; no inference operations are stubbed. FastPitch weights loaded with strict
matching of all keys. The benchmark follows the reference frontend, pace 0.8, EMA weights
when present, WaveGlow sigma 0.9 and denoiser strength 0.01. PCM export uses a 0.98 peak
ceiling instead of the reference's potentially overflowing integer conversion.

Reproduce the separate comparison setup:

```powershell
python -m venv .venv-mbaza
$nativePackages = (Resolve-Path .venv-kinyarwanda/Lib/site-packages).Path
Set-Content .venv-mbaza/Lib/site-packages/native_benchmark_base.pth $nativePackages
.\.venv-mbaza\Scripts\python -m pip install -r requirements-mbaza-eval.txt
.\.venv\Scripts\python -m scripts.setup_mbaza_eval
.\.venv-mbaza\Scripts\python -m scripts.benchmark_mbaza
```

This is a research comparison, not a cleared production provider. The pinned model SHA256
values and download sizes are in `scripts/setup_mbaza_eval.py`. No gated dataset download
or data-sharing agreement was accepted during this work. Wakanda's model file alone is
5,625,114,005 bytes; its runtime benchmark is not completed and no timing/memory/quality
results are invented. Its configuration does include `rw`, but that does not remove the
base model's non-commercial restriction or resolve the unspecified Common Voice release.

## Application use and review

Select an episode, open **Native Kinyarwanda speech (local evaluation)**, select the
character/voice and generate a sample. `KinyaFlexTTS.synthesize(dialogue, character,
destination)` implements the existing replaceable TTS protocol through a subprocess.
Heavy inference dependencies never load into Streamlit's interpreter. Native-speaker
recordings remain available through the existing audio importer.

Samples are evaluation audio until listened to and imported with their attribution.
The model has speaker conditioning, not an explicit happiness/anger/sadness control.
Emotion cases test text and punctuation; emotion labels cannot guarantee performance.
Importing audio does not generate lips or certify alignment. The silent technical pilot
remains marked `DRY_RUN_NOT_FOR_POSTING`.

## Benchmark method

The benchmark generates both pilot lines, seven conversational/emotional/pause cases,
and a repeated pilot at seed 42 for all three voices (27 WAV files). Output directory:
`projects/mini_dramas/tts_benchmark/kinya_flex/`. `metrics.json` records model load time,
per-sample wall-clock generation time, output duration and sampled process RSS peak
(50 ms sampling, including load). Generation time excludes model load and WAV writing.
Real-time factor is generation seconds divided by audio seconds. These are CPU results,
not GPU forecasts. Repeated waveform equality tests determinism, not perceived identity.

Measured Kinya-Flex run on this Intel i7-1255U CPU, four inference threads:

| Voice | Generated samples | Audio seconds | Generation seconds | Real-time factor |
| --- | ---: | ---: | ---: | ---: |
| Aline, female 0 | 9 | 29.899 | 26.649 | 0.891 |
| Aline alternative, female 1 | 9 | 26.805 | 20.436 | 0.762 |
| Mugabo, male 2 | 9 | 26.635 | 21.529 | 0.808 |

Model load: 22.281 seconds; sampled peak process RSS: 594.863 MiB. This is a shared desktop,
not a dedicated benchmark host. Seeded pilot repeats were byte-identical for each voice.
All 27 PCM WAV exports decoded as mono 24 kHz, non-silent, with no full-scale clipped samples.
One raw male waveform marginally exceeded 1.0; export now applies attenuation only when
needed to keep the peak at or below 0.98. Raw signal metrics and the applied gain are retained.
The female and male voices have different levels; this is not dialogue loudness mastering.

The pilot dialogue lasts 5.344 seconds (female 0) and 4.299 seconds (male 2). With the default
three-second reaction, this is below the imported workflow's 15-second minimum. Do not
claim that these speech samples are already a finished 15–20-second episode. Natural
performance/timing must be reviewed; the existing silent technical pilot remains 17.04 seconds.

Pronunciation, tone, perceived emotion, natural pauses and cross-line voice consistency
require a native speaker's listening scores. An RMS/clipping check or successful WAV decode
does not replace that review. No lip-sync quality measurement is possible without genuine
generated or imported talking footage and playback.

Installed dependency inventory and complete notice snapshots are saved locally in
`.tools/kinyarwanda-integration/native_dependency_licenses.json` and `dependency_notices/`.
The CPU stack includes BSD, MIT, PSF and Apache-licensed packages. SoundFile's bundled
libsndfile uses LGPL 2.1; NumPy/SciPy wheels also carry bundled runtime notices and compiler
runtime exceptions. These are not non-commercial licences, but redistribution requires
preserving applicable notices and fulfilling library/source/relinking requirements. No
blanket claim that every dependency is MIT or BSD is intended. The isolated environment's
resolved versions are in `requirements-native-lock.txt` beside those audit files.

## Audio-driven lip-sync candidates (research only)

[Sync's official language guidance](https://support.sync.so/articles/4079312867-what-languages-does-sync-support-for-lip-syncing)
describes audio-driven, language-agnostic lip-sync. Its
[commercial-rights guidance](https://support.sync.so/articles/2618163041-commercial-usage-rights-across-sync-so-subscription-plans)
covers paid subscription tiers; its [billing documentation](https://sync.so/docs/product/billing)
charges by generated frames. Process Aline and Mugabo separately, as the publisher recommends
for [two-person dialogue](https://support.sync.so/articles/5077624656-how-do-i-lip-sync-a-video-with-multiple-speakers-or-a-two-person-dialogue).
Actual Kinyarwanda performance is untested here. No account was charged or generation submitted.

[HeyGen terms](https://www.heygen.com/terms) grant commercial output rights under specified
paid plans, with voice-consent and other conditions. Free-plan rights differ. It is a secondary
provider candidate, not a validated local engine. Neither candidate is configured for automatic
spending. Existing cleared recordings plus externally reviewed footage remain the fallback.
