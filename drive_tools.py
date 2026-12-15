# Tools for reading the Contract Intake folder in Google Drive, read-only.
# This file only DEFINES tools. Other files (drive_check.py, later agent.py) import and use them.

# --- Bring in the packages this file needs ---
import os                                    # lets Python check files and read settings
from dotenv import load_dotenv               # reads my private settings from .env
from google.auth.transport.requests import Request              # used to renew an expired permission
from google.oauth2.credentials import Credentials               # loads the saved permission (token.json)
from google_auth_oauthlib.flow import InstalledAppFlow          # runs the browser sign-in
from googleapiclient.discovery import build                    # creates the connection to Drive

# --- Settings ---
# The permission we ask for: read-only access to Drive. Nothing more.
# This is least privilege: the program can look, but cannot change, delete, or share.
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

load_dotenv()                                # load the settings in .env
FOLDER_ID = os.getenv("DRIVE_FOLDER_ID")     # read the folder ID from .env


def get_drive():
    # Sign in to Google Drive and hand back a connection to it.

    # Step 1: use the saved permission (token.json) if there is one.
    creds = None                             # "creds" = credentials; None means "nothing yet"
    if os.path.exists("token.json"):         # is there a saved permission from an earlier run?
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    # Step 2: if there is no valid permission, get one.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            # The permission exists but has expired: renew it quietly, with no browser.
            creds.refresh(Request())
        else:
            # No permission at all: open a browser so I can sign in and approve read-only access.
            # credentials.json tells Google which program is asking.
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)   # waits until I finish signing in
        # Save the permission to token.json, so next time there is no browser step.
        with open("token.json", "w") as f:
            f.write(creds.to_json())

    # Step 3: hand back a connection to the Drive service (version 3 of Drive's API).
    return build("drive", "v3", credentials=creds)


def list_contracts():
    # List the files in the intake folder (not in the trash).
    drive = get_drive()                      # sign in and get the connection

    # The search, in Drive's own query language:
    # "files whose parent is my intake folder, and that are not in the trash."
    # This line is what limits the program to ONE folder, even though the permission covers all of Drive.
    query = f"'{FOLDER_ID}' in parents and trashed = false"

    # Ask Drive for the matching files, and only three facts about each: id, name, and type.
    results = drive.files().list(q=query, fields="files(id, name, mimeType)").execute()

    # Drive answers with a dictionary. The list of files is under the label "files".
    return results.get("files", [])          # .get gives [] (an empty list) if there are no files



def read_contract(file_id):
    # Read one file's text. Handles Google Docs and plain text files.
    drive = get_drive()
    info = drive.files().get(fileId=file_id, fields="name, mimeType").execute()

    if info["mimeType"] == "application/vnd.google-apps.document":
        # A Google Doc: ask Drive to export it as plain text.
        data = drive.files().export(fileId=file_id, mimeType="text/plain").execute()
    elif info["mimeType"] == "text/plain":
        # A plain text file: download it as it is.
        data = drive.files().get_media(fileId=file_id).execute()
    else:
        # A format this agent does not read, such as Word or PDF.
        return None

    # Drive hands back raw bytes; turn them into text.
    return data.decode("utf-8", errors="replace")
