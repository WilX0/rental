#!/usr/bin/env python3
"""Portable commands used by students and by the course documentation."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
CAR_SERVICE = ROOT / "apps" / "car-rental-service"
PRICING_SERVICE = ROOT / "apps" / "pricing-service"
WORKFLOWS = ROOT / ".github" / "workflows"

FULL_SHA = re.compile(r"@[0-9a-f]{40}$")
DIGEST = re.compile(r"@sha256:[0-9a-f]{64}$")
IGNORED_DIRS = {".git", ".gradle", "build", "node_modules", ".venv"}


def run(command: list[str], *, cwd: Path = ROOT) -> None:
    print(f"+ {' '.join(command)}", flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def gradle_command() -> list[str]:
    if os.name == "nt":
        return ["cmd", "/c", "gradlew.bat"]
    return ["./gradlew"]


def test_java() -> None:
    run([*gradle_command(), "clean", "test"], cwd=CAR_SERVICE)


def test_python() -> None:
    run([sys.executable, "-m", "pytest"], cwd=PRICING_SERVICE)


def test() -> None:
    test_java()
    test_python()


def lint_java() -> None:
    run([*gradle_command(), "checkstyleMain", "checkstyleTest"], cwd=CAR_SERVICE)


def lint_python() -> None:
    run([sys.executable, "-m", "ruff", "check", "app", "tests"], cwd=PRICING_SERVICE)
    run(
        [sys.executable, "-m", "ruff", "format", "--check", "app", "tests"],
        cwd=PRICING_SERVICE,
    )


def lint() -> None:
    lint_java()
    lint_python()


def verify() -> None:
    test()
    lint()
    supply_chain_policy()


def unpinned_actions() -> list[str]:
    """Actions distantes qui ne sont pas épinglées par un SHA de 40 caractères."""
    violations = []
    for workflow in sorted(WORKFLOWS.glob("*.y*ml")):
        lines = workflow.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            match = re.match(r"\s*(?:-\s*)?uses:\s*([^\s#]+)", line)
            if not match:
                continue
            ref = match.group(1).strip("'\"")
            if ref.startswith("./"):
                continue  # action locale, stockée dans ce dépôt
            pinned = DIGEST if ref.startswith("docker://") else FULL_SHA
            if not pinned.search(ref):
                where = f"{workflow.relative_to(ROOT)}:{number}"
                violations.append(f"{where}: action sans SHA complet -> {ref}")
    return violations


def find_dockerfiles() -> list[Path]:
    paths = sorted(ROOT.rglob("Dockerfile*"))
    return [p for p in paths if not IGNORED_DIRS & set(p.relative_to(ROOT).parts)]


def unpinned_images() -> list[str]:
    """Instructions FROM dont l'image externe n'a pas de digest SHA-256."""
    violations = []
    for dockerfile in find_dockerfiles():
        stages: set[str] = set()
        lines = dockerfile.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            words = line.split()
            if not words or words[0].upper() != "FROM":
                continue
            args = [word for word in words[1:] if not word.startswith("--")]
            image = args[0]
            external = image != "scratch" and image.lower() not in stages
            if len(args) >= 3 and args[1].upper() == "AS":
                stages.add(args[2].lower())
            if external and not DIGEST.search(image):
                where = f"{dockerfile.relative_to(ROOT)}:{number}"
                violations.append(f"{where}: FROM sans digest SHA-256 -> {image}")
    return violations


def supply_chain_policy() -> None:
    violations = unpinned_actions() + unpinned_images()
    for violation in violations:
        print(f"REFUSE {violation}", flush=True)
    if violations:
        raise RuntimeError(f"{len(violations)} référence(s) non épinglée(s)")
    print("OK toutes les actions et images de base sont épinglées")


def compose_up() -> None:
    require_command("docker")
    run(["docker", "compose", "up", "--build", "--detach"])


def compose_down() -> None:
    require_command("docker")
    run(["docker", "compose", "down"])


def wait_for(url: str, *, timeout_seconds: int = 45) -> None:
    deadline = time.monotonic() + timeout_seconds
    last_error: Exception | None = None

    while time.monotonic() < deadline:
        try:
            with urlopen(url, timeout=3) as response:
                if 200 <= response.status < 300:
                    print(f"OK {url}")
                    return
        except (URLError, TimeoutError) as error:
            last_error = error
        time.sleep(1)

    raise RuntimeError(f"Service unavailable at {url}: {last_error}")


def smoke() -> None:
    wait_for("http://localhost:8080/health")
    wait_for("http://localhost:8080/cars")
    wait_for("http://localhost:8000/health")
    request = Request(
        "http://localhost:8000/quotes",
        data=json.dumps({"category": "standard", "days": 2}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=3) as response:
        quote = json.load(response)
    if quote.get("total") != 120.0 or quote.get("currency") != "EUR":
        raise RuntimeError(f"Unexpected pricing response: {quote}")
    print("OK pricing quote")


def require_command(command: str) -> None:
    if shutil.which(command) is None:
        raise RuntimeError(f"Required command not found: {command}")


def prerequisites() -> None:
    checks = {
        "Python": sys.executable,
        "Java": shutil.which("java"),
        "Docker": shutil.which("docker"),
    }
    missing = False

    for name, location in checks.items():
        if location:
            print(f"OK {name}: {location}")
        else:
            print(f"MISSING {name}")
            missing = True

    if missing:
        raise RuntimeError("One or more prerequisites are missing")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=[
            "prerequisites",
            "test",
            "test-java",
            "test-python",
            "lint",
            "lint-java",
            "lint-python",
            "verify",
            "supply-chain-policy",
            "compose-up",
            "compose-down",
            "smoke",
        ],
    )
    args = parser.parse_args()

    commands = {
        "prerequisites": prerequisites,
        "test": test,
        "test-java": test_java,
        "test-python": test_python,
        "lint": lint,
        "lint-java": lint_java,
        "lint-python": lint_python,
        "verify": verify,
        "supply-chain-policy": supply_chain_policy,
        "compose-up": compose_up,
        "compose-down": compose_down,
        "smoke": smoke,
    }

    try:
        commands[args.command]()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
