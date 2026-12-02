"""
Tests for masked override keys in _apply_layer_overrides / _do_override.

The key use case: when a node has an 'svg' field (the rendered SVG from the
node template), overrides should NOT replace that field — it should always
come from the data-backed value so that template changes are respected.

Covers:
- Masked key is preserved from data-backed value when overriding
- Non-masked keys are still applied from the override
- Masking works for both node and edge overrides
- Empty masked_keys list applies full override (backward compat)
- Add operation also strips masked keys from the override state
"""
import pytest
from terranova.api.routers.output import _do_override
from terranova.models import MapOverrides, OverrideRule, OverrideType


def _override(state: dict, operation=OverrideType.override) -> OverrideRule:
    return OverrideRule(operation=operation, state=state, render=True)


def _make_overrides(nodes: dict = None, edges: dict = None) -> MapOverrides:
    return MapOverrides(nodes=nodes or {}, edges=edges or {})


class TestMaskedOverrideKeys:

    def test_masked_key_preserved_from_data_backed_value(self):
        """svg in override should NOT replace data-backed svg when svg is masked."""
        nodes = [
            {"name": "A", "svg": "<circle/>", "color": "blue"}
        ]
        overrides = {"A": _override({"name": "A", "svg": "<square/>", "color": "red"})}
        _do_override(overrides, nodes, masked_keys=["svg"])
        node = next(n for n in nodes if n["name"] == "A")
        assert node["svg"] == "<circle/>", "masked svg should come from data-backed value"
        assert node["color"] == "red", "non-masked color should come from override"

    def test_non_masked_keys_applied_from_override(self):
        """Non-masked keys are still applied normally."""
        nodes = [{"name": "A", "svg": "<circle/>", "color": "blue", "size": 5}]
        overrides = {"A": _override({"name": "A", "svg": "<square/>", "color": "red", "size": 10})}
        _do_override(overrides, nodes, masked_keys=["svg"])
        node = next(n for n in nodes if n["name"] == "A")
        assert node["color"] == "red"
        assert node["size"] == 10

    def test_empty_masked_keys_applies_full_override(self):
        """Backward compat: no masking means full override is applied."""
        nodes = [{"name": "A", "svg": "<circle/>", "color": "blue"}]
        overrides = {"A": _override({"name": "A", "svg": "<square/>", "color": "red"})}
        _do_override(overrides, nodes, masked_keys=[])
        node = next(n for n in nodes if n["name"] == "A")
        assert node["svg"] == "<square/>", "without masking, svg from override should apply"

    def test_none_masked_keys_applies_full_override(self):
        """Backward compat: None masked_keys means full override."""
        nodes = [{"name": "A", "svg": "<circle/>"}]
        overrides = {"A": _override({"name": "A", "svg": "<square/>"})}
        _do_override(overrides, nodes, masked_keys=None)
        node = next(n for n in nodes if n["name"] == "A")
        assert node["svg"] == "<square/>"

    def test_multiple_masked_keys(self):
        """Multiple keys can be masked simultaneously."""
        nodes = [{"name": "A", "svg": "<circle/>", "template": "default", "color": "blue"}]
        overrides = {"A": _override({
            "name": "A", "svg": "<square/>", "template": "custom", "color": "red"
        })}
        _do_override(overrides, nodes, masked_keys=["svg", "template"])
        node = next(n for n in nodes if n["name"] == "A")
        assert node["svg"] == "<circle/>", "svg should be masked"
        assert node["template"] == "default", "template should be masked"
        assert node["color"] == "red", "color should come from override"

    def test_add_operation_strips_masked_keys(self):
        """When adding a new node, masked keys from the override state are removed."""
        nodes = []
        overrides = {"B": _override({"name": "B", "svg": "<square/>", "color": "red"}, OverrideType.add)}
        _do_override(overrides, nodes, masked_keys=["svg"])
        assert len(nodes) == 1
        assert "svg" not in nodes[0], "masked svg should not be present in added node"
        assert nodes[0]["color"] == "red"

    def test_delete_operation_unaffected_by_masking(self):
        """Delete operations are unaffected by masked keys."""
        nodes = [{"name": "A", "svg": "<circle/>"}]
        overrides = {"A": OverrideRule(operation=OverrideType.delete, state=None, render=True)}
        _do_override(overrides, nodes, masked_keys=["svg"])
        assert len(nodes) == 0

    def test_edges_also_respect_masked_keys(self):
        """Masking works for edges too."""
        edges = [{"name": "A--B", "svg": "<line/>", "color": "blue"}]
        overrides = {"A--B": _override({"name": "A--B", "svg": "<arrow/>", "color": "red"})}
        _do_override(overrides, edges, masked_keys=["svg"])
        edge = next(e for e in edges if e["name"] == "A--B")
        assert edge["svg"] == "<line/>", "masked svg should come from data-backed value"
        assert edge["color"] == "red"
