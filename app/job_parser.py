def _is_navigation_text(line: str) -> bool:
    """
    Return True if the line looks like a navigation/button label
    instead of real job content.
    """

    nav_phrases = [
        "back to jobs",
        "back to job listings",
        "apply now",
        "submit application",
        "apply for this job",
        "view all jobs",
        "search jobs",
        "sign in",
        "log in",
        "cookie preferences",
        "privacy policy",
        "terms of service",
    ]

    lower = line.strip().lower()
    if not lower:
        return False

    return any(phrase in lower for phrase in nav_phrases)


def _looks_like_job_title(line: str) -> bool:
    """
    Simple checks to see if a line could be a job title.
    We avoid lines that are too short, too long, or obviously generic.
    """

    text = line.strip()
    lower = text.lower()

    # Length limits to avoid very short or very long lines
    if len(text) < 4 or len(text) > 80:
        return False

    # Skip lines that look like headings or generic labels
    bad_bits = [
        "job description",
        "about the role",
        "about us",
        "responsibilities",
        "requirements",
        "company overview",
    ]
    if any(bit in lower for bit in bad_bits):
        return False

    # Also skip navigation/button text
    if _is_navigation_text(text):
        return False

    # Prefer titles that have at least two words
    if " " not in text:
        return False

    return True


def _find_best_title_line(lines):
    """
    Look near the top of the text for a good job title line.
    We first try to match common design job titles, then fall back
    to any line that "looks like" a title.
    """

    # Common design titles we want to catch quickly
    design_titles = [
        "product designer",
        "ui/ux designer",
        "ui designer",
        "ux designer",
        "product design lead",
        "senior product designer",
    ]

    # Only scan the first few lines to keep it simple
    top_lines = lines[:20]

    # First pass: look for known design titles
    for line in top_lines:
        lower = line.lower()
        if _is_navigation_text(lower):
            continue
        if any(title in lower for title in design_titles):
            return line

    # Second pass: more generic job title check
    for line in top_lines:
        if _looks_like_job_title(line):
            return line

    # Fallback: first non navigation line
    for line in lines:
        if not _is_navigation_text(line):
            return line

    # Last resort: return empty string
    return ""


def _extract_location(text: str, lines) -> str:
    """
    Try to extract a location string.
    We keep this simple and rely on common words.
    """

    # Words that usually describe pay, not location
    compensation_bits = [
        "salary",
        "compensation",
        "benefits",
        "pay",
        "range",
        "per year",
        "per annum",
        "bonus",
        "$",
        "£",
        "€",
    ]

    # Look for simple location related words
    location_keywords = [
        "remote",
        "hybrid",
        "onsite",
        "on-site",
        "lagos",
        "nigeria",
        "london",
        "san francisco",
        "new york",
        "berlin",
    ]

    # Collect possible location lines that pass our simple rules
    candidates = []

    for line in lines[:80]:
        raw = line.strip()
        if not raw:
            continue

        lower = raw.lower()

        # Ignore lines that clearly talk about money or benefits
        if any(bit in lower for bit in compensation_bits):
            continue

        # Ignore long paragraph style lines
        word_count = len(raw.split())
        if word_count == 0 or word_count > 8:
            continue

        # We only care about short lines that look like locations
        has_location_word = "location" in lower or any(
            word in lower for word in location_keywords
        )
        if not has_location_word:
            continue

        # If the line has "Location:", keep the part after the colon
        if "location" in lower and ":" in lower:
            after_colon = raw.split(":", 1)[1].strip(" -\u00b7")
            if after_colon:
                candidates.append(after_colon)
                continue

        candidates.append(raw)

    if candidates:
        return candidates[0]

    for line in lines[:60]:
        lower = line.lower()

        # As a final lightweight fallback, allow "based in" or "located in"
        # if the line is short and not about compensation.
        if any(bit in lower for bit in compensation_bits):
            continue

        word_count = len(line.split())
        if word_count == 0 or word_count > 8:
            continue

        if "based in" in lower or "located in" in lower:
            return line.strip()

    # As a final fallback, use old markers on the whole text,
    # but still keep the result short and free of pay words.
    lower_text = text.lower()
    markers = ["location:", "based in", "located in"]
    for marker in markers:
        if marker in lower_text:
            start = lower_text.index(marker) + len(marker)
            after = text[start:].strip()
            location_line = after.splitlines()[0].strip(" -:.,")

            # Apply the same short line and "no compensation" rules
            if any(bit in location_line.lower() for bit in compensation_bits):
                continue

            if len(location_line.split()) <= 8:
                return location_line

    # If we reach here we did not find a clear location
    return "Unknown Location"


