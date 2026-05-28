#!/usr/bin/env python3
"""
Nano Banana edit API client — Gemini Image models.

Usage (minimal):
    python3 nb-api.py --image <path-in> --prompt "<edit>" --out <path-out>

Full params (all optional except --image, --prompt, --out):
    --model {nb1|nb2|nb-pro|<full-id>}   (default: nb2)
    --temperature FLOAT                  (default: 1.0)
    --top-p FLOAT                        (default: 0.95)
    --top-k INT                          (default: 40)
    --seed INT                           (default: random)
    --candidate-count INT                (default: 1)
    --thinking-budget INT                (default: model auto; NB Pro only)
    --safety-level {off|low|medium|high} (default: medium)

Writes a JSON sidecar with all params at <out>.params.json
Reads GEMINI_API_KEY from .env in skill root.
"""
import argparse
import base64
import json
import os
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = SKILL_ROOT / ".env"

MODEL_ALIAS = {
    "nb1": "gemini-2.5-flash-image",
    "nb2": "gemini-3.1-flash-image-preview",
    "nb-pro": "gemini-3-pro-image-preview",
}

THINKING_MODELS = {"gemini-3-pro-image-preview"}  # models supporting thinkingConfig

SAFETY_THRESHOLDS = {
    "off": "BLOCK_NONE",
    "low": "BLOCK_ONLY_HIGH",
    "medium": "BLOCK_MEDIUM_AND_ABOVE",
    "high": "BLOCK_LOW_AND_ABOVE",
}

SAFETY_CATEGORIES = [
    "HARM_CATEGORY_HARASSMENT",
    "HARM_CATEGORY_HATE_SPEECH",
    "HARM_CATEGORY_SEXUALLY_EXPLICIT",
    "HARM_CATEGORY_DANGEROUS_CONTENT",
]


def load_api_key() -> str:
    if not ENV_FILE.exists():
        sys.exit(f"ERROR: missing {ENV_FILE} — create it with GEMINI_API_KEY=...")
    for line in ENV_FILE.read_text().splitlines():
        line = line.strip()
        if line.startswith("GEMINI_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit(f"ERROR: GEMINI_API_KEY not found in {ENV_FILE}")


def mime_for(path: Path) -> str:
    ext = path.suffix.lower()
    return {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }.get(ext, "image/jpeg")


def resolve_model(value: str) -> str:
    return MODEL_ALIAS.get(value, value)


def build_payload(image_path: Path, prompt: str, args: argparse.Namespace, ref_images=None) -> dict:
    image_b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
    gen_config = {
        "temperature": args.temperature,
        "topP": args.top_p,
        "topK": args.top_k,
        "candidateCount": args.candidate_count,
    }
    if args.seed is not None:
        gen_config["seed"] = args.seed
    model_full = resolve_model(args.model)
    if args.thinking_budget is not None and model_full in THINKING_MODELS:
        gen_config["thinkingConfig"] = {"thinkingBudget": args.thinking_budget}
    image_config = {}
    if args.image_size is not None and model_full in THINKING_MODELS:
        # Supported on NB Pro: "1K", "2K", "4K"
        image_config["imageSize"] = args.image_size
    if args.aspect_ratio is not None and model_full in THINKING_MODELS:
        image_config["aspectRatio"] = args.aspect_ratio
    if image_config:
        gen_config["imageConfig"] = image_config

    parts = [
        {"text": prompt},
        {"inline_data": {"mime_type": mime_for(image_path), "data": image_b64}},
    ]
    for ref in (ref_images or []):
        ref_b64 = base64.b64encode(ref.read_bytes()).decode("ascii")
        parts.append({"inline_data": {"mime_type": mime_for(ref), "data": ref_b64}})
    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": gen_config,
        "safetySettings": [
            {"category": cat, "threshold": SAFETY_THRESHOLDS[args.safety_level]}
            for cat in SAFETY_CATEGORIES
        ],
    }
    return payload


def call_nb(payload: dict, model: str, api_key: str) -> dict:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    last_err = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            if e.code >= 500 and attempt < 2:
                last_err = f"HTTP {e.code} {e.reason}"
                time.sleep(2 ** attempt)
                continue
            sys.exit(f"HTTP {e.code} {e.reason}\n{err_body}")
        except urllib.error.URLError as e:
            last_err = f"Network error: {e}"
            if attempt < 2:
                time.sleep(2 ** attempt)
                continue
            sys.exit(last_err)
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
            if attempt < 2:
                time.sleep(2 ** attempt)
                continue
            sys.exit(last_err)
    sys.exit(last_err or "Unknown error")


