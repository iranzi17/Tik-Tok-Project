# Provider and voice investigation — checked October 25, 2026

No paid calls were made. No credentials detected in environment variables. A connected app is not proof of API entitlement.

* Runway API: https://docs.dev.runwayml.com/api/ and https://docs.dev.runwayml.com/guides/pricing/ list gen4.5 and 12 credits/second, $0.01/credit. Thirty-five generated seconds would be 420 credits / $4.20 before retakes and tax; 70 seconds $8.40. This is an estimate, not an authorized budget. API credits are separate from web subscriptions. Live adapter intentionally unavailable until current schema/account access and expense are approved. No commercial-rights conclusion based solely on pricing.
* Luma documents Ray 2 POST /dream-machine/v1/generations, polling and 9:16 aspect ratio: https://docs.lumalabs.ai/docs/video-generation . Its FAQ permits commercial API outputs: https://docs.lumalabs.ai/docs/faq . Docs now direct developers to a newer Agents API; do not infer old-account availability. No cost estimate verified, so paid generation remains disabled.
* Google's https://ai.google.dev/gemini-api/docs/video confirms the Veo 3.1 preview endpoints shut down October 22, 2026. No stale preview adapter implemented. Migration requires current model and pricing review.
* Pexels permits commercial stock use: https://www.pexels.com/license/ . Per-asset identifiable-person, trademark and endorsement restrictions still apply. Two relevant vintage-TV candidates are logged in asset_rights_manifest.json. Direct public page access returned HTTP 403; no media downloaded. No API key found. The other five scene needs remain unsourced.

## Personal voice

* Official OpenVoice V2 README https://github.com/myshell-ai/OpenVoice says MIT and commercial use allowed, with English, Spanish, French, Chinese, Japanese and Korean native support. Kinyarwanda is not verified. Repository setup uses a separate Python 3.9 environment; checkpoint files plus tone converter and base speech engine are needed. Intel integrated GPU is not CUDA. CPU feasibility/latency not benchmarked on this PC; accent preservation must be auditioned, never promised.
* XTTS-v2 default weights: https://huggingface.co/coqui/XTTS-v2/blob/main/LICENSE.txt explicitly noncommercial, including outputs. Not selected for monetized production. Any separate commercial permission needs evidence.
* F5-TTS https://github.com/SWivid/F5-TTS has MIT code but official pretrained weights under CC-BY-NC. Not selected for commercial output.

At the initial audit no personal reference was supplied. The user has since provided a 61.85-second recording; a local reference has been prepared. See VOICE_SETUP.md for the optional local synthesis implementation and its current review status. src/voice/enrollment.py validates basic duration/rate, normalizes a local private copy and saves settings. This is reference preparation, not a working clone. No sample is uploaded. Listening, SNR/noise evaluation, clipping detection, model enrollment, segmented generation and naturalness assessment remain pending. The VoiceProvider interface explicitly fails until a real implementation is installed and enrolled. No synthetic fallback was generated; import a WAV from a voice whose license permits this use. No robotic substitute has been used.

## OpenAI script assistance

No key was found. Research/script work in this repository was performed in this chat, not by a running backend OpenAI integration. That optional integration remains unimplemented. No OpenAI API charges were incurred by this pipeline.
