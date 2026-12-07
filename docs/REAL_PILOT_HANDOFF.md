# Real pilot handoff (offline-first)

Baseline: `0c6c5113c22a56b0d8a28399ddff80c2f6e26b34`. This patch includes the earlier media-binding safeguard. Apply once, not after separately applying that safeguard. The documentary code and assets are untouched. No external provider is enabled.

## First 15–20 second episode

1. Open the mini-drama pilot and save the two dialogue lines. Import cleared fictional portraits (one per actor) under `face_A` and `face_B`, then save each to the reusable actor library. The library stores local versioned copies; applying a saved actor copies its portrait and profile to the current episode. Do not use someone else's likeness without permission.
2. Record two native speakers delivering the saved lines naturally. Import under `audio_a` and `audio_b` or use Pronunciation correction to record a complete corrected line. Confirm permission for production; future training retention is separate and optional. This does not retrain TTS. No third-party sharing is implied by local permission.
3. In settings turn off dry run; adjust silent reaction duration so measured speech lengths plus reaction total 15–20 seconds. Do not stretch speech artificially.
4. In Prepare real video shots, select each shot and download its ZIP. It includes an exact request ID, portrait, approved audio for speaking shots, optional performance reference and generation instructions. Keep each ID. Use an authorized provider only after verifying rights, privacy and spending. The reaction needs movement but no speech. If an external service needs a moving source, generate/import a suitable performance clip first. The package itself is not a provider call.
5. Inspect each generated video and import with the corresponding request ID and rights. Check face consistency, natural motion and audio/lip alignment. A changed recording or visual input requires new footage for the affected shot; a subtitle-only edit does not invalidate speaking footage. The existing general import remains a manual route and depends on a truthful rights/matching-media attestation. Existing non-dry-run media without the new binding fields must be reimported in audio-then-video order.
6. Export episode draft, inspect the complete MP4 and English SRT, then approve manually. No automated posting.

Private assets and corrections are stored below `projects/mini_dramas/`, already ignored by Git. Keep backups private. No paid integration, automatic visual generation or model training is implemented. The handoff requires real portraits, approved recordings, generated moving shots and human review. Unit tests use mocked media inspection; integration fixtures are synthetic, not actual lip-sync.

Candidate for separate human-approved provider evaluation: https://sync.so/docs/models/sync-3 (image and audio input) and https://sync.so/docs/product/how-ai-lip-sync-works. Verify account terms and actual Kinyarwanda performance before use. Pricing and account availability are not enforced by the offline handoff; no automatic upload occurs.
