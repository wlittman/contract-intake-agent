# Save one NDA's text to a file, so it is easy to read with real line breaks.
# Used to check the reviewer's mistakes against the actual clause.
import json

# A VARIABLE holding a NUMBER: the id of the NDA to read. Change it, save, and run again.
NDA_ID = 21    # change this to the id of the NDA you want to read

# READ the test set into a DICTIONARY.
with open("eval/test_set.json") as f:
    test_set = json.load(f)

# LOOP through the 20 NDAs (a list of dictionaries) to find the one with that id.
for nda in test_set["ndas"]:
    # IF this NDA's id matches, save its text and show the annotators' answers.
    if nda["id"] == NDA_ID:
        # WRITE the NDA's text to a scratch file ("w" = write; it replaces the last NDA saved there).
        with open("eval/read_nda.txt", "w") as f:
            f.write(nda["text"])
        print("Saved NDA", NDA_ID, "to eval/read_nda.txt")
        print("Annotators' answers:", nda["answers"]) # a dictionary of the five answers
