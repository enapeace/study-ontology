"""
Document 위·아래 EvidenceChunk 분리: 초록(abstract) / 초록 이외(body) 두 개로 저장.

- 입력: PubMed JSON(필수) + PMC 섹션 JSON(선택)
- 출력: 문서별 document_id, evidence_chunks[ { chunk_type: "abstract"|"body", text } ]
- 온톨로지: ebkg:hasEvidenceChunk, ebkg:chunkType (abstract | body)

사용 예:
  python scripts/build_documents_with_evidence_chunks.py ../data/pubmed_cancer_biology_oncology_50.json -o ../data/documents_with_evidence_chunks.json
  python scripts/build_documents_with_evidence_chunks.py ../data/pubmed_50.json --pmc-sections ../data/pmc_sections_index.json -o ../data/documents_with_evidence_chunks.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from extract_mentions import extract_mentions


CHUNK_TYPE_ABSTRACT = "abstract"
CHUNK_TYPE_BODY = "body"


def load_pubmed_json(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        return [data]
    return data


def load_pmc_sections_index(path: Path) -> dict[str, str]:
    """
    PMC 섹션 인덱스: pmid -> body 텍스트(섹션들 concatenated).
    입력 JSON 형식: list of { "pmid": "...", "pmcid": "...", "sections": [ { "title", "text" } ] }
    또는 dict: { "pmid": { "sections": [...] } }
    """
    with path.open(encoding="utf-8") as f:
        data = json.load(f)

    out: dict[str, str] = {}
    if isinstance(data, list):
        for item in data:
            pmid = item.get("pmid") or item.get("pmcid", "").replace("PMC", "")
            if not pmid:
                continue
            sections = item.get("sections", [])
            parts = []
            for s in sections:
                t = (s.get("text") or "").strip()
                if t:
                    parts.append(t)
            out[str(pmid)] = "\n\n".join(parts)
    elif isinstance(data, dict):
        for pmid, val in data.items():
            if isinstance(val, dict) and "sections" in val:
                parts = []
                for s in val["sections"]:
                    t = (s.get("text") or "").strip()
                    if t:
                        parts.append(t)
                out[str(pmid)] = "\n\n".join(parts)
            elif isinstance(val, str):
                out[str(pmid)] = val
    return out


def build_documents_with_chunks(
    pubmed_docs: list[dict],
    pmc_body_by_pmid: dict[str, str] | None = None,
) -> list[dict]:
    """
    Document당 evidence_chunks 두 개(abstract, body)로 구성.
    - 위(abstract): PubMed 초록
    - 아래(body): PMC 섹션 합친 텍스트 (없으면 빈 문자열)
    """
    pmc = pmc_body_by_pmid or {}
    result = []

    for doc in pubmed_docs:
        pmid = doc.get("pmid") or doc.get("document_id") or ""
        if not pmid and doc.get("pmcid"):
            pmid = str(doc.get("pmcid", "")).replace("PMC", "")
        if not pmid:
            continue

        abstract_text = (doc.get("abstract") or "").strip()
        body_text = pmc.get(str(pmid), "")

        evidence_chunks = [
            {
                "chunk_type": CHUNK_TYPE_ABSTRACT,
                "text": abstract_text,
                "mentions": extract_mentions(abstract_text),
            },
            {
                "chunk_type": CHUNK_TYPE_BODY,
                "text": body_text,
                "mentions": extract_mentions(body_text),
            },
        ]

        # Document mentions are deduplicated union of chunk mentions.
        doc_mentions_by_id: dict[str, dict] = {}
        for chunk in evidence_chunks:
            for mention in chunk.get("mentions", []):
                entity_id = mention.get("entity_id")
                if entity_id and entity_id not in doc_mentions_by_id:
                    doc_mentions_by_id[entity_id] = mention

        result.append({
            "document_id": f"pmid:{pmid}",
            "pmid": str(pmid),
            "title": doc.get("title") or "",
            "evidence_chunks": evidence_chunks,
            "mentions": list(doc_mentions_by_id.values()),
        })

    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Document + EvidenceChunk(abstract/body) JSON 생성"
    )
    parser.add_argument(
        "pubmed_json",
        type=Path,
        help="PubMed 메타데이터 JSON (abstract 포함)",
    )
    parser.add_argument(
        "--pmc-sections",
        type=Path,
        default=None,
        help="PMC 섹션 인덱스 JSON (pmid -> sections 또는 list of {pmid, sections})",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=None,
        help="출력 JSON 경로 (기본: data/documents_with_evidence_chunks.json)",
    )

    args = parser.parse_args()

    pubmed_path = args.pubmed_json
    if not pubmed_path.is_absolute():
        pubmed_path = (Path(__file__).resolve().parent.parent / pubmed_path).resolve()
    if not pubmed_path.exists():
        raise FileNotFoundError(f"PubMed JSON not found: {pubmed_path}")

    pubmed_docs = load_pubmed_json(pubmed_path)

    pmc_body_by_pmid: dict[str, str] | None = None
    if args.pmc_sections:
        pmc_path = Path(args.pmc_sections)
        if not pmc_path.is_absolute():
            pmc_path = (Path(__file__).resolve().parent.parent / pmc_path).resolve()
        if pmc_path.exists():
            pmc_body_by_pmid = load_pmc_sections_index(pmc_path)

    documents = build_documents_with_chunks(pubmed_docs, pmc_body_by_pmid)

    out_path = args.output
    if out_path is None:
        out_path = Path(__file__).resolve().parent.parent / "data" / "documents_with_evidence_chunks.json"
    else:
        out_path = Path(out_path)
        if not out_path.is_absolute():
            out_path = (Path(__file__).resolve().parent.parent / out_path).resolve()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(documents, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(documents)} documents with 2 evidence chunks each -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
