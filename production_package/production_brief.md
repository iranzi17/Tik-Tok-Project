# AI TikTok Video Studio — Quality-first proof of concept V2

**Topic:** The Cosby Show: Behind the Laughter (Part 1 of a possible series)\
**Status:** Production-ready plan, **NOT** a rendered or approved MP4.\
**Prepared:** 2026-10-25\
**Duration:** 30–35s; narration at a measured, natural pace determines exact cut.\
**Format:** Vertical 9:16. Shoot/source at 720x1280 minimum; master at 1080x1920 if source fidelity allows.\
**Concept:** One 30-second narrative arc, not an exhaustive cast roster. Use authentic licensed portraits for named people, dramatic live-action/AI-produced moving B-roll for atmosphere, and no fabricated archival images.

## Core creative rule
The first film failed because static retro graphics were treated as cinematic footage. V2 must have actual on-screen motion (real stock film or generated video) for most of the duration. Documentary fact anchors must use authentic properly cleared images or footage. AI re-creations must never be presented as genuine footage from the 1980s or of real cast members.

## Narration

How did one sitcom dominate American television? From 1984, The Cosby Show turned the Huxtables into household names and topped the ratings for five straight seasons. Today, Phylicia Rashad is directing major theater productions. Keshia Knight Pulliam continues working in entertainment. Tragically, Malcolm-Jamal Warner, who played Theo, died in July 2025. And controversy around Bill Cosby has transformed how many people view the show's legacy. This is the story behind the laughter.

## Technical and quality gates

- Generate 5–6 distinct 4–6 second moving clips in a cinematic consistent visual style. Absolutely no static text-card montage.
- For named people, use authentic photos with legal attribution/reuse checked; photo overlays should be small, purposeful editorial anchors.
- One dominant soundscape, no music vocals; mix narration clearly above music; target -14 to -16 integrated LUFS (check final audio and true peaks).
- Caption each phrase (not every single word in giant moving type), retime the provided rough SRT to the **real recorded audio**. Keep TikTok UI safe-zone margins.
- Avoid making AI-generated actors appear to be the original Cosby Show cast. AI footage may depict anonymous settings only.
- Historical framing must acknowledge Bill Cosby's controversies; do not imply his misconduct erases all other cast members' achievements.
- Film is not approved until editorial, legal, audio and visual QA are all passed.

## Essential verified facts and links

1. The Cosby Show ran 1984–1992. Five consecutive seasons topped the Nielsen rankings (1985–1990, with 1989–90 tied with Roseanne). https://www.latimes.com/archives/la-xpm-1990-04-17-ca-1470-story.html and https://en.wikipedia.org/wiki/The_Cosby_Show
2. Malcolm-Jamal Warner died July 20, 2025; Associated Press confirmation: https://apnews.com/article/330d6643dcb2cd038a3fe5a9cc8abb70
3. Phylicia Rashad is directing *Purpose* at Geffen Playhouse, with previews scheduled November 11, 2026: https://www.geffenplayhouse.org/press-releases/rehearsals-begin-for-los-angeles-premiere-of-purpose-at-geffen-playhouse/
4. Wider cast background: https://people.com/the-cosby-show-cast-where-are-they-now-11776021
5. Keshia Knight Pulliam Commons photo (2015), CC BY 2.0, credit Paula R. Lively: https://commons.wikimedia.org/wiki/File:Keshia_Knight_Pulliam.jpg
6. Malcolm-Jamal Warner Commons photo (2007), CC BY-SA 2.0, credit Sean Coon. **ShareAlike requires a license strategy**: https://commons.wikimedia.org/wiki/File:Malcolm-Jamal_Warner.jpg
7. Phylicia Rashad recent Commons portrait (2025). **Verify license, author and attribution** before reuse: https://commons.wikimedia.org/wiki/File:PhyliciaRashad-byPhilipRomano.jpg
8. 1985 *The Cosby Show* cast publicity photo at Getty is RIGHTS-MANAGED. It is **not** free for our pilot: https://www.gettyimages.co.uk/detail/news-photo/cast-portrait-of-cosby-show-for-the-1984-85-season-lisa-news-photo/73907276

## Example prompts for video generation

**Clip A — 1980s living room / opening:** Photorealistic live-action cinema. Tight macro shot of a vintage cathode-ray television powering on in a dim late-1980s apartment. Soft tungsten lamplight, textured shadows, realistic dust motes, slow handheld dolly-in, authentic film grain. Slightly suspenseful but nostalgic. Continuous purposeful subject and camera movement. Vertical 9:16. No text, no logos, no actors resembling real people, no TV-program images.

**Clip B — Brooklyn exterior:** Filmic neighborhood brownstone exterior inspired by New York City in the 1980s, light evening rain, pedestrians passing, moving taxi reflection, smooth lateral tracking movement, rich cinematic contrast and practical lighting. No signs, brands, cast likenesses or media references. Vertical 9:16. Historical recreation—not archival.

**Clip C — theater:** Cinematic backstage theater tracking shot: curtain moves, warm stage practicals switch on, shadowy anonymous silhouettes prepare, smooth camera move from backstage to footlights. Highly realistic motion, no celebrity likenesses. Vertical 9:16.

**Clip D — ending:** Dim vintage television and empty room, purposeful slow dolly-out as screen light fades, restrained mood, tasteful film grain, silent contemplative finish. Vertical 9:16, no logos, no text.

## Provider notes (verified 2026-10-25)

- Runway Gen-4.5: image-to-video supports 9:16, 2–10s at 720p; costs 12 credits/s. Four 5s clips cost 240 credits *before* discarded takes, edits or voice.
  https://help.runwayml.com/hc/en-us/articles/46974685288467-Creating-with-Gen-4-5
- Runway Pro includes custom voice creation for your own voice, 50 credits to create, with rights consent.
  https://help.runwayml.com/hc/en-us/articles/24388305544083-Creating-a-custom-voice
- F5-TTS software MIT but official pretrained model weights CC-BY-NC. Do not use official weights for monetized videos.
  https://github.com/SWivid/F5-TTS
- Google Veo 3.1 Gemini API preview endpoints retired Oct 22 2026; use a currently supported API instead.
  https://ai.google.dev/gemini-api/docs/video

## Rendering only after media clearance

Deliverable requires: approved narrator WAV, 5–6 downloadable moving source MP4s, cleared authentic archival imagery, royalty-free soundtrack/sound effects with commercial scope, and signed asset/attribution log. FFmpeg assembly should only occur after these are verified. Do not create an imitation documentary from placeholders and call it a quality test.
