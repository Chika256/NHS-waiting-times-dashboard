"""Run the dashboard headless and use its filters."""

import pytest
from streamlit.testing.v1 import AppTest

from ingest.config import ROOT


@pytest.fixture
def app():
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()


def test_opens_on_england(app):
    assert not app.exception
    assert len(app.metric) == 5


@pytest.mark.parametrize("measure", range(5))
def test_every_measure_renders_for_a_trust_and_specialty(app, measure):
    app.selectbox[0].select("Barts Health NHS Trust")
    app.selectbox[1].select("Cardiology")
    app.selectbox[2].select_index(measure).run()
    assert not app.exception


def test_warns_when_a_trust_stopped_submitting(app):
    app.selectbox[0].select("Sheffield Teaching Hospitals NHS Foundation Trust").run()
    assert not app.exception
    assert "No data after June 2025" in app.warning[0].value
