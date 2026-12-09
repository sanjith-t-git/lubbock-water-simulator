"""Run every page the way a visitor would, without a browser."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app" / "main.py")
TODAY = "Today's rules"
PAGES = ["views/outlook.py", "views/cost.py", "views/model_check.py", "views/assumptions.py"]


def run(page=None):
    at = AppTest.from_file(APP, default_timeout=60).run()
    if page:
        at = at.switch_page(page).run()
    assert not at.exception, at.exception
    return at


@pytest.mark.parametrize("page", PAGES)
def test_page_loads(page):
    assert run(page).title


def pick(at, rule, preset):
    at.segmented_control(key="rule").set_value(rule).run()
    at.selectbox(key=f"preset_{rule != TODAY}").set_value(preset).run()
    assert not at.exception, at.exception
    return at


def test_every_preset_on_both_pages():
    from lubbock_water.presets import COOLING, PRESETS
    for page in PAGES[:2]:
        at = run(page)
        for rule in ("Today's rules", "If the cooling rule passes"):
            for p in PRESETS:
                if rule == "Today's rules" or COOLING[p.cooling].meets_draft_rule != "no":
                    pick(at, rule, p.name)
            pick(at, rule, "No new data centers")


def test_explainer_opens():
    at = run()
    next(b for b in at.button if "deciding" in b.label).click().run()
    assert not at.exception
    assert any("three separate measures" in m.value for m in at.markdown)


def test_headline_reports_temporary_gap():
    at = run()
    at.checkbox(key="lake7").check().run()
    assert not at.exception
    assert "from 2032 to 2033" in at.title[0].value


def test_settings_survive_a_visit_to_another_page():
    at = run()
    at.slider(key="growth").set_value(2.0).run()
    pick(at, TODAY, "Project Infrared, as proposed")
    at.switch_page(PAGES[2]).run()
    at.switch_page(PAGES[0]).run()
    assert at.slider(key="growth").value == 2.0
    assert at.selectbox(key="preset_False").value == "Project Infrared, as proposed"
    assert not at.warning and not at.exception
