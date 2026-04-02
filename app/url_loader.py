"""
Beginner friendly helpers to load a job description.

This file shows two simple ways to get text:
- from a local file path
- from a web page URL

It uses:
- requests         for downloading the HTML page
- BeautifulSoup    for pulling out the visible text
"""

import requests
from requests.exceptions import RequestException
from bs4 import BeautifulSoup


def _detect_source_type(url: str) -> str:
    """
    Very small helper to guess where the job is hosted.
    """

    lower = (url or "").lower()
    if "greenhouse" in lower:
        return "greenhouse"
    if "lever" in lower:
        return "lever"
    return "generic"


def load_job_from_file(path: str) -> dict:
    """
    Load a job description from a local text file.

    We return a small dictionary so it looks like the URL loader:
    {
        "success": True,
        "error": "",
        "page_title": "",
        "raw_text": "...",
        "cleaned_text": "...",
        "source_type": "file",
        "job_url": "Local File"
    }
    """

    # Open the file using UTF 8 encoding and read all text
    with open(path, "r", encoding="utf-8") as file:
        text = file.read()

    # For plain text files we treat the raw and cleaned text as the same
    return {
        "success": True,
        "error": "",
        "page_title": "",
        "raw_text": text,
        "cleaned_text": _clean_text_lines(text, source_type="file"),
        "source_type": "file",
        "job_url": "Local File",
    }


def load_job_from_url(url: str) -> dict:
    """
    Load a job description from a URL.

    Step 1: download the HTML page (with a simple retry).
    Step 2: clean up the text and return a small dictionary:
        - success: True / False
        - error: error message when success is False
        - page_title: title element of the page
        - raw_text:   unfiltered text from the page
        - cleaned_text: main text with obvious junk removed
        - source_type: "greenhouse" / "lever" / "generic"
    """

    source_type = _detect_source_type(url)

    response = None
    last_error = None

    # We keep retry logic very simple: try once, then retry one more time
    for attempt in range(2):
        try:
            # Download the page from the internet
            # Timeout increased to 20 seconds to be more forgiving
            response = requests.get(url, timeout=20)
            # This will raise a clear error if the request failed (for example: 404)
            response.raise_for_status()
            # If we reach here, the request succeeded, so we can stop retrying
            break
        except RequestException as error:
            last_error = error

    # If we never got a successful response, return a failure result
    if response is None or last_error is not None and not response.ok:
        print("\nERROR: Could not load job description from URL after retrying.")
        if last_error is not None:
            print("Details:", last_error)
            error_message = str(last_error)
        else:
            error_message = "Unknown error while loading URL."

        return {
            "success": False,
            "error": error_message,
            "page_title": "",
            "raw_text": "",
            "cleaned_text": "",
            "source_type": source_type,
            "job_url": url,
        }

    # Parse the HTML with BeautifulSoup inside a try/except
    try:
        soup = BeautifulSoup(response.text, "html.parser")
    except Exception as error:
        print("\nERROR: Failed to parse HTML from URL.")
        print("Details:", error)
        return {
            "success": False,
            "error": str(error),
            "page_title": "",
            "raw_text": "",
            "cleaned_text": "",
            "source_type": source_type,
            "job_url": url,
        }

    # Get a simple page title if we can
    page_title = ""
    if soup.title and soup.title.string:
        page_title = soup.title.string.strip()

    # Remove script and style elements so we do not get a lot of noise
    for tag in soup(["script", "style"]):
        tag.decompose()

    # Grab text from the body if it exists, otherwise from the whole document
    root = soup.body if soup.body else soup

    # Raw text: all visible text joined by new lines
    raw_text = root.get_text(separator="\n", strip=True)

    # Cleaned text: remove navigation, cookie banners, duplicates, etc.
    cleaned_text = _clean_text_lines(raw_text, source_type=source_type)

    return {
        "success": True,
        "error": "",
        "page_title": page_title,
        "raw_text": raw_text,
        "cleaned_text": cleaned_text,
        "source_type": source_type,
        "job_url": url,
    }


def _clean_text_lines(text: str, source_type: str) -> str:
    """
    Clean up text lines in a very simple way.

    We try to:
    - remove obvious navigation / button / cookie lines
    - remove very short useless lines
    - remove duplicate lines
    - keep the main job description content
    """

    if not text:
        return ""

    lines = [line.strip() for line in text.splitlines()]

    # Common junk lines shared across many job boards
    junk_phrases = [
        "back to jobs",
        "back to job listings",
        "search jobs",
        "view all jobs",
        "apply now",
        "apply for this job",
        "submit application",
        "cookie preferences",
        "cookies settings",
        "privacy policy",
        "data protection",
        "terms of service",
        "terms & conditions",
        "powered by greenhouse",
        "powered by lever",
    ]

    cleaned_lines = []
    seen_lower = set()

    for line in lines:
        if not line:
            continue

        lower = line.lower()

        # Remove very short lines that are unlikely to be useful
        if len(line) < 3:
            continue

        # Skip lines that are clearly junk / navigation
        if any(lower == phrase for phrase in junk_phrases):
            continue
        if any(lower.startswith(phrase) for phrase in junk_phrases):
            continue

        # Avoid exact duplicate lines (case insensitive)
        if lower in seen_lower:
            continue
        seen_lower.add(lower)

        cleaned_lines.append(line)

    # For Greenhouse pages, text after "apply for this job" is often not needed
    if source_type == "greenhouse":
        for index, line in enumerate(cleaned_lines):
            if "apply for this job" in line.lower():
                cleaned_lines = cleaned_lines[:index]
                break

    return "\n".join(cleaned_lines)

