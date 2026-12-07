"""Streamlit extension; the original documentary page remains the default."""
import subprocess
from pathlib import Path

import streamlit as st

from src.episodes import core, production
from src.episodes.native_tts import KinyaFlexTTS


def project_selector(root: Path) -> bool:
    folder = root / "projects" / "mini_dramas"
    episodes = sorted(p for p in folder.glob("*/state.json"))
    options = ["Cosby documentary", "New Episode"] + [p.parent.name for p in episodes]
    pending = st.session_state.pop("episode_pending", None)
    if pending in options:
        st.session_state["studio_project"] = pending
    choice = st.sidebar.selectbox("Project", options, key="studio_project")
    if choice == options[0]:
        return False
    st.title("Kinyarwanda Mini-Drama Studio")
    st.caption("Original fictional stories • manual posting only • no paid providers enabled")
    if choice == "New Episode":
        trends = []
        csv_file = st.file_uploader("Google Sheets trend CSV (optional)", type=["csv"])
        if csv_file:
            try:
                trends = core.read_trends(csv_file.getvalue())
            except (ValueError, UnicodeError) as error:
                st.error(str(error))
                return True
        trend = None
        if trends:
            index = st.selectbox("Select trend", range(len(trends)), format_func=lambda i: trends[i]["topic"])
            trend = trends[index]
            st.json(trend)
        with st.form("new_episode"):
            title = st.text_input("Episode title", "Where did the water go?")
            brief = st.text_area("Fictional premise / pasted brief", trend["topic"] if trend else core.PILOT)
            if st.form_submit_button("Generate episode draft"):
                if not title.strip() or not brief.strip():
                    st.error("Enter a title and premise")
                else:
                    created = core.create(folder, title.strip(), brief.strip(), trend)
                    st.session_state["episode_pending"] = created.name
                    st.rerun()
        st.info("The offline generator includes a curated flood pilot. Other premises open editable templates; "
                "general AI script generation is not enabled.")
        return True
    episode(folder / choice)
    return True


