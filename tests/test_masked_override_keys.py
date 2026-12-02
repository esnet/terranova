"""
Tests for svg_source-based override logic in _do_override.

- If svg_source == "mask"      → always use data-backed svg
- If svg_source == "svg"       → use override's svg verbatim (user-set)
- If svg_source == "template"  → re-render using template looked up by ID in override
- If svg_source is None and _tn_svg_auto=True → treat as "mask"
- If svg_source is None and no _tn_svg_auto   → treat as "svg"
"""
import pytest
from unittest.mock import patch
from terranova.api.routers.output import _do_override
from terranova.models import OverrideRule, OverrideType

USER_SVG = '<g><rect width="10" height="10" /></g>'


def _node(name, svg, auto=False, **extra):
    """Helper: build a node with svg nested inside meta (real topology structure)."""
    meta = {"svg": svg, **extra}
    if auto:
        meta["_tn_svg_auto"] = True
    return {"name": name, "meta": meta, "coordinate": [0, 0]}


def _override(state: dict, operation=OverrideType.override) -> OverrideRule:
    return OverrideRule(operation=operation, state=state, render=True)


class TestSvgSource:

    def test_mask_uses_data_backed_svg(self):
        """svg_source=mask: data-backed meta.svg is preserved."""
        nodes = [_node("A", "<circle/>", color="blue")]
        override_state = {"name": "A", "meta": {"svg": USER_SVG, "color": "red"}, "svg_source": "mask"}
        overrides = {"A": _override(override_state)}
        _do_override(overrides, nodes, masked_keys=[])
        assert nodes[0]["meta"]["svg"] == "<circle/>", "mask: data-backed svg preserved"
        assert nodes[0]["meta"]["color"] == "red"

    def test_svg_uses_override_meta_svg(self):
        """svg_source=svg: override meta.svg used verbatim."""
        nodes = [_node("A", "<circle/>", color="blue")]
        override_state = {"name": "A", "meta": {"svg": USER_SVG, "color": "red"}, "svg_source": "svg"}
        overrides = {"A": _override(override_state)}
        _do_override(overrides, nodes, masked_keys=[])
        assert nodes[0]["meta"]["svg"] == USER_SVG, "svg: override svg used"

    def test_auto_svg_treated_as_mask_when_no_svg_source(self):
        """Auto-generated SVG (_tn_svg_auto=True) → data-backed svg when svg_source not set."""
        nodes = [_node("A", "<circle/>")]
        override_state = {"name": "A", "meta": {"svg": USER_SVG, "_tn_svg_auto": True}}
        overrides = {"A": _override(override_state)}
        _do_override(overrides, nodes, masked_keys=[])
        assert nodes[0]["meta"]["svg"] == "<circle/>", "_tn_svg_auto → data-backed"

    def test_user_svg_used_when_not_auto_and_no_svg_source(self):
        """User-set SVG (no _tn_svg_auto) → applied when svg_source not set."""
        nodes = [_node("A", "<circle/>")]
        override_state = {"name": "A", "meta": {"svg": USER_SVG}}
        overrides = {"A": _override(override_state)}
        _do_override(overrides, nodes, masked_keys=[])
        assert nodes[0]["meta"]["svg"] == USER_SVG, "user svg → override applied"

    def test_svg_source_not_stored_in_output(self):
        """svg_source should be consumed, not appear in output."""
        nodes = [_node("A", "<circle/>")]
        override_state = {"name": "A", "meta": {"svg": USER_SVG}, "svg_source": "svg"}
        overrides = {"A": _override(override_state)}
        _do_override(overrides, nodes, masked_keys=[])
        assert "svg_source" not in nodes[0], "svg_source should not leak into output"

    def test_other_keys_applied_with_mask(self):
        """Non-svg keys from override are still applied when svg is masked."""
        nodes = [_node("A", "<circle/>")]
        nodes[0]["color"] = "blue"
        override_state = {"name": "A", "meta": {"svg": USER_SVG}, "color": "red", "svg_source": "mask"}
        overrides = {"A": _override(override_state)}
        _do_override(overrides, nodes, masked_keys=[])
        assert nodes[0]["color"] == "red"
        assert nodes[0]["meta"]["svg"] == "<circle/>"

    def test_delete_unaffected_by_svg_source(self):
        nodes = [_node("A", "<circle/>")]
        overrides = {"A": OverrideRule(operation=OverrideType.delete, state=None, render=True)}
        _do_override(overrides, nodes, masked_keys=[])
        assert len(nodes) == 0

    def test_masked_keys_work_alongside_svg_source(self):
        """maskedOverrideKeys still work alongside svg_source."""
        nodes = [_node("A", "<circle/>")]
        nodes[0]["template"] = "default"
        override_state = {
            "name": "A", "meta": {"svg": USER_SVG},
            "template": "custom", "svg_source": "svg"
        }
        overrides = {"A": _override(override_state)}
        _do_override(overrides, nodes, masked_keys=["template"])
        assert nodes[0]["meta"]["svg"] == USER_SVG
        assert nodes[0]["template"] == "default", "template masked from data-backed"

    def test_template_rerenders_with_looked_up_template(self):
        """svg_source=template: re-renders using the template string from storage."""
        TEMPLATE_STR = "<g><rect width='5' height='5'/><text>{{endpoint_name}}</text></g>"
        node = _node("A", "<circle/>")
        node["endpoint_name"] = "A"
        nodes = [node]
        override_state = {
            "name": "A",
            "meta": {"svg": "<circle/>", "_tn_svg_auto": True},
            "endpoint_name": "A",
            "template": "template-id-123",
            "svg_source": "template",
        }
        overrides = {"A": _override(override_state)}

        with patch("terranova.api.routers.output._get_template", return_value=TEMPLATE_STR):
            _do_override(overrides, nodes, masked_keys=[])

        assert "<rect" in nodes[0]["meta"]["svg"], "re-rendered svg should contain rect"
        assert ">A<" in nodes[0]["meta"]["svg"], "endpoint_name should be rendered in text element"
        assert "svg_source" not in nodes[0], "svg_source stripped from output"
        assert "template" not in nodes[0], "template key stripped from output"
        assert nodes[0]["meta"].get("_tn_svg_auto") is True, "re-rendered svg still marked auto"

    def test_template_falls_back_to_geographic_when_no_stored_template(self):
        """svg_source=template with no template key → falls back to GEOGRAPHIC default."""
        node = _node("A", "<circle/>")
        node["endpoint_name"] = "A"
        nodes = [node]
        override_state = {
            "name": "A",
            "meta": {"svg": "<circle/>"},
            "endpoint_name": "A",
            "svg_source": "template",
            # no "template" key
        }
        overrides = {"A": _override(override_state)}
        _do_override(overrides, nodes, masked_keys=[])
        # Should produce some SVG (the GEOGRAPHIC default rect), not crash
        assert nodes[0]["meta"]["svg"], "fallback should produce non-empty svg"

    def test_add_strips_svg_source(self):
        """Add operation: svg_source not stored in output."""
        nodes = []
        overrides = {"B": _override({"name": "B", "meta": {"svg": USER_SVG}, "svg_source": "svg"}, OverrideType.add)}
        _do_override(overrides, nodes, masked_keys=[])
        assert len(nodes) == 1
        assert "svg_source" not in nodes[0]
