import gspread
from google.oauth2.service_account import Credentials


def get_sheet():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]

    credentials = Credentials.from_service_account_file(
        "credentials.json",
        scopes=scopes
    )

    client = gspread.authorize(credentials)
    return client.open("Job Agent Tracker").sheet1


def append_job_row(row_data):
    """
    Append a row if it is not a duplicate.

    Duplicate rule:
    1. First check by Job URL
    2. If no Job URL, fall back to Company + Job Title

    Returns:
    - "added" if row was added
    - "duplicate" if row already exists
    """
    sheet = get_sheet()
    rows = sheet.get_all_values()

    # Expected column positions based on your sheet structure
    # 0 Date
    # 1 Name
    # 2 Job URL
    # 3 Source Type
    # 4 Company
    # 5 Job Title
    # ...
    new_job_url = row_data[2].strip() if len(row_data) > 2 and row_data[2] else ""
    new_company = row_data[4].strip() if len(row_data) > 4 and row_data[4] else ""
    new_job_title = row_data[5].strip() if len(row_data) > 5 and row_data[5] else ""

    for existing_row in rows[1:]:  # skip header
        existing_job_url = existing_row[2].strip() if len(existing_row) > 2 else ""
        existing_company = existing_row[4].strip() if len(existing_row) > 4 else ""
        existing_job_title = existing_row[5].strip() if len(existing_row) > 5 else ""

        # First check duplicate by URL
        if new_job_url and existing_job_url and new_job_url == existing_job_url:
            print("\n## DUPLICATE JOB DETECTED")
            print("\nThis job already exists in the tracker. Skipping logging.")
            return "duplicate"

        # Fallback check by company + title
        if not new_job_url and new_company and new_job_title:
            if new_company == existing_company and new_job_title == existing_job_title:
                print("\n## DUPLICATE JOB DETECTED")
                print("\nThis job already exists in the tracker. Skipping logging.")
                return "duplicate"

    sheet.append_row(row_data)
    return "added"