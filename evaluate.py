# Evaluate the NDA reviewer: ask Claude about each NDA and compare with the annotators' answers.
import json
from datetime import datetime   # used to date each run's file
from dotenv import load_dotenv
import anthropic

load_dotenv()
client = anthropic.Anthropic()


# ---------- Section A: settings (change these between runs) ----------

MODEL = "claude-haiku-5-5"
PROMPT_FILE = "prompts/eval_prompt_v2.txt"
SPLIT = "dev"   # "dev" = the first 15 NDAs; "held_out" = the last 5


# ---------- Section B: load the test set and the instructions ----------

with open("eval/test_set.json") as f:
    test_set = json.load(f)

with open(PROMPT_FILE) as f:
    prompt_text = f.read()

questions = test_set["questions"]   # short name -> full wording of each statement

if SPLIT == "dev":
    ndas = test_set["ndas"][:15]    # the first 15
else:
    ndas = test_set["ndas"][15:]    # from number 15 to the end: the last 5


# ---------- Section C: the schema (one answer per statement, from three allowed values) ----------

properties = {}
for name in questions:
    properties[name] = {"type": "string", "enum": ["Entailment", "Contradiction", "NotMentioned"]}

schema = {
    "type": "object",
    "properties": properties,
    "required": list(questions),     # every statement must be answered
    "additionalProperties": False,
}


# ---------- Section D: a function that asks Claude about one NDA ----------

def ask_claude(nda_text):
    # List the statements, one per line.
    statement_lines = ""
    for name, wording in questions.items():
        statement_lines += f"- {name}: {wording}\n"

# Assemble the full message for Claude by joining five strings with +:
# my instructions, a STATEMENTS label, the five statements, an NDA label, and the NDA's text.
# \n means "new line"; the labels act like tab dividers in a review packet.

    message = prompt_text + "\n\nSTATEMENTS:\n" + statement_lines + "\nNDA:\n" + nda_text

    response = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        messages=[{"role": "user", "content": message}],
        output_config={"format": {"type": "json_schema", "schema": schema}},
    )

    # If Claude did not finish, hand back no answers (None), plus the response.
    if response.stop_reason != "end_turn":
        return None, response

    text = next(block.text for block in response.content if block.type == "text")
    return json.loads(text), response


# ---------- Section E: run the test on each NDA ----------

correct = 0
total = 0
tokens_in = 0
tokens_out = 0
skipped = []
mistakes = []
all_answers = {}    # every answer Claude gave, saved for checking consistency later
by_question = {}
for name in questions:
    by_question[name] = {"correct": 0, "total": 0}

number = 0
for nda in ndas:
    number += 1
    print(f"NDA {number} of {len(ndas)} (id {nda['id']})...")

    answers, response = ask_claude(nda["text"])
    tokens_in += response.usage.input_tokens
    tokens_out += response.usage.output_tokens

    if answers is None:
        print("   Skipped: Claude did not finish. Stop reason:", response.stop_reason)
        skipped.append(nda["id"])
        continue    # move straight on to the next NDA

    all_answers[str(nda["id"])] = answers

    # Compare each answer with the annotators' answer.
    for name in questions:
        expected = nda["answers"][name]
        got = answers[name]
        total += 1
        by_question[name]["total"] += 1
        if got == expected:
            correct += 1
            by_question[name]["correct"] += 1
        else:
            mistakes.append({"nda_id": nda["id"], "statement": name, "expected": expected, "got": got})


# ---------- Section F: report the score ----------

accuracy = correct / total if total > 0 else 0
print()
print(f"Overall: {correct} of {total} correct ({accuracy:.0%})")
for name, score in by_question.items():
    print(f"   {name}: {score['correct']} of {score['total']}")
print("Skipped:", len(skipped))
print("Tokens used:", tokens_in, "in,", tokens_out, "out")


# ---------- Section G: save this run under its own name ----------

stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")    # for example 2026-12-08_143015
run = {
    "date": stamp,
    "model": MODEL,
    "prompt": PROMPT_FILE,
    "split": SPLIT,
    "correct": correct,
    "total": total,
    "accuracy": round(accuracy, 3),
    "by_question": by_question,
    "tokens_in": tokens_in,
    "tokens_out": tokens_out,
    "skipped": skipped,
    "mistakes": mistakes,
    "all_answers": all_answers,
}
filename = f"eval/runs/{stamp}_{SPLIT}.json"
with open(filename, "w") as f:
    json.dump(run, f, indent=2)
print("Saved this run to", filename)
