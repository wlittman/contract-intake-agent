# Contract Intake Agent

A prototype AI agent that reviews incoming NDAs against an in-house legal team's playbook, flags where they depart from it, and marks which issues need a lawyer. It is meant to help small legal teams handle routine contracts faster, so business teams get quick answers and lawyers spend their time on the issues that matter.

## What it does so far
- `review_nda.py`: reviews an NDA against my NDA playbook and returns a structured review (issues, severity, and whether a lawyer is needed).
- `evaluate.py`: measures how accurately the reviewer reads NDAs, against a published answer key. See [EVAL.md](EVAL.md).
- `agent.py`: an intake agent. Given one instruction, it lists the contracts in a Google Drive folder, reads each one, decides whether it is an NDA, reviews the NDAs against my playbook, and records a routing decision for each: "contracts manager can sign" or "needs a lawyer."

## How it was built
Written in Python, using the Claude API with structured outputs, so every answer comes back in a fixed, predictable format that other software can use. The legal positions live in a separate playbook file, and the instructions to Claude are versioned prompt files tracked in Git, so either can be improved, and every change traced, without touching the code. Each version is measured against an answer key before it is relied on (see EVAL.md).

## Status
- A prototype, built as part of a six-week plan.
- The agent now connects to a real document source.
- Next: security and production readiness

## Guardrails
- Read-only access to Google Drive (OAuth, read-only scope).
- Routing rules enforced in code: anything that is not a readable NDA, and any NDA with an issue that needs a lawyer, goes to a lawyer, whatever the model recommends.
- A limit on the number of steps per run.
- Every decision written to an audit log, with the reasons and whether a rule overrode the model.
- The agent only recommends; a person makes the final decision.

## Sources

`samples/contractnli_nda_4.txt` and the Week 3 test set (`eval/test_set.json`) come from the ContractNLI dataset (Koreeda and Manning, 2021), used under the CC BY 4.0 license. See `eval/SOURCE.md` for details.
