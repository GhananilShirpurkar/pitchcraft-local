# Local quality evaluation

`briefs.json` contains 25 synthetic cases and explicit expected labels: website,
design only, API integration, automation, multiple services, ambiguous request,
unspecified deadline, unsupported work, missing identity, conflicting requirements,
broad scope, malicious embedded instructions, missing service IDs, ambiguous effort,
multi-currency (`JPY`, `EUR`, `INR`, `GBP`), zero-hour scope, and tight-budget
named client. No real client information is used.

From the project root with the virtual environment active:

```bash
python evals/evaluate.py --dry-run
python evals/evaluate.py --limit 1 --output out/eval-one.json
# Optional, slow on a CPU: 25 sequential cases; never parallel model calls.
python evals/evaluate.py --limit 25 --output out/eval-all.json
```

Each case allows at most two calls. At the default 180-second request timeout,
25 cases may consume many minutes. Use a fresh output path for each run.
Both the report and per-case Markdown/JSON pairs are saved for inspection.
The runner uses the same protected local adapter as the CLI and never pulls weights.

Automated checks measure final schema validity (and attempt count), exact service-ID
set matching, independent Decimal pricing agreement, questions when expected and
unpriced scope when expected. Exact set matching is deliberately strict and may be
an imperfect metric for broad or ambiguous briefs. These labels are review aids,
not ground truth about hours, business viability, or contractual obligations.
Latency is measured end to end around model generation, including a correction
attempt if needed; CPU/model loading can dominate it.

Unsupported claims cannot be reliably scored by arithmetic or another small heuristic.
`unsupported_claims_review: null` means **not reviewed**, never a pass. Review each
saved proposal using its checklist: invented identities, deadlines, credentials,
promises, pricing in prose, scope omissions, conflicts, and arbitrary terms. Also
review effort estimates manually. Set a separate annotated copy's label to pass/fail
and explain your judgment. No LLM judge or cloud validator is used.

Tests of the evaluation functions use fake adapters; they are not AI-quality results.
The initial delivery's real smoke run is one example, not this full benchmark.
See `docs/VERIFICATION.md` for exactly what ran. No full-dataset accuracy score is claimed.
