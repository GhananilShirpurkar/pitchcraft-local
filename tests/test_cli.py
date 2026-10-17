import json
from unittest.mock import Mock

import pytest
from typer.testing import CliRunner

from pitchcraft.cli import app
from pitchcraft.errors import ModelError

runner = CliRunner()


@pytest.fixture
def cli_env(tmp_path, monkeypatch, adapter):
    monkeypatch.chdir(tmp_path)
    assert runner.invoke(app, ["init"]).exit_code == 0
    monkeypatch.setattr("pitchcraft.cli.OllamaAdapter", Mock(return_value=adapter))
    (tmp_path / "brief.txt").write_text("Design and build a landing page. नमस्ते", encoding="utf-8")
    return tmp_path, adapter


def test_help_and_init(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert runner.invoke(app, ["--help"]).exit_code == 0
    assert runner.invoke(app, ["generate", "--help"]).exit_code == 0
    assert runner.invoke(app, ["init"]).exit_code == 0
    before = (tmp_path / "pitchcraft.yaml").read_bytes()
    assert runner.invoke(app, ["init"]).exit_code == 2
    assert (tmp_path / "pitchcraft.yaml").read_bytes() == before
    assert runner.invoke(app, ["init", "--config", "missing/c.yaml"]).exit_code == 2


def test_doctor(cli_env):
    _, adapter = cli_env
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0 and "Ready to generate" in result.output
    adapter.check_ready.assert_called_once()
    adapter.complete.assert_not_called()
    adapter.check_ready.side_effect = ModelError("Start ollama serve")
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 1 and "ollama serve" in result.output


def test_e2e(cli_env):
    path, adapter = cli_env
    result = runner.invoke(
        app,
        ["generate", "brief.txt", "--rate", "85", "--style", "friendly", "--output", "out/p.md"],
    )
    assert result.exit_code == 0, result.output
    data = json.loads((path / "out/p.json").read_text())
    assert data["quotation"]["total_minimum"] == "1040.00"
    assert data["style"] == "friendly"
    assert "Saved" in result.output
    assert "नमस्ते" not in result.output
    assert runner.invoke(app, ["generate", "brief.txt", "--output", "out/p.md"]).exit_code == 2
    assert adapter.complete.call_count == 1
    assert (
        runner.invoke(app, ["generate", "brief.txt", "--output", "out/p.md", "--force"]).exit_code
        == 0
    )


@pytest.mark.parametrize(
    "args",
    [
        ["--rate", "-1"],
        ["--rate", "NaN"],
        ["--rate", "hello"],
        ["--rate", "100001"],
        ["--style", "hostile"],
        ["--output", "out/p.txt"],
    ],
)
def test_invalid_options(cli_env, args):
    _, adapter = cli_env
    assert runner.invoke(app, ["generate", "brief.txt", *args]).exit_code == 2
    adapter.complete.assert_not_called()


@pytest.mark.parametrize("body", [b"", b" ", b"x" * 4001, b"\xff\xfe"])
def test_bad_briefs(cli_env, body):
    path, adapter = cli_env
    (path / "brief.txt").write_bytes(body)
    assert runner.invoke(app, ["generate", "brief.txt"]).exit_code == 2
    adapter.complete.assert_not_called()


def test_absent_config_and_brief(cli_env):
    _, adapter = cli_env
    assert runner.invoke(app, ["generate", "absent.txt"]).exit_code == 2
    result = runner.invoke(app, ["doctor", "--config", "missing.yaml"])
    assert result.exit_code == 2 and "init" in result.output
    adapter.complete.assert_not_called()


def test_model_error_safe(cli_env):
    _, adapter = cli_env
    adapter.complete.side_effect = ModelError("Timed out; shorten brief")
    result = runner.invoke(app, ["generate", "brief.txt"])
    assert result.exit_code == 1 and "Timed out" in result.output
    assert "Traceback" not in result.output


def test_source_overwrite_protection(cli_env):
    path, adapter = cli_env
    (path / "source.md").write_text("Original brief")
    result = runner.invoke(app, ["generate", "source.md", "--output", "source.md", "--force"])
    assert result.exit_code == 2
    assert (path / "source.md").read_text() == "Original brief"
    adapter.complete.assert_not_called()


def test_bad_output_parent_before_inference(cli_env):
    path, adapter = cli_env
    (path / "blocker").write_text("file")
    result = runner.invoke(app, ["generate", "brief.txt", "--output", "blocker/p.md"])
    assert result.exit_code == 2
    adapter.complete.assert_not_called()


def test_fifo_brief_does_not_block(cli_env):
    import os

    path, adapter = cli_env
    os.mkfifo(path / "pipe.txt")
    result = runner.invoke(app, ["generate", "pipe.txt"])
    assert result.exit_code == 2 and "regular" in result.output
    adapter.complete.assert_not_called()


def test_overlong_output_path_is_safe(cli_env):
    _, adapter = cli_env
    result = runner.invoke(app, ["generate", "brief.txt", "--output", "x" * 5000 + ".md"])
    assert result.exit_code == 2 and "Traceback" not in result.output
    adapter.complete.assert_not_called()
