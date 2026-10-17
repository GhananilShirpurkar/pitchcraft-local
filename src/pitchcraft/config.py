"""Validated YAML configuration, bounded reads, and packaged init template."""

from importlib.resources import files
from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import Field, ValidationError, field_validator, model_validator

from .errors import ConfigError
from .privacy import local_endpoint, local_model
from .schemas import Rate, Short, StrictModel, Text

Style = Literal["friendly", "professional", "concise"]
Currency = Literal["USD", "INR", "EUR", "GBP", "CAD", "AUD", "JPY"]


class Service(StrictModel):
    id: Annotated[str, Field(pattern=r"^[a-z][a-z0-9_-]{0,39}$")]
    name: Short
    description: Text
    scope_hints: Annotated[list[Short], Field(max_length=6)]
    hourly_rate: Rate | None = None


class Inference(StrictModel):
    endpoint: str = "http://127.0.0.1:11434"
    model: str = "qwen2.5:3b"
    timeout_seconds: Annotated[int, Field(ge=10, le=600)] = 180
    num_predict: Annotated[int, Field(ge=512, le=4096)] = 2048
    num_ctx: Annotated[int, Field(ge=4096, le=16384)] = 8192
    temperature: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)] = 0
    num_thread: Annotated[int, Field(ge=1, le=8)] = 2
    max_brief_chars: Annotated[int, Field(ge=100, le=8000)] = 4000

    _endpoint = field_validator("endpoint")(local_endpoint)
    _model = field_validator("model")(local_model)

    @model_validator(mode="after")
    def context_budget(self) -> "Inference":
        if self.num_predict > self.num_ctx // 2:
            raise ValueError("num_predict must be at most half of num_ctx")
        return self


class Config(StrictModel):
    freelancer_name: Short
    business_name: Short
    contact: Annotated[str, Field(max_length=300)] | None = None
    currency: Currency
    default_hourly_rate: Rate
    services: Annotated[list[Service], Field(min_length=1, max_length=12)]
    tone: Style = "professional"
    payment_terms: Text
    revision_policy: Text
    business_terms: Annotated[list[Text], Field(max_length=8)] = []
    inference: Inference = Field(default_factory=Inference)

    @model_validator(mode="after")
    def unique_services(self) -> "Config":
        ids = [s.id for s in self.services]
        if len(ids) != len(set(ids)):
            raise ValueError("service IDs must be unique")
        return self


def example_config() -> str:
    return files("pitchcraft").joinpath("default_config.yaml").read_text(encoding="utf-8")


def load_config(path: Path) -> Config:
    try:
        if not path.is_file():
            raise ConfigError("Configuration must be a regular file. Run 'pitchcraft init'")
        with path.open("rb") as stream:
            content = stream.read(32769)
        if len(content) > 32768:
            raise ConfigError("Configuration exceeds 32 KiB; shorten the service catalogue")
        # Disallow YAML aliases/anchors: no recursive or exponential alias structures.
        if any(
            isinstance(t, (yaml.tokens.AliasToken, yaml.tokens.AnchorToken))
            for t in yaml.scan(content)
        ):
            raise ConfigError("YAML aliases and anchors are not supported")
        raw = yaml.safe_load(content)
        return Config.model_validate(raw)
    except (OSError, UnicodeError):
        raise ConfigError(
            "Cannot read configuration. Run 'pitchcraft init' or use --config PATH"
        ) from None
    except yaml.YAMLError:
        raise ConfigError(
            "Malformed YAML. Check indentation and quoting in the configuration"
        ) from None
    except (ValidationError, RecursionError) as error:
        if isinstance(error, ValidationError):
            # Field locations/types only; Pydantic's full string can disclose input values.
            fields = ", ".join(
                f"{'.'.join(map(str, e['loc'])) or 'configuration'}: {e['msg']}"
                for e in error.errors()[:8]
            )
        else:
            fields = "configuration nesting"
        raise ConfigError(
            f"Invalid configuration fields: {fields}. Check pitchcraft.yaml.example"
        ) from None