def _extract_company_from_page_title(page_title: str) -> str:
    """
    Try to pull out a company name from the browser page title.
    Examples:
    - "Senior Product Designer - ACME - Greenhouse"
    - "ACME – Senior Product Designer – Greenhouse"
    - "Senior Product Designer | ACME Careers"
    """

    if not page_title:
        return ""

    title = page_title.strip()
    lower = title.lower()

    # Remove common job platform suffixes like " - Greenhouse"
    platform_words = ["greenhouse", "lever"]
    for platform in platform_words:
        marker = f"- {platform}"
        marker_alt = f"| {platform}"
        if lower.endswith(marker):
            title = title[: -len(marker)].strip()
            lower = title.lower()
        if lower.endswith(marker_alt):
            title = title[: -len(marker_alt)].strip()
            lower = title.lower()

    # If we see " at ", we assume the company is on the right
    if " at " in lower:
        parts = title.split(" at ", 1)
        if len(parts) == 2:
            return parts[1].strip()

    # Otherwise try to use the last piece after "-" or "|"
    for sep in [" - ", " | ", " – "]:
        if sep in title:
            chunks = [chunk.strip() for chunk in title.split(sep) if chunk.strip()]
            if len(chunks) >= 2:
                candidate = chunks[-1]
                cand_lower = candidate.lower()
                # Avoid generic words
                if all(word not in cand_lower for word in ["jobs", "careers", "greenhouse", "lever"]):
                    return candidate

    return ""


def _extract_salary(text: str, lines) -> dict:
    """
    Try to find a salary amount or range.

    We keep the rules simple and beginner friendly:
    - first look for $ ranges like "$80,000 - $100,000" or "$80k-$100k"
    - then look for single values like "$90,000" or "$90k"
    We return:
    - salary_found: True / False
    - salary_min: lower value formatted like "$80,000"
    - salary_max: upper value formatted like "$100,000"
    - salary_display: nicely formatted string (range or single)
    """

    import re

    # Default values when nothing is found
    result = {
        "salary_found": False,
        "salary_min": "",
        "salary_max": "",
        "salary_display": "Not listed",
    }

    if not lines:
        return result

    def _format_salary_currency(amount: int) -> str:
        """
        Turn an integer like 80000 into a currency string like "$80,000".
        """

        return f"${amount:,.0f}"

    # Helper to turn "$80k" or "$80,000" into an integer like 80000
    def normalize_salary_value(raw: str):
        """
        Convert a string like "$80k" or "$80,000" into a plain integer.
        If we cannot parse it, return None.
        """

        raw_lower = raw.lower()

        # Find the number part
        match = re.search(r"\d[\d,]*", raw_lower)
        if not match:
            return None

        number_part = match.group(0).replace(",", "")

        try:
            value = int(number_part)
        except ValueError:
            return None

        # If the text contains "k", treat it as thousands (e.g. 80k -> 80000)
        if "k" in raw_lower:
            value *= 1000

        return value

    # Regex for ranges like:
    # "$80,000-$100,000", "$80,000 - $100,000", "$80k-$100k"
    range_pattern = re.compile(
        r"(\$\s?\d[\d,]*\s*(k|K)?)\s*[-–]\s*(\$\s?\d[\d,]*\s*(k|K)?)"
    )

    # Regex for single values like:
    # "$90,000", "$90k"
    single_pattern = re.compile(r"\$\s?\d[\d,]*\s*(k|K)?")

    # 1) Look for a salary range first
    for line in lines:
        raw = line.strip()
        if not raw:
            continue

        match = range_pattern.search(raw)
        if match:
            full_range = match.group(0).strip()
            left_part = match.group(1)
            right_part = match.group(3)

            min_value = normalize_salary_value(left_part)
            max_value = normalize_salary_value(right_part)

            # If we parsed both numbers, format them nicely
            if isinstance(min_value, int) and isinstance(max_value, int):
                min_str = _format_salary_currency(min_value)
                max_str = _format_salary_currency(max_value)
                display = f"{min_str}-{max_str}"
            else:
                # Fallback to the original range if parsing failed
                min_str = ""
                max_str = ""
                display = full_range

            result["salary_found"] = True
            result["salary_min"] = min_str
            result["salary_max"] = max_str
            result["salary_display"] = display
            return result

    # 2) If we did not find a range, look for a single value
    for line in lines:
        raw = line.strip()
        if not raw:
            continue

        match = single_pattern.search(raw)
        if match:
            full_value = match.group(0).strip()
            value_int = normalize_salary_value(full_value)

            if isinstance(value_int, int):
                value_str = _format_salary_currency(value_int)
            else:
                value_str = full_value

            result["salary_found"] = True
            result["salary_min"] = value_str
            result["salary_max"] = value_str
            result["salary_display"] = value_str
            return result

    # If we reach here, we could not find any salary
    return result


