#!/usr/bin/env python3
"""
nb-edit — orchestrator for Nano Banana edits.

Handles session directory, manifest, local HTTP server, viewer setup,
and forwards all API params to nb-api.py.

Usage:
    python3 nb-edit.py --image <path> --prompt "<edit>" [--session <dir>] [API params]

API params (all optional, forwarded to nb-api.py):
    --model {nb1|nb2|nb-pro|<full-id>}   (default: nb2)
    --temperature FLOAT                  (default: 1.0)
    --top-p FLOAT                        (default: 0.95)
    --top-k INT                          (default: 40)
    --seed INT                           (default: random)
    --candidate-count INT                (default: 1)
    --thinking-budget INT                (default: model auto, NB Pro only)
    --safety-level {off|low|medium|high} (default: medium)
"""
import argparse
import datetime
import json
import shutil
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
NB_API = SKILL_ROOT / "lib" / "nb-api.py"
VIEWER_TEMPLATE = SKILL_ROOT / "lib" / "viewer.html"


def find_free_port() -> int:
    s = socket.socket()
    s.bind(("", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def server_alive(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://localhost:{port}/manifest.json", timeout=1) as r:
            return r.status == 200
    except Exception:
        return False


def ensure_server(session: Path) -> int:
    pid_file = session / ".server-pid"
    port_file = session / ".server-port"
    if port_file.exists():
        try:
            port = int(port_file.read_text().strip())
            if server_alive(port):
                return port
        except Exception:
            pass

    port = find_free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port)],
        cwd=str(session),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    pid_file.write_text(str(proc.pid))
    port_file.write_text(str(port))
    import time
    for _ in range(20):
        if server_alive(port):
            break
        time.sleep(0.1)
    return port


def ensure_session_dir(session: Path) -> tuple[Path, int]:
    session.mkdir(parents=True, exist_ok=True)
    viewer = session / "viewer.html"
    is_first = not viewer.exists()
    if is_first:
        shutil.copy(VIEWER_TEMPLATE, viewer)
    manifest = session / "manifest.json"
    if not manifest.exists():
        manifest.write_text("[]")

    port = ensure_server(session)
    if is_first:
        url = f"http://localhost:{port}/viewer.html"
        try:
            subprocess.run(["open", url], check=False)
            print(f"[nb-edit] viewer opened: {url}")
        except FileNotFoundError:
            print(f"[nb-edit] viewer ready: {url}")
    return session, port


def ensure_source_in_manifest(session: Path, source: Path) -> None:
    """Copy source image into session and add it as a 'source' entry in manifest, once."""
    manifest = session / "manifest.json"
    items = json.loads(manifest.read_text()) if manifest.exists() else []
    if any(it.get("is_source") and it.get("source_path") == str(source) for it in items):
        return
    ext = source.suffix.lower() or ".jpg"
    local_name = f"00-source{ext}"
    local_path = session / local_name
    if not local_path.exists():
        shutil.copy(source, local_path)
    items.insert(0, {
        "filename": local_name,
        "prompt": "(image source — point de départ)",
        "source": str(source),
        "source_path": str(source),
        "timestamp": datetime.datetime.fromtimestamp(source.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
        "is_source": True,
    })
    manifest.write_text(json.dumps(items, indent=2, ensure_ascii=False))


def append_manifest(session: Path, filename: str, prompt: str, source: str, params: dict) -> None:
    manifest = session / "manifest.json"
    items = json.loads(manifest.read_text()) if manifest.exists() else []
    items.append({
        "filename": filename,
        "prompt": prompt,
        "source": source,
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "params": params,
    })
    manifest.write_text(json.dumps(items, indent=2, ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser(description="Run a Nano Banana edit with session tracking")
    ap.add_argument("--image", required=True, help="Source/main image path")
    ap.add_argument("--ref-image", action="append", default=[],
                    help="Reference image(s) — repeatable. Sent to NB alongside the main image.")
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--prompt", help="Edit prompt (inline)")
    group.add_argument("--prompt-file", help="Read prompt from a file")
    ap.add_argument("--session", help="Session directory (default: ./nb-sessions/{timestamp})")
    ap.add_argument("--name", help="Output filename prefix (default: edit-{n:03d})")

    # API params (forwarded to nb-api.py)
    ap.add_argument("--model", default=None)
    ap.add_argument("--temperature", type=float, default=None)
    ap.add_argument("--top-p", type=float, default=None)
    ap.add_argument("--top-k", type=int, default=None)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--candidate-count", type=int, default=None)
    ap.add_argument("--thinking-budget", type=int, default=None)
    ap.add_argument("--safety-level", default=None)
    ap.add_argument("--image-size", default=None)
    ap.add_argument("--aspect-ratio", default=None)

    args = ap.parse_args()

    image_path = Path(args.image).expanduser().resolve()
    if not image_path.exists():
        sys.exit(f"Source not found: {image_path}")

    prompt = args.prompt if args.prompt else Path(args.prompt_file).read_text().strip()

    if args.session:
        session = Path(args.session).expanduser().resolve()
    else:
        ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        session = Path.cwd() / "nb-sessions" / ts

    ensure_session_dir(session)
    ensure_source_in_manifest(session, image_path)

    existing = list(session.glob("edit-*.png"))
    n = len(existing) + 1
    name = args.name or f"edit-{n:03d}"
    out_path = session / f"{name}.png"

    cmd = [
        sys.executable, str(NB_API),
        "--image", str(image_path),
        "--prompt", prompt,
        "--out", str(out_path),
    ]
    for ref in args.ref_image:
        cmd.extend(["--ref-image", str(Path(ref).expanduser().resolve())])
    # forward API params if provided
    for flag, val in [
        ("--model", args.model),
        ("--temperature", args.temperature),
        ("--top-p", args.top_p),
        ("--top-k", args.top_k),
        ("--seed", args.seed),
        ("--candidate-count", args.candidate_count),
        ("--thinking-budget", args.thinking_budget),
        ("--safety-level", args.safety_level),
        ("--image-size", args.image_size),
        ("--aspect-ratio", args.aspect_ratio),
    ]:
        if val is not None:
            cmd.extend([flag, str(val)])

    result = subprocess.run(cmd)
    if result.returncode != 0:
        sys.exit(result.returncode)

    # read back params sidecar to enrich manifest
    params_file = out_path.with_suffix(out_path.suffix + ".params.json")
    params = json.loads(params_file.read_text()) if params_file.exists() else {}

    append_manifest(session, out_path.name, prompt, str(image_path), params)
    print(f"[nb-edit] session: {session}")
    print(f"[nb-edit] viewer auto-refreshes within ~1.5s.")


if __name__ == "__main__":
    main()
