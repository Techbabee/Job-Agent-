import json
import argparse

from url_loader import load_job_from_url
from job_processor import process_job


def load_profile():
    with open("data/profile.json", "r", encoding="utf-8") as file:
        return json.load(file)


def load_job_description(args):
    """
    Load the job description from URL, file, or default sample file.
    """
    if args.url:
        result = load_job_from_url(args.url)

        if not result["success"]:
            print("\nURL LOAD FAILED")
            print("---------------")
            print("Could not load the job page after retrying.")
            print("Reason:", result["error"])
            return None, None, None

        return result["content"], args.url, result["source_type"]

    if args.file:
        with open(args.file, "r", encoding="utf-8") as file:
            return file.read(), "Local File", "file"

    with open("data/sample_job.txt", "r", encoding="utf-8") as file:
        return file.read(), "Local File", "file"


def main():
    profile = load_profile()
    sources = load_sources()

    all_jobs = []

    with ThreadPoolExecutor(max_workers=5) as executor:
        results = executor.map(discover_from_source, sources)

    for result in results:
        all_jobs.extend(result)
    if not job_description:
        return

    process_job(
        profile=profile,
        job_description=job_description,
        job_url=job_url,
        source_type=source_type
    )


if __name__ == "__main__":
    main()
    