from datetime import datetime

from scorer import score_job
from sheets_logger import append_job_row
from job_parser import parse_job_details
from relevance_checker import check_role_relevance


def process_job(
    profile,
    job_description,
    job_url="Local File",
    source_type="file",
    discovered_job=None
):
    """
    Clean Phase 2 pipeline:
    Parse → Relevance → Score → Log
    """

    # -------------------------
    # PARSE JOB DETAILS
    # -------------------------
    job_details = parse_job_details(job_description)

    job_details["job_title"] = job_details.get("job_title", job_details.get("title", "Unknown Job Title"))
    job_details["company"] = job_details.get("company", "Unknown Company")
    job_details["location"] = job_details.get("location", "Unknown Location")

    job_details["salary_display"] = job_details.get("salary_display", "Not listed")

    # Prefer clean API data if available
    if discovered_job:
        job_details["company"] = discovered_job.get("company", job_details["company"])
        job_details["job_title"] = discovered_job.get("title", job_details["job_title"])
        job_details["location"] = discovered_job.get("location", job_details["location"])

    job_details["job_url"] = job_url
    job_details["source_type"] = source_type

    # -------------------------
    # CHECK RELEVANCE
    # -------------------------
    relevance = check_role_relevance(
        job_details["job_title"],
        job_description,
        profile["target_roles"]
    )

    if isinstance(relevance, tuple):
        relevance = {
            "is_relevant": relevance[0],
            "relevance_level": relevance[1],
            "reason": relevance[2]
        }

    # -------------------------
    # SCORE JOB
    # -------------------------
    result = score_job(profile, job_description)

    # -------------------------
    # PRINT CLEAN OUTPUT
    # -------------------------
    print("\n==============================")
    print("JOB RESULT")
    print("==============================")

    print("Company:", job_details["company"])
    print("Title:", job_details["job_title"])
    print("Location:", job_details["location"])
    print("Salary:", job_details["salary_display"])
    print("Relevance:", relevance["relevance_level"])
    print("Score:", result["score"])
    print("Summary:", result["summary"])

    # -------------------------
    # BUILD CLEAN SHEETS ROW
    # -------------------------
    row = [
        job_details["job_url"],
        job_details["company"],
        job_details["job_title"],
        job_details["location"],
        job_details["salary_display"],
        relevance["relevance_level"],
        result["score"],
        result["summary"]
    ]

    # -------------------------
    # LOG TO GOOGLE SHEETS
    # -------------------------
    try:
        logging_result = append_job_row(row)

        if logging_result == "added":
            print("\n✅ Logged to Google Sheets")

        elif logging_result == "duplicate":
            print("\n⚠️ Already exists (skipped)")

    except Exception as error:
        print("\n❌ Sheets logging failed")
        print("Details:", error)