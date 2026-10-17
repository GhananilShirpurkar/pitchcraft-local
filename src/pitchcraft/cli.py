"""Simple init / doctor / generate commands. Exit codes: 0 success, 1 model, 2 input/I/O."""

import platform
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Annotated

import typer
from pydantic import TypeAdapter, ValidationError
from rich.console import Console

from .config import Style, example_config, load_config
from .errors import ModelError, PitchCraftError
from .generator import generate as generate_document
from .ollama_client import OllamaAdapter
from .outputs import check_outputs, write_outputs
from .schemas import Rate

app = typer.Typer(
    no_args_is_help=True, help="Private local proposal drafts with transparent pricing."
)
console = Console(highlight=False)
ConfigOption = Annotated[Path, typer.Option("--config", "-c", help="YAML configuration path")]


def fail(error: Exception) -> None:
    console.print(f"Error: {error}", style="red", markup=False)
    raise typer.Exit(1 if isinstance(error, ModelError) else 2)


@app.command()
def init(config: ConfigOption = Path("pitchcraft.yaml")) -> None:
    """Create an editable example configuration; existing files are protected."""
    try:
        # Exclusive create protects existing files, including symlinks.
        with config.open("x", encoding="utf-8") as stream:
            stream.write(example_config())
    except FileExistsError:
        fail(PitchCraftError("Configuration already exists; edit it or choose --config PATH"))
    except OSError:
        fail(
            PitchCraftError(
                "Cannot create configuration. Check the parent directory and permissions"
            )
        )
    console.print(
        f"Created {config.resolve()}. Edit your identity, services, rates and terms.", markup=False
    )


@app.command()
def doctor(config: ConfigOption = Path("pitchcraft.yaml")) -> None:
    """Check configuration and local model availability without loading a model."""
    adapter = None
    try:
        console.print(f"Python {platform.python_version()} · PitchCraft Local")
        settings = load_config(config)
        console.print("Configuration: valid")
        console.print(
            f"Endpoint: {settings.inference.endpoint} (loopback, proxies/redirects disabled)",
            markup=False,
        )
        console.print(f"Model: {settings.inference.model}", markup=False)
        adapter = OllamaAdapter(settings.inference)
        adapter.check_ready()
        console.print(
            "Ollama reachable; configured model installed. Ready to generate.", style="green"
        )
        console.print(
            "Readiness checks do not verify model quality or server cloud-disable settings."
        )
    except PitchCraftError as error:
        fail(error)
    except OSError:
        fail(PitchCraftError("Cannot access paths. Check filenames and directory permissions"))
    finally:
        if adapter:
            adapter.close()


@app.command()
def generate(
    brief: Annotated[Path, typer.Argument(help="UTF-8 client brief text file")],
    output: Annotated[Path, typer.Option("--output", "-o")] = Path("out/proposal.md"),
    rate: Annotated[
        str | None, typer.Option(help="Replace default hourly rate; explicit service rates win")
    ] = None,
    style: Annotated[str | None, typer.Option(help="friendly, professional or concise")] = None,
    config: ConfigOption = Path("pitchcraft.yaml"),
    force: Annotated[bool, typer.Option(help="Replace existing Markdown and JSON outputs")] = False,
) -> None:
    """Draft with the installed local model and write Markdown plus canonical JSON."""
    adapter = None
    try:
        settings = load_config(config)
        check_outputs(output, force)
        # Never overwrite the source brief or configuration, even with --force.
        destinations = {p.resolve() for p in (output, output.with_suffix(".json"))}
        if brief.resolve() in destinations or config.resolve() in destinations:
            raise PitchCraftError("Outputs must not replace the input brief or configuration")
        try:
            override = (
                TypeAdapter(Rate).validate_python(Decimal(rate)) if rate is not None else None
            )
            selected_style = (
                TypeAdapter(Style).validate_python(style) if style is not None else None
            )
        except (InvalidOperation, ValidationError):
            raise PitchCraftError(
                "Invalid --rate or --style. Rate: 0–100000 with at most 2 decimals. "
                "Style: friendly/professional/concise"
            ) from None
        try:
            if not brief.is_file():
                raise PitchCraftError("Brief must be a readable regular UTF-8 text file")
            with brief.open("rb") as stream:
                raw = stream.read(settings.inference.max_brief_chars * 4 + 1)
            content = raw.decode("utf-8")
        except (OSError, UnicodeError):
            raise PitchCraftError("Cannot read brief. Supply a readable UTF-8 text file") from None
        if not content.strip() or len(content) > settings.inference.max_brief_chars:
            raise PitchCraftError(
                f"Brief must contain 1–{settings.inference.max_brief_chars} characters"
            )
        adapter = OllamaAdapter(settings.inference)
        adapter.check_ready()
        console.print("Drafting with local Ollama (up to two bounded attempts)…")
        document = generate_document(content, settings, adapter, override, selected_style)
        md, sidecar = write_outputs(document, output, force)
        console.print(f"Saved {md} and {sidecar} ({document.inference_seconds:.1f}s)", markup=False)
        warnings = [
            line.missing_information
            for line in document.quotation.lines
            if line.missing_information
        ]
        warnings += document.proposal.human_review_flags + document.proposal.unanswered_questions
        warnings += [
            item.review_reason
            for item in document.proposal.scope
            if item.review_required and item.review_reason
        ]
        if not document.quotation.complete:
            console.print("INCOMPLETE QUOTATION: unpriced scope requires review.", style="yellow")
        for warning in warnings:
            # Do not echo model/brief prose into terminal logs.
            if warning:
                console.print(
                    "Review warning: see scope, questions and flags in the saved proposal."
                )
                break
        console.print("Review all AI-generated content and estimates before sending.")
    except PitchCraftError as error:
        fail(error)
    except OSError:
        fail(PitchCraftError("Cannot access paths. Check filenames and directory permissions"))
    finally:
        if adapter:
            adapter.close()
