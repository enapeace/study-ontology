from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable, List, Tuple
from urllib.parse import quote, unquote

from rdflib import Graph, Literal, Namespace, RDF, URIRef


BASE_DIR = Path(__file__).parent
DATA_TTL_PATH = BASE_DIR / "../output/data_instances.ttl"
ONTOLOGY_TTL_PATH = BASE_DIR / "../ontology/pubmed_ontology.ttl"


def _slug(s: str) -> str:
    s = s.strip()
    if not s:
        return ""
    return quote(s, safe="")


def _local_name(uri: URIRef) -> str:
    """
    ex:Author/Foo_Bar → "Foo_Bar"
    """
    s = str(uri)
    return s.rsplit("/", 1)[-1]


def _pmid_from_article_uri(uri: URIRef) -> str:
    """
    ex:Article/34813064 → "34813064"
    """
    return unquote(_local_name(uri))


def load_graph() -> Graph:
    """
    온톨로지 스키마(.ttl)와 인스턴스 데이터(.ttl)를 모두 로드한 rdflib.Graph 를 돌려준다.
    """
    g = Graph()
    if ONTOLOGY_TTL_PATH.exists():
        g.parse(ONTOLOGY_TTL_PATH.as_posix(), format="turtle")
    g.parse(DATA_TTL_PATH.as_posix(), format="turtle")
    return g


def _get_article_triples(g: Graph) -> Iterable[Tuple[URIRef, Literal, URIRef]]:
    ex = Namespace("http://example.org/pubmed-ontology#")
    for s, _, _ in g.triples((None, RDF.type, ex.Article)):
        yield s


def cmd_list(g: Graph) -> None:
    """
    모든 Article 인스턴스를 간단 요약으로 출력.
    """
    ex = Namespace("http://example.org/pubmed-ontology#")

    articles: List[URIRef] = list(g.subjects(RDF.type, ex.Article))
    if not articles:
        print("No Article instances found.")
        return

    print(f"Found {len(articles)} Article instances:\n")
    for art in sorted(articles, key=lambda u: _pmid_from_article_uri(u)):
        pmid = _pmid_from_article_uri(art)
        title = g.value(art, ex.hasTitle)
        journal = g.value(art, ex.publishedIn)
        journal_name = ""
        if isinstance(journal, URIRef):
            journal_name = unquote(_local_name(journal))

        print(f"- PMID {pmid}")
        if title:
            print(f"  Title  : {title}")
        if journal_name:
            print(f"  Journal: {journal_name}")
        print()


def cmd_pmid(g: Graph, pmid: str) -> None:
    """
    PMID로 Article 하나를 찾아 상세 정보 출력.
    """
    ex = Namespace("http://example.org/pubmed-ontology#")
    art = ex[f"Article/{_slug(pmid)}"]
    if (art, RDF.type, ex.Article) not in g:
        print(f"Article with PMID {pmid} not found.")
        return

    title = g.value(art, ex.hasTitle)
    abstract = g.value(art, ex.hasAbstract)
    journal = g.value(art, ex.publishedIn)
    pub_date = g.value(art, ex.hasPubDate)

    print(f"PMID   : {pmid}")
    if title:
        print(f"Title  : {title}")
    if journal:
        jname = ""
        if isinstance(journal, URIRef):
            jname = unquote(_local_name(journal))
        print(f"Journal: {jname}")
    if pub_date:
        print(f"Date   : {pub_date}")
    if abstract:
        abs_str = str(abstract)
        if len(abs_str) > 400:
            abs_str = abs_str[:397] + "..."
        print(f"Abstract:\n{abs_str}")

    # Authors
    print("\nAuthors:")
    for _, _, author in g.triples((art, ex.hasAuthor, None)):
        if isinstance(author, URIRef):
            name = unquote(_local_name(author)).replace("_", " ")
            print(f"- {name}")

    # MeSH
    print("\nMeSH terms:")
    for _, _, mesh in g.triples((art, ex.hasMeSH, None)):
        if isinstance(mesh, URIRef):
            term = unquote(_local_name(mesh))
            print(f"- {term}")


