from pathlib import Path
from datetime import date
from urllib.parse import urlparse

import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data" / "research" / "ventureforge_research_dataset"
QUEUE = DATA_DIR / "evidence_review_queue.csv"

if not QUEUE.exists():
    raise FileNotFoundError(
        f"Queue not found: {QUEUE}\n"
        "Run create_evidence_queue.py first."
    )

df = pd.read_csv(QUEUE, dtype=str).fillna("")

REQUIRED_COLUMNS = [
    "research_record_id",
    "company_name",
    "description",
    "description_available",
    "evidence_review_status",
    "evidence_url_1",
    "evidence_url_2",
    "evidence_publication_date",
    "evidence_claim",
    "evidence_supports",
    "evidence_limitations",
    "reviewer",
    "review_notes",
    "independent_source_count",
    "evidence_quality",
    "review_decision",
    "outcome_label",
    "outcome_label_status",
    "label_source_type",
]

for column in REQUIRED_COLUMNS:
    if column not in df.columns:
        df[column] = ""

def save():
    df.to_csv(QUEUE, index=False)

def ask(prompt, default=""):
    suffix = f" [{default}]" if default else ""
    return input(f"{prompt}{suffix}: ").strip()

def is_valid_url(value):
    if not value:
        return False

    try:
        parsed = urlparse(value)
        return (
            parsed.scheme in {"http", "https"}
            and bool(parsed.netloc)
            and "." in parsed.netloc
        )
    except ValueError:
        return False

def ask_url(prompt, optional=False):
    while True:
        value = ask(prompt)

        if value.lower() == "q":
            return None

        if optional and not value:
            return ""

        if is_valid_url(value):
            return value

        print(
            "Enter a full URL starting with https:// or http://."
            " Type q to quit."
        )

def ask_date():
    while True:
        value = ask(
            "Evidence publication date (YYYY-MM-DD, blank if unknown)"
        )

        if value.lower() == "q":
            return None

        if not value:
            return ""

        try:
            date.fromisoformat(value)
            return value
        except ValueError:
            print("Invalid date. Use YYYY-MM-DD, or leave blank.")

def ask_decision():
    allowed = {"supported", "mixed", "insufficient"}

    while True:
        value = ask(
            "Evidence decision: supported / mixed / insufficient"
        ).lower()

        if value == "q":
            return None

        if value in allowed:
            return value

        print("Please enter supported, mixed, insufficient, or q.")

while True:
    pending = df[
        df["evidence_review_status"].eq("pending")
        & df["description_available"].str.lower().eq("true")
    ]

    if pending.empty:
        print("\nNo pending companies with descriptions remain.")
        break

    row = pending.iloc[0]
    idx = row.name

    print("\n" + "=" * 72)
    print(f"ID: {row['research_record_id']}")
    print(f"Company: {row['company_name']}")
    print(f"Description: {row['description']}")
    print(f"Industry: {row.get('industry', '')}")
    print(f"Directory status: {row.get('status', '')}")
    print(f"Website: {row.get('website', '')}")
    print("\nDirectory status and website availability do not prove success.")

    action = ask("[r] Review, [s] Skip for now, [q] Quit", "r").lower()

    if action == "q":
        break

    if action == "s":
        # Leave pending so it can be reviewed in a future session.
        print("Skipped. This company remains pending.")
        continue

    if action != "r":
        print("Enter r, s, or q.")
        continue

    url1 = ask_url("Independent evidence URL 1")
    if url1 is None:
        break

    url2 = ask_url("Independent evidence URL 2 (optional)", optional=True)
    if url2 is None:
        break

    if not url1 and not url2:
        print("At least one evidence URL is required. Record left pending.")
        continue

    publication_date = ask_date()
    if publication_date is None:
        break

    claim = ask("Specific factual claim this source addresses")
    if claim.lower() == "q":
        break

    supports = ask("What facts does the evidence support?")
    if supports.lower() == "q":
        break

    limitations = ask("Evidence limitations or missing context")
    if limitations.lower() == "q":
        break

    reviewer = ask("Reviewer (optional)")
    if reviewer.lower() == "q":
        break

    notes = ask("Review notes (optional)")
    if notes.lower() == "q":
        break

    decision = ask_decision()
    if decision is None:
        break

    df.at[idx, "evidence_url_1"] = url1
    df.at[idx, "evidence_url_2"] = url2
    df.at[idx, "evidence_publication_date"] = publication_date
    df.at[idx, "evidence_claim"] = claim
    df.at[idx, "evidence_supports"] = supports
    df.at[idx, "evidence_limitations"] = limitations
    df.at[idx, "reviewer"] = reviewer
    df.at[idx, "review_notes"] = notes
    df.at[idx, "independent_source_count"] = str(
        int(bool(url1)) + int(bool(url2))
    )
    df.at[idx, "evidence_quality"] = decision
    df.at[idx, "evidence_review_status"] = "reviewed"
    df.at[idx, "review_decision"] = decision

    # Evidence review is not a startup outcome label.
    df.at[idx, "outcome_label"] = ""
    df.at[idx, "outcome_label_status"] = "unknown"
    df.at[idx, "label_source_type"] = "none"

    save()
    print(f"\nSaved review for {row['company_name']}.")

print("\nReview session ended.")
print(f"Queue saved at: {QUEUE}")
print("The original company dataset was not modified.")
