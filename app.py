import json
from pathlib import Path

import streamlit as st

from src.episodes.dashboard import project_selector
from src.rendering.editorial import render_editorial
from src.rendering.pipeline import render
from src.voice.enrollment import enroll
from src.voice.provider import OpenVoiceProvider

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "projects/cosby_show_v2"
STATUS = PROJECT / "project_status.json"
SCRIPT = PROJECT / "script/narration.txt"


def set_status(status: str, topic: str) -> None:
    STATUS.write_text(json.dumps({"status": status, "topic": topic}, indent=2), encoding="utf-8")


st.set_page_config(page_title="Documentary Studio", layout="centered")
if project_selector(ROOT):
    st.stop()

st.title("Documentary Studio")
if (PROJECT / "outputs/cosby_show_v2_final.mp4").exists():
    st.info(
        "The complete cut is available for review. Check the full picture, narration and credits before approving."
    )
else:
    st.warning("Documentary preparation is in progress. Technical tests are labeled separately.")
state = json.loads(STATUS.read_text())
st.caption("Status: " + state["status"])
topic = st.text_input("Documentary topic", state["topic"])
script = st.text_area("Narration script", SCRIPT.read_text(encoding="utf-8"), height=220)
if st.button("Save draft"):
    SCRIPT.write_text(script, encoding="utf-8")
    set_status("DRAFT", topic)
    st.success("Draft saved. Record new narration and align captions after script changes.")
st.selectbox("Video provider", ["Imported licensed moving footage"])
st.caption("Runway, Google and Luma live generation is unavailable. No paid calls are made.")
voice = st.selectbox(
    "Narration source",
    ["Imported approved WAV", "Licensed synthetic WAV (external)", "Personal voice (local, experimental)"],
)
if voice == "Personal voice (local, experimental)":
    st.caption(
        "AI speech based on your authorized recording. Review likeness, accent and pronunciation before use."
    )
    speed = st.slider("Speaking speed", 0.7, 1.3, 1.0, 0.05)
    ready = (ROOT / ".tools/openvoice/converter.pth").exists() and (
        ROOT / "assets/voice_samples/personal/settings.json"
    ).exists()
    if st.button("Generate personal narration", disabled=not ready):
        try:
            with st.spinner("Generating locally on CPU…"):
                narration = OpenVoiceProvider().synthesize(
                    script, PROJECT / "audio/personal_narration_synthetic.wav", speed
                )
            st.audio(str(narration))
            st.success("Synthetic narration generated. Review it and align captions before rendering.")
        except (RuntimeError, ValueError, OSError) as error:
            st.error(str(error))
preview = ROOT / "assets/voice_samples/personal/personal_voice_test.mp3"
if preview.exists():
    with st.expander("Listen to personal voice test"):
        st.audio(str(preview))
media = st.file_uploader(
    "Upload licensed footage or approved narration", type=["mp4", "wav"], accept_multiple_files=True
)
if st.button("Save media", disabled=not media):
    target = PROJECT / "generated_media"
    for item in media:
        (target / Path(item.name).name).write_bytes(item.getvalue())
    st.success("Media saved locally. Record source, license and clearance in your render manifest.")
with st.expander("Prepare my personal voice reference"):
    reference = st.file_uploader("Private reference", type=["wav", "mp3", "m4a"])
    consent = st.checkbox("This is my own voice and I authorize local processing")
    if st.button("Prepare reference", disabled=not reference or not consent):
        destination = ROOT / "assets/voice_samples/personal"
        destination.mkdir(parents=True, exist_ok=True)
        path = destination / ("input" + Path(reference.name).suffix.lower())
        path.write_bytes(reference.getvalue())
        try:
            st.json(enroll(path, destination, own_voice_consent=consent))
        except (ValueError, RuntimeError, StopIteration) as error:
            st.error(str(error))
    st.caption("Local only. Reference preparation does not enroll a cloning model or generate speech.")
manifest = PROJECT / "render_manifest.json"
st.caption(
    "Complete render_manifest.example.json with seven cleared clips and actual-audio-reviewed captions; save as render_manifest.json."
)
sourced_ready = all(
    (ROOT / p).exists()
    for p in [
        "assets/licensed/crt_televisions_6955102.mp4",
        "assets/licensed/curtain_7946010.mp4",
        "assets/licensed/camera_10253357.mp4",
        "assets/licensed/theater_3975494.mp4",
        "assets/licensed/projector_856593.mp4",
        "assets/licensed/PhyliciaRashad-byPhilipRomano.jpg",
        "assets/licensed/Keshia Knight Pulliam.jpg",
        "assets/licensed/Malcolm-Jamal Warner.jpg",
        "assets/licensed/House used for the Cosby Show (48072660056).jpg",
        "assets/music/cylinder_five.m4a",
        "projects/cosby_show_v2/audio/cosby_show_v2_narration.wav",
    ]
)
if st.button("Render documentary from prepared media", disabled=not (manifest.exists() or sourced_ready)):
    set_status("GENERATING", topic)
    try:
        with st.spinner("Rendering and checking..."):
            final = render(manifest) if manifest.exists() else render_editorial()
        report = json.loads(final.with_suffix(".quality_report.json").read_text())
        set_status("READY_FOR_REVIEW" if report["technical_pass"] else "REJECTED", topic)
        st.rerun()
    except (RuntimeError, ValueError, KeyError, OSError, StopIteration) as error:
        set_status("DRAFT", topic)
        st.error(str(error))
final = PROJECT / "outputs/cosby_show_v2_final.mp4"
report_path = final.with_suffix(".quality_report.json")
if final.exists() and report_path.exists():
    report = json.loads(report_path.read_text())
    st.video(str(final))
    st.json(report)
    st.download_button("Download MP4", final.read_bytes(), final.name, "video/mp4")
    reviewed = st.checkbox("I reviewed factual accuracy, rights, captions and the full picture and audio")
    if st.button("Approve", disabled=not reviewed or not report["technical_pass"]):
        set_status("APPROVED", topic)
        st.success("Approved locally. Publishing remains manual.")
    if st.button("Reject"):
        set_status("REJECTED", topic)
        st.info("Rejected locally.")
else:
    st.json(json.loads((PROJECT / "outputs/cosby_show_v2_quality_report.json").read_text()))
