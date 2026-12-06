import argparse
import getpass
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import HTTPCookieProcessor, Request, build_opener
from http.cookiejar import CookieJar


def request_json(opener, base_url: str, path: str, payload: dict | None = None) -> dict:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(
        f"{base_url.rstrip('/')}{path}",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST" if body is not None else "GET",
    )
    try:
        with opener.open(request, timeout=600) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {error.code}: {detail}") from error
    except URLError as error:
        raise RuntimeError(f"Could not reach {base_url}: {error.reason}") from error


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the labeled router benchmark.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8001")
    parser.add_argument("--judge-provider", choices=("ollama", "vertex_ai", "gemini_api"))
    parser.add_argument("--judge-model")
    args = parser.parse_args()
    username = input("Username: ").strip()
    password = getpass.getpass("Password: ")
    opener = build_opener(HTTPCookieProcessor(CookieJar()))
    try:
        request_json(
            opener,
            args.base_url,
            "/api/auth/login",
            {"username": username, "password": password},
        )
        current = request_json(opener, args.base_url, "/api/settings")
        result = request_json(
            opener,
            args.base_url,
            "/api/benchmarks/run",
            {
                "judge_provider": args.judge_provider or current["judge_provider"],
                "judge_model": args.judge_model or current["judge_model"],
            },
        )
    except RuntimeError as error:
        print(f"Benchmark failed: {error}", file=sys.stderr)
        return 1

    accuracy = result["routing_accuracy"]
    print(
        f"\nRun {result['id']}: {result['total_cases']} cases, "
        f"routing accuracy {accuracy * 100:.1f}%"
    )
    print(f"Judge: {result['judge_provider']} / {result['judge_model']}")
    for case in result["results"]:
        judge = f"{case['judge_score']}/5" if case["judge_score"] is not None else "failed"
        route = "correct" if case["routing_correct"] else "mismatch"
        print(
            f"- {case['case_name']}: expected {case['expected_tier']}, "
            f"routed {case['routed_tier']} ({route}), judge {judge}"
        )
        if case["judge_error"]:
            print(f"  {case['judge_error']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
