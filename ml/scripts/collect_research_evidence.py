
from pathlib import Path
import time
import requests
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "data/research/startup_evidence_review.csv"
OUTPUT = ROOT / "data/research/openalex_evidence_candidates_v2.csv"

# Topic-focused queries for the first five sampled companies.
TOPIC_QUERIES = {
    "Bun": "JavaScript developer tools runtime package manager performance",
    "Powerdocs": "business proposal software document automation sales workflow",
    "MetricWire": "mobile survey software experience sampling research methods",
    "Peer": "digital freight brokerage road freight transport management platforms",
    "EdotEnv": "quantitative finance autonomous agents financial data machine learning",
}

RESULTS_PER_COMPANY = 10
TIMEOUT_SECONDS = 20

HEADERS = {
    "User-Agent": "VentureForgeResearch/0.1 (academic evidence discovery)"
}


def main():
    sample = pd.read_csv(INPUT, dtype=str).fillna("")
    sample = sample[sample["company_name"].isin(TOPIC_QUERIES)]

    rows = []

    with requests.Session() as session:
        for _, company_row in sample.iterrows():
            company = company_row["company_name"]
            query = TOPIC_QUERIES[company]

            print(f"\nSearching {company}: {query}")

            try:
                response = session.get(
                    "https://api.openalex.org/works",
                    params={
                        "search": query,
                        "per-page": RESULTS_PER_COMPANY,
                        "sort": "relevance_score:desc",
                        "select": (
                            "id,doi,title,publication_year,"
                            "publication_date,authorships,primary_location"
                        ),
                    },
                    headers=HEADERS,
                    timeout=TIMEOUT_SECONDS,
                )
                response.raise_for_status()
                works = response.json().get("results", [])

                for work in works:
                    location = work.get("primary_location") or {}
                    source = location.get("source") or {}
                    authorships = work.get("authorships") or []

                    rows.append({
                        "company_name": company,
                        "company_description": company_row["description"],
                        "topic_query": query,
                        "paper_title": work.get("title") or "",
                        "publication_year": work.get("publication_year") or "",
                        "publication_date": work.get("publication_date") or "",
                        "doi": work.get("doi") or "",
                        "openalex_url": work.get("id") or "",
                        "source_name": source.get("display_name") or "",
                        "first_author": (
                            (authorships[0].get("author") or {}).get(
                                "display_name", ""
                            ) if authorships else ""
                        ),
                        "relevance_status": "pending_title_and_abstract_review",
                        "review_notes": "",
                        "market_evidence_type": "",
                        "research_category": "",
                    })

                print("Candidate papers:", len(works))

            except (requests.RequestException, ValueError) as exc:
                print("Search failed:", type(exc).__name__)

            time.sleep(1)

    columns = [
        "company_name",
        "company_description",
        "topic_query",
        "paper_title",
        "publication_year",
        "publication_date",
        "doi",
        "openalex_url",
        "source_name",
        "first_author",
        "relevance_status",
        "review_notes",
        "market_evidence_type",
        "research_category",
    ]

    output = pd.DataFrame(rows, columns=columns)
    output.to_csv(OUTPUT, index=False)

    print("\nTopic-focused discovery complete.")
    print("Candidate papers:", len(output))
    print("Companies covered:", output["company_name"].nunique())
    print("Output:", OUTPUT)
    print(
        "No papers were automatically accepted as evidence, "
        "and no startup labels were assigned."
    )


if __name__ == "__main__":
    main()
