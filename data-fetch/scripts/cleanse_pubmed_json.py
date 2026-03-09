"""
PubMed JSON 클렌징 스크립트.

목표: 온톨로지 예제에서 쓰기 좋게, 필드 공백/빈값/중복을 정리하고 스키마를 안정화.

사용 예:
  python cleanse_pubmed_json.py input.json -o output_clean.json
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

_MONTH_MAP = {
    "jan": "01", "feb": "02", "mar": "03", "apr": "04",
    "may": "05", "jun": "06", "jul": "07", "aug": "08",
    "sep": "09", "oct": "10", "nov": "11", "dec": "12",
}


def _normalize_pub_date(raw: str) -> str:
    """
    다양한 PubMed pub_date 포맷을 YYYY, YYYY-MM, YYYY-MM-DD 중 하나로 정규화.
    파싱 불가 시 원본 반환.

    입력 예: "2021", "2021-1", "2021-Jan", "2021 Jan 15", "2021 Jan-Feb"
    """
    s = raw.strip().lower()
    if not s:
        return s

    # 숫자만: "2021"
    if re.fullmatch(r"\d{4}", s):
        return s

    # YYYY-MM-DD 또는 YYYY-M-D
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        y, mo, d = m.groups()
        return f"{y}-{int(mo):02d}-{int(d):02d}"

    # YYYY-MM 또는 YYYY-M
    m = re.fullmatch(r"(\d{4})-(\d{1,2})", s)
    if m:
        y, mo = m.groups()
        return f"{y}-{int(mo):02d}"

    # YYYY-Mon-DD (예: "2021-Jan-15")
    m = re.fullmatch(r"(\d{4})-([a-z]{3})-(\d{1,2})", s)
    if m:
        y, mon, d = m.groups()
        mo = _MONTH_MAP.get(mon)
        return f"{y}-{mo}-{int(d):02d}" if mo else y

    # YYYY-Mon (예: "2021-Jan")
    m = re.fullmatch(r"(\d{4})-([a-z]{3})", s)
    if m:
        y, mon = m.groups()
        mo = _MONTH_MAP.get(mon)
        return f"{y}-{mo}" if mo else y

    # "YYYY Mon DD" (예: "2021 Jan 15")
    m = re.fullmatch(r"(\d{4})\s+([A-Za-z]{3})\s+(\d{1,2})", s)
    if m:
        y, mon, d = m.groups()
        mo = _MONTH_MAP.get(mon.lower())
        return f"{y}-{mo}-{int(d):02d}" if mo else y

    # "YYYY Mon" (예: "2021 Jan")
    m = re.fullmatch(r"(\d{4})\s+([A-Za-z]{3})", s)
    if m:
        y, mon = m.groups()
        mo = _MONTH_MAP.get(mon.lower())
        return f"{y}-{mo}" if mo else y

    # MedlineDate 범위: "2021 Jan-Feb" → YYYY-MM (시작 월)
    m = re.fullmatch(r"(\d{4})\s+([A-Za-z]{3})-[A-Za-z]{3}", s)
    if m:
        y, mon = m.groups()
        mo = _MONTH_MAP.get(mon.lower())
        return f"{y}-{mo}" if mo else y

    # 앞 4자리가 연도인 경우 연도만 추출
    m = re.match(r"(\d{4})", s)
    if m:
        return m.group(1)

    return s


def _clean_str(v: Any) -> str:
    if v is None:
        return ""
    if not isinstance(v, str):
        v = str(v)
    return v.strip()


def _dedupe_keep_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for x in items:
        if x in seen:
            continue
        seen.add(x)
        out.append(x)
    return out


def cleanse_record(r: dict[str, Any], *, max_abstract_chars: int = 2000) -> dict[str, Any]:
    pmid = _clean_str(r.get("pmid"))
    title = _clean_str(r.get("title"))
    abstract = _clean_str(r.get("abstract"))
    if len(abstract) > max_abstract_chars:
        abstract = abstract[: max_abstract_chars - 1].rstrip() + "…"

    journal = _clean_str(r.get("journal"))
    pub_date = _normalize_pub_date(_clean_str(r.get("pub_date")))
    category = _clean_str(r.get("category")) or None

    authors_in = r.get("authors") or []
    authors: list[dict[str, str]] = []
    if isinstance(authors_in, list):
        for a in authors_in:
            if not isinstance(a, dict):
                continue
            lastname = _clean_str(a.get("lastname"))
            forename = _clean_str(a.get("forename"))
            if lastname or forename:
                authors.append({"lastname": lastname, "forename": forename})

    mesh_in = r.get("mesh_terms") or []
    mesh_terms: list[str] = []
    if isinstance(mesh_in, list):
        mesh_terms = [_clean_str(x) for x in mesh_in if _clean_str(x)]
        mesh_terms = _dedupe_keep_order(mesh_terms)

    out: dict[str, Any] = {
        "pmid": pmid,
        "title": title,
        "abstract": abstract,
        "authors": authors,
        "journal": journal,
        "pub_date": pub_date,
        "mesh_terms": mesh_terms,
    }
    if category:
        out["category"] = category
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Cleanse PubMed JSON for ontology exercises.")
    p.add_argument("input", type=str, help="입력 JSON 경로 (list of records)")
    p.add_argument("-o", "--output", type=str, required=True, help="출력 JSON 경로")
    args = p.parse_args(argv)

    inp = Path(args.input)
    outp = Path(args.output)

    data = json.loads(inp.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("입력 JSON은 레코드 리스트(list)여야 합니다.")

    cleaned = [cleanse_record(r) for r in data if isinstance(r, dict)]
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(cleaned, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(cleaned)} records to {outp}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())