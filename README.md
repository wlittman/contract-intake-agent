# Contract Intake Agent

A prototype AI agent that reviews incoming NDAs against an in-house legal team's playbook, flags where they depart from it, and marks which issues need a lawyer. It is meant to help small legal teams handle routine contracts faster, so business teams get quick answers and lawyers spend their time on the issues that matter.

## What it does so far
- `review_nda.py`: reviews an NDA against my NDA playbook and returns a structured review (issues, severity, and whether a lawyer is needed).
- `evaluate.py`: measures how accurately the reviewer reads NDAs, against a published answer key. See [EVAL.md](EVAL.md).

## How it was built
Written in Python, using the Claude API with structured outputs, so every answer comes back in a fixed, predictable format that other software can use. The legal positions live in a separate playbook file, and the instructions to Claude are versioned prompt files tracked in Git, so either can be improved, and every change traced, without touching the code. Each version is measured against an answer key before it is relied on (see EVAL.md).

## Status
A prototype, built as part of a six-week plan. Next: connecting it to a real document source.