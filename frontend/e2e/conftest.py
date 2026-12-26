"""Shared Playwright fixtures for the AFLOS browser-level QA suite.

By default this fixture starts an isolated SQLite-backed FastAPI process and the
Vite development server. Existing services can be reused by setting
AFLOS_E2E_BASE_URL and AFLOS_E2E_API_URL.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import pytest
from playwright.sync_api import Browser, Page, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_url(
    url: str,
    process: subprocess.Popen[bytes] | None,
    log_path: Path,
    timeout_seconds: float = 60.0,
) -> None:
    deadline = time.monotonic() + timeout_seconds
    last_error = "No response received yet."
    while time.monotonic() < deadline:
        if process is not None and process.poll() is not None:
            output = log_path.read_text(encoding="utf-8", errors="replace")
            raise RuntimeError(
                f"Service exited with code {process.returncode}. Logs:\n{output}"
            )
        try:
            with urlopen(url, timeout=2) as response:
                if 200 <= response.status < 500:
                    return
        except (OSError, URLError) as exc:
            last_error = str(exc)
        time.sleep(0.5)
    output = log_path.read_text(encoding="utf-8", errors="replace")
    raise RuntimeError(
        f"Timed out waiting for {url}: {last_error}\nService logs:\n{output}"
    )


def _npm_command(*args: str) -> list[str]:
    """Build a cross-platform command for invoking npm.

    On Windows, npm is commonly exposed as npm.cmd. CreateProcess cannot start
    a .cmd file directly when shell=False, so invoke npm's JS CLI with Node.
    Fall back to cmd.exe for non-standard Node/npm installations.
    """
    npm_executable = shutil.which("npm")
    if npm_executable is None:
        raise RuntimeError("npm is required to start the Vite frontend for E2E tests.")

    if os.name == "nt":
        node_executable = shutil.which("node")
        npm_cli = Path(npm_executable).resolve().parent / "node_modules" / "npm" / "bin" / "npm-cli.js"
        if node_executable and npm_cli.is_file():
            return [node_executable, str(npm_cli), *args]

        # Fallback for installations where npm.cmd and npm-cli.js are not
        # located in the same Node installation directory.
        command = subprocess.list2cmdline([npm_executable, *args])
        return [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/s", "/c", command]

    return [npm_executable, *args]


@pytest.fixture(scope="session")
def e2e_urls(tmp_path_factory: pytest.TempPathFactory) -> Iterator[dict[str, str]]:
    """Expose frontend/backend URLs and start isolated services when needed."""
    external_frontend = os.getenv("AFLOS_E2E_BASE_URL")
    external_backend = os.getenv("AFLOS_E2E_API_URL")
    if external_frontend and external_backend:
        yield {
            "frontend": external_frontend.rstrip("/"),
            "backend": external_backend.rstrip("/"),
        }
        return

    if not (FRONTEND_DIR / "node_modules").is_dir():
        raise RuntimeError(
            "Frontend dependencies are missing. Run `npm ci` in frontend/ "
            "before starting the Playwright E2E suite."
        )
    if shutil.which("npm") is None:
        raise RuntimeError("npm is required to start the Vite frontend for E2E tests.")

    work_dir = tmp_path_factory.mktemp("aflos-playwright")
    backend_port = _free_port()
    frontend_port = _free_port()
    backend_url = f"http://127.0.0.1:{backend_port}"
    frontend_url = f"http://127.0.0.1:{frontend_port}"
    backend_log = work_dir / "backend.log"
    frontend_log = work_dir / "frontend.log"
    database_path = work_dir / "aflos_e2e.sqlite3"

    backend_env = os.environ.copy()
    backend_env.update(
        {
            "DATABASE_URL": f"sqlite:///{database_path.as_posix()}",
            "AFLOS_SEED_ON_STARTUP": "true",
            "AFLOS_DEMO_PASSWORD": "aflos-demo-2026",
            "AFLOS_SECRET_KEY": "aflos-playwright-test-secret-only",
            "AFLOS_CORS_ORIGINS": frontend_url,
            "PYTHONPATH": str(BACKEND_DIR),
        }
    )

    frontend_env = os.environ.copy()
    frontend_env.update(
        {
            "VITE_API_BASE_URL": "",
            "VITE_API_PROXY_TARGET": backend_url,
        }
    )

    processes: list[subprocess.Popen[bytes]] = []
    with backend_log.open("wb") as backend_stream:
        backend_process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(backend_port),
            ],
            cwd=BACKEND_DIR,
            env=backend_env,
            stdout=backend_stream,
            stderr=subprocess.STDOUT,
        )
        processes.append(backend_process)

    try:
        _wait_for_url(
            f"{backend_url}/api/v1/health", backend_process, backend_log
        )
        with frontend_log.open("wb") as frontend_stream:
            frontend_process = subprocess.Popen(
                _npm_command(
                    "run",
                    "dev",
                    "--",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(frontend_port),
                    "--strictPort",
                ),
                cwd=FRONTEND_DIR,
                env=frontend_env,
                stdout=frontend_stream,
                stderr=subprocess.STDOUT,
            )
            processes.append(frontend_process)
        _wait_for_url(f"{frontend_url}/", frontend_process, frontend_log)
        yield {"frontend": frontend_url, "backend": backend_url}
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=3)


@pytest.fixture(scope="session")
def browser() -> Iterator[Browser]:
    """Launch Chromium; optionally honour a system Chromium executable path."""
    with sync_playwright() as playwright:
        launch_options: dict[str, object] = {
            "headless": True,
            "args": ["--no-sandbox", "--disable-dev-shm-usage"],
        }
        executable_path = os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH")
        if executable_path:
            launch_options["executable_path"] = executable_path
        instance = playwright.chromium.launch(**launch_options)
        try:
            yield instance
        finally:
            instance.close()


@pytest.fixture()
def page(browser: Browser, e2e_urls: dict[str, str]) -> Iterator[Page]:
    """Create a desktop browser context and prevent live OSM tile requests."""
    context = browser.new_context(
        viewport={"width": 1440, "height": 1000},
        ignore_https_errors=True,
    )
    current_page = context.new_page()
    current_page.set_default_timeout(12_000)
    current_page.route(
        "**://*.tile.openstreetmap.org/**", lambda route: route.abort()
    )
    current_page.goto(e2e_urls["frontend"], wait_until="domcontentloaded")
    yield current_page
    context.close()
