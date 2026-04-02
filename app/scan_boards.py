import json
import re
import requests
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

from job_processor import process_job
from scraper.company_scraper import fetch_company_jobs


TARGET_KEYWORDS = [
    "product designer",
    "ux designer",
    "ui designer",
    "ui/ux designer",
    "user experience designer",
    "product design",
    "visual designer",
    "web designer",
    "framer",
    "no-code designer",
    "no-code developer",
    "senior product designer",
    "product design lead",
    "staff product designer",
    "principal designer",
    "interaction designer"
]


COMPANY_URLS = [
    "https://boards.greenhouse.io/figma",
    "https://boards.greenhouse.io/notion",
    "https://jobs.lever.co/paystack",
]


def load_profile():
    with open("data/profile.json", "r", encoding="utf-8") as file:
        return json.load(file)


def load_sources():
    with open("data/board_sources.json", "r", encoding="utf-8") as file:
        data = json.load(file)
        return data.get("sources", [])


def is_target_role(title):
    if not title:
        return False

    title_lower = title.lower()
    return any(keyword in title_lower for keyword in TARGET_KEYWORDS)


def strip_html(text):
    if not text:
        return ""

    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&[a-zA-Z0-9#]+;", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


# -------------------------
# FETCHERS
# -------------------------

def fetch_remotive_jobs(source):
    jobs = []

    try:
        response = requests.get(source["url"], timeout=30)
        data = response.json()

        for job in data.get("jobs", []):
            title = job.get("title", "")

            if not is_target_role(title):
                continue

            jobs.append({
                "company": job.get("company_name", "Unknown"),
                "title": title,
                "location": job.get("candidate_required_location", "Remote"),
                "url": job.get("url", ""),
                "description": job.get("description", ""),
                "source_type": "remotive"
            })

    except Exception as error:
        print("Remotive error:", error)

    return jobs


def fetch_greenhouse_jobs(source):
    jobs = []
    board = source["board_name"]

    url = f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true"

    try:
        response = requests.get(url, timeout=30)
        data = response.json()

        for job in data.get("jobs", []):
            title = job.get("title", "")

            if not is_target_role(title):
                continue

            jobs.append({
                "company": source.get("company", board),
                "title": title,
                "location": job.get("location", {}).get("name", "Unknown"),
                "url": job.get("absolute_url", ""),
                "description": job.get("content", ""),
                "source_type": "greenhouse"
            })

    except Exception as error:
        print("Greenhouse error:", error)

    return jobs


def fetch_lever_jobs(source):
    jobs = []
    board = source["board_name"]

    url = f"https://api.lever.co/v0/postings/{board}?mode=json"

    try:
        response = requests.get(url, timeout=30)
        data = response.json()

        for job in data:
            title = job.get("text", "")

            if not is_target_role(title):
                continue

            jobs.append({
                "company": source.get("company", board),
                "title": title,
                "location": job.get("categories", {}).get("location", "Unknown"),
                "url": job.get("hostedUrl", ""),
                "description": strip_html(job.get("description", "")),
                "source_type": "lever"
            })

    except Exception as error:
        print("Lever error:", error)

    return jobs


def discover_from_source(source):
    kind = source.get("kind", "").lower()

    if kind == "remotive_api":
        return fetch_remotive_jobs(source)

    if kind == "greenhouse":
        return fetch_greenhouse_jobs(source)

    if kind == "lever":
        return fetch_lever_jobs(source)

    return []


# -------------------------
# COMPANY SCRAPER
# -------------------------

def fetch_company_jobs_flow():
    jobs = []

    print("\nScanning company pages...\n")

    for url in COMPANY_URLS:
        try:
            scraped = fetch_company_jobs(url)

            for job in scraped:
                if not is_target_role(job["job_title"]):
                    continue

                jobs.append({
                    "company": url.split("/")[-1],
                    "title": job["job_title"],
                    "location": "Unknown",
                    "url": job["job_url"],
                    "description": job["job_title"],
                    "source_type": "company_site"
                })

        except Exception as error:
            print("Company scrape error:", error)

    return jobs


# -------------------------
# MAIN
# -------------------------

def main():
    profile = load_profile()
    sources = load_sources()

    all_jobs = []
    seen_jobs = set()

    # ✅ PARALLEL JOB BOARD SCANNING
    with ThreadPoolExecutor(max_workers=5) as executor:
        results = executor.map(discover_from_source, sources)

    for result in results:
        all_jobs.extend(result)

    # ✅ COMPANY SCRAPING
    company_jobs = fetch_company_jobs_flow()
    all_jobs.extend(company_jobs)

    print("Total jobs found:", len(all_jobs))

    # ✅ REMOVE DUPLICATES + PROCESS
    for job in all_jobs:
        job_id = job["url"]

        if job_id in seen_jobs:
            continue

        seen_jobs.add(job_id)

        try:
            process_job(
                profile=profile,
                job_description=job["description"],
                job_url=job["url"],
                source_type=job["source_type"],
                discovered_job=job
            )
        except Exception as error:
            print("Processing error:", error)


if __name__ == "__main__":
    main()