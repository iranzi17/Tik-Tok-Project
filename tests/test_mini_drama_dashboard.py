import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402


def test_new_episode_form(tmp_path):
    source = f'''from pathlib import Path
import streamlit as st
from src.episodes.dashboard import project_selector
st.set_page_config(page_title="Documentary Studio")
if not project_selector(Path({str(tmp_path)!r})):
    st.title("Documentary Studio")
'''
    app = AppTest.from_string(source).run(timeout=20)
    assert not app.exception
    assert app.title[0].value == "Documentary Studio"
    app.sidebar.selectbox[0].select("New Episode").run(timeout=20)
    assert not app.exception
    next(b for b in app.button if b.label == "Generate episode draft").click().run(timeout=20)
    assert not app.exception
    assert list((tmp_path / "projects" / "mini_dramas").glob("*/state.json"))
    assert any(b.label == "Export episode draft" for b in app.button)
