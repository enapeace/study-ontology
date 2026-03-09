from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import quote

from rdflib import Graph, Literal, Namespace, RDF, URIRef


BASE_DIR = Path(__file__).parent

# 상대 경로는 01-beginner/scripts 기준
DATA_JSON_PATH = BASE_DIR / "../data/pubmed_cancer_biology_oncology_10.json"
ONTOLOGY_TTL_PATH = BASE_DIR / "../ontology/pubmed_ontology.ttl"
OUTPUT_TTL_PATH = BASE_DIR / "../output/data_instances.ttl"

ex = Namespace("http://example.org/pubmed-ontology#")

def _slug(s: str) -> str:
    """
    URI path segment로 안전하게 쓰기 위한 helper.
    공백 등은 URL 인코딩하고, 빈 문자열이면 그대로 반환.
    """
    s = s.strip()
    if not s:
        return ""
    return quote(s, safe="")


def build_graph(
    data_json_path: Path = DATA_JSON_PATH,
    ontology_ttl_path: Path = ONTOLOGY_TTL_PATH,
) -> Graph:
    """
    온톨로지(.ttl)와 클렌징된 PubMed JSON을 읽어 *RDF 그래프를 구성한다.
    *웹에서 데이터를 표현하기 위한 표준 모델인 RDF(Resource Description Framework)

    이 함수 안에서 하는 일(요약):
    - Article 인스턴스 URI에 rdf:type ex:Article 및 hasTitle/hasAbstract/hasPubDate 리터럴 추가
    - authors[] 로부터 Author URI를 만들고 ex:hasAuthor 로 Article → Author 연결
    - Journal URI를 만들고 ex:publishedIn 으로 Article → Journal 연결
    - mesh_terms[] 로부터 MeSHTerm URI를 만들고 ex:hasMeSH 로 Article → MeSHTerm 연결
    - 동일 Author/Journal/MeSHTerm 문자열은 캐시를 통해 같은 URI를 재사용하고, 각 URI에 rdf:type ex:Author/ex:Journal/ex:MeSHTerm 을 한 번만 부여
    """
    g = Graph()

    # 온톨로지 스키마 로드 - 붕어빵 틀 로드
    g.parse(ontology_ttl_path.as_posix(), format="turtle")

    g.bind("ex", ex)

    # JSON 로드 - 붕어빵 반죽 로드
    raw = json.loads(data_json_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("입력 JSON은 레코드 리스트(list)여야 합니다.")

    # 동일 Author / Journal / MeSHTerm 재사용을 위한 캐시
    author_cache: dict[str, URIRef] = {}
    journal_cache: dict[str, URIRef] = {}
    mesh_cache: dict[str, URIRef] = {}

    for rec in raw:
        if not isinstance(rec, dict):
            continue

        pmid: str = (rec.get("pmid") or "").strip()
        if not pmid:
            # PMID가 없으면 Article 인스턴스를 만들 수 없으므로 건너뜀
            continue

        title: str = (rec.get("title") or "").strip()
        abstract: str = (rec.get("abstract") or "").strip()
        pub_date: str = (rec.get("pub_date") or "").strip()
        journal_name: str = (rec.get("journal") or "").strip()
        authors_in: Any = rec.get("authors") or []
        mesh_terms_in: Any = rec.get("mesh_terms") or []

        # Article URI: ex:Article/<pmid>
        article_uri = ex[f"Article/{_slug(pmid)}"]
        g.add((article_uri, RDF.type, ex.Article))

        if title:
            g.add((article_uri, ex.hasTitle, Literal(title)))
        if abstract:
            g.add((article_uri, ex.hasAbstract, Literal(abstract)))
        if pub_date:
            g.add((article_uri, ex.hasPubDate, Literal(pub_date)))

        # Journal: ex:Journal/<저널명>
        if journal_name:
            journal_key = journal_name
            journal_uri = journal_cache.get(journal_key)
            if journal_uri is None:
                journal_uri = ex[f"Journal/{_slug(journal_name)}"]
                journal_cache[journal_key] = journal_uri
                g.add((journal_uri, RDF.type, ex.Journal))
            g.add((article_uri, ex.publishedIn, journal_uri))

        # Authors: ex:Author/<lastname>_<forename>
        if isinstance(authors_in, list):
            for a in authors_in:
                if not isinstance(a, dict):
                    continue
                lastname: str = (a.get("lastname") or "").strip()
                forename: str = (a.get("forename") or "").strip()
                if not (lastname or forename):
                    continue

                key = f"{lastname}_{forename}"
                author_uri = author_cache.get(key)
                if author_uri is None:
                    # 표시 문자열은 lastname_forename 형태를 기본으로 두되, URI에는 slug 사용
                    label_str = f"{lastname} {forename}".strip()
                    local_part = f"{lastname}_{forename}".strip() or label_str
                    author_uri = ex[f"Author/{_slug(local_part)}"]
                    author_cache[key] = author_uri
                    g.add((author_uri, RDF.type, ex.Author))
                g.add((article_uri, ex.hasAuthor, author_uri))

        # MeSH terms: ex:MeSHTerm/<문자열>
        if isinstance(mesh_terms_in, list):
            for mesh in mesh_terms_in:
                mesh_str: str = (mesh or "").strip()
                if not mesh_str:
                    continue
                mesh_key = mesh_str
                mesh_uri = mesh_cache.get(mesh_key)
                if mesh_uri is None:
                    mesh_uri = ex[f"MeSHTerm/{_slug(mesh_str)}"]
                    mesh_cache[mesh_key] = mesh_uri
                    g.add((mesh_uri, RDF.type, ex.MeSHTerm))
                g.add((article_uri, ex.hasMeSH, mesh_uri))

    return g


def main() -> int:
    graph = build_graph()

    # 간단 검증 출력
    total_triples = len(graph)

    article_count = sum(1 for _ in graph.triples((None, RDF.type, ex.Article)))

    print(f"Total triples in graph: {total_triples}")
    print(f"Article instances: {article_count}")

    # 결과 TTL 저장 (선택적이지만 이후 ask.py에서 재사용하기 좋음)
    output_path = OUTPUT_TTL_PATH
    output_path.parent.mkdir(parents=True, exist_ok=True)
    graph.serialize(destination=output_path.as_posix(), format="turtle")
    print(f"Serialized instances to: {output_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())