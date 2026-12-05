# Local personal voice test

This optional module runs on CPU in a separate Python 3.12 environment. It uses the official OpenVoice V1 English base TTS and official V2 tone converter. Mixing those components is an experimental local configuration, not a claim of matching the official V2 MeloTTS demo. Accent preservation, speaker likeness, pronunciation and naturalness require listening review.

## Privacy and authorization

Only the user's supplied recording is used. The original is unchanged. Prepared reference, embeddings, settings and test outputs live under assets/voice_samples/personal, which Git ignores. No reference or embedding is sent to a remote service. Internet requests download public code, model files and packages only. Generated files are labeled synthetic. No paid API is used.

## Setup

```powershell
python -m venv .venv-voice
.\.venv-voice\Scripts\python -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu
.\.venv-voice\Scripts\python -m pip install -r requirements-voice.txt
```

Official source: https://github.com/myshell-ai/OpenVoice (MIT). Official checkpoints: https://huggingface.co/myshell-ai/OpenVoice and https://huggingface.co/myshell-ai/OpenVoiceV2 . Upstream documents commercial permission: https://github.com/myshell-ai/OpenVoice#license . No Kinyarwanda support is claimed.

Source code is extracted to .tools/openvoice/OpenVoice-main. Models are stored as .tools/openvoice/base.pth, base_config.json, converter.pth and converter_config.json. Local download_manifest.json records sizes and SHA256 hashes. The setup uses modern librosa/numpy instead of upstream's Python 3.9 dependency pins, and bypasses the optional CUDA Whisper/VAD helper by invoking the documented converter.extract_se on a locally prepared 24-second sample. Audio watermark embedding is disabled because optional wavmark is not installed; generated filenames and sidecars identify synthetic audio.

## Generate a test

```powershell
.\.venv-voice\Scripts\python -X utf8 src/voice/openvoice_local.py --text "Every familiar story has another side. This is a short test of my documentary narration." --reference assets/voice_samples/personal/cloning_reference.wav --output assets/voice_samples/personal/personal_voice_test.wav --own-voice-consent
```

The first run caches a private speaker embedding keyed to the reference's SHA256. This is zero-shot conditioning, not training a new model. Never copy that embedding into Git. CPU inference limits PyTorch to two threads. WAV output is accompanied by a JSON sidecar containing measured runtime and explicit pending listening assessments.

The main environment can use src.voice.provider.OpenVoiceProvider().synthesize(text, output, speed=1.0), which calls the isolated environment and also exports MP3. Speed is controlled in the base speech model (0.7â€“1.3); sentence splitting/short pauses use OpenVoice's base engine. User-selected expressive pause controls are not yet implemented. No sample should be accepted for the documentary until the user reviews likeness and accent.

Pocket TTS was also investigated: https://github.com/kyutai-labs/pocket-tts and https://huggingface.co/kyutai/pocket-tts . Its cloning model is gated behind Hugging Face access and information-sharing acceptance; no access was assumed and no private reference was uploaded.

## Verified local result

The supplied own-voice reference produced personal_voice_test.wav and .mp3 under assets/voice_samples/personal. Actual duration: 5.340590 seconds, mono PCM16 WAV at 22050 Hz, measured sample peak -10.89 dBFS. Generation took 39.34 seconds on CPU, including model setup/reference extraction. WAV full decode passed. This validates actual synthesis and file integrity, not speaker likeness, accent preservation or naturalness. Those remain pending listening review. No service cost; no voice upload.

Compatibility fixes: subprocess runs with Python -X utf8 to print phonetics on Windows. A local subclass initializes the converter without wavmark because the upstream enable_watermark keyword is incorrectly passed into its base constructor. No upstream model/source files were modified. The models passed SHA256 checks against their Hugging Face linked-file hashes; source URLs and hashes are in voice_model_sources.json. The isolated environment passes pip check.

## Approved voice and documentary narration

The user approved the personal voice sample. Approval is saved in private settings and preserved across synthesis. The Cosby documentary narration is generated: 33.619063 seconds, normalized audio measured -16.3 LUFS integrated and -1.5 dBFS true peak. WAV and MP3 are in projects/cosby_show_v2/audio. SRT and ASS are in the project's subtitles folder.

Production commands:
```powershell
.\.venv-voice\Scripts\python -X utf8 src/voice/documentary_batch.py projects/cosby_show_v2/script/narration_plan.json
.\.venv\Scripts\python -m src.voice.assemble_narration projects/cosby_show_v2/audio/narration_chunks.json
```
The batch caches short phrase audio, reuses the private voice embedding and rejects unknown phonetic-dictionary words. Phylicia and Keshia have explicit phonetic handling; spoken years are expanded without hyphens. Caption spelling remains canonical. Phrase boundaries derive from the actual WAV sample counts plus explicit 60/180ms pauses; they are not script-length estimates. Full-script listening review remains pending, distinct from the approved voice identity. No video is claimed from this audio-only milestone.
