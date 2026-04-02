def score_job(profile, job_description):
    """
    Compare the user's profile with the job description
    and return a simple fit score.
    """

    # Convert job description to lowercase so matching is easier
    job_text = job_description.lower()

    # Start score at 0
    score = 0

    # Store matched and missing skills
    matched_skills = []
    missing_skills = []

    # Check target roles
    for role in profile["target_roles"]:
        if role.lower() in job_text:
            score += 20

    # Check skills
    for skill in profile["skills"]:
        if skill.lower() in job_text:
            matched_skills.append(skill)
            score += 5
        else:
            missing_skills.append(skill)

    # Prevent score from going above 100
    if score > 100:
        score = 100

    # Create a short summary
    if score >= 75:
        summary = "Strong match for your background."
    elif score >= 50:
        summary = "Moderate match. Worth reviewing."
    else:
        summary = "Low match based on current keyword comparison."

    return {
        "score": score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "summary": summary
    }