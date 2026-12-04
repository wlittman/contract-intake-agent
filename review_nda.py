# ---------- Setup ----------

# json is built into Python: it converts between JSON text and Python dictionaries.

import json
from dotenv import load_dotenv   # reads the .env file
import anthropic                 # Anthropic's package for talking to Claude

# Load the API key from .env, then create the connection to Claude.
load_dotenv()
client = anthropic.Anthropic()


# ---------- Read the two files ----------

# The NDA to review. Reading the file into a variable
with open("samples/falcon_nda.txt") as f:
    nda_text = f.read()

# My Fernway NDA positions, kept in their own file, separate from the code.
with open("prompts/nda_playbook.txt") as f:
    playbook = f.read()


# ---------- The schema: the form Claude's answer must fill in ----------

schema = {
    "type": "object",            # the whole answer is one filled-in form
    "properties": {              # the fields on the form:
        # Chosen from a fixed list ("enum"), so answers stay consistent.
        "agreement_type": {"type": "string", "enum": ["mutual", "one-way", "unclear"]},
        "term": {"type": "string"},             # free text
        "governing_law": {"type": "string"},    # free text
        # A list ("array") of issues. Each issue is its own small form.
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "clause": {"type": "string"},              # which clause
                    "what_the_nda_says": {"type": "string"},   # short description
                    "playbook_position": {"type": "string"},   # what my playbook says instead
                    "severity": {"type": "string", "enum": ["low", "medium", "high"]},
                    "needs_lawyer": {"type": "boolean"},       # True or False
                },
                # Every field on each issue must be filled in, and no extra fields are allowed.
                "required": ["clause", "what_the_nda_says", "playbook_position", "severity", "needs_lawyer"],
                "additionalProperties": False,
            },
        },
    },
    # Every field on the main form must be filled in, and no extra fields are allowed.
    "required": ["agreement_type", "term", "governing_law", "issues"],
    "additionalProperties": False,
}


# ---------- The instructions to Claude ----------

# Several pieces of text joined into one, then the playbook and the NDA added with +.
instructions = (
    "You are reviewing an NDA for a business team. "
    "Compare the NDA to the playbook positions below. "
    "List each clause that departs from the playbook as an issue. "
    "Mark needs_lawyer as true whenever the playbook says the point must go to a lawyer.\n\n"
    "PLAYBOOK:\n" + playbook + "\n\nNDA:\n" + nda_text
)


# ---------- Send the request ----------

response = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=16000,   # room for the full review; too low and the answer gets cut off
    messages=[{"role": "user", "content": instructions}],
    # The new part: tells Claude to answer using my schema.
    output_config={"format": {"type": "json_schema", "schema": schema}},
)

# Check that Claude finished: "end_turn" means done; "max_tokens" means it was cut off.
print("Stop reason:", response.stop_reason)


# ---------- Turn the answer into a dictionary and save it ----------

# Find the text part of Claude's answer.
text = next(block.text for block in response.content if block.type == "text")

# Convert the JSON text into a Python dictionary.
review = json.loads(text)

# Save the review as a readable JSON file ("w" means open for writing).
with open("outputs/falcon_review.json", "w") as f:
    json.dump(review, f, indent=2)

# Report what happened and what it cost.
print("Review saved. Issues found:", len(review["issues"]))
print("Tokens used:", response.usage.input_tokens, "in,", response.usage.output_tokens, "out")

