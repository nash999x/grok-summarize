# grok-summarize

Turn long articles and posts into a short summary with Grok.

Give it a long piece of text — a file, pasted input, or a web page — and it
sends the text to Grok and prints a short summary: a TL;DR line, the key
points as bullets, and a short "Why it matters" section.

## Why this exists

Long articles pile up faster than anyone can read them, and most summaries
are either a wall of text or a hosted service that wants an account. This
one is deliberately small: Python 3.10+, zero third-party runtime
dependencies (stdlib `urllib` only), one API call, readable output you can
paste anywhere.

This project was built with AI assistance.

## Requirements

- Python 3.10 or newer
- A Grok API key, from your own account at <https://console.x.ai>
- API usage is billed to your own account. This tool makes one
  `POST https://api.x.ai/v1/chat/completions` call per summary.

## Install

```bash
git clone https://github.com/nash999x/grok-summarize.git
cd grok-summarize
```

No installation step is needed to run it. To install it as a command,
optionally run:

```bash
pip install .
grok-summarize --demo
```

## Get an API key

1. Sign up / sign in at <https://console.x.ai>.
2. Create an API key and add credits to your account.
3. Export it (never commit a real key):

```bash
export XAI_API_KEY=<your key here>
```

Or copy `.env.example` to `.env` and fill it in. `.env` is gitignored.

## Usage

Summarize a file:

```bash
export XAI_API_KEY=<your key here>
python -m grok_summarize --file article.txt
```

Summarize a web page:

```bash
python -m grok_summarize --url https://example.com/article
```

Summarize text from stdin:

```bash
cat article.txt | python -m grok_summarize --stdin
```

Shorter, more detailed, or plain-text output, or writing to a file:

```bash
python -m grok_summarize --file article.txt --length short
python -m grok_summarize --file article.txt --length detailed
python -m grok_summarize --file article.txt --format text
python -m grok_summarize --file article.txt --output summary.md
python -m grok_summarize --file article.txt --model grok-4.7 --timeout 120
python -m grok_summarize --file article.txt --max-bullets 3
```

All flags:

| Flag | Description |
| --- | --- |
| `--file FILE` | Path to a text file to summarize |
| `--stdin` | Read the text from stdin |
| `--url URL` | Fetch a web page and summarize its text |
| `--demo` | Built-in sample text, no API key needed |
| `--model MODEL` | Grok model (default: `grok-4.7`) |
| `--length short\|medium\|detailed` | Summary length (default: `medium`) |
| `--max-bullets N` | Limit the number of key-point bullets kept |
| `--format markdown\|text` | Output format (default: `markdown`) |
| `--output FILE` | Write the summary to FILE instead of stdout |
| `--api-key KEY` | API key (or set `XAI_API_KEY`); never logged |
| `--timeout SECONDS` | API timeout (default: 60) |
| `--version` | Print the version and exit |

## Try it with no setup (demo mode)

```bash
python -m grok_summarize --demo
```

Example output (`examples/sample-output.md`):

```
TL;DR: Small, single-purpose command-line tools are winning because they are fast to build, easy to trust, and simple to combine.

- A focused tool does one job well instead of trying to cover every use case.
- With no server and no account, there is nothing to sign up for and nothing to leak.
```

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests use only the standard library (`unittest`, `unittest.mock`).
No network calls are made in the tests; the API client is mocked.

## How it works

1. `grok_summarize/cli.py` — argument parsing, input handling (`--file` /
   `--stdin` / `--url` / `--demo`), fetching pages and stripping HTML,
   output handling.
2. `grok_summarize/summarize.py` — builds the summary prompt, cleans
   Grok's reply (code fences, labels), formats the summary for the
   requested length and format.
3. `grok_summarize/client.py` — the Grok API client (`urllib`, one POST to
   `https://api.x.ai/v1/chat/completions`).

## Limitations

- It summarizes only the text you give it; a web page that loads its
  content with JavaScript may come back with little readable text.
- Very long texts are sent as-is, so extremely long inputs may hit the
  model's context limit — split them into parts first.
- Grok's reply is a model output, not a guarantee: treat the summary as
  a starting point and check it against the original before quoting it.
- If Grok returns plain text instead of the expected format, the tool
  prints it as-is after stripping code fences.

## License

MIT — see LICENSE.
