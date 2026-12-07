# Read the whole ContractNLI test file into a Python dictionary.
import json

with open("data/contract-nli/test.json") as f:
    data = json.load(f)   # json.load reads JSON straight from a file; turns JSON text into Python

# The file has two parts: "documents" (the NDAs) and "labels" (the 17 statements).
print("NDAs in this file:", len(data["documents"]))
print()

# Go through the statements. .items() gives each label together with its details.
for key, label in data["labels"].items():
    print(key, "-", label["short_description"])
    print("   ", label["hypothesis"])
