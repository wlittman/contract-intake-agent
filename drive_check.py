# Check the Drive connection: list what is in the intake folder.
from drive_tools import list_contracts    # import a function from my own file

files = list_contracts()
print("Files in Contract Intake:", len(files))
for file in files:
    print("-", file["name"], "(id:", file["id"] + ")")
    