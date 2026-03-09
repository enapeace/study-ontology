"""
PubMed E-utilities 연동: 검색어로 논문 ID(PMID) 조회 후 상세 메타데이터 수집.

- esearch: 검색어로 PMID 목록 조회
- efetch: PMID 메타데이터(제목, 초록, 저자, 저널, MeSH 등) 조회

참고: db=pubmed 는 논문 "원문(본문)" 이 아닌 메타데이터+초록만 제공합니다.
      전체 원문이 필요하면 PMC(db=pmc) 를 사용해야 합니다.

사용 예:
  python fetch_pubmed.py
  python fetch_pubmed.py --list
  python fetch_pubmed.py "Cancer Biology & Oncology" -n 50
  python fetch_pubmed.py -d -n 200 --distribute-categories advanced
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import quote_plus
import xml.etree.ElementTree as ET

import requests

import config

import sys
sys.path.insert(0, str(Path(__file__).parent / "scripts"))
from cleanse_pubmed_json import cleanse_record


EUTILS_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
DEFAULT_DB = "pubmed"


def _env(name: str) -> str | None:
    v = os.getenv(name)
    return v.strip() if v and v.strip() else None


def _slugify(name: str) -> str:
    s = name.strip().lower()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s or "category"


def _ensure_unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    stem, suffix = path.stem, path.suffix
    parent = path.parent
    i = 1
    while True:
        candidate = parent / f"{stem}_{i}{suffix}"
        if not candidate.exists():
            return candidate
        i += 1


def _chunks(seq: list[str], size: int) -> Iterable[list[str]]:
    for i in range(0, len(seq), size):
        yield seq[i : i + size]


@dataclass(frozen=True)
class PubmedRecord:
    pmid: str
    title: str
    abstract: str
    authors: list[dict[str, str]]
    journal: str
    pub_date: str
    mesh_terms: list[str]
    category: str | None = None

    def to_dict(self) -> dict:
        d = {
            "pmid": self.pmid,
            "title": self.title,
            "abstract": self.abstract,
            "authors": self.authors,
            "journal": self.journal,
            "pub_date": self.pub_date,
            "mesh_terms": self.mesh_terms,
        }
        if self.category:
            d["category"] = self.category
        return d


def _request(url: str, params: dict, *, timeout_s: int = 30) -> requests.Response:
    headers = {"User-Agent": "study-ontology-data-fetch/1.0"}
    resp = requests.get(url, params=params, headers=headers, timeout=timeout_s)
    resp.raise_for_status()
    return resp


def esearch_pmids(query: str, *, limit: int) -> list[str]:
    url = f"{EUTILS_BASE}/esearch.fcgi"
    params = {
        "db": DEFAULT_DB,
        "term": query,
        "retmode": "xml",
        "retmax": str(limit),
        "sort": "relevance",
    }
    api_key = _env("NCBI_API_KEY")
    email = _env("NCBI_EMAIL")
    if api_key:
        params["api_key"] = api_key
    if email:
        params["email"] = email

    xml = _request(url, params).text
    root = ET.fromstring(xml)
    ids = [elem.text.strip() for elem in root.findall(".//IdList/Id") if elem.text and elem.text.strip()]
    return ids


def _text(elem: ET.Element | None) -> str:
    if elem is None:
        return ""
    t = elem.text or ""
    return t.strip()


def _join_texts(elems: list[ET.Element]) -> str:
    parts: list[str] = []
    for e in elems:
        if e.text and e.text.strip():
            parts.append(e.text.strip())
    return " ".join(parts).strip()


def _extract_pub_date(article: ET.Element) -> str:
    # 우선순위: ArticleDate > PubDate(Year/Month/Day) > MedlineDate
    ad = article.find(".//Article/ArticleDate")
    if ad is not None:
        y = _text(ad.find("./Year"))
        m = _text(ad.find("./Month"))
        d = _text(ad.find("./Day"))
        parts = [p for p in [y, m, d] if p]
        if parts:
            return "-".join(parts)

    pub = article.find(".//Journal/JournalIssue/PubDate")
    if pub is not None:
        y = _text(pub.find("./Year"))
        m = _text(pub.find("./Month"))
        d = _text(pub.find("./Day"))
        if y and m and d:
            return f"{y}-{m}-{d}"
        if y and m:
            return f"{y}-{m}"
        if y:
            return y
        med = _text(pub.find("./MedlineDate"))
        if med:
            return med
    return ""


def _extract_abstract(article: ET.Element, *, max_chars: int = 2000) -> str:
    # AbstractText는 여러 조각(라벨 포함)으로 올 수 있음
    abs_elems = article.findall(".//Article/Abstract/AbstractText")
    parts: list[str] = []
    for e in abs_elems:
        label = e.attrib.get("Label") or e.attrib.get("NlmCategory") or ""
        text = "".join(e.itertext()).strip()
        if not text:
            continue
        if label:
            parts.append(f"{label}: {text}")
        else:
            parts.append(text)
    abstract = "\n".join(parts).strip()
    if len(abstract) > max_chars:
        abstract = abstract[: max_chars - 1].rstrip() + "…"
    return abstract


def _extract_authors(article: ET.Element) -> list[dict[str, str]]:
    authors: list[dict[str, str]] = []
    for au in article.findall(".//Article/AuthorList/Author"):
        # CollectiveName(기관명)만 있는 경우도 있음 -> 제외(초급에서는 개인 저자만)
        lastname = _text(au.find("./LastName"))
        forename = _text(au.find("./ForeName")) or _text(au.find("./FirstName"))
        if not (lastname or forename):
            continue
        authors.append({"lastname": lastname, "forename": forename})
    return authors


def _extract_mesh_terms(article: ET.Element) -> list[str]:
    terms: list[str] = []
    for desc in article.findall(".//MeshHeadingList/MeshHeading/DescriptorName"):
        t = "".join(desc.itertext()).strip()
        if t:
            terms.append(t)
    # 중복 제거(순서 유지)
    seen: set[str] = set()
    out: list[str] = []
    for t in terms:
        if t in seen:
            continue
        seen.add(t)
        out.append(t)
    return out


def efetch_records(pmids: list[str], *, category: str | None = None) -> list[PubmedRecord]:
    if not pmids:
        return []

    url = f"{EUTILS_BASE}/efetch.fcgi"
    api_key = _env("NCBI_API_KEY")
    email = _env("NCBI_EMAIL")

    records: list[PubmedRecord] = []
    # NCBI는 한 번에 너무 많은 id를 주지 않는 편이 안전 (200 정도로 배치)
    for batch in _chunks(pmids, 200):
        params = {
            "db": DEFAULT_DB,
            "id": ",".join(batch),
            "retmode": "xml",
        }
        if api_key:
            params["api_key"] = api_key
        if email:
            params["email"] = email

        xml = _request(url, params).text
        root = ET.fromstring(xml)
        for art in root.findall(".//PubmedArticle"):
            pmid = _text(art.find(".//MedlineCitation/PMID"))
            title = "".join(art.findtext(".//Article/ArticleTitle", default="")).strip()
            abstract = _extract_abstract(art)
            authors = _extract_authors(art)
            journal = _text(art.find(".//Article/Journal/Title"))
            pub_date = _extract_pub_date(art)
            mesh_terms = _extract_mesh_terms(art)
            if not pmid:
                continue
            records.append(
                PubmedRecord(
                    pmid=pmid,
                    title=title,
                    abstract=abstract,
                    authors=authors,
                    journal=journal,
                    pub_date=pub_date,
                    mesh_terms=mesh_terms,
                    category=category,
                )
            )

        # API 키가 없으면 더 보수적으로 슬립
        if not api_key:
            time.sleep(0.34)  # 대략 3 req/sec 정도로 제한

    return records


def fetch_category(category: str, *, limit: int) -> list[PubmedRecord]:
    query = config.get_query_string(category)
    if not query:
        raise ValueError(f"카테고리 '{category}'에 대한 검색어가 없습니다. config.CATEGORIES를 확인하세요.")
    pmids = esearch_pmids(query, limit=limit)
    return efetch_records(pmids, category=None)


def _write_json(path: Path, data: list[dict]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    final_path = _ensure_unique_path(path)
    cleaned = [cleanse_record(r) for r in data]
    final_path.write_text(json.dumps(cleaned, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return final_path


def list_categories() -> None:
    names = sorted(config.CATEGORIES.keys())
    for n in names:
        print(n)


def _pick_distribute_categories(mode: str | None) -> list[str]:
    if mode == "advanced":
        return config.ADVANCED_RECOMMENDED
    if mode == "intermediate" or mode is None:
        # config.FETCH_CATEGORIES가 있으면 우선 사용
        if config.FETCH_CATEGORIES:
            return list(config.FETCH_CATEGORIES)
        return config.INTERMEDIATE_RECOMMENDED
    raise ValueError("--distribute-categories는 'intermediate' 또는 'advanced'만 가능합니다.")


def distribute_fetch(*, total_limit: int, category_mode: str | None) -> list[PubmedRecord]:
    categories = _pick_distribute_categories(category_mode)
    if not categories:
        raise ValueError("분배 모드에서 사용할 카테고리가 비어있습니다.")

    base = total_limit // len(categories)
    extra = total_limit % len(categories)

    all_records: list[PubmedRecord] = []
    for i, cat in enumerate(categories):
        n = base + (1 if i < extra else 0)
        if n <= 0:
            continue
        query = config.get_query_string(cat)
        pmids = esearch_pmids(query, limit=n)
        all_records.extend(efetch_records(pmids, category=cat))
    return all_records


def _default_output_for_category(category: str, limit: int) -> Path:
    slug = _slugify(category)
    return Path("output") / f"pubmed_{slug}_{limit}.json"


def _default_output_for_distributed(limit: int) -> Path:
    return Path("output") / f"pubmed_distributed_{limit}.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch PubMed metadata (title/abstract/authors/journal/MeSH) via E-utilities.")
    parser.add_argument("category", nargs="?", default="Protein Structure & Enzyme Engineering", help="config.py에 정의된 카테고리명")
    parser.add_argument("-n", "--limit", type=int, default=config.FETCH_LIMIT, help="최대 수집 건수")
    parser.add_argument("-o", "--output", type=str, default=None, help="출력 JSON 파일 경로 (기본: output/...)")
    parser.add_argument("--list", action="store_true", help="사용 가능한 카테고리 목록 출력")
    parser.add_argument("-d", "--distribute", action="store_true", help="여러 카테고리에 균등 분배해 수집")
    parser.add_argument(
        "--distribute-categories",
        type=str,
        default=None,
        choices=["intermediate", "advanced"],
        help="분배 모드에서 사용할 카테고리 묶음 선택",
    )

    args = parser.parse_args(argv)

    if args.list:
        list_categories()
        return 0

    limit = max(0, int(args.limit))
    if limit <= 0:
        raise ValueError("limit(-n)은 1 이상이어야 합니다.")

    if args.distribute:
        records = distribute_fetch(total_limit=limit, category_mode=args.distribute_categories)
        out_path = Path(args.output) if args.output else _default_output_for_distributed(limit)
        written = _write_json(out_path, [r.to_dict() for r in records])
        print(f"Wrote {len(records)} records to {written}")
        return 0

    category = args.category
    if category not in config.CATEGORIES:
        raise ValueError(f"알 수 없는 카테고리 '{category}'. --list로 목록을 확인하세요.")

    query = config.get_query_string(category)
    pmids = esearch_pmids(query, limit=limit)
    records = efetch_records(pmids, category=None)

    out_path = Path(args.output) if args.output else _default_output_for_category(category, limit)
    written = _write_json(out_path, [r.to_dict() for r in records])
    print(f"Wrote {len(records)} records to {written}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
