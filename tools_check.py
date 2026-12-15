# Test the three tools by hand: list, read, review.
from drive_tools import list_contracts, read_contract
from reviewer import review_nda_text

# Tool 1: list the intake folder.
files = list_contracts()
print("Files found:", len(files))

# Tool 2: read the first file.
first = files[0]
print("Reading:", first["name"])
text = read_contract(first["id"])
print(text[:300])       # the first 300 characters, to check it read properly
print("...")

# Tool 3: review it against my playbook.
review = review_nda_text(text)
if review is None:
    print("The review did not finish.")
else:
    print("Agreement type:", review["agreement_type"])
    for issue in review["issues"]:
        print("-", issue["clause"], "|", issue["severity"], "| needs lawyer:", issue["needs_lawyer"])
