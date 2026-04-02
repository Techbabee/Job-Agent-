def generate_cover_letter(profile, job_details, score_result):
    """
    Generate a simple cover letter based on profile, job details, and score result.
    """

    name = profile.get("name", "Your Name")
    portfolio = profile.get("portfolio_url", "")
    matched_skills = score_result.get("matched_skills", [])

    matched = ", ".join(matched_skills[:3]) if matched_skills else "product design and user experience design"

    company = job_details.get("company", "Unknown Company")
    job_title = job_details.get("job_title", "this role")

    if company and company != "Unknown Company":
        opening = f"I am excited to apply for the {job_title} position at {company}."
    else:
        opening = f"I am excited to apply for the {job_title} position."

    cover_letter = f"""
Dear Hiring Manager,

{opening} With a background in product design and user experience design, I specialize in creating clean, user-friendly interfaces for digital products.

Based on the job description, my experience with {matched} aligns well with what your team is looking for. I enjoy working closely with engineers and product teams to design intuitive user journeys and improve product usability.

You can view examples of my work here:
{portfolio}

I would love the opportunity to contribute my design skills and product thinking to your team.

Best regards,
{name}
"""

    return cover_letter.strip()