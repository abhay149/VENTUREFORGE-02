
from pathlib import Path
import time
import requests
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "data/research/openalex_evidence_review.csv"
OUTPUT = ROOT / "data/research/openalex_evidence_review_with_abstracts.csv"

TIMEOUT_SECONDS = 20
DELAY_SECONDS = 0.5

HEADERS = {
    "User-Agent": "VentureForgeResearch/0.1 (academic evidence discovery)"
}


def reconstruct_abstract(inverted_index):
    """Reconstruct an abstract from OpenAlex's word-position index."""
    if not isinstance(inverted_index, dict) or not inverted_index:
        return ""

    positioned_words = []

    for word, positions in inverted_index.items():
        if not isinstance(positions, list):
            continue

        for position in positions:
            if isinstance(position, int) and position >= 0:
                positioned_words.append((position, word))

    positioned_words.sort(key=lambda item: item[0])

    if not positioned_words:
        return ""

    # Do not silently overwrite repeated positions.
    words = []
    last_position = -1

    for position, word in positioned_words:
        if position == last_position:
            continue
        words.append(word)
        last_position = position

    return " ".join(words)


def main():
    df = pd.read_csv(INPUT, dtype=str).fillna("")

    if "openalex_url" not in df.columns:
        raise ValueError("Input CSV has no openalex_url column.")

    session = requests.Session()
    session.headers.update(HEADERS)

    abstracts = []
    fetch_statuses = []
    doi_values = []
    publication_dates = []
    types = []
    cited_by_counts = []

    try:
        for index, row in df.iterrows():
            url = row["openalex_url"].strip()

            if not url.startswith("https://openalex.org/W"):
                abstracts.append("")
                fetch_statuses.append("invalid_or_missing_openalex_id")
                doi_values.append("")
                publication_dates.append("")
                types.append("")
                cited_by_counts.append("")
                continue

            try:
                response = session.get(
                    "https://api.openalex.org/works/" + url.rsplit("/", 1)[-1],
                    timeout=TIMEOUT_SECONDS,
                )
                response.raise_for_status()
                work = response.json()

                abstract = reconstruct_abstract(
                    work.get("abstract_inverted_index")
                )

                abstracts.append(abstract)
                fetch_statuses.append(
                    "abstract_found" if abstract else "abstract_unavailable"
                )
                doi_values.append(work.get("doi") or "")
                publication_dates.append(
                    work.get("publication_date") or ""
                )
                types.append(work.get("type") or "")
                cited_by_counts.append(work.get("cited_by_count", ""))

                print(
                    f"{index + 1}/{len(df)} "
                    f"{row.get('company_name', '')}: "
                    f"{'abstract found' if abstract else 'no abstract available'}"
                )

            except (requests.RequestException, ValueError) as exc:
                abstracts.append("")
                fetch_statuses.append(
                    "request_error_" + type(exc).__name__
                )
                doi_values.append("")
                publication_dates.append("")
                types.append("")
                cited_by_counts.append("")
                print(
                    f"{index + 1}/{len(df)} request failed: "
                    f"{type(exc).__name__}"
                )

            time.sleep(DELAY_SECONDS)

    finally:
        session.close()

    df["abstract"] = abstracts
    df["abstract_fetch_status"] = fetch_statuses
    df["verified_doi_from_openalex"] = doi_values
    df["verified_publication_date_from_openalex"] = publication_dates
    df["openalex_work_type"] = types
    df["openalex_citation_count"] = cited_by_counts

    df.to_csv(OUTPUT, index=False)

    print("\nAbstract retrieval complete.")
    print("Total candidates:", len(df))
    print("\nFetch status:")
    print(df["abstract_fetch_status"].value_counts(dropna=False))
    print("\nWork types:")
    print(df["openalex_work_type"].value_counts(dropna=False))
    print("\nOutput:", OUTPUT)
    print("Missing abstracts remain missing; none were invented.")
    print("No paper was automatically accepted as evidence.")


if __name__ == "__main__":
    main()
