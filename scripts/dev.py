import argparse
import os
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
VENV = BACKEND / ".venv"


def venv_python() -> Path:
    if os.name == "nt":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def ensure_env_file() -> None:
    env_file = BACKEND / ".env"
    if env_file.exists():
        return
    template = (BACKEND / ".env.example").read_text(encoding="utf-8")
    template = template.replace(
        "replace-this-with-a-long-random-value",
        secrets.token_urlsafe(48),
    )
    env_file.write_text(template, encoding="utf-8")
    print("Created backend/.env with a generated local session secret.")


def npm_command(*arguments: str) -> list[str]:
    if os.name == "nt":
        npm = shutil.which("npm.cmd")
        if npm is None:
            raise SystemExit("npm.cmd was not found. Install Node.js and ensure it is on PATH.")
        return [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", npm, *arguments]
    return ["npm", *arguments]


def install() -> None:
    if shutil.which("npm") is None:
        raise SystemExit("Node.js and npm are required. Install a supported Node.js LTS release first.")
    if not VENV.exists():
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
    subprocess.run(
        [str(venv_python()), "-m", "pip", "install", "-r", str(BACKEND / "requirements-dev.txt")],
        check=True,
    )
    if (FRONTEND / "package-lock.json").exists():
        npm_args = npm_command("ci")
    else:
        npm_args = npm_command("install")
    subprocess.run(npm_args, cwd=FRONTEND, check=True)
    ensure_env_file()
    print("\nInstall complete.")
    print("Optional: install the configured Ollama models and add GCP credentials to backend/.env.")


def run_processes() -> None:
    if not venv_python().exists() or not (FRONTEND / "node_modules").exists():
        raise SystemExit("Dependencies are missing. Run `make install` or `scripts/dev.ps1 install` first.")
    node = shutil.which("node")
    if node is None:
        raise SystemExit("Node.js is required. Install a supported Node.js LTS release first.")
    ensure_env_file()
    backend_port = os.environ.get("BACKEND_PORT", "8001")
    frontend_port = os.environ.get("FRONTEND_PORT", "5174")
    backend_env = os.environ.copy()
    backend_env["CORS_ORIGINS"] = (
        f"http://127.0.0.1:{frontend_port},http://localhost:{frontend_port}"
    )
    frontend_env = os.environ.copy()
    frontend_env["BACKEND_PORT"] = backend_port
    frontend_env["FRONTEND_PORT"] = frontend_port
    commands = [
        (
            "backend",
            [
                str(venv_python()),
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                backend_port,
                "--reload",
            ],
            BACKEND,
            backend_env,
        ),
        (
            "frontend",
            [
                node,
                str(FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"),
                "--host",
                "127.0.0.1",
                "--port",
                frontend_port,
                "--strictPort",
            ],
            FRONTEND,
            frontend_env,
        ),
    ]
    processes: list[tuple[str, subprocess.Popen]] = []
    try:
        for name, command, cwd, process_env in commands:
            process = subprocess.Popen(command, cwd=cwd, env=process_env)
            processes.append((name, process))
        print(f"Backend:  http://127.0.0.1:{backend_port}")
        print(f"Frontend: http://127.0.0.1:{frontend_port}")
        print("Press Ctrl+C to stop both services.")
        while all(process.poll() is None for _, process in processes):
            time.sleep(0.5)
        failed = [(name, process.returncode) for name, process in processes if process.returncode not in (0, None)]
        if failed:
            raise SystemExit(f"A development service stopped unexpectedly: {failed}")
    except KeyboardInterrupt:
        print("\nStopping frontend and backend…")
    finally:
        for _, process in processes:
            if process.poll() is None:
                process.terminate()
        for _, process in processes:
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def test() -> None:
    if not venv_python().exists() or not (FRONTEND / "node_modules").exists():
        raise SystemExit("Dependencies are missing. Run `make install` first.")
    ensure_env_file()
    subprocess.run([str(venv_python()), "-m", "pytest", "-q"], cwd=BACKEND, check=True)
    subprocess.run(npm_command("run", "build"), cwd=FRONTEND, check=True)


def benchmark(args: argparse.Namespace) -> None:
    if not venv_python().exists():
        raise SystemExit("Backend dependencies are missing. Run `make install` first.")
    command = [
        str(venv_python()),
        str(ROOT / "scripts" / "benchmark.py"),
        "--base-url",
        args.base_url,
    ]
    if args.judge_provider:
        command.extend(["--judge-provider", args.judge_provider])
    if args.judge_model:
        command.extend(["--judge-model", args.judge_model])
    subprocess.run(command, cwd=BACKEND, check=True)


def load_test(args: argparse.Namespace) -> None:
    if not venv_python().exists():
        raise SystemExit("Backend dependencies are missing. Run `make install` first.")
    command = [
        str(venv_python()),
        str(ROOT / "scripts" / "load_test.py"),
        "--base-url",
        args.base_url,
        "--requests",
        str(args.requests),
        "--concurrency",
        str(args.concurrency),
        "--timeout",
        str(args.timeout),
        "--tier",
        args.tier,
        "--provider",
        args.provider,
        "--prompt",
        args.prompt,
    ]
    subprocess.run(command, cwd=BACKEND, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Cross-platform local development tasks.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name in ("install", "run", "test"):
        subparsers.add_parser(name)
    benchmark_parser = subparsers.add_parser("benchmark")
    benchmark_parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    benchmark_parser.add_argument("--judge-provider", choices=("ollama", "vertex_ai", "gemini_api"))
    benchmark_parser.add_argument("--judge-model")
    load_parser = subparsers.add_parser("load-test")
    load_parser.add_argument("--base-url", default="http://127.0.0.1:8001")
    load_parser.add_argument("--requests", type=int, default=6)
    load_parser.add_argument("--concurrency", type=int, default=2)
    load_parser.add_argument("--timeout", type=float, default=300.0)
    load_parser.add_argument("--tier", choices=("auto", "cheap", "medium", "premium"), default="auto")
    load_parser.add_argument("--provider", choices=("auto", "ollama", "vertex_ai", "gemini_api"), default="auto")
    load_parser.add_argument("--prompt", default="What is a health check endpoint?")
    args = parser.parse_args()
    {
        "install": install,
        "run": run_processes,
        "test": test,
        "benchmark": lambda: benchmark(args),
        "load-test": lambda: load_test(args),
    }[args.command]()


if __name__ == "__main__":
    main()
