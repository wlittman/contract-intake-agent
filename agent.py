# The Contract Intake Agent: Claude chooses the steps; my code runs the tools and enforces the rules.
import json
from datetime import datetime
from dotenv import load_dotenv
import anthropic

# The agent runs here, on my Mac. Google Drive is only the intake inbox it reads from, read-only.
# Claude runs at Anthropic; this program sends it messages over the API.
from drive_tools import list_contracts, read_contract
from reviewer import review_nda_text

load_dotenv()
client = anthropic.Anthropic()



# ---------- Section A: settings ----------

MODEL = "claude-haiku-5-5"
MAX_STEPS = 30                          # guardrail: the most steps allowed in one run
# JSONL = one JSON record per line. Each decision is added as a new line; old lines are never rewritten.
LOG_FILE = "outputs/intake_log.jsonl"   # the audit log


# ---------- Section B: the agent's instructions ----------

# These instructions set the ORDER of the agent's work (list, read, decide, review, record).
# Claude follows them by judgment; nothing here is enforced. The enforcement is in Section D.
# Claude decides whether a document is an NDA by reading it. No code checks that.
# The playbook is NOT here. Only reviewer.py sends my playbook to Claude.
# The Week 3 eval prompts are not used anywhere in the agent. They were for testing only.
SYSTEM = (
    "You are a contract intake assistant for an in-house legal team. "
    "Process every document in the Contract Intake folder. "
    "First list the documents. Then, for each one: read it, decide whether it is a non-disclosure agreement (NDA), "
    "and if it is an NDA, review it with review_nda. "
    "Then record exactly one decision for every document with record_decision. "
    "Recommend contracts_manager_can_sign only for an NDA whose review has no issue marked needs_lawyer. "
    "Recommend needs_lawyer for everything else, including any document that is not an NDA or cannot be read. "
    "You only recommend; a person makes the final decision. "
    "When every document has a recorded decision, reply with a short summary."
)


# ---------- Section C: the tools Claude may ask for ----------

# A menu, not the tools themselves. Claude reads each name and description to decide WHEN to use a tool.
# input_schema says what Claude must supply. Claude gets each file_id from list_contracts' result
# and copies it into later requests. The real work happens in my functions, called in Section D.
TOOLS = [
    {
        "name": "list_contracts",
        "description": "List the documents in the Contract Intake folder. Returns each document's name and file_id.",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "read_contract",
        "description": "Read the text of one document. Returns the text, or a note if the document cannot be read.",
        "input_schema": {
            "type": "object",
            "properties": {"file_id": {"type": "string", "description": "The file_id from list_contracts"}},
            "required": ["file_id"],
        },
    },
    {
        "name": "review_nda",
        "description": "Review one NDA against the legal team's NDA playbook. Returns the issues found, each with a severity and whether a lawyer is needed. Use only for NDAs.",
        "input_schema": {
            "type": "object",
            "properties": {"file_id": {"type": "string", "description": "The file_id from list_contracts"}},
            "required": ["file_id"],
        },
    },
    {
        "name": "record_decision",
        "description": "Record the routing decision for one document in the audit log. Call exactly once per document.",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_id": {"type": "string"},
                "file_name": {"type": "string"},
                "document_type": {"type": "string", "enum": ["nda", "not_nda", "unreadable"]},
                "recommendation": {"type": "string", "enum": ["contracts_manager_can_sign", "needs_lawyer"]},
                "reasons": {"type": "string", "description": "One or two sentences explaining the recommendation"},
            },
            "required": ["file_id", "file_name", "document_type", "recommendation", "reasons"],
        },
    },
]


# ---------- Section D: running the tools, with the guardrails in code ----------

# Saves each review, so the routing rules can check the actual review, not what Claude says about it.
reviews = {}   # file_id -> the review, kept so the routing rules can check it


