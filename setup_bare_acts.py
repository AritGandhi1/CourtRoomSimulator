"""Download Indian Bare Acts from Indian Kanoon for the local RAG corpus.

Fixed to strictly enforce "Entire Act" logic and prevent cross-contamination.
"""

from __future__ import annotations

import argparse
import re
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://indiankanoon.org"
SEARCH_URL = f"{BASE_URL}/search/"
USER_AGENT = "indian-supreme-court-judgments/0.1 (research corpus downloader)"


@dataclass(frozen=True)
class Act:
	domain: str
	filename: str
	search_name: str


ACTS = (
    # CONSTITUTIONAL
	Act("constitutional", "constitution_of_india.txt", "Constitution of India"),
	Act("constitutional", "representation_of_the_people_act_1951.txt", "Representation of the People Act, 1951"),
    
    # CORPORATE
	Act("corporate", "arbitration_and_conciliation_act_1996.txt", "Arbitration and Conciliation Act, 1996"),
	Act("corporate", "companies_act_2013.txt", "Companies Act, 2013"),
	Act("corporate", "insolvency_and_bankruptcy_code_2016.txt", "Insolvency and Bankruptcy Code, 2016"),
	Act("corporate", "negotiable_instruments_act_1881.txt", "Negotiable Instruments Act, 1881"),
	Act("corporate", "securities_and_exchange_board_of_india_act_1992.txt", "Securities and Exchange Board of India Act, 1992"),
    
    # TAXATION
	Act("taxation", "central_goods_and_services_tax_act_2017.txt", "Central Goods and Services Tax Act, 2017"),
	Act("taxation", "customs_act_1962.txt", "Customs Act, 1962"),
	Act("taxation", "income_tax_act_1961.txt", "Income-tax Act, 1961"),
	Act("taxation", "central_excise_act_1944.txt", "Central Excise Act, 1944"),

    # CYBER AND EVIDENCE (needed by the simulator's data-leak case; issue C2)
	Act("cyber", "information_technology_act_2000.txt", "Information Technology Act, 2000"),
	Act("evidence", "bharatiya_sakshya_adhiniyam_2023.txt", "Bharatiya Sakshya Adhiniyam, 2023"),
	Act("evidence", "indian_evidence_act_1872.txt", "Indian Evidence Act, 1872"),
)


def normalize(value: str) -> str:
	return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def get_html(session: requests.Session, url: str, params: dict[str, str] | None = None) -> BeautifulSoup:
	response = session.get(url, params=params, timeout=30)
	response.raise_for_status()
	return BeautifulSoup(response.text, "html.parser")


def find_act_url(session: requests.Session, act: Act) -> str:
	if "Constitution of India" in act.search_name:
		raise RuntimeError("Kanoon does not provide an 'Entire Act' view for the Constitution. Please download manually.")

	query = f'"{act.search_name}" doctypes:laws'
	soup = get_html(session, SEARCH_URL, {"formInput": query})
	wanted = normalize(act.search_name)
	candidates: list[tuple[int, str]] = []

	for link in soup.select('a[href*="/doc/"]'):
		href = link.get("href")
		if not isinstance(href, str):
			continue
		text = " ".join(link.stripped_strings)
		combined = normalize(text)
		
		# MUST contain "entire act" or "entire code"
		if "entire act" not in combined and "entire code" not in combined:
			continue
			
		# Score based on how closely the title matches the Act we want
		score = 0
		if wanted in combined:
			score = 10
		# fallback partial matches
		elif wanted.replace(" 19", "").replace(" 20", "") in combined:
			score = 5
			
		if score > 0:
			candidates.append((score, urljoin(BASE_URL, href)))

	if not candidates:
		raise RuntimeError(f'No strict "Entire Act" match found for {act.search_name!r}')
		
	# Return the highest scored URL
	return max(candidates, key=lambda candidate: candidate[0])[1]


def extract_text(soup: BeautifulSoup, act: Act) -> str:
	title = soup.select_one(".doc_title, h1, title")
	title_text = " ".join(title.stripped_strings) if title else ""
	content = soup.select_one("div.judgments, div#content, main")
	if content is None:
		raise RuntimeError(f"Could not locate document content for {act.search_name}")

	for element in content.select("script, style, nav, form, .docinfo, .share, .sidebar"):
		element.decompose()
	body = "\n".join(line.strip() for line in content.get_text("\n").splitlines() if line.strip())
	if len(body) < 500:
		raise RuntimeError(f"Document content for {act.search_name} is unexpectedly short")
	return f"{title_text}\n\n{body}".strip()


def write_atomically(path: Path, text: str) -> None:
	path.parent.mkdir(parents=True, exist_ok=True)
	with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as file:
		file.write(text + "\n")
		temporary_path = Path(file.name)
	temporary_path.replace(path)


def is_placeholder(path: Path) -> bool:
	return path.is_file() and "[System Note:" in path.read_text(encoding="utf-8")


def download_act(session: requests.Session, act: Act, output_dir: Path, force: bool) -> None:
	destination = output_dir / act.domain / act.filename
	if destination.exists() and not force and not is_placeholder(destination):
		print(f"SKIP {destination} (exists; use --force to replace)")
		return
	url = find_act_url(session, act)
	text = extract_text(get_html(session, url), act)
	write_atomically(destination, text)
	print(f"WROTE {destination} <- {url}")


def parse_args() -> argparse.Namespace:
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--output-dir", type=Path, default=Path("bare_acts"))
	parser.add_argument("--act", choices=[act.filename for act in ACTS], help="Download one act")
	parser.add_argument("--force", action="store_true", help="Replace existing files")
	parser.add_argument("--delay", type=float, default=2.0, help="Seconds between acts (default: 2)")
	return parser.parse_args()


def main() -> int:
	args = parse_args()
	if args.delay < 0:
		print("--delay cannot be negative", file=sys.stderr)
		return 2
	selected = [act for act in ACTS if not args.act or act.filename == args.act]
	session = requests.Session()
	session.headers.update({"User-Agent": USER_AGENT, "Accept": "text/html"})
	for index, act in enumerate(selected):
		try:
			download_act(session, act, args.output_dir, args.force)
		except (requests.RequestException, RuntimeError) as error:
			print(f"ERROR {act.search_name}: {error}", file=sys.stderr)
			continue
		if index + 1 < len(selected):
			time.sleep(args.delay)
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
