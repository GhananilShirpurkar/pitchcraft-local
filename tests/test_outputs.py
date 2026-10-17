import json
from pathlib import Path

import pytest

from pitchcraft.errors import OutputError
from pitchcraft.generator import Document, generate
from pitchcraft.outputs import check_outputs, write_outputs


def test_pair_and_roundtrip(config, adapter, tmp_path):
    doc = generate("Website", config, adapter)
    md, js = write_outputs(doc, tmp_path / "nested/p.md")
    assert md.is_file() and js.is_file()
    assert Document.model_validate_json(js.read_text()) == doc
    assert json.loads(js.read_text())["quotation"]["total_minimum"] == "960.00"
    assert not list(tmp_path.rglob(".pitchcraft-*"))


def test_protection_and_force(config, adapter, tmp_path):
    doc = generate("Website", config, adapter)
    p = tmp_path / "p.md"
    p.write_text("Original")
    with pytest.raises(OutputError, match="exists"):
        write_outputs(doc, p)
    assert p.read_text() == "Original"
    write_outputs(doc, p, True)
    assert "Executive summary" in p.read_text()
    with pytest.raises(OutputError):
        write_outputs(doc, tmp_path / "p.txt")


@pytest.mark.parametrize("force", [False, True])
def test_second_publish_failure_rolls_back(config, adapter, tmp_path, monkeypatch, force):
    import os

    doc = generate("Website", config, adapter)
    p = tmp_path / "p.md"
    if force:
        p.write_text("old md")
        p.with_suffix(".json").write_text("old json")
    original = os.replace if force else os.link

    def broken(source, destination):
        if Path(destination).suffix == ".json":
            raise OSError("disk full")
        return original(source, destination)

    monkeypatch.setattr(os, "replace" if force else "link", broken)
    with pytest.raises(OutputError):
        write_outputs(doc, p, force)
    if force:
        assert p.read_text() == "old md"
        assert p.with_suffix(".json").read_text() == "old json"
    else:
        assert not p.exists() and not p.with_suffix(".json").exists()
    assert not list(tmp_path.glob(".pitchcraft-*"))


def test_symlink_directory_and_bad_parent(config, adapter, tmp_path):
    p = tmp_path / "p.md"
    p.symlink_to(tmp_path / "absent")
    with pytest.raises(OutputError):
        check_outputs(p, True)
    p.unlink()
    p.mkdir()
    with pytest.raises(OutputError):
        check_outputs(p, True)
    blocker = tmp_path / "blocker"
    blocker.write_text("file")
    with pytest.raises(OutputError):
        write_outputs(generate("Website", config, adapter), blocker / "p.md")
