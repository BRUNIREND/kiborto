"""Контраст цветов темы не ниже WCAG: текст 4,5, границы элементов 3."""
import pytest

from app.ui.palette import CONTRAST_PAIRS, contrast


@pytest.mark.parametrize("name,fg,bg,minimum", CONTRAST_PAIRS, ids=[p[0] for p in CONTRAST_PAIRS])
def test_contrast(name, fg, bg, minimum):
    ratio = contrast(fg, bg)
    assert ratio >= minimum, f"{name}: {fg} на {bg} = {ratio:.2f}, нужно ≥ {minimum}"


def test_fit_headline_and_span():
    from app.core.fit import headline, problem_span_mm
    assert headline(None) == "" and problem_span_mm({"ok": True}) is None
    bad = {"ok": False, "lack_mm": 23.1, "z_from_mm": 54.5, "z_to_mm": 76.5, "z_mm": 60}
    assert headline(bad) == "Крепление не помещается"
    assert problem_span_mm(bad) == (54.5, 76.5)
    out = {"ok": False, "outside": True, "mount_z_mm": [400, 470], "shell_top_mm": 450}
    assert headline(out).startswith("Крепление выходит") and problem_span_mm(out) == (400.0, 470.0)
