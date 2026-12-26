"""Propose new public ORCID journal articles without rewriting existing entries."""

import argparse
import html
import json
import re
import time
import unicodedata
from pathlib import Path
from urllib.parse import quote, unquote
from urllib.request import Request, urlopen

ORCID = "0000-0002-8990-3200"


def fetch_json(url):
    request = Request(url, headers={
        "Accept": "application/json",
        "User-Agent": "PengfeiChen-publication-sync/1.0 (public ORCID metadata)",
    })
    for attempt in range(3):
        try:
            with urlopen(request, timeout=30) as response:
                return json.load(response)
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def plain(value):
    return html.unescape(re.sub(r"<[^>]*>", "", value or "")).strip()


def title_key(value):
    return "".join(c for c in unicodedata.normalize("NFKC", plain(value)).casefold() if c.isalnum())


def doi_key(value):
    value = unquote(value.strip()).lower()
    match = re.search(r"10\.\d{4,9}/[^\s?#]+", value)
    return match.group(0) if match else value


def existing_keys(text):
    dois = {doi_key(url) for url in re.findall(r'^\s+link:\s*[\"\']?([^\s\"\']+)', text, re.M)}
    titles = set()
    for raw in re.findall(r'^\s+- title:\s*(.+)$', text, re.M):
        try:
            value = json.loads(raw)
        except ValueError:
            value = raw.strip("\"'")
        titles.add(title_key(value))
    return dois, titles


def public_works(record):
    works = {}
    for group in record.get("group", []):
        for work in group.get("work-summary", []):
            if work.get("type") != "journal-article":
                continue
            for identifier in (work.get("external-ids") or {}).get("external-id", []):
                if identifier.get("external-id-type") == "doi" and identifier.get("external-id-relationship") == "self":
                    doi = doi_key(identifier["external-id-value"])
                    if re.fullmatch(r"10\.\d{4,9}/\S+", doi):
                        works[doi] = work["title"]["title"]["value"]
    return works


def entry_from_crossref(doi, message):
    if message.get("type") != "journal-article":
        raise ValueError("Crossref record is not a journal article")
    if doi_key(message.get("DOI", "")) != doi:
        raise ValueError("Crossref DOI mismatch")
    title = plain(message["title"][0])
    authors = []
    own_author_found = False
    for author in message.get("author", []):
        given, family = plain(author.get("given")), plain(author.get("family"))
        is_own = author.get("ORCID", "").rstrip("/").endswith(ORCID) or (
            title_key(given) == "pengfei" and title_key(family) == "chen")
        if is_own:
            authors.append("**P. Chen**")
            own_author_found = True
        elif family:
            initials = " ".join("-".join(part[0] + "." for part in word.split("-") if part)
                                for word in given.split())
            authors.append((initials + " " + family).strip())
        elif author.get("name"):
            authors.append(plain(author["name"]))
    if not own_author_found:
        raise ValueError("Pengfei Chen not identified in Crossref author list; manual review needed")
    published = message.get("published") or message.get("published-online") or message.get("published-print")
    year = int(published["date-parts"][0][0])
    journal = message.get("short-container-title") or message.get("container-title")
    if not journal:
        raise ValueError("Missing journal name")
    entry = {"title": title, "link": "https://doi.org/" + doi,
             "authors": ", ".join(authors), "journal": plain(journal[0]), "year": year}
    if message.get("volume"):
        volume = str(message["volume"])
        if message.get("issue"):
            volume += " (" + str(message["issue"]) + ")"
        entry["volume"] = volume
    if message.get("article-number"):
        entry["id"] = str(message["article-number"])
    elif message.get("page"):
        entry["pages"] = str(message["page"])
    return entry


def yaml_entry(entry):
    lines = []
    for index, (key, value) in enumerate(entry.items()):
        lines.append(("  - " if index == 0 else "    ") + key + ": " + json.dumps(value, ensure_ascii=False))
    return "\n".join(lines) + "\n\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--publications", type=Path, default=Path("data/publications.yaml"))
    parser.add_argument("--report", type=Path, default=Path("publication-update-report.md"))
    parser.add_argument("--write", action="store_true", help="Write candidates to the checked-out file (never deploys)")
    args = parser.parse_args()
    original = args.publications.read_text(encoding="utf-8")
    if not original.startswith("full_publications:\n"):
        raise ValueError("Unexpected publication file format")
    dois, titles = existing_keys(original)
    works = public_works(fetch_json(f"https://pub.orcid.org/v3.0/{ORCID}/works"))
    additions, skipped = [], []
    for doi, orcid_title in sorted(works.items()):
        if doi in dois or title_key(orcid_title) in titles:
            continue
        try:
            message = fetch_json("https://api.crossref.org/works/" + quote(doi, safe=""))["message"]
            entry = entry_from_crossref(doi, message)
            if title_key(entry["title"]) in titles:
                continue
            additions.append(entry)
            dois.add(doi)
            titles.add(title_key(entry["title"]))
        except Exception as error:
            skipped.append(f"- {doi}: {error}")
    additions.sort(key=lambda entry: entry["year"], reverse=True)
    report = ["# ORCID publication update", "", f"Source: https://orcid.org/{ORCID}", "",
              f"Public journal-article DOIs checked: {len(works)}. New candidates: {len(additions)}.", "",
              "Existing entries and Featured Publications are preserved. Review author order, journal details, and author roles before merging.",
              "PDF and supporting-information links require manual verification and are not guessed.", ""]
    report.extend(f"- {entry['title']} — {entry['link']}" for entry in additions)
    if skipped:
        report.extend(["", "## Records needing manual review", "", *skipped])
    args.report.write_text("\n".join(report) + "\n", encoding="utf-8")
    if args.write and additions:
        prefix = "full_publications:\n"
        args.publications.write_text(prefix + "\n" + "".join(map(yaml_entry, additions)) + original[len(prefix):], encoding="utf-8")
    print(f"Checked {len(works)} public DOIs; {len(additions)} new candidates; {len(skipped)} need manual review.")


if __name__ == "__main__":
    main()

