# PitchCraft Local

[![CI](https://github.com/GhananilShirpurkar/pitchcraft-local/actions/workflows/ci.yml/badge.svg)](https://github.com/GhananilShirpurkar/pitchcraft-local/actions/workflows/ci.yml)

A small Python CLI that turns a client brief into an editable freelance proposal
with itemized pricing. It targets independent freelancers who maintain their own
service catalogue and want to evaluate drafting with a local open-weight model.
No cloud LLM API, paid subscription, telemetry, database or frontend is required.

**Model licensing matters:** the default `qwen2.5:3b` uses the Qwen Research
License. Commercial use requires resolving licensing with the licensor. This
repository's MIT code license does not license the model weights. Read
[MODEL_LICENSE.md](MODEL_LICENSE.md) before using it for paid work.

Implemented: `init`, `doctor`, `generate`, validated YAML/JSON, bounded local
inference with one correction attempt, deterministic Decimal pricing, unknown
service handling, Markdown/JSON pairs, offline tests, and a 25-case evaluation runner.
This is an MVP for evaluation; passing tests does not establish production readiness,
commercial demand, accurate effort estimates or guaranteed time savings.

## Local terminal demo

The project is published at [GhananilShirpurkar/pitchcraft-local](https://github.com/GhananilShirpurkar/pitchcraft-local).
These are actual screenshots of the CLI running locally with synthetic input and the existing `qwen2.5:3b` model.
See [demo details and limitations](docs/DEMO.md).

![Local model readiness check](docs/screenshots/01-local-doctor.png)

![Actual generated proposal excerpt](docs/screenshots/03-generated-proposal.png)

[Generation result](docs/screenshots/02-local-generation.png) · [Offline tests and lint](docs/screenshots/04-tests-and-lint.png)

## How it works

```mermaid
flowchart LR
    B[Untrusted UTF-8 brief] --> L[Local Ollama: qwen2.5:3b]
    C[Validated catalogue and tone] --> L
    L --> V[Pydantic proposal validation]
    V --> P[Deterministic Python pricing]
    R[Configured rates and terms] --> P
    P --> J[Canonical JSON]
    J --> M[Markdown presentation]
    M --> H[Freelancer review and editing]
```

The model drafts scope and estimates hours. Python checks service IDs, applies
rate precedence and computes prices. Business contacts, rates and configured terms
are not needed in the model prompt. Terms are rendered from configuration.
No model-generated commands or code run. No tools are exposed to the model.

## Design Decisions

- **`Decimal` over `float` for pricing:** [pricing.py](src/pitchcraft/pricing.py) uses
  `Decimal` arithmetic with `ROUND_HALF_UP` per line item before summing, avoiding
  binary floating-point rounding drift across line items and totals. Monetary fields
  are excluded from the model draft schema ([schemas.py](src/pitchcraft/schemas.py))
  and computed solely in Python.
- **Local inference only:** [privacy.py](src/pitchcraft/privacy.py) and
  [ollama_client.py](src/pitchcraft/ollama_client.py) enforce validated loopback
  endpoints with `trust_env=False` and redirects disabled, and reject cloud-tagged
  or registry-qualified models. Keeping inference local protects client briefs and
  eliminates cloud API billing risk.
- **At most one correction attempt:** [generator.py](src/pitchcraft/generator.py)
  allows one initial draft plus at most one fresh retry without echoing invalid
  output back into the prompt, and does not retry timeouts or connection failures.
  Bounding retries keeps CPU latency predictable and prevents infinite retry loops.
- **Evaluation harness separate from unit tests:** [tests/](tests/) runs offline
  with network sockets disabled and mocked/fixture responses to verify deterministic
  pricing, schemas, privacy guards and CLI behavior. [evals/evaluate.py](evals/evaluate.py)
  runs sequentially against a real local model to measure schema validity, service
  matching, pricing agreement and latency—a separate model-quality signal that does
  not block fast, deterministic CI.

## Requirements and Linux setup

Python 3.11+, Linux, Ollama with the **existing** `qwen2.5:3b` model, and space for
a Python virtual environment. Designed for an i3 / 8 GB RAM machine; CPU execution
is explicit and integrated-graphics acceleration is not assumed. Requests are
sequential; model weights are released after each response (`keep_alive=0`).

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
ollama --version
ollama list                 # Verify qwen2.5:3b is already present; no pull required.
pitchcraft init
# Edit pitchcraft.yaml: identity, catalogue, rates, contact and business terms.
pitchcraft doctor
pitchcraft generate examples/client_brief.txt \
  --rate 85 --style friendly --output out/proposal.md
```

If `venv` or pip is unavailable, install your distribution's Python venv/pip
package. As an alternative with an existing uv installation:

```bash
uv venv .venv --python python3
uv pip install --python .venv/bin/python -e '.[dev]'
source .venv/bin/activate
# For the exact tested dependency set instead, use: uv sync --extra dev --frozen
```

Ollama is already installed on the target machine. For another Linux installation,
follow [Ollama's official Linux instructions](https://docs.ollama.com/linux).
Initial software/model installation can require internet access. This app never
installs, pulls or downloads weights, including after errors.

If the local server is stopped, start it in another terminal:

```bash
OLLAMA_NO_CLOUD=1 OLLAMA_HOST=127.0.0.1:11434 ollama serve
```

An existing system service needs its environment configured at the service, not
just in your client terminal. See the privacy setup below. Do not start a competing
server if the service is already running.

## Configuration and commands

`pitchcraft init` creates a commented `pitchcraft.yaml` in the current directory.
It refuses existing files. `pitchcraft.yaml.example` documents the default template;
the same template is packaged so installed wheels support `init` anywhere.
All commands accept `--config PATH` (`-c PATH`); the default is the current directory's
`pitchcraft.yaml`. Personal config and `out/` are ignored by Git.

The catalogue uses stable IDs such as `web_design`, `web_development`,
`api_integration`, `automation`. Keep descriptions concise. Example rates are
illustrative values, not market benchmarks. Set payment terms and revision policy
explicitly; no taxes, fees or discounts are invented or applied.

```bash
pitchcraft init --config demo.yaml
pitchcraft doctor --config demo.yaml
pitchcraft generate examples/client_brief.txt --config demo.yaml \
  --rate 85.00 --style concise --output out/demo.md
pitchcraft generate examples/client_brief.txt --output out/demo.md --force
pitchcraft --help
```

`doctor` checks Python, config, normalized loopback endpoint, reachability and local
model availability through `/api/tags`. It never loads a model or sends a brief.
It reports API readiness, not inference quality, cloud-disable state, model
provenance, or free RAM guarantees. An actual generation may still fail.

`generate` accepts a UTF-8 file and creates both `.md` and `.json` paths. Output
must end in `.md`. Existing files are protected unless `--force` is provided.
The input brief and configuration cannot be output destinations. Exit codes:
0 = saved successfully (possibly incomplete, prominently labeled), 1 = model/runtime
failure, 2 = invalid input/configuration or filesystem failure. Standard CLI syntax
errors also use 2. Errors omit brief/model-response content.

Boundaries: 32 KiB configuration; 12 catalogue services; 4000 brief characters by
default (configurable up to 8000); 16 scope items; 8 phases; bounded text fields;
10000 hours maximum per item and across the whole proposal. Empty scopes are
rejected; zero-hour scopes and zero rates are allowed. Rates must be finite,
nonnegative, at most 100000, with at most 2 decimal places. Hours allow 2 decimals.
Currencies implemented: USD, INR, EUR, GBP, CAD, AUD, JPY. Other currency codes
are rejected rather than assigned an incorrect precision.

Inference defaults: `qwen2.5:3b`, 2 CPU threads, temperature 0, 8192-token context,
2048 output tokens, 180-second timeout per attempt, 5-second connection timeout,
maximum 2 attempts. Config limits cap context at 16384, output at 4096, timeout
at 600 seconds. A correction starts fresh without echoing invalid output. Timeout
or connection errors are not retried. Old runtimes without JSON Schema support
fail with an upgrade/support explanation; there is no silent unstructured fallback.
Keep long briefs and catalogues short enough for the configured context window;
context truncation by the runtime can still reduce quality.

## Pricing rules

1. Explicit service hourly rates take precedence.
2. `--rate` replaces the default only for services without an explicit rate.
3. Otherwise use the configured default hourly rate.

For each priced scope item, minimum/maximum cost equals minimum/maximum hours
multiplied by the resolved hourly rate. Money is Decimal throughout, rounded with
`ROUND_HALF_UP` **per line**, then summed. USD, INR, EUR, GBP, CAD and AUD use 2
monetary decimal places; JPY uses 0. Hourly-rate precision remains up to 2 decimals,
including JPY. No currency conversion takes place.

Unknown service IDs are replaced with null and flagged for review, preserving the
scope description. Model-marked unpriceable items are also flagged. Missing scope
information stays visible. Any unpriced item makes the quote incomplete:
`total_minimum` and `total_maximum` become null; priced subtotals exclude unpriced
work and are explicitly labeled partial in Markdown. Review-required matched items
may carry tentative estimates, always subject to confirmation. All scope items
are treated as required; optional scope packages are not implemented.

The JSON `quotation` stores hours, resolved rates, CLI/default inputs, currency,
rounded lines, partial subtotals and complete totals. A configuration snapshot,
validated proposal, attempt count and measured generation duration make it
reviewable. Pricing fields in model output are rejected by the draft schema and
never replace Python calculations. The JSON is canonical; editing Markdown does
not update JSON, and hand-editing JSON does not automatically revalidate or reprice it.

## Example and reproducible demonstration

Input (`examples/client_brief.txt`):

> I need a modern landing page for my consulting business. It should work well on
> mobile, explain our three services, include a contact form, and be ready in about
> two weeks. My existing logo and copy are available. Please quote for design and development.

[Sample Markdown](examples/expected_proposal.md) and its
[JSON sidecar](examples/expected_proposal.json) use a **hand-authored synthetic draft**,
not a benchmark or a claim about real effort. Reproduce without Ollama:

```bash
python examples/render_sample.py --output out/sample.md
```

The fixture has 4–6 design hours at USD 90 and 8–12 development hours at USD 75,
for USD 960–1440. With `--rate 85` on an identical generated scope, only development
changes and the total would be USD 1040–1560. Real model scopes/estimates will vary.
The draft asks where form submissions go and labels the two-week timeline tentative.
The real local smoke run, if completed, is separately recorded in
[verification](docs/VERIFICATION.md).

To record a terminal demo using Linux `script` (util-linux), run this in a clean
demo directory with the editable installation active:

```bash
script -q demo.typescript
pitchcraft init
pitchcraft doctor
pitchcraft generate /absolute/path/to/pitchcraft-local/examples/client_brief.txt \
  --rate 85 --style friendly --output out/demo.md
cat out/demo.md
exit
```

Use synthetic information; the recording and output files contain proposal data.
For a no-model walkthrough, run `examples/render_sample.py` from the repo root and
clearly label it a fixture demo. A recording must not imply fixture latency is model latency.

## Privacy model

The application only connects to validated HTTP(S) loopback endpoints: literal
loopback IPv4 or IPv6 `::1`, and `localhost` pinned to `127.0.0.1`. Standard URL/IP
parsing rejects remote hosts, userinfo, paths, fragments, queries, escaped hosts,
IPv4-mapped IPv6 addresses and malformed ports. Proxies and redirects are disabled;
environment `OLLAMA_HOST` cannot change the endpoint, and environment API keys are
not forwarded. Cloud-tagged and registry-qualified model names are rejected.
There is no external inference, analytics, web search or telemetry integration.
No application logging includes the full brief or response. Saved proposals and
configuration snapshots are sensitive local files (staged outputs use mode 0600).

Client briefs remain in a separate user message and are explicitly untrusted.
Schema validation, catalogue matching, independent prices, escaped Markdown and
human-review flags reduce prompt-injection risks. Simple suspicious-phrase
flagging is only a review aid. These controls do **not** guarantee factual accuracy,
confidentiality, complete scope extraction or perfect prompt-injection protection.
A model may still invent misleading prose; review every draft, especially numbers
in narrative text. Do not put secrets into briefs. Local admins and other processes
with appropriate access may read files/memory. Inference errors omit raw content,
but a separately configured Ollama server/logger is outside this program's control.

Disable Ollama's cloud functionality using its
[documented configuration](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features):
set `OLLAMA_NO_CLOUD=1` in the **server** environment, or merge
`"disable_ollama_cloud": true` into `~/.ollama/server.json`, then restart Ollama.
Do not replace other existing server settings. For the official Linux systemd service:

```bash
sudo systemctl edit ollama.service
# Add these lines in the editor:
# [Service]
# Environment="OLLAMA_NO_CLOUD=1"
# Environment="OLLAMA_HOST=127.0.0.1:11434"
sudo systemctl daemon-reload
sudo systemctl restart ollama.service
# Check Ollama logs for: Ollama cloud disabled: true
```

This repository does not change your system service automatically. A loopback
address does not prove the process listening there is trustworthy; a local proxy
or custom model alias could change server behavior. Protect and configure your
runtime independently. The application is **not an OS firewall**; other apps can
still use the internet. Initial dependency/model downloads can require it. Strict
whole-machine offline isolation needs OS/network controls beyond this application.

## Tests, evaluation and contributing

```bash
python -m pip install -e '.[dev]'
pytest --cov=pitchcraft --cov-report=term-missing
ruff check .
ruff format --check .
python evals/evaluate.py --dry-run
# Optional, one real case; see evals/README.md before running all 25.
python evals/evaluate.py --limit 1 --output out/eval-one.json
```

Tests forbid socket connections and use injected fake responses or HTTP mock
transports. They need no internet, running server or model weights. Coverage is a
measure of exercised code, not AI quality. [Evaluation](evals/README.md) separately
checks schema validity, exact service matching, independent pricing agreement,
missing information and real latency. Unsupported claims/effort realism need
manual review and are never silently counted as passes.

Evaluation status (`qwen2.5:3b`, CPU): `--dry-run` validates all 25 synthetic cases.
A full `--limit 25` run was stopped after 4 cases (~69–109 s/case on CPU); in that
partial sample, 0/4 were fully priced and 4/4 were flagged for review. The full
25-case run remains pending.

Contributions: open a focused issue/PR with synthetic reproduction input, keep
local-only and deterministic-pricing boundaries intact, add observable-behavior
tests for substantive changes, and run the commands above. Never include real
client briefs, personal config, model weights or secret logs. No contribution is
committed or published automatically.

## Limitations and next steps

- Model hours, prose, service matching and deadlines need human review; no customer
  validation or full AI-quality benchmark is claimed.
- CPU generation may be slow or exceed the request timeout; shorten prompts first.
- Two file paths cannot be replaced as one atomic filesystem transaction. Writes
  stage both files and roll back normal failures, but power loss/process termination
  between publication steps can leave an inconsistent pair. Inspect both after interruption.
- No tax/discount rules, currency conversion, revision command, PDF, UI, database,
  authentication, cloud synchronization or automatic model downloads.
- Before a public challenge submission: review the exact challenge rules, finish
  the 25-case human quality review, resolve model licensing for intended use, and
  record a synthetic-data demo. Optional later improvements: calibrated estimates,
  evidence-based scope matching and a validated revision workflow.

Source: [MIT](LICENSE). Model: [separate Qwen Research License](MODEL_LICENSE.md).