def run_tool(name, tool_input):
    # Carry out the tool Claude asked for, and hand back the result as text.
    if name == "list_contracts":
        summary = []
        for f in list_contracts():
            summary.append({"name": f["name"], "file_id": f["id"]})
        return json.dumps(summary)

    elif name == "read_contract":
        text = read_contract(tool_input["file_id"])
        if text is None:
            return "This document cannot be read (it is not plain text or a Google Doc)."
        return text

    elif name == "review_nda":
        text = read_contract(tool_input["file_id"])
        if text is None:
            return "This document cannot be read, so it cannot be reviewed."
        review = review_nda_text(text)
        if review is None:
            return "The review did not finish."
        reviews[tool_input["file_id"]] = review   # keep it for the routing rules
        return json.dumps(review)

    elif name == "record_decision":
        return record_decision(tool_input)

    else:
        return "Unknown tool: " + name


# Two decisions are made here. Claude's recommendation arrives in "decision".
# My code then applies three rules to the facts, whatever Claude recommended.
# Severity and needs_lawyer come from my playbook, through reviewer.py.
# If the final routing differs from Claude's recommendation, overridden_by_rule is true.
def record_decision(decision):
    # Apply the routing rules in code, whatever Claude recommended, then write to the audit log.
    file_id = decision["file_id"]
    final = decision["recommendation"]
    rule = "Claude's recommendation stands."

    # Rule 1: anything that is not a readable NDA goes to a lawyer.
    if decision["document_type"] != "nda":
        final = "needs_lawyer"
        rule = "Rule: not a readable NDA, so it goes to a lawyer."
    # Rule 2: an NDA that was never reviewed goes to a lawyer.
    elif file_id not in reviews:
        final = "needs_lawyer"
        rule = "Rule: the NDA was not reviewed, so it goes to a lawyer."
    # Rule 3: any issue marked needs_lawyer sends the NDA to a lawyer.
    else:
        for issue in reviews[file_id]["issues"]:
            if issue["needs_lawyer"]:
                final = "needs_lawyer"
                rule = "Rule: at least one issue needs a lawyer."

    overridden = final != decision["recommendation"]
    entry = {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "file_name": decision["file_name"],
        "file_id": file_id,
        "document_type": decision["document_type"],
        "claude_recommendation": decision["recommendation"],
        "final_routing": final,
        "overridden_by_rule": overridden,
        "rule": rule,
        "reasons": decision["reasons"],
    }
    # "a" means append: add a line to the end of the log, never replace it.
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")

    print(f"   Recorded: {decision['file_name']} -> {final}")
    if overridden:
        print("   (Claude's recommendation was overridden by a rule.)")
    return f"Recorded. Final routing: {final}."


# ---------- Section E: the agent loop ----------

messages = [{"role": "user", "content": "Process the Contract Intake folder now."}]
finished = False

# The agent loop. Claude asks for one tool; my code runs it; the result goes back; repeat.
# It stops when Claude says it is done (end_turn) or after MAX_STEPS, whichever comes first.
# This section RUNS (lines at the left edge). Sections C and D only DEFINE.
for step in range(1, MAX_STEPS + 1):
    response = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        tools=TOOLS,
        tool_choice={"type": "auto", "disable_parallel_tool_use": True},   # one tool at a time
        messages=messages,
    )
    # Keep Claude's reply in the conversation, so it remembers what it has done.
    messages.append({"role": "assistant", "content": response.content})

    if response.stop_reason == "tool_use":
        # Claude asked for a tool: run it, and send the result back.
        tool_use = next(block for block in response.content if block.type == "tool_use")
        print(f"Step {step}: {tool_use.name} {tool_use.input}")
        result = run_tool(tool_use.name, tool_use.input)
        messages.append({
            "role": "user",
            "content": [{"type": "tool_result", "tool_use_id": tool_use.id, "content": result}],
        })

    elif response.stop_reason == "end_turn":
        # Claude says it is done: print its summary.
        print()
        for block in response.content:
            if block.type == "text":
                print(block.text)
        finished = True
        break

    else:
        print("Stopped early. Stop reason:", response.stop_reason)
        break

if not finished:
    print("The agent did not finish. Check the audit log for what was recorded.")
