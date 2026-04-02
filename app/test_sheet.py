from sheets_logger import append_job_row

row = [
    "2026-03-12 10:00:00",
    "Grace Adejubee",
    "https://example.com/job",
    "test",
    "Test Company",
    "Test Product Designer",
    "Remote",
    "No",
    "Not listed",
    "",
    "",
    "Strongly Relevant",
    "Test reason",
    80,
    "Test summary",
    "Figma, UX Design",
    "Framer",
    "Test cover letter",
    "Test interview questions",
    "https://tayeadejubee.framer.website/",
    "New"
]

append_job_row(row)
print("Test row added.")