def extract_images(response: dict) -> list[bytes]:
    """Return list of image bytes from response candidates."""
    images = []
    for cand in response.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            data = part.get("inline_data") or part.get("inlineData")
            if data:
                images.append(base64.b64decode(data["data"]))
    if not images:
        text_parts = []
        for cand in response.get("candidates", []):
            for part in cand.get("content", {}).get("parts", []):
                if "text" in part:
                    text_parts.append(part["text"])
        sys.exit(f"No image in response. Text returned:\n{' '.join(text_parts)[:1500]}")
    return images


def write_params_sidecar(out_path: Path, args: argparse.Namespace, model_full: str, prompt: str, source: Path) -> None:
    params = {
        "model": model_full,
        "model_alias": args.model,
        "prompt": prompt,
        "source": str(source),
        "ref_images": [str(r) for r in (Path(p).expanduser().resolve() for p in args.ref_image)],
        "temperature": args.temperature,
        "top_p": args.top_p,
        "top_k": args.top_k,
        "seed": args.seed,
        "candidate_count": args.candidate_count,
        "thinking_budget": args.thinking_budget if model_full in THINKING_MODELS else None,
        "image_size": args.image_size if model_full in THINKING_MODELS else None,
        "aspect_ratio": args.aspect_ratio if model_full in THINKING_MODELS else None,
        "safety_level": args.safety_level,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    sidecar = out_path.with_suffix(out_path.suffix + ".params.json")
    sidecar.write_text(json.dumps(params, indent=2, ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser(description="Edit an image with Nano Banana (Gemini Image)")
    ap.add_argument("--image", required=True, help="Path to source/main image (image 1)")
    ap.add_argument("--ref-image", action="append", default=[],
                    help="Path to a reference image (image 2, 3...). Can be passed multiple times. NB will see these in addition to the main image.")
    ap.add_argument("--prompt", required=True, help="Edit instruction")
    ap.add_argument("--out", required=True, help="Output image path")
    ap.add_argument("--model", default=os.environ.get("NB_MODEL", "nb-pro"),
                    help="Model alias (nb1, nb2, nb-pro) or full ID. Default: nb-pro (best quality)")
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--top-k", type=int, default=40)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--candidate-count", type=int, default=1)
    ap.add_argument("--thinking-budget", type=int, default=None,
                    help="Tokens of internal reasoning. Only effective for thinking models (NB Pro).")
    ap.add_argument("--safety-level", choices=list(SAFETY_THRESHOLDS.keys()), default="medium")
    ap.add_argument("--image-size", choices=["1K", "2K", "4K"], default="2K",
                    help="Output resolution. NB Pro only. Default: 2K")
    ap.add_argument("--aspect-ratio", choices=["1:1", "3:4", "4:3", "9:16", "16:9", "2:3", "3:2"], default=None,
                    help="Aspect ratio. NB Pro only. Default: preserve source ratio.")
    args = ap.parse_args()

    image_path = Path(args.image).expanduser().resolve()
    out_path = Path(args.out).expanduser().resolve()
    if not image_path.exists():
        sys.exit(f"Source not found: {image_path}")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    ref_paths = [Path(p).expanduser().resolve() for p in args.ref_image]
    for r in ref_paths:
        if not r.exists():
            sys.exit(f"Ref image not found: {r}")
    api_key = load_api_key()
    model_full = resolve_model(args.model)
    payload = build_payload(image_path, args.prompt, args, ref_images=ref_paths)

    t0 = time.time()
    print(f"[nb-edit] calling {model_full} on {image_path.name} ({image_path.stat().st_size / 1024:.0f} KB)…")
    resp = call_nb(payload, model_full, api_key)
    images = extract_images(resp)
    dt = time.time() - t0

    if len(images) == 1:
        out_path.write_bytes(images[0])
        print(f"[nb-edit] saved {out_path} ({len(images[0]) / 1024:.0f} KB) in {dt:.1f}s")
    else:
        # multiple candidates → out-1.png, out-2.png…
        for i, data in enumerate(images, 1):
            variant_path = out_path.with_suffix(f".cand-{i}{out_path.suffix}")
            variant_path.write_bytes(data)
            print(f"[nb-edit] saved {variant_path} ({len(data) / 1024:.0f} KB)")
        # keep canonical at out_path too (first variant)
        out_path.write_bytes(images[0])
        print(f"[nb-edit] {len(images)} candidates generated in {dt:.1f}s")

    write_params_sidecar(out_path, args, model_full, args.prompt, image_path)
    # legacy sidecar (prompt-only) for compatibility
    out_path.with_suffix(out_path.suffix + ".prompt.txt").write_text(args.prompt)


if __name__ == "__main__":
    main()
