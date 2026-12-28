
from pathlib import Path
import time

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "data/research/startup_website_audit.csv"
OUTPUT = ROOT / "data/research/startup_website_checks.csv"

TIMEOUT_SECONDS = 8
DELAY_SECONDS = 1

HEADERS = {
    "User-Agent": "VentureForgeResearch/0.1 (public website availability check)"
}


def main():
    df = pd.read_csv(INPUT, dtype=str).fillna("")
    results = []

    with requests.Session() as session:
        session.headers.update(HEADERS)

        for index, row in df.iterrows():
            url = row["normalized_website"]

            result = {
                "company_name": row["company_name"],
                "requested_url": url,
                "final_url": "",
                "http_status": "",
                "check_result": "",
                "checked_at_utc": pd.Timestamp.now(tz="UTC").isoformat(),
            }

            try:
                response = session.get(
                    url,
                    timeout=TIMEOUT_SECONDS,
                    allow_redirects=True,
                    stream=True,
                )

                result["final_url"] = response.url
                result["http_status"] = response.status_code

                if response.status_code == 429:
                    result["check_result"] = "rate_limited"
                elif response.status_code in (401, 403):
                    result["check_result"] = "access_restricted"
                elif response.status_code >= 500:
                    result["check_result"] = "server_error"
                elif response.status_code >= 400:
                    result["check_result"] = "http_error"
                else:
                    result["check_result"] = "responded"

                response.close()

            except requests.exceptions.Timeout:
                result["check_result"] = "timeout"
            except requests.exceptions.SSLError:
                result["check_result"] = "ssl_error"
            except requests.exceptions.RequestException as exc:
                result["check_result"] = (
                    "request_error: " + type(exc).__name__
                )

            results.append(result)

            print(
                f"{index + 1}/{len(df)} "
                f"{row['company_name']}: {result['check_result']} "
                f"{result['http_status']}"
            )

            # Stop rather than continuing if a site asks us to slow down.
            if result["check_result"] == "rate_limited":
                print("HTTP 429 received; stopping further requests.")
                break

            time.sleep(DELAY_SECONDS)

    pd.DataFrame(results).to_csv(OUTPUT, index=False)

    print("\nWebsite check finished.")
    print("Sites checked:", len(results))
    print("Output:", OUTPUT)
    print(
        "\nThese results indicate website response only, "
        "not startup quality or market viability."
    )


if __name__ == "__main__":
    main()