def cmd_mesh(g: Graph, term: str) -> None:
    """
    MeSHTerm 문자열(부분 일치)로 Article 목록 조회.
    """
    ex = Namespace("http://example.org/pubmed-ontology#")
    term_lower = term.lower()

    # MeSHTerm 노드들 중 URI local-name에 term이 포함된 것 찾기
    mesh_nodes: List[URIRef] = []
    for mesh in g.subjects(RDF.type, ex.MeSHTerm):
        if not isinstance(mesh, URIRef):
            continue
        local = unquote(_local_name(mesh)).lower()
        if term_lower in local:
            mesh_nodes.append(mesh)

    if not mesh_nodes:
        print(f"No MeSH terms matching '{term}' found.")
        return

    articles: List[URIRef] = []
    for mesh in mesh_nodes:
        for art, _, _ in g.triples((None, ex.hasMeSH, mesh)):
            if (art, RDF.type, ex.Article) in g:
                articles.append(art)

    if not articles:
        print(f"No Articles found for MeSH '{term}'.")
        return

    unique_articles = sorted(set(articles), key=lambda u: _pmid_from_article_uri(u))
    print(f"Articles for MeSH '{term}' ({len(unique_articles)}):\n")
    for art in unique_articles:
        pmid = _pmid_from_article_uri(art)
        title = g.value(art, ex.hasTitle)
        print(f"- PMID {pmid}: {title}")


def cmd_author(g: Graph, name: str) -> None:
    """
    저자 이름(부분 문자열)으로 Article 목록 조회.
    """
    ex = Namespace("http://example.org/pubmed-ontology#")
    pattern = name.lower()

    author_nodes: List[URIRef] = []
    for auth in g.subjects(RDF.type, ex.Author):
        if not isinstance(auth, URIRef):
            continue
        local = unquote(_local_name(auth)).replace("_", " ").lower()
        if pattern in local:
            author_nodes.append(auth)

    if not author_nodes:
        print(f"No Authors matching '{name}' found.")
        return

    articles: List[URIRef] = []
    for auth in author_nodes:
        for art, _, _ in g.triples((None, ex.hasAuthor, auth)):
            if (art, RDF.type, ex.Article) in g:
                articles.append(art)

    if not articles:
        print(f"No Articles found for author '{name}'.")
        return

    unique_articles = sorted(set(articles), key=lambda u: _pmid_from_article_uri(u))
    print(f"Articles for author '{name}' ({len(unique_articles)}):\n")
    for art in unique_articles:
        pmid = _pmid_from_article_uri(art)
        title = g.value(art, ex.hasTitle)
        print(f"- PMID {pmid}: {title}")


def cmd_journal(g: Graph, name: str) -> None:
    """
    저널 이름(부분 문자열)으로 Article 목록 조회.
    """
    ex = Namespace("http://example.org/pubmed-ontology#")
    pattern = name.lower()

    journal_nodes: List[URIRef] = []
    for j in g.subjects(RDF.type, ex.Journal):
        if not isinstance(j, URIRef):
            continue
        local = unquote(_local_name(j)).lower()
        if pattern in local:
            journal_nodes.append(j)

    if not journal_nodes:
        print(f"No Journals matching '{name}' found.")
        return

    articles: List[URIRef] = []
    for j in journal_nodes:
        for art, _, _ in g.triples((None, ex.publishedIn, j)):
            if (art, RDF.type, ex.Article) in g:
                articles.append(art)

    if not articles:
        print(f"No Articles found for journal '{name}'.")
        return

    unique_articles = sorted(set(articles), key=lambda u: _pmid_from_article_uri(u))
    print(f"Articles for journal '{name}' ({len(unique_articles)}):\n")
    for art in unique_articles:
        pmid = _pmid_from_article_uri(art)
        title = g.value(art, ex.hasTitle)
        print(f"- PMID {pmid}: {title}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="간단한 RDF 질의 스크립트 (list / pmid / mesh / author / journal)"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="모든 Article 요약 목록")

    p_pmid = sub.add_parser("pmid", help="PMID로 Article 상세 조회")
    p_pmid.add_argument("pmid", type=str, help="예: 34813064")

    p_mesh = sub.add_parser("mesh", help="MeSH 용어(부분 일치)로 논문 검색")
    p_mesh.add_argument("term", type=str, help='예: "Neoplasms"')

    p_author = sub.add_parser("author", help="저자 이름(부분 일치)으로 논문 검색")
    p_author.add_argument("name", type=str, help='예: "Wongnate"')

    p_journal = sub.add_parser("journal", help="저널 이름(부분 일치)으로 논문 검색")
    p_journal.add_argument("name", type=str, help='예: "FEBS"')

    args = parser.parse_args()

    g = load_graph()
    ex = Namespace("http://example.org/pubmed-ontology#")

    # 간단 검증 출력: 트리플 수, Article 인스턴스 수
    total_triples = len(g)
    article_count = sum(1 for _ in g.triples((None, RDF.type, ex.Article)))
    print(f"Loaded {total_triples} triples, {article_count} Article instances.\n")

    if args.command == "list":
        cmd_list(g)
    elif args.command == "pmid":
        cmd_pmid(g, args.pmid)
    elif args.command == "mesh":
        cmd_mesh(g, args.term)
    elif args.command == "author":
        cmd_author(g, args.name)
    elif args.command == "journal":
        cmd_journal(g, args.name)
    else:
        parser.error(f"Unknown command: {args.command}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())