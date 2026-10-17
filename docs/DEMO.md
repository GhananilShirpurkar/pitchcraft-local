# Published repository and local demonstration

Repository: [GhananilShirpurkar/pitchcraft-local](https://github.com/GhananilShirpurkar/pitchcraft-local)

The source, tests, documentation, synthetic examples and dependency lockfile were
committed and pushed to public `main` with GitHub CLI on 2026-10-17. Local personal
configuration, virtual environment, caches and generated `out/` files are ignored.
The published proposal artifacts use only the synthetic example and sample configuration.

A fresh local run executed:

```bash
pitchcraft doctor
pitchcraft generate examples/client_brief.txt --rate 85 --style friendly --output out/github-demo.md
pytest -q --cov=pitchcraft --cov-report=term
ruff check .
ruff format --check .
```

Doctor reported the existing `qwen2.5:3b` model ready at the loopback endpoint.
The actual generation took 139.076 seconds in 1 attempt.
Both the [Markdown proposal](demo-proposal.md) and [canonical JSON](demo-proposal.json)
were saved. The model marked matched work unpriceable pending client approval;
Python withheld full-project totals and labeled the quote incomplete. Timeline
wording and some questions also require review. This remains a known model-quality
limitation; the demo does not establish suitability for client use.

The fresh offline checks passed: 170 tests, 98% statement coverage, Ruff lint and
format checks. [Full command output](demo-checks.txt) is preserved.

## Screenshots

The PNGs are actual window captures. No image generation or retouching was used.
The proposal screenshot shows a compact, read-only terminal excerpt of the saved
canonical data. The checks screenshot shows selected actual stdout lines; the full
output is linked above. This keeps the evidence readable without changing its results.

1. [Local doctor](screenshots/01-local-doctor.png)
2. [Completed generation](screenshots/02-local-generation.png)
3. [Generated proposal excerpt](screenshots/03-generated-proposal.png)
4. [Tests, coverage and lint](screenshots/04-tests-and-lint.png)

Copies are saved on the owner's Desktop in `PitchCraft-Local-Screenshots`.
The previous [verification record](VERIFICATION.md) describes the initial build,
its two earlier model smoke runs and the distinction between fixtures and inference.
The full 12-case AI-quality evaluation remains unrun.
