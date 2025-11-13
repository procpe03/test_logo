"""
logo_downloader.py
------------------

Utility for downloading company logos using the free Clearbit Logo API.
The script accepts one or more domain names (from CLI or the bundled
`domains_example.txt`) and saves the fetched logos to the specified
output directory.

Usage examples:

    python main.py --domains openai.com example.com --output-dir logos
    python main.py --input-file domains.txt --size 256

Notes:
- Clearbit's Logo API is free and does not require authentication for basic usage.
- Logos are fetched via https://logo.clearbit.com/<domain>?size=<n>
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import urllib.error
import urllib.request
from typing import Iterable, List


DEFAULT_API_ENDPOINT = "https://logo.clearbit.com"
DEFAULT_DOMAIN_FILE = pathlib.Path(__file__).with_name("domains_example.txt")


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download company logos via the Clearbit Logo API.",
    )
    parser.add_argument(
        "--domains",
        metavar="DOMAIN",
        nargs="*",
        help="Domain names to fetch logos for (e.g. openai.com)",
    )
    parser.add_argument(
        "--input-file",
        type=pathlib.Path,
        help="File containing one domain per line (defaults to domains_example.txt).",
    )
    parser.add_argument(
        "--output-dir",
        type=pathlib.Path,
        default=pathlib.Path("logos"),
        help="Directory to store downloaded logos (default: %(default)s).",
    )
    parser.add_argument(
        "--size",
        type=int,
        default=256,
        help="Requested logo size in pixels (16-512, default: %(default)s).",
    )
    parser.add_argument(
        "--endpoint",
        default=DEFAULT_API_ENDPOINT,
        help="Override the logo API endpoint (default: %(default)s).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print extra logging information.",
    )
    args = parser.parse_args(argv)

    if args.size < 16 or args.size > 512:
        parser.error("--size must be between 16 and 512")

    if not args.domains and not args.input_file:
        if DEFAULT_DOMAIN_FILE.exists():
            args.input_file = DEFAULT_DOMAIN_FILE
        else:
            parser.error(
                "provide domains via --domains/--input-file or add domains_example.txt"
            )

    if args.input_file and not args.input_file.exists():
        parser.error(f"input file not found: {args.input_file}")

    return args


def iter_domains(domains: Iterable[str] | None, input_file: pathlib.Path | None) -> Iterable[str]:
    if domains:
        for domain in domains:
            value = domain.strip().lower()
            if value:
                yield value
    if input_file:
        for line in input_file.read_text().splitlines():
            value = line.strip().lower()
            if value and not value.startswith("#"):
                yield value


def build_logo_url(endpoint: str, domain: str, size: int) -> str:
    return f"{endpoint.rstrip('/')}/{domain}?size={size}"


def download_logo(domain: str, url: str, output_dir: pathlib.Path, verbose: bool = False) -> bool:
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / f"{domain.replace('.', '_')}.png"

    request = urllib.request.Request(url, headers={"User-Agent": "LogoFetcher/1.0"})

    if verbose:
        print(f"→ Fetching {url}")

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            if response.status != 200:
                raise urllib.error.HTTPError(url, response.status, response.reason, response.headers, None)
            data = response.read()
    except urllib.error.HTTPError as err:
        print(f"[WARN] {domain}: HTTP {err.code} - {err.reason}")
        return False
    except urllib.error.URLError as err:
        print(f"[WARN] {domain}: network error - {err.reason}")
        return False

    destination.write_bytes(data)
    print(f"[OK] Saved {destination} ({len(data)} bytes)")
    return True


def main(argv: List[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])

    domains = list(iter_domains(args.domains, args.input_file))
    if not domains:
        print("No domains to process.", file=sys.stderr)
        return 1

    successes = 0
    for domain in domains:
        url = build_logo_url(args.endpoint, domain, args.size)
        if download_logo(domain, url, args.output_dir, verbose=args.verbose):
            successes += 1

    total = len(domains)
    print(f"\nCompleted: {successes}/{total} logos downloaded successfully.")
    return 0 if successes == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
