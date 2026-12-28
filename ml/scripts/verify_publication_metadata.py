
from pathlib import Path
from urllib.parse import quote
import time

import pandas as pd
import requests

INPUT = Path("data/research/openalex_abstract_review_queue.csv")
OUTPUT = Path("data/research/publication_verification_queue.csv")

HEADERS = {
    "User-Agent": "VentureForgeResearch/1.0 (academic metadata verification)"
}
TIMEOUT = 15
DELAY_SECONDS = 0.5


def clean_text(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


def normalize_doi(value):
    doi = clean_text(value)
    for prefix in (
        "https://doi.org/",
        "http://doi.org/",
        "https://dx.doi.org/",
        "http://dx.doi.org/",
        "doi:",
    ):
        if doi.lower().startswith(prefix.lower()):
            doi = doi[len(prefix):]
            break
    return doi.strip()


def get_crossref_metadata(doi):
    if not doi:
        return {
            "crossref_status": "no_doi",
            "crossref_title_match": "",
            "crossref_type": "",
            "crossref_container_title": "",
            "crossref_publisher": "",
            "crossref_issued_date": "",
            "crossref_url": "",
        }

    url = "https://api.crossref.org/works/" + quote(doi, safe="")

    try:
        response = requests.get(
            url, headers=HEADERS, timeout=TIMEOUT
        )

        if response.status_code == 404:
            status = "doi_not_found_in_crossref"
            message = {}
        else:
            response.raise_for_status()
            message = response.json().get("message", {})
            status = "metadata_found"

        titles = message.get("title", [])
        title = titles[0] if titles else ""

        container = message.get("container-title", [])
        container_title = container[0] if container else ""

        issued = message.get("issued", {}).get("date-parts", [])
        issued_date = ""
        if issued and issued[0]:
            issued_date = "-".join(
                str(part) for part in issued[0]
            )

        return {
            "crossref_status": status,
            "crossref_title_match": title,
            "crossref_type": message.get("type", ""),
            "crossref_container_title": container_title,
            "crossref_publisher": message.get("publisher", ""),
            "crossref_issued_date": issued_date,
            "crossref_url": message.get("URL", ""),
        }

    except requests.RequestException as exc:
        return {
            "crossref_status": f"request_error: {type(exc).__name__}",
            "crossref_title_match": "",
            "crossref_type": "",
            "crossref_container_title": "",
            "crossref_publisher": "",
            "crossref_issued_date": "",
            "crossref_url": "",
        }

    except (ValueError, TypeError, KeyError):
        return {
            "crossref_status": "invalid_response",
            "crossref_title_match": "",
            "crossref_type": "",
            "crossref_container_title": "",
            "crossref_publisher": "",
            "crossref_issued_date": "",
            "crossref_url": "",
        }


def title_similarity(a, b):
    import re
    from difflib import SequenceMatcher

    def normalize(text):
        text = clean_text(text).lower()
        return " ".join(re.findall(r"[a-z0-9]+", text))

    a_norm = normalize(a)
    b_norm = normalize(b)

    if not a_norm or not b_norm:
        return ""

    return round(SequenceMatcher(None, a_norm, b_norm).ratio(), 3)


def main():
    if not INPUT.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT}")

    df = pd.read_csv(INPUT)

    required = [
        "paper_title",
        "doi",
        "openalex_url",
        "openalex_work_type",
        "source_name",
    ]
    missing = [column for column in required if column not in df.columns]

    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    # Check article records first; preserve all other rows in the output.
    results = []

    for index, row in df.iterrows():
        work_type = clean_text(row.get("openalex_work_type", ""))
        doi = normalize_doi(row.get("verified_doi_from_openalex", ""))

        if not doi:
            doi = normalize_doi(row.get("doi", ""))

        should_check = work_type == "article" and bool(doi)

        if should_check:
            metadata = get_crossref_metadata(doi)
            time.sleep(DELAY_SECONDS)
        else:
            metadata = {
                "crossref_status": (
                    "not_checked_non_article_or_no_doi"
                ),
                "crossref_title_match": "",
                "crossref_type": "",
                "crossref_container_title": "",
                "crossref_publisher": "",
                "crossref_issued_date": "",
                "crossref_url": "",
            }

        similarity = title_similarity(
            row.get("paper_title", ""),
            metadata.get("crossref_title_match", ""),
        )

        if metadata["crossref_status"] == "metadata_found":
            if similarity != "" and similarity >= 0.90:
                verification = "doi_metadata_title_match_review"
            else:
                verification = "doi_metadata_title_mismatch_review"
        elif metadata["crossref_status"] == "no_doi":
            verification = "missing_doi_manual_review"
        elif metadata["crossref_status"] == "doi_not_found_in_crossref":
            verification = "not_found_in_crossref_check_other_registry"
        elif metadata["crossref_status"].startswith("request_error"):
            verification = "metadata_check_failed_retry_later"
        else:
            verification = "manual_verification_required"

        results.append({
            "source_row_number": index + 2,
            "company_name": clean_text(row.get("company_name", "")),
            "paper_title": clean_text(row.get("paper_title", "")),
            "openalex_work_type": work_type,
            "listed_source_name": clean_text(row.get("source_name", "")),
            "original_doi": clean_text(row.get("doi", "")),
            "normalized_doi_checked": doi,
            "openalex_url": clean_text(row.get("openalex_url", "")),
            **metadata,
            "title_similarity_score": similarity,
            "metadata_verification_status": verification,
            "venue_manually_verified": "",
            "peer_review_status": "not_verified",
            "eligible_for_journal_only_table": "pending_manual_review",
            "reviewer_notes": "",
        })

        print(
            f"{index + 1}/{len(df)} "
            f"{clean_text(row.get('company_name', ''))}: "
            f"{verification}"
        )

    output = pd.DataFrame(results)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(OUTPUT, index=False)

    print("\nPublication metadata check complete.")
    print(f"Records processed: {len(output)}")
    print(f"Output: {OUTPUT.resolve()}")

    print("\nVerification status:")
    print(output["metadata_verification_status"].value_counts(
        dropna=False
    ).to_string())

    print("\nCrossref status:")
    print(output["crossref_status"].value_counts(
        dropna=False
    ).to_string())

    print("\nImportant:")
    print("- A DOI match does not prove peer review.")
    print("- A Crossref miss does not prove a paper is invalid.")
    print("- Journal eligibility remains pending manual review.")
    print("- No startup-success labels were created.")


if __name__ == "__main__":
    main()
