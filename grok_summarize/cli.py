"""Command-line interface for grok-summarize."""

from __future__ import annotations

import argparse
import html
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

from . import __version__
from .client import DEFAULT_MODEL, DEFAULT_TIMEOUT, GrokAPIError, GrokClient
from .summarize import FORMATS, LENGTHS, build_messages, format_summary, parse_summary

SAMPLE_TEXT_NAME = "sample.txt"

DEMO_SUMMARY = (
    "TL;DR: Small, single-purpose command-line tools are winning because "
    "they are fast to build, easy to trust, and simple to combine.\n"
    "\n"
    "- A focused tool does one job well instead of trying to cover every use case.\n"
    "- With no server and no account, there is nothing to sign up for and nothing to leak.\n"
    "- Plain-text input and output make the tools easy to chain together in scripts.\n"
    "- A small codebase is easier to read, test, and fix when something breaks.\n"
    "- Users can try a tool in seconds with a demo mode that needs no API key.\n"
    "\n"
    "## Why it matters\n"
    "\n"
    "For builders, a small tool is a realistic way to ship something real: "
    "it solves one problem, it can be reviewed in an afternoon, and it "
    "grows by adding one small feature at a time.\n"
)


def _project_root() -> Path:
    # grok_summarize/cli.py -> package dir -> project root
    return Path(__file__).resolve().parent.parent


def load_sample_text() -> str:
    path = _project_root() / "examples" / SAMPLE_TEXT_NAME
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


def fetch_url_text(url: str, timeout: int) -> str:
    """Fetch `url` and return its readable text with HTML stripped."""
    request = urllib.request.Request(
        url, headers={"User-Agent": f"grok-summarize/{__version__}"}, method="GET"
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"error: fetching {url} failed: HTTP {exc.code}")
    except urllib.error.URLError as exc:
        raise SystemExit(f"error: fetching {url} failed: {exc.reason}")
    except TimeoutError:
        raise SystemExit(f"error: fetching {url} timed out after {timeout}s")
    text = raw.decode("utf-8", "replace")
    text = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", text)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</(p|div|h[1-6]|li|tr)>", "\n", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    lines = [line.strip() for line in text.splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    if len(cleaned) < 50:
        raise SystemExit(
            f"error: no readable text found at {url} "
            "(page may be empty or mostly images/scripts)"
        )
    return cleaned


def get_input(args: argparse.Namespace) -> str:
    if args.demo:
        return load_sample_text()
    if args.stdin:
        return sys.stdin.read()
    if args.file:
        return Path(args.file).read_text(encoding="utf-8")
    if args.url:
        return fetch_url_text(args.url, args.timeout)
    raise SystemExit(
        "error: provide input with --file <file>, --stdin, --url <url>, or --demo"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="grok-summarize",
        description="Summarize long text with the Grok API.",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--file", metavar="FILE",
                       help="path to a text file to summarize")
    group.add_argument("--stdin", action="store_true",
                       help="read the text from stdin")
    group.add_argument("--url", metavar="URL",
                       help="fetch a web page and summarize its text")
    parser.add_argument("--demo", action="store_true",
                        help="run with built-in sample text, no API key needed")
    parser.add_argument("--model", default=DEFAULT_MODEL,
                        help=f"Grok model to use (default: {DEFAULT_MODEL})")
    parser.add_argument("--length", choices=list(LENGTHS), default="medium",
                        help="summary length (default: medium)")
    parser.add_argument("--max-bullets", type=int, default=None, metavar="N",
                        help="limit the number of key-point bullets kept")
    parser.add_argument("--format", choices=list(FORMATS), default="markdown",
                        help="output format (default: markdown)")
    parser.add_argument("--output", metavar="FILE",
                        help="write the summary to FILE instead of stdout")
    parser.add_argument("--api-key", default=None,
                        help="Grok API key (or set XAI_API_KEY); never logged")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT,
                        help=f"API timeout in seconds (default: {DEFAULT_TIMEOUT})")
    parser.add_argument("--version", action="version",
                        version=f"grok-summarize {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.max_bullets is not None and args.max_bullets < 1:
        print("error: --max-bullets must be at least 1", file=sys.stderr)
        return 2

    try:
        text = get_input(args)
    except FileNotFoundError as exc:
        print(f"error: could not read input file: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: could not read input: {exc}", file=sys.stderr)
        return 2

    if not text.strip():
        print("error: input is empty, nothing to summarize", file=sys.stderr)
        return 2

    if args.demo:
        summary = DEMO_SUMMARY
    else:
        api_key = args.api_key or os.environ.get("XAI_API_KEY")
        if not api_key:
            print(
                "error: missing API key. Set XAI_API_KEY or pass --api-key. "
                "Get a key at https://console.x.ai",
                file=sys.stderr,
            )
            return 2
        try:
            client = GrokClient(api_key, model=args.model, timeout=args.timeout)
            reply = client.chat(build_messages(text, args.length))
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        except GrokAPIError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        summary = parse_summary(reply)
        if not summary:
            print("error: Grok returned an empty summary", file=sys.stderr)
            return 1

    output = format_summary(summary, args.length, args.format, args.max_bullets)

    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
    else:
        print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
