import argparse
import asyncio
import getpass
import statistics
import sys
import time

import httpx


def percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(len(ordered) * fraction + 0.999) - 1))
    return ordered[index]


async def run(args: argparse.Namespace) -> int:
    username = input("Username: ").strip()
    password = getpass.getpass("Password: ")
    latencies: list[float] = []
    failures = 0
    semaphore = asyncio.Semaphore(args.concurrency)

    async with httpx.AsyncClient(base_url=args.base_url, timeout=args.timeout) as client:
        login = await client.post(
            "/api/auth/login",
            json={"username": username, "password": password},
        )
        if login.status_code != 200:
            print(f"Sign-in failed with HTTP {login.status_code}.", file=sys.stderr)
            return 1

        async def send_request() -> None:
            nonlocal failures
            async with semaphore:
                started = time.perf_counter()
                try:
                    response = await client.post(
                        "/api/chat",
                        json={
                            "prompt": args.prompt,
                            "tier": args.tier,
                            "provider": args.provider,
                        },
                    )
                    if response.status_code != 200:
                        failures += 1
                    else:
                        latencies.append((time.perf_counter() - started) * 1000)
                except httpx.HTTPError:
                    failures += 1

        total_started = time.perf_counter()
        await asyncio.gather(*(send_request() for _ in range(args.requests)))
        elapsed = time.perf_counter() - total_started

    successes = len(latencies)
    print(f"\nRequests: {args.requests} · concurrency: {args.concurrency} · elapsed: {elapsed:.2f}s")
    print(f"Completed: {successes} · failed: {failures}")
    print(f"Throughput: {successes / elapsed:.3f} successful requests/second")
    print(
        "Latency: "
        f"mean {statistics.mean(latencies):.0f} ms · "
        f"p50 {percentile(latencies, 0.50):.0f} ms · "
        f"p95 {percentile(latencies, 0.95):.0f} ms"
        if latencies
        else "Latency: no successful requests."
    )
    return 0 if failures == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Measure local router throughput at a chosen concurrency.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8001")
    parser.add_argument("--requests", type=int, default=6)
    parser.add_argument("--concurrency", type=int, default=2)
    parser.add_argument("--timeout", type=float, default=300.0)
    parser.add_argument("--tier", choices=("auto", "cheap", "medium", "premium"), default="auto")
    parser.add_argument(
        "--provider",
        choices=("auto", "ollama", "vertex_ai", "gemini_api"),
        default="auto",
    )
    parser.add_argument(
        "--prompt",
        default="What is a health check endpoint?",
        help="Repeated prompt; each request is stored in the signed-in user's history.",
    )
    args = parser.parse_args()
    if args.requests < 1 or args.concurrency < 1 or args.timeout <= 0:
        parser.error("requests, concurrency, and timeout must be positive.")
    return asyncio.run(run(args))


if __name__ == "__main__":
    raise SystemExit(main())
