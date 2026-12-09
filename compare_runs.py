# Compare two runs of evaluate.py: which of Claude's answers changed between them?
# Used to measure consistency (the noise level) and to compare prompt versions or models.
import json

# Two VARIABLES holding STRINGS: the paths of the two run files to compare.
RUN_A = "eval/runs/2026-12-08_121148_dev.json" # put own file names here
RUN_B = "eval/runs/2026-12-09_115619_dev.json"

# READ two files, each into a DICTIONARY: a for the first run, b for the second.
with open(RUN_A) as f:
    a = json.load(f)
with open(RUN_B) as f:
    b = json.load(f)

# Print a header for each run: which prompt, which model, and its accuracy as a percentage.
print("Run A:", a["prompt"], a["model"], f"{a['accuracy']:.0%}")
print("Run B:", b["prompt"], b["model"], f"{b['accuracy']:.0%}")
print()

# Two counters, starting at 0.
changed = 0     # answers that differ between the runs
compared = 0    # answers compared in total

# LOOP through every NDA in run A. Each time around:
#   nda_id    = the NDA's number (a string)
#   answers_a = run A's five answers for that NDA (a dictionary)
for nda_id, answers_a in a["all_answers"].items():
    # IF run B skipped this NDA, there is nothing to compare, so move on.
    if nda_id not in b["all_answers"]:
        continue    # this NDA was skipped in run B, so there is nothing to compare
    answers_b = b["all_answers"][nda_id] # run B's five answers for the same NDA

    # LOOP INSIDE A LOOP: compare the two runs' answers, statement by statement.
    for name, answer in answers_a.items():
        compared += 1
        # IF the answers differ, count it and print what changed.
        if answers_b[name] != answer:
            changed += 1
            print(f"NDA {nda_id}, {name}: {answer} -> {answers_b[name]}")

# The bottom line: how many answers changed, out of how many compared.
print()
print(f"{changed} of {compared} answers changed between the two runs")
