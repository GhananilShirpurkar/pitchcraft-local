# Verification — 2026-10-17

This is the initial implementation record, written before GitHub publication.
See [the repository demo](DEMO.md) for the later publication and fresh local run.

The project was created in `/home/koanoir/Desktop/Projects/04_hackathons/pitchcraft-local`.
The destination was absent at inspection; sibling projects were left untouched.
There was no enclosing Git repository. No commits, pushes, publication or remote
resources were created. A local example `pitchcraft.yaml` is ready for editing.

## Passed

- Python 3.12.13 virtual environment and editable installation.
- 170 offline tests: configuration, strict proposal schema, rate precedence,
  Decimal rounding, complete/incomplete quotes, privacy bypass cases, bounded
  correction, timeout/connection/missing-model errors, CLI, renderer, file-pair
  rollback, independent evaluation arithmetic and dataset validation.
- Test coverage: 507 of 516 executable statements, 98% rounded. Pricing module: 100%.
  Coverage is not a claim about AI correctness.
- `ruff check .` and `ruff format --check .`.
- `python -m pip check`: no broken requirements.
- `uv lock --check`: tested dependency lock is consistent.
- Wheel and source-distribution builds. The wheel includes the init YAML template.
  Source archive inspection found no virtual environment, local config or `out/` artifacts.
- Offline installation of the built wheel and `--help`, `init`, `doctor` from a fresh
  directory outside the source tree; no editable source import was needed.
- `pitchcraft init`: created a valid config; existing-file protection verified by CLI tests.
- `pitchcraft doctor`: local endpoint reachable; configured `qwen2.5:3b` installed.
- Dataset dry-run: all 12 synthetic evaluation records valid, with no model call.
- Hand-authored fixture rendering: Markdown/JSON pair reproduces USD 960–1440 at
  configured example rates; CLI mock with --rate 85 produces USD 1040–1560.
- Installed model license verified with `ollama show qwen2.5:3b --license`, as well
  as the official Ollama model card and upstream Qwen license.

## Real local inference — completed, with quality limitations

Two sequential smoke runs used the already installed `qwen2.5:3b` model (manifest
prefix `357c53fb659c`), with 2 CPU threads, GPU disabled, 8192 context tokens,
2048 maximum output tokens and a 180-second request timeout. No weights were
pulled. Both used `examples/client_brief.txt`, --rate 85 and --style friendly.

- First run: 107.406 seconds, one attempt; saved `out/proposal.md` and `.json`.
- After clarifying priceability versus pending approval in the prompt: 139.568 seconds,
  one attempt; saved `out/confirmed-proposal.md` and `.json`.

These are measured single-run generation times, including runtime/model load costs,
not benchmark averages, speed guarantees or a comparison of models. Both proposals
validated and selected catalogue service IDs. Both nevertheless marked matched work
unpriceable because client approval was pending. Python preserved that uncertainty,
returned null full-project totals and labeled the quotations incomplete. Independent
reference arithmetic agrees with both canonical JSON artifacts. No invented full
price was presented. Complete-price behavior is demonstrated by the fixture and
mocked tests, rather than claimed for these two real runs.

Manual inspection also found overbroad effort estimates, a question phrased from the
wrong role, and inconsistent tentative timelines. The second summary mentions two
weeks while its phases could imply four; it requires review before use. These are
known model-quality weaknesses, not passing quality judgments. The renderer now
places a provisional-draft notice at the top and avoids advertising a zero subtotal
when no lines can be priced. Saved smoke Markdown was re-rendered from the unchanged
canonical JSON; that was not another inference call.

[Second real smoke proposal](local-smoke-proposal.md) and its
[canonical JSON](local-smoke-proposal.json) are retained with synthetic/example data.
The sample under `examples/expected_proposal.*` is separately hand-authored, with
zero inference attempts and zero inference seconds; it is not a model result.

## Not run / not established

- The complete 12-case AI-quality evaluation has not run. No accuracy, unsupported-
  claims success rate, or full-dataset schema-validity rate is claimed.
- No user study, commercial validation, production-hardening audit, whole-machine
  firewall configuration or independent CPU/RAM benchmark was performed.
- The app did not change Ollama's service environment. Cloud-disable state and
  arbitrary local model/proxy provenance remain outside doctor readiness checks.
- Runtime checks used Python 3.12.13; other supported Python versions were not tested here.
- DevRelay community/challenge discovery returned account-not-connected errors.
  No community consensus, challenge eligibility, deadline or submission readiness
  was inferred from those failed requests.

## Priority before submission

1. Review the specific challenge's current rules, repository/license requirements,
   and required submission format. No eligibility claim has been made.
2. Resolve the Qwen 3B model's separate commercial licensing for intended use.
   Source code is MIT; model weights are under the Qwen Research License.
3. Run the 12-case evaluation sequentially and manually annotate unsupported claims,
   service matching, scope omissions, timelines and effort realism. Improve priceability
   calibration with the existing model before presenting it as useful for paid workflows.
4. Edit your own catalogue and terms; record a synthetic-data terminal demonstration.
   Consider a validated revision command or estimate calibration only after core quality review.
