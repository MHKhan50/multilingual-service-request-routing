EVIDENCE = [
    {
        "id": "SYN-001",
        "topic": "housing",
        "text": "Synthetic rule: the fictional HomeStart service may offer housing advice to people facing homelessness.",
        "required_facts": ["housing_risk"],
        "source_type": "synthetic_fixture",
    },
    {
        "id": "SYN-002",
        "topic": "income",
        "text": "Synthetic rule: the fictional IncomePath service requires an income band before support options can be screened.",
        "required_facts": ["income_band"],
        "source_type": "synthetic_fixture",
    },
    {
        "id": "SYN-003",
        "topic": "disability",
        "text": "Synthetic rule: the fictional AccessSupport service may offer an accessibility assessment when access needs are reported.",
        "required_facts": ["access_need"],
        "source_type": "synthetic_fixture",
    },
    {
        "id": "SYN-004",
        "topic": "employment",
        "text": "Synthetic rule: the fictional WorkRoute service provides employment guidance; current work status helps route the request.",
        "required_facts": ["work_status"],
        "source_type": "synthetic_fixture",
    },
]
