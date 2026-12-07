# Build eval/test_set.json: 20 NDAs with the experts' answers for 5 statements.
import json


# ---------- Part 1: which statements to test ----------

# CHOSEN is a variable holding a LIST of five STRINGS: the short names of the statements.
# (Capital letters are a convention meaning "a setting that does not change.")
CHOSEN = [
    "No solicitation",
    "Permissible development of similar information",
    "Return of confidential information",
    "Permissible post-agreement possession",
    "Inclusion of verbally conveyed information",
]


# ---------- Part 2: read the dataset ----------

# READ A FILE: open the dataset, and turn its JSON into a DICTIONARY stored in the variable data.
with open("data/contract-nli/test.json") as f:
    data = json.load(f)


# ---------- Part 3: find each chosen statement ----------

# Two empty DICTIONARIES, to be filled in by the loop below.
questions = {}   # will pair each short name with the statement's full wording
keys = {}        # will pair each short name with the dataset's code for it, such as "nda-18"

# LOOP through all 17 statements. Each time round:
#   key   = the code, such as "nda-18" (a string)
#   label = that statement's details (a dictionary)
for key, label in data["labels"].items():
    # IF this statement's short name is one of our five, keep it.
    if label["short_description"] in CHOSEN:
        questions[label["short_description"]] = label["hypothesis"]   # add: short name -> full wording
        keys[label["short_description"]] = key                        # add: short name -> code

# Check that all five were found. len() counts the items in the dictionary.
print("Found", len(questions), "of", len(CHOSEN), "statements")


# ---------- Part 4: collect the first 20 NDAs and their answers ----------

# An empty LIST. Each item will be a dictionary for one NDA.
ndas = []

# LOOP through the first 20 NDAs. [:20] means "the first 20 items of this list."
for document in data["documents"][:20]:
    # Look up the experts' answers for this NDA (a dictionary, keyed by code).
    annotations = document["annotation_sets"][0]["annotations"]

    # A small DICTIONARY for this NDA's five answers.
    answers = {}
    # LOOP INSIDE A LOOP: for each of our five statements, copy the experts' answer.
    for name, key in keys.items():
        answers[name] = annotations[key]["choice"]   # "Entailment", "Contradiction", or "NotMentioned"

    # Add one DICTIONARY for this NDA to the end of the LIST ndas.
    ndas.append({
        "id": document["id"],               # the NDA's number
        "file_name": document["file_name"], # its original file name
        "text": document["text"],           # the full text of the NDA (a long string)
        "answers": answers,                 # the five experts' answers
    })


# ---------- Part 5: save the test set ----------

# One DICTIONARY holding everything: where it came from, the statements, and the 20 NDAs.
test_set = {
    "source": "ContractNLI (Koreeda and Manning, 2021), CC BY 4.0, https://stanfordnlp.github.io/contract-nli/",
    "questions": questions,
    "ndas": ndas,
}

# WRITE A FILE: "w" opens it for writing; json.dump saves the dictionary as JSON, indented to be readable.
with open("eval/test_set.json", "w") as f:
    json.dump(test_set, f, indent=2)

print("Saved", len(ndas), "NDAs to eval/test_set.json")
print()


# ---------- Part 6: show the mix of answers for each statement ----------

# LOOP through the five statements.
for name in questions:
    # A DICTIONARY of three counters, each starting at 0.
    counts = {"Entailment": 0, "Contradiction": 0, "NotMentioned": 0}
    # LOOP through the 20 NDAs and add one to the matching counter. += 1 means "add one."
    for nda in ndas:
        counts[nda["answers"][name]] += 1
    print(name, counts)
    