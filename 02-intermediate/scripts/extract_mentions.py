"""
NER 모델 기반 생물의학 멘션 추출 스크립트 (중급 단계).
Biomedical mention extractor (library-based).

Primary extractor:
- scispaCy/spaCy NER model (기본값: en_ner_bionlp13cg_md)

Optional supplements:
- 정규식 히스테리스 기반 유전자 심볼 추출
- Pathway/Phenotype/Assay 키워드 매처
"""

from __future__ import annotations

import os
import re
from functools import lru_cache

import spacy


# Change this via env when needed.
# Example: EBKG_NER_MODEL=en_core_sci_sm
DEFAULT_MODEL = os.getenv("EBKG_NER_MODEL", "en_ner_bionlp13cg_md")

# NER label -> ontology label mapping
NER_LABEL_TO_ONTOLOGY = {
    "GENE_OR_GENE_PRODUCT": "Gene",
    "GENE_OR_PROTEIN": "Gene",
    "PROTEIN": "Protein",
    "DNA": "Gene",
    "RNA": "Gene",
    "DISEASE": "Disease",
    "CANCER": "Disease",
    "SIMPLE_CHEMICAL": "Drug",
    "CHEMICAL": "Drug",
    "DRUG": "Drug",
    "PATHWAY": "Pathway",
}

SUPPLEMENT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Pathway": ("jak/stat3", "pi3k/akt", "mapk", "hippo pathway", "signal transduction"),
    "Phenotype": ("drug resistance", "chemoresistance", "immune evasion", "angiogenesis"),
    "Assay": ("western blot", "qpcr", "elisa", "rna sequencing", "immunohistochemistry"),
}

# Simple gene symbol heuristic: 2-10 uppercase letters/digits/hyphen.
GENE_SYMBOL_RE = re.compile(r"\b[A-Z][A-Z0-9-]{1,9}\b")


def _entity_id(label: str, name: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return f"{label.lower()}:{normalized}"


def _append_mention(
    out: list[dict[str, str]], seen: set[tuple[str, str]], label: str, name: str
) -> None:
    key = (label, name.lower())
    if key in seen:
        return
    seen.add(key)
    out.append(
        {
            "label": label,
            "name": name,
            "entity_id": _entity_id(label, name),
            "source_id": "",
        }
    )


@lru_cache(maxsize=1)
def get_nlp():
    try:
        return spacy.load(DEFAULT_MODEL)
    except OSError as exc:
        raise RuntimeError(
            f"NER model '{DEFAULT_MODEL}' is not installed. "
            "Install model first, e.g.:\n"
            "python -m pip install https://s3-us-west-2.amazonaws.com/"
            "ai2-s2-scispacy/releases/v0.5.4/en_ner_bionlp13cg_md-0.5.4.tar.gz"
        ) from exc


def extract_mentions(text: str) -> list[dict[str, str]]:
    if not text:
        return []

    nlp = get_nlp()
    doc = nlp(text)

    lowered = text.lower()
    mentions: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    for ent in doc.ents:
        mapped = NER_LABEL_TO_ONTOLOGY.get(ent.label_)
        if not mapped:
            continue
        value = ent.text.strip()
        if value:
            _append_mention(mentions, seen, mapped, value)

    for label, keywords in SUPPLEMENT_KEYWORDS.items():
        for keyword in keywords:
            if keyword in lowered:
                _append_mention(mentions, seen, label, keyword)

    for token in GENE_SYMBOL_RE.findall(text):
        if token in {"DNA", "RNA", "TME", "CAR", "ELISA"}:
            continue
        _append_mention(mentions, seen, "Gene", token)

    return mentions
