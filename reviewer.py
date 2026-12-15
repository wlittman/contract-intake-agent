# The NDA reviewer as a reusable function: review any NDA text against my playbook.
import json
from dotenv import load_dotenv
import anthropic

load_dotenv()
client = anthropic.Anthropic()

# My Fernway NDA positions, read once when this file is imported.
with open("prompts/nda_playbook.txt") as f:
    PLAYBOOK = f.read()

# The review form (the same schema as Week 2).
SCHEMA = {
    "type": "object",
    "properties": {
        "agreement_type": {"type": "string", "enum": ["mutual", "one-way", "unclear"]},
        "term": {"type": "string"},
        "governing_law": {"type": "string"},
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "clause": {"type": "string"},
                    "what_the_nda_says": {"type": "string"},
                    "playbook_position": {"type": "string"},
                    "severity": {"type": "string", "enum": ["low", "medium", "high"]},
                    "needs_lawyer": {"type": "boolean"},
                },
                "required": ["clause", "what_the_nda_says", "playbook_position", "severity", "needs_lawyer"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["agreement_type", "term", "governing_law", "issues"],
    "additionalProperties": False,
}


def review_nda_text(nda_text):
    # Build the instructions: guidance, then my playbook, then the NDA.
    instructions = (
        "You are reviewing an NDA for a business team. "
        "Compare the NDA to the playbook positions below. "
        "List each clause that departs from the playbook as an issue. "
        "List the issues in the order the clauses appear in the NDA. "
        "Mark needs_lawyer as true whenever the playbook says the point must go to a lawyer.\n\n"
        "PLAYBOOK:\n" + PLAYBOOK + "\n\nNDA:\n" + nda_text
    )

    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=16000,
        messages=[{"role": "user", "content": instructions}],
        output_config={"format": {"type": "json_schema", "schema": SCHEMA}},
    )

    # If Claude did not finish, hand back nothing rather than a broken review.
    if response.stop_reason != "end_turn":
        return None

    text = next(block.text for block in response.content if block.type == "text")
    return json.loads(text)
