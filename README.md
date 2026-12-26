# injected-prompt-overhead-meter

Measure how much of a gateway's reported prompt tokens you never sent, and whether the lane is only fit for bulk low-tier work.

Shell only: structure, pure verdict functions, and design notes distilled from real
operations work. No complete implementation of any probing/transport/billing system,
no secrets, no real addresses, accounts, or data.

## Where the idea comes from

A free gateway advertised a large weekly token allowance, but every request quietly carried several thousand injected prompt tokens that the caller never sent, with double-digit-second latency on top. The nominal quota looked generous; the effective quota — what fraction of each reported prompt was actually the caller's own text, and how little output came back per reported token — told a different story. The lane was kept, but only for bulk low-tier, non-sensitive work. This shell distils that judgement: compare declared prompt tokens against reported prompt tokens, compute the injected share, and tier the lane accordingly.

## Design notes

- The core signal is `reported - declared`: usage the provider reports beyond what the caller sent. No tokenizer guessing, no model fingerprinting — just the provider's own numbers against yours.
- `overhead_ratio >= 0.5` means most of every prompt is not yours: verdict `bulk_low_tier_only`, however large the advertised allowance.
- `overhead_ratio >= 0.2` is material for small requests, where fixed injection dominates; large batch prompts dilute it, which is exactly why the recommendation is tiering, not rejection.
- `effective_output_ratio` (completion over reported prompt + completion) keeps the other half of the story visible: a lane can have low injection and still return almost nothing.
- Pure functions only: sending probe requests and reading usage fields is the caller's job. No real provider, model, or account appears anywhere; all numbers in examples are invented.

## Usage

```bash
cat > sample.json <<'JSON'
{"name": "example-gateway", "declared_prompt_tokens": 120,
 "reported_prompt_tokens": 6420, "completion_tokens": 300, "latency_ms": 18000}
JSON
python3 src/cli.py sample.json; echo exit=$?
# {"verdict": "bulk_low_tier_only", "injected_tokens": 6300, "overhead_ratio": 0.9813, ...} exit=2
```

A JSON array of samples returns per-sample verdicts plus a summary; exit code is the worst verdict's.
Exit codes: 0 no/minor injection, 1 material overhead, 2 bulk low-tier only.

## Tests

```bash
python3 -m unittest discover -s test -v
```

Tests cover every verdict and its boundary values, using invented example data only.

## License

MIT. See [LICENSE](LICENSE).
