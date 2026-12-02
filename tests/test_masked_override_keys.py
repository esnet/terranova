"""
Tests for svg_source-based override logic in _do_override.

The key insight: when Terranova auto-generates SVG via a template, it marks
it with <!-- data-tn-source="template" -->. When applying overrides:

- If svg_source == "mask"  → always use data-backed svg
- If svg_source == "svg"   → use override's svg verbatim (user-set)
- If svg_source == "template" → re-render using template stored in override
- If svg_source is None and override svg has canary → treat as "mask"
- If svg_source is None and override svg has no canary → treat as "svg"
"""
import pytest
from terranova.api.routers.output import _do_override
from terranova.models import OverrideRule, OverrideType

CANARY = '<!-- data-tn-source="template" -->'
AUTO_SVG = f'{CANARY}<g><circle r="5" /></g>'
USER_SVG = '<g><rect width="10" height="10" /></g>'


def _override(state: dict, operation=OverrideType.override) -> OverrideRule:
    return OverrideRule(operation=operation, state=state, render=True)


class TestSvgSource:

    def test_mask_uses_data_backed_svg(self):
        nodes = [{"name": "A", "svg": "<circle/>", "color": "blue"}]
        overrides = {"A": _override({"name": "A", "svg": USER_SVG, "color": "red", "svg_source": "mask"})}
        _do_override(overrides, nodes, masked_keys=[])
        node = nodes[0]
        assert node["svg"] == "<circle/>", "mask: data-backed svg preserved"
        assert node["color"] == "red"

    def test_svg_uses_override_svg(self):
        nodes = [{"name": "A", "svg": "<circle/>", "color": "blue"}]
        overrides = {"A": _override({"name": "A", "svg": USER_SVG, "color": "red", "svg_source": "svg"})}
        _do_override(overrides, nodes, masked_keys=[])
        node = nodes[0]
        assert node["svg"] == USER_SVG, "svg: override svg used"

    def test_canary_svg_treated_as_mask_when_no_svg_source(self):
        """Auto-generated SVG (has canary) → data-backed svg when svg_source not set."""
        nodes = [{"name": "A", "svg": "<circle/>"}]
        overrides = {"A": _override({"name": "A", "svg": AUTO_SVG})}
        _do_override(overrides, nodes, masked_keys=[])
        node = nodes[0]
        assert node["svg"] == "<circle/>", "canary svg without svg_source → data-backed"

    def test_user_svg_used_when_no_canary_and_no_svg_source(self):
        """User-set SVG (no canary) → override svg applied when svg_source not set."""
        nodes = [{"name": "A", "svg": "<circle/>"}]
        overrides = {"A": _override({"name": "A", "svg": USER_SVG})}
        _do_override(overrides, nodes, masked_keys=[])
        node = nodes[0]
        assert node["svg"] == USER_SVG, "user svg without svg_source → override applied"

    def test_svg_source_not_stored_in_output(self):
        """svg_source should be consumed by override logic, not appear in output."""
        nodes = [{"name": "A", "svg": "<circle/>"}]
        overrides = {"A": _override({"name": "A", "svg": USER_SVG, "svg_source": "svg"})}
        _do_override(overrides, nodes, masked_keys=[])
        assert "svg_source" not in nodes[0], "svg_source should not leak into output"

    def test_no_svg_in_override_no_svg_source(self):
        """Override with no svg key — no svg change, other keys applied."""
        nodes = [{"name": "A", "svg": "<circle/>", "color": "blue"}]
        overrides = {"A": _override({"name": "A", "color": "red"})}
        _do_override(overrides, nodes, masked_keys=[])
        assert nodes[0]["color"] == "red"

    def test_non_svg_keys_applied_regardless_of_svg_source(self):
        nodes = [{"name": "A", "svg": "<circle/>", "color": "blue", "size": 5}]
        overrides = {"A": _override({"name": "A", "svg": USER_SVG, "color": "red", "size": 10, "svg_source": "mask"})}
        _do_override(overrides, nodes, masked_keys=[])
        assert nodes[0]["color"] == "red"
        assert nodes[0]["size"] == 10
        assert nodes[0]["svg"] == "<circle/>"

    def test_delete_unaffected_by_svg_source(self):
        nodes = [{"name": "A", "svg": "<circle/>"}]
        overrides = {"A": OverrideRule(operation=OverrideType.delete, state=None, render=True)}
        _do_override(overrides, nodes, masked_keys=[])
        assert len(nodes) == 0

    def test_masked_keys_still_applied_alongside_svg_source(self):
        """maskedOverrideKeys still works alongside svg_source."""
        nodes = [{"name": "A", "svg": "<circle/>", "color": "blue", "template": "default"}]
        overrides = {"A": _override({
            "name": "A", "svg": USER_SVG, "color": "red",
            "template": "custom", "svg_source": "svg"
        })}
        _do_override(overrides, nodes, masked_keys=["template"])
        assert nodes[0]["svg"] == USER_SVG
        assert nodes[0]["color"] == "red"
        assert nodes[0]["template"] == "default", "template masked from data-backed"
