from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_dashboard_opens_with_render_control():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run(timeout=20)
    assert not app.exception
    assert app.title[0].value == "Documentary Studio"
    render = next(b for b in app.button if b.label == "Render documentary from prepared media")
    assert render.label == "Render documentary from prepared media"
