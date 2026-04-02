import os
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()

# Get API key
api_key = os.getenv("OPENAI_API_KEY")

# Initialize OpenAI client
client = OpenAI(api_key=api_key) if api_key else None


def generate_interview_questions_ai(job_description):
    """
    Try to generate interview questions using OpenAI.
    If it fails, raise the error so main.py can handle it.
    """
    if not client:
        raise ValueError("OPENAI_API_KEY is missing.")

    prompt = f"""
You are a hiring manager interviewing a Product Designer.

Based on the following job description, generate 8 likely interview questions.

Job Description:
{job_description}
"""

    response = client.responses.create(
        model="gpt-5-mini",
        input=prompt
    )

    return response.output_text


def generate_interview_questions_local(profile, score_result):
    """
    Fallback version that works without AI.
    """
    matched_skills = score_result.get("matched_skills", [])

    questions = [
        "Can you walk us through your design process from problem to solution?",
        "How do you collaborate with product managers and engineers during a project?",
        "How do you approach user experience problems in digital products?",
        "Can you share an example of a design decision you made based on user needs?",
        "How do you handle feedback from stakeholders?",
        "How do you ensure your designs are responsive across devices?",
        "How do you use Figma in your workflow?",
        "How do you evaluate whether a design solution is successful?"
    ]

    # Add a couple of skill-specific questions if possible
    extra_questions = []
    for skill in matched_skills[:2]:
        extra_questions.append(f"Can you describe a project where you used {skill}?")

    all_questions = questions + extra_questions

    return "\n".join([f"{i + 1}. {q}" for i, q in enumerate(all_questions[:8])])
    