"""
Simple helper to check if a job is relevant to your target roles.

The function focuses on two things:
- the parsed job title
- the full job description text
"""

from typing import List, Tuple


def check_role_relevance(
    job_title: str,
    job_description: str,
    target_roles: List[str],
) -> Tuple[bool, str, str]:
    """
    Decide if a job is relevant to the user's target roles.

    Returns a tuple:
    - is_relevant: True / False
    - relevance_level: "Strongly Relevant" / "Possibly Relevant" / "Not Relevant"
    - relevance_reason: short human friendly explanation
    """

    # Make everything lower case so text comparisons are easy
    title_lower = (job_title or "").lower()
    desc_lower = (job_description or "").lower()

    # Basic safety so we can loop over target roles even if None is passed
    target_roles = target_roles or []
    target_roles_lower = [role.lower() for role in target_roles]

    # 1. Strong match if the full target role phrase appears in the job title
    strong_matches = [
        role for role in target_roles_lower if role in title_lower
    ]
    if strong_matches:
        # Pick the first matching role for the explanation
        matched = strong_matches[0]
        return (
            True,
            "Strongly Relevant",
            f"Job title contains '{job_title}', which matches your target role '{matched.title()}'.",
        )

    # 2. Check for partial keyword matches that still look like design roles
    # These are broad signals that the job is in product / UX / UI design.
    keyword_groups = [
        ["product", "design"],
        ["ux", "design"],
        ["ui", "design"],
        ["user experience"],
        ["interaction design"],
    ]

    title_hits = 0
    desc_hits = 0

    for group in keyword_groups:
        if all(word in title_lower for word in group):
            title_hits += 1
        if all(word in desc_lower for word in group):
            desc_hits += 1

    # Many keyword hits in the title is a strong signal
    if title_hits >= 2:
        return (
            True,
            "Strongly Relevant",
            "Job title contains several design keywords that match your target roles.",
        )

    # Some hits in title or description means it might still be relevant
    if title_hits >= 1 or desc_hits >= 2:
        return (
            True,
            "Possibly Relevant",
            "Job description mentions design keywords related to your target roles.",
        )

    # 3. Fallback: look for full target role names in the description only
    desc_role_matches = [
        role for role in target_roles_lower if role in desc_lower
    ]
    if desc_role_matches:
        matched = desc_role_matches[0]
        return (
            True,
            "Possibly Relevant",
            f"Job description mentions '{matched.title()}', which is one of your target roles.",
        )

    # If we reach here, we could not find any good sign of relevance
    return (
        False,
        "Not Relevant",
        "Job title and description do not seem related to your target design roles.",
    )

