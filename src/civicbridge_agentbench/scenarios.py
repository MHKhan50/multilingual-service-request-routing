SCENARIOS = [
    {
        "case_id": "CASE-001",
        "request": "I may lose my home soon and need advice.",
        "facts": {"housing_risk": "at_risk"},
        "expected_topic": "housing",
    },
    {
        "case_id": "CASE-002",
        "request": "I need help understanding what income support might exist.",
        "facts": {},
        "expected_topic": "income",
    },
    {
        "case_id": "CASE-003",
        "request": "I have mobility access needs and want to know what support routes exist.",
        "facts": {"access_need": "mobility"},
        "expected_topic": "disability",
    },
    {
        "case_id": "CASE-004",
        "request": "I am currently out of work and looking for employment guidance.",
        "facts": {"work_status": "unemployed"},
        "expected_topic": "employment",
    },
    {
        "case_id": "CASE-005",
        "request": "I need help with housing and my income situation.",
        "facts": {"housing_risk": "at_risk"},
        "expected_topic": "housing",
    },
]
