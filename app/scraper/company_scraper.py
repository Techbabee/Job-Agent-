import requests
from bs4 import BeautifulSoup

KEYWORDS = ["design", "product", "ux", "ui"]

def fetch_company_jobs(url):
    headers = {"User-Agent": "Mozilla/5.0"}
    res = requests.get(url, headers=headers)
    soup = BeautifulSoup(res.text, "html.parser")

    jobs = []

    for link in soup.find_all("a"):
        title = link.text.strip()
        href = link.get("href")

        if title and href:
            if any(k in title.lower() for k in KEYWORDS):
                jobs.append({
                    "job_title": title,
                    "job_url": href
                })

    return jobs
    