
from pathlib import Path
import pandas as pd

INPUT = Path("data/research/openalex_evidence_review_with_abstracts.csv")
OUTPUT = Path("data/research/openalex_abstract_review_queue.csv")

if not INPUT.exists():
    raise FileNotFoundError(f"Input file not found: {INPUT}")

df = pd.read_csv(INPUT)

required = [
    "company_name",
    "paper_title",
    "abstract",
    "openalex_work_type",
    "verified_doi_from_openalex",
    "verified_publication_date_from_openalex",
    "openalex_citation_count",
]

missing = [column for column in required if column not in df.columns]
if missing:
    raise ValueError(f"Missing required columns: {missing}")

def classify_record(row):
    title = str(row.get("paper_title", "")).lower()
    abstract = str(row.get("abstract", "")).lower()
    text = f"{title} {abstract}"

    work_type = str(row.get("openalex_work_type", "")).lower()
    company = str(row.get("company_name", "")).strip()

    if not abstract.strip() or abstract.lower() == "nan":
        abstract_status = "abstract_unavailable"
    else:
        abstract_status = "abstract_available"

    if work_type == "article":
        publication_review = "check_journal_and_peer_review"
    elif work_type == "conference-paper":
        publication_review = "conference_paper_exclude_from_journal_only_table"
    elif work_type == "dissertation":
        publication_review = "dissertation_not_journal_article"
    elif work_type == "preprint":
        publication_review = "preprint_peer_review_status_unconfirmed"
    else:
        publication_review = "other_publication_type_requires_review"

    # Topic matching is a triage aid only, not proof of relevance.
    topic_terms = {
        "Bun": [
            "javascript", "runtime", "node.js", "deno",
            "package manager", "developer tools"
        ],
        "Powerdocs": [
            "proposal", "document automation", "sales workflow",
            "business process", "robotic process automation"
        ],
        "MetricWire": [
            "experience sampling", "mobile survey", "survey",
            "mobile research", "ecological momentary assessment"
        ],
        "Peer": [
            "freight", "logistics", "transport management",
            "digital freight", "supply chain"
        ],
        "EdotEnv": [
            "quantitative finance", "financial data",
            "portfolio", "reinforcement learning", "trading"
        ],
    }

    terms = topic_terms.get(company, [])
    matches = [term for term in terms if term in text]

    if abstract_status == "abstract_unavailable":
        relevance_triage = "title_only_manual_review"
    elif len(matches) >= 2:
        relevance_triage = "possible_topic_match_review_required"
    elif len(matches) == 1:
        relevance_triage = "weak_topic_match_review_required"
    else:
        relevance_triage = "no_keyword_match_manual_review"

    return pd.Series({
        "abstract_status": abstract_status,
        "publication_review": publication_review,
        "matched_abstract_topic_terms": "; ".join(matches),
        "relevance_triage": relevance_triage,
        "human_review_status": "pending_human_review",
        "accepted_as_evidence": "",
        "evidence_claim": "",
        "evidence_scope": "",
        "reviewer_notes": "",
    })

review_columns = df.apply(classify_record, axis=1)
result = pd.concat([df, review_columns], axis=1)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
result.to_csv(OUTPUT, index=False)

print("\nAbstract review queue created.")
print(f"Input records: {len(df)}")
print(f"Output: {OUTPUT.resolve()}")

print("\nAbstract status:")
print(result["abstract_status"].value_counts(dropna=False))

print("\nPublication review:")
print(result["publication_review"].value_counts(dropna=False))

print("\nRelevance triage:")
print(result["relevance_triage"].value_counts(dropna=False))

print("\nHuman review status:")
print(result["human_review_status"].value_counts(dropna=False))

print("\nNo evidence was automatically accepted.")
print("No startup success labels were created.")