def episode(folder):
    state = core.load(folder)
    key = folder.name
    st.header(state["title"])
    st.caption(str(folder))
    if state["trend_evidence"]:
        with st.expander("Trend evidence (not fictional facts)"):
            st.json(state["trend_evidence"])
    with st.form(key + "_script"):
        hooks = [st.text_input(f"Opening hook {i+1}", value) for i, value in enumerate(state["hooks"])]
        lines = []
        for line in state["dialogue"]:
            speaker = line["speaker"]
            st.markdown(f"**{state['characters'][speaker]['name']} ({speaker})**")
            lines.append({"speaker": speaker, "rw": st.text_area("Kinyarwanda", line["rw"], key=key+speaker+"rw"),
                          "en": st.text_area("English subtitle", line["en"], key=key+speaker+"en"),
                          "emotion": st.text_input("Emotion", line["emotion"], key=key+speaker+"emotion")})
        caption = st.text_area("TikTok caption", state["caption"])
        keywords = st.text_input("Keywords", state["keywords"])
        if st.form_submit_button("Save script and caption"):
            state.update(hooks=hooks, dialogue=lines, caption=caption, keywords=keywords)
            core.save(folder, state)
            st.success("Saved; previous approval is checked against current content.")
    with st.expander("Recurring character profiles and shot list"):
        st.json(state["characters"])
        st.json(state["shots"])
        st.caption("Import cleared face references for each character. Identity and wardrobe consistency "
                   "must be checked by a human; no live character generator is configured.")
    with st.expander("Reusable digital actors"):
        actor = st.selectbox("Library character", ["A", "B"], key=key+"library_actor")
        face = state["assets"].get("face_" + actor)
        if face and (folder / face["path"]).is_file():
            st.image(str(folder / face["path"]), width=180)
        st.caption("Import a cleared fictional portrait below, then save it for future episodes.")
        if st.button("Save current portrait to library", disabled=not face, key=key+"library_save"):
            try:
                production.save_actor(folder, state, actor)
                st.success("Actor saved privately on this computer.")
            except (ValueError, OSError, KeyError) as error:
                st.error(str(error))
        pointer = folder.parent / "character_library" / actor / "current.json"
        if st.button("Use saved actor in this episode", disabled=not pointer.exists(), key=key+"library_use"):
            try:
                production.use_actor(folder, state, actor)
                st.rerun()
            except (ValueError, OSError, KeyError) as error:
                st.error(str(error))
    with st.form(key + "_settings"):
        dry = st.checkbox("Dry run (silent technical placeholders; not for posting)", state["dry_run"])
        cap = st.number_input("Spending cap (USD)", min_value=0.0, value=float(state["spending_cap_usd"]))
        reaction = st.number_input("Silent reaction length (seconds)", min_value=1.0, max_value=8.0,
                                   value=float(state["shots"]["reaction"]["seconds"]))
        if st.form_submit_button("Save settings"):
            state["shots"]["reaction"]["seconds"] = reaction
            state.update(dry_run=dry, spending_cap_usd=cap)
            core.save(folder, state)
    st.caption("Provider: local FFmpeg/imports • estimated and actual external spend: $0.00 • paid calls disabled")
    with st.expander("Native Kinyarwanda speech (local evaluation)"):
        engine = KinyaFlexTTS(Path(__file__).resolve().parents[2])
        st.caption("Kinya-Flex • C4IR Rwanda and KiNLP • CC BY 4.0. "
                   "Generated speech requires listening review. Emotion labels do not directly control this model.")
        st.warning("Evaluation only: the current Aline samples failed pronunciation/tone review. "
                   "Use native-speaker recordings for production until a voice passes review.")
        st.info("Native-speaker recordings remain available through Import cleared audio below.")
        speaker = st.selectbox("Character for speech sample", ["A", "B"],
                               format_func=lambda s: state["characters"][s]["name"], key=key+"tts_character")
        voices = [0, 1] if speaker == "A" else [2]
        voice = st.selectbox("Voice", voices, format_func=lambda s: ["Female 1", "Female 2", "Male"][s],
                             key=key+speaker+"tts_voice")
        if not engine.available():
            st.caption("The isolated local engine is not installed yet.")
        if st.button("Generate local speech sample", disabled=not engine.available(), key=key+"tts_generate"):
            try:
                line = next(line for line in state["dialogue"] if line["speaker"] == speaker)
                character = dict(state["characters"][speaker], tts_speaker_id=voice)
                destination = folder / "assets" / f"kinya-flex-{speaker}-voice{voice}.wav"
                with st.spinner("Generating on this computer; no API charges"):
                    engine.synthesize(line, character, destination)
                st.session_state[key+"tts_preview"] = str(destination)
            except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
                st.error(str(error))
        preview = st.session_state.get(key+"tts_preview")
        if preview and Path(preview).is_file():
            st.audio(preview)
            st.caption("Evaluation sample only. Listen before importing it as episode audio; "
                       "this does not create or verify lip-sync.")
    with st.expander("Import cleared audio, face references, performance and footage", expanded=not state["dry_run"]):
        role = st.selectbox("Asset role", ["audio_a", "audio_b", "video_a", "video_reaction", "video_b",
                                          "face_A", "face_B", "performance_A", "performance_B"], key=key+"role")
        file = st.file_uploader("Local file", type=["wav", "mp3", "m4a", "mp4", "mov", "png", "jpg", "jpeg"],
                                key=key+"file"+role)
        source = st.text_input("Source / creator / reference link", key=key+"source"+role)
        rights = st.text_input("Usage rights and license", key=key+"rights"+role)
        ai = st.checkbox("AI-generated or modified", key=key+"ai"+role)
        clearance_label = ("I have permission and reviewed footage against current dialogue and visual references"
                           if role.startswith("video_") else "I have permission for this use")
        clearance = st.checkbox(clearance_label, key=key+"clear"+role)
        if st.button("Save asset", disabled=file is None, key=key+"save"+role):
            try:
                core.import_asset(folder, state, role, file.name, file.getvalue(), source, rights, ai, clearance)
                st.success("Local asset saved. Review current output after changes.")
            except (ValueError, RuntimeError, OSError) as error:
                st.error(str(error))
        for asset_role, asset in state["assets"].items():
            st.caption(asset_role + " • " + asset["rights"])
    with st.expander("Pronunciation correction — native recording"):
        correction_shot = st.selectbox("Dialogue to correct", ["a", "b"], key=key+"correct_shot")
        line = next(line for line in state["dialogue"] if line["speaker"] == core.SHOTS[correction_shot][0])
        st.write(line["rw"])
        word = st.text_input("Word or phrase to correct", key=key+"correct_word")
        notes = st.text_area("Tone, vowel length or performance notes", key=key+"correct_notes")
        recorded = st.audio_input("Record the complete saved line", key=key+"correct_record"+correction_shot)
        source = st.text_input("Authorized speaker / source", key=key+"correct_source")
        rights = st.text_input("Recording usage rights", key=key+"correct_rights")
        allowed = st.checkbox("I reviewed this full line and have permission to use it in this episode",
                              key=key+"correct_permission")
        training = st.checkbox("Speaker also permits retaining this example for future local training",
                               key=key+"correct_training")
        if st.button("Use corrected dialogue", disabled=not recorded or not allowed, key=key+"correct_save"):
            try:
                production.save_correction(folder, state, correction_shot, word, notes, recorded.getvalue(),
                                           source, rights, training)
                st.success("Corrected audio saved. Any old talking footage must be replaced.")
            except (ValueError, RuntimeError, OSError, KeyError) as error:
                st.error(str(error))
        st.caption("Saving a training example does not retrain or change a speech model.")
    with st.expander("Prepare real video shots — external provider handoff"):
        shot = st.selectbox("Production shot", list(core.SHOTS), key=key+"production_shot")
        st.caption("Files stay local. Upload externally only after checking rights, privacy and provider cost.")
        try:
            request, package = production.shot_package(folder, state, shot)
            st.write(f"Duration: {request['duration_seconds']:.2f} seconds")
            st.write(request["direction"])
            st.code(request["request_id"])
            st.download_button("Download shot input ZIP", package, shot+"-inputs.zip", key=key+"shot_zip")
            result = st.file_uploader("Returned video", type=["mp4", "mov"], key=key+"shot_return"+shot)
            request_id = st.text_input("Request ID used for generation", key=key+"shot_id"+shot)
            source = st.text_input("Video generator / source", key=key+"shot_source"+shot)
            rights = st.text_input("Commercial use rights", key=key+"shot_rights"+shot)
            reviewed = st.checkbox("I reviewed identity, motion, rights and matching dialogue",
                                   key=key+"shot_review"+shot)
            if st.button("Import reviewed shot", disabled=not result or not reviewed, key=key+"shot_import"):
                production.import_shot(folder, state, shot, request_id, result.name, result.getvalue(),
                                       source, rights, reviewed)
                st.success("Shot imported. Lip-sync remains a human quality check.")
        except (ValueError, RuntimeError, OSError, KeyError) as error:
            st.info(str(error))
    with st.expander("Subtitle timing (seconds relative to each line)"), st.form(key+"_timing"):
        overrides = {}
        for shot in ("a", "b"):
            previous = state["subtitle_overrides"].get(shot, {})
            imported = state["assets"].get("audio_"+shot)
            default = 7.0
            if imported and not state["dry_run"]:
                try:
                    default = core.duration(folder / imported["path"], "audio")
                except (ValueError, RuntimeError, OSError):
                    st.warning("Could not measure audio for shot " + shot)
            use_actual = st.checkbox("Use full audio duration for " + shot, not previous, key=key+shot+"actual")
            start = st.number_input("Start " + shot, min_value=0.0, value=float(previous.get("start", 0)))
            end = st.number_input("End " + shot, min_value=0.0, value=float(previous.get("end", default)))
            if not use_actual:
                overrides[shot] = {"start": start, "end": end}
        if st.form_submit_button("Save timing"):
            state["subtitle_overrides"] = overrides
            core.save(folder, state)
    st.subheader("Shot jobs")
    for shot in core.SHOTS:
        st.write(shot, state["jobs"].get(shot, {}).get("status", "pending"))
        if st.button("Retry " + shot, key=key+"retry"+shot):
            try:
                with st.spinner("Processing only this shot"):
                    core.render_shot(folder, state, shot, force=True)
                st.rerun()
            except (ValueError, RuntimeError, OSError, KeyError) as error:
                st.error(str(error))
    if st.button("Export episode draft", key=key+"export"):
        try:
            with st.spinner("Assembling three shots"):
                core.assemble(folder, state)
            st.rerun()
        except (ValueError, RuntimeError, OSError, KeyError, subprocess.CalledProcessError) as error:
            st.error(str(error))
    rendered = state.get("rendered")
    if rendered:
        final = folder / rendered["path"]
        try:
            current = core.fingerprint(folder, state) == rendered["fingerprint"] and final.is_file()
        except OSError:
            current = False
        if not current:
            st.warning("Export is stale. Re-export before review.")
        else:
            st.video(str(final))
            for name in (final.name, "english.srt", "caption.txt", "credits.json"):
                path = final.parent / name
                st.download_button("Download " + name, path.read_bytes(), name, key=key+name)
            st.warning("Dry run — no real dialogue or lip-sync" if state["dry_run"] else
                       "Imported footage — lip-sync and pronunciation require human review")
            reviewed = st.checkbox("I reviewed picture, audio, subtitles, rights and (for real footage) lip-sync",
                                   key=key+"review"+rendered["fingerprint"])
            if st.button("Record review approval", disabled=not reviewed, key=key+"approval"):
                try:
                    core.approve(folder, state, reviewed)
                    st.rerun()
                except (OSError, ValueError) as error:
                    st.error(str(error))
    st.write("Approval current:", core.approved(folder, state))
    st.json(state["jobs"])
