"""Reproduce the hand-authored example without running Ollama (from project root)."""

import argparse
from pathlib import Path

from pitchcraft.config import load_config
from pitchcraft.generator import Document
from pitchcraft.outputs import write_outputs
from pitchcraft.pricing import quote
from pitchcraft.schemas import Proposal

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=Path, default=Path("out/sample.md"))
args = parser.parse_args()
config = load_config(Path("pitchcraft.yaml.example"))
proposal = Proposal.model_validate_json(Path(__file__).with_name("sample_draft.json").read_text())
document = Document(
    proposal=proposal,
    quotation=quote(proposal, config),
    configuration=config,
    style=config.tone,
    attempts=0,
    inference_seconds=0,
)
md, js = write_outputs(document, args.output)
print(f"Saved {md} and {js}. Hand-authored fixture, not an inference benchmark.")
