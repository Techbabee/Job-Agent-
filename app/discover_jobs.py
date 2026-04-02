import json
import requests

from job_processor import process_job

TARGET_KEYWORDS = [
    "product designer",
    "ux designer",
    "ui designer",
    "ui/ux designer",
    "product design",
    "user experience designer",
    "visual designer",
    "senior product designer",
    "product design lead",
    "staff product designer",
    "principal designer",
    "interaction designer",
]


def load_profile():
    with open("data/profile.json", "r", encoding="utf-8") as file:
        return json.load(file)


def load_job_sources():
    with open("data/job_sources.json", "r", encoding="utf-8") as file:
        data = json.load(file)
        return data.get("sources", [])


def is_relevant_design_role(job_title):
    if not job_title:
        return False

    title_lower = job_title.lower()

    for keyword in TARGET_KEYWORDS:
        if keyword in title_lower:
            return True

    return False


def fetch_greenhouse_jobs(board_name):
    url = f"https://boards-api.greenhouse.io/v1/boards/{board_name}/jobs?content=true"

    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()
        data = response.json()
        return data.get("jobs", [])
    except requests.RequestException as error:
        print(f"ERROR: Could not fetch Greenhouse jobs for board '{board_name}'.")
        print("Details:", error)
        return []
    except ValueError as error:
        print(f"ERROR: Invalid JSON from Greenhouse board '{board_name}'.")
        print("Details:", error)
        return []


def fetch_lever_jobs(board_name):
    url = f"https://api.lever.co/v0/postings/{board_name}?mode=json"

    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        print(f"ERROR: Could not fetch Lever jobs for board '{board_name}'.")
        print("Details:", error)
        return []
    except ValueError as error:
        print(f"ERROR: Invalid JSON from Lever board '{board_name}'.")
        print("Details:", error)
        return []


def extract_greenhouse_job_data(job, company_name):
    title = job.get("title", "Unknown Title")

    location = "Unknown Location"
    location_data = job.get("location")
    if isinstance(location_data, dict):
        location = location_data.get("name", "Unknown Location")

    job_url = job.get("absolute_url", "")
    description = job.get("content", "")

    return {
        "company": company_name,
        "title": title,
        "location": location,
        "url": job_url,
        "description": description,
        "source_type": "greenhouse"
    }


def extract_lever_job_data(job, company_name):
    title = job.get("text", "Unknown Title")

    location = "Unknown Location"
    categories = job.get("categories", {})
    if isinstance(categories, dict):
        location = categories.get("location", "Unknown Location")

    job_url = job.get("hostedUrl", "")

    description_parts = []
    for key in ["description", "descriptionPlain", "lists"]:
        value = job.get(key)

        if isinstance(value, str) and value.strip():
            description_parts.append(value)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    text = item.get("text", "")
                    if text:
                        description_parts.append(text)

    description = "\n".join(description_parts)

    return {
        "company": company_name,
        "title": title,
        "location": location,
        "url": job_url,
        "description": description,
        "source_type": "lever"
    }


def discover_jobs_for_source(source):
    company = source.get("company", "Unknown Company")
    source_type = source.get("type", "").lower()
    board_name = source.get("board_name", "")

    print(f"\nChecking source: {company} ({source_type})")

    discovered_jobs = []

    if source_type == "greenhouse":
        jobs = fetch_greenhouse_jobs(board_name)
        print(f"Jobs returned: {len(jobs)}")

        for job in jobs:
            job_data = extract_greenhouse_job_data(job, company)
            if is_relevant_design_role(job_data["title"]):
                discovered_jobs.append(job_data)

    elif source_type == "lever":
        jobs = fetch_lever_jobs(board_name)
        print(f"Jobs returned: {len(jobs)}")

        for job in jobs:
            job_data = extract_lever_job_data(job, company)
            if is_relevant_design_role(job_data["title"]):
                discovered_jobs.append(job_data)

    else:
        print(f"WARNING: Unsupported source type '{source_type}' for company '{company}'.")

    return discovered_jobs


def print_discovered_job(job_data):
    print("DISCOVERED JOB")
    print("--------------")
    print("Company:", job_data["company"])
    print("Title:", job_data["title"])
    print("Location:", job_data["location"])
    print("URL:", job_data["url"])
    print("Source Type:", job_data["source_type"])
    print()


def main():
    profile = load_profile()
    sources = load_job_sources()

    if not sources:
        print("No job sources found in data/job_sources.json")
        return

    all_relevant_jobs = []

    for source in sources:
        jobs = discover_jobs_for_source(source)
        all_relevant_jobs.extend(jobs)

    print("\nDISCOVERY SUMMARY")
    print("-----------------")
    print("Relevant jobs found across all sources:", len(all_relevant_jobs))
    print()

    if not all_relevant_jobs:
        print("No relevant jobs found.")
        return

    for job_data in all_relevant_jobs:
        try:
            print_discovered_job(job_data)

            process_job(
                profile=profile,
                job_description=job_data["description"],
                job_url=job_data["url"],
                source_type=job_data["source_type"],
                discovered_job=job_data
            )

        except Exception as error:
            print("ERROR: Failed to process this discovered job.")
            print("Details:", error)
            print()


if __name__ == "__main__":
    main()
