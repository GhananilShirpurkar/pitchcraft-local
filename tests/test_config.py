import pytest
import yaml
from pydantic import ValidationError

from pitchcraft.config import Config, example_config, load_config
from pitchcraft.errors import ConfigError


def test_valid_and_packaged_template(config, tmp_path):
    assert config.inference.model == "qwen2.5:3b"
    p = tmp_path / "c.yaml"
    p.write_text(example_config())
    assert load_config(p) == config


@pytest.mark.parametrize(
    "change",
    [
        {"currency": "ZZZ"},
        {"currency": "usd"},
        {"default_hourly_rate": "-1"},
        {"default_hourly_rate": "NaN"},
        {"default_hourly_rate": "Infinity"},
        {"default_hourly_rate": "100000.01"},
        {"default_hourly_rate": "0.001"},
        {"freelancer_name": ""},
        {"business_name": "x" * 161},
        {"unexpected": 1},
        {"inference": {"timeout_seconds": 0}},
        {"inference": {"num_predict": -1}},
        {"inference": {"num_ctx": 4096, "num_predict": 4096}},
        {"inference": {"endpoint": "https://example.com"}},
        {"inference": {"model": "qwen2.5:3b-cloud"}},
    ],
)
def test_invalid(raw_config, change):
    raw_config.update(change)
    with pytest.raises(ValidationError):
        Config.model_validate(raw_config)


def test_missing_and_duplicate(raw_config):
    raw_config.pop("payment_terms")
    with pytest.raises(ValidationError):
        Config.model_validate(raw_config)
    raw_config["payment_terms"] = "On approval"
    raw_config["services"].append(raw_config["services"][0])
    with pytest.raises(ValidationError):
        Config.model_validate(raw_config)


@pytest.mark.parametrize(
    "body",
    ["a: [", "", "[]", "x: &anchor [*anchor]", "a" * 32769, "currency: SECRET_CONFIG_MARKER"],
)
def test_bad_files(body, tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text(body)
    with pytest.raises(ConfigError) as error:
        load_config(path)
    assert "SECRET_CONFIG_MARKER" not in str(error.value)


def test_missing_file(tmp_path):
    with pytest.raises(ConfigError, match="init"):
        load_config(tmp_path / "missing")


def test_negative_service_rate(raw_config):
    raw_config["services"][0]["hourly_rate"] = "-2"
    with pytest.raises(ValidationError):
        Config.model_validate(raw_config)


def test_example_matches_package():
    from pathlib import Path

    assert Path("pitchcraft.yaml.example").read_text() == example_config()


def test_utf8_config(tmp_path, raw_config):
    raw_config["business_name"] = "工作室"
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump(raw_config, allow_unicode=True))
    assert load_config(p).business_name == "工作室"


def test_fifo_config_does_not_block(tmp_path):
    import os

    path = tmp_path / "pipe.yaml"
    os.mkfifo(path)
    with pytest.raises(ConfigError, match="regular"):
        load_config(path)