def parse_job_details(job_description: str, page_title: str = "", source_type: str = "generic") -> dict:
    """
    Extract simple job details from a text description.

    It tries to find:
    - company name
    - job title
    - location

    The function returns a dictionary like:
    {
        "company": "...",
        "title": "...",
        "location": "..."
    }
    """

    # Default values if we cannot find anything
    result = {
        "company": "Unknown Company",
        "title": "",
        "location": "",
        "salary_found": False,
        "salary_min": "",
        "salary_max": "",
        "salary_display": "Not listed",
    }



    if not job_description:
        return result

    # Work on a copy so we can safely split into lines
    text = job_description.strip()
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    if not lines:
        return result

    # Try to guess the company from the browser page title first
    company_from_title = _extract_company_from_page_title(page_title)
    if company_from_title:
        result["company"] = company_from_title

    # Find a better candidate for the job title line
    header = _find_best_title_line(lines)

    # Try to split location after a dash, for example:
    # "Software Engineer at ACME Corp - London, UK"
    # "Data Analyst, XYZ Inc. - Remote"
    header_main = header
    parts_dash = [part.strip() for part in header.split(" - ", 1)]
    if len(parts_dash) == 2:
        header_main, location = parts_dash
        result["location"] = location

    # Try a few common separators between title and company
    # Examples:
    # "Software Engineer at ACME Corp"
    # "Software Engineer - ACME Corp"
    # "ACME Corp: Software Engineer"
    # We keep it very simple and check in order.
    separators = [" at ", " - ", " @ ", ": "]

    title = ""
    company = ""

    for sep in separators:
        if sep in header_main:
            left, right = [part.strip() for part in header_main.split(sep, 1)]
            # Heuristic:
            # - if "at" or "@": left is usually title, right is company
            # - if "-" or ":" we guess that the company is the part with
            #   words like "Inc", "Ltd", "Corp", "LLC", "Company"
            if sep in [" at ", " @ "]:
                title = left
                company = right
            else:
                known_company_words = ["inc", "ltd", "corp", "llc", "company"]
                left_is_company = any(word in left.lower() for word in known_company_words)
                right_is_company = any(word in right.lower() for word in known_company_words)

                if left_is_company and not right_is_company:
                    company = left
                    title = right
                elif right_is_company and not left_is_company:
                    title = left
                    company = right
                else:
                    # When we are not sure:
                    # assume left is title and right is company
                    title = left
                    company = right

            break

    # If we still did not figure it out, just try a fallback:
    if not title and not company:
        # If the header has a comma, often "Company, Location" or "Title, Company"
        if "," in header_main:
            first, second = [part.strip() for part in header_main.split(",", 1)]
            title = first
            company = second
        else:
            # As a last resort, treat the whole header as the job title
            title = header_main

    # Ignore titles that look like navigation text
    if _is_navigation_text(title):
        title = ""

    result["title"] = title

    # Only override the default company if we found something non empty
    # and we do not already have a company from the page title.
    if company.strip() and result["company"] == "Unknown Company":
        result["company"] = company.strip()

    # If we still did not find a location, try our helper
    if not result["location"]:
        result["location"] = _extract_location(text, lines)

    # Ensure we always have some company name
    if not result["company"].strip():
        result["company"] = "Unknown Company"

    # Extract salary information separately (does not affect location)
    salary_info = _extract_salary(text, lines)
    result["salary_found"] = salary_info["salary_found"]
    result["salary_min"] = salary_info["salary_min"]
    result["salary_max"] = salary_info["salary_max"]
    result["salary_display"] = salary_info["salary_display"]

    return result


