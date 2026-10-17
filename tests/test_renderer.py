from pitchcraft.generator import generate
from pitchcraft.renderer import render, text


def test_render(config, adapter):
    doc = generate("A website", config, adapter)
    md = render(doc)
    for section in [
        "Executive summary",
        "Objectives",
        "Scope and deliverables",
        "Tentative timeline",
        "Pricing estimate",
        "Assumptions",
        "Exclusions",
        "Risks",
        "Open questions",
        "Payment terms",
        "Revision policy",
        "Next steps",
    ]:
        assert f"## {section}" in md
    assert "USD 960.00–USD 1,440.00" in md
    assert "For:" not in md
    assert "AI-generated draft" in md


def test_incomplete_render(config, adapter, draft):
    import json

    draft["scope"][1]["service_id"] = None
    adapter.complete.return_value = json.dumps(draft)
    doc = generate("A website", config, adapter)
    md = render(doc)
    assert "INCOMPLETE QUOTATION" in md and "subtotal only" in md
    assert "**Estimated total:" not in md
    assert doc.quotation.total_minimum is None
    assert "Scope 2:" in md


def test_escaping():
    assert "<script>" not in text("<script>alert(1)</script>")
    assert "[click](https://evil.test)" not in text("[click](https://evil.test)")
    assert "\n" not in text("a\nb")


def test_all_unpriced_does_not_advertise_zero_subtotal(config, adapter, draft):
    import json

    for item in draft["scope"]:
        item["can_price"] = False
    adapter.complete.return_value = json.dumps(draft)
    md = render(generate("A website", config, adapter))
    assert "No scope items are priced yet" in md
    assert "subtotal only" not in md
    assert "require freelancer confirmation" in md
