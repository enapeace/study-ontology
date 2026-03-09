# 중급 (Intermediate) — 근거 중심 지식 그래프

이 레벨부터 **근거 중심 지식 그래프** 도메인을 적용합니다.  
코드는 작성하지 않고 **뼈대(폴더·문서)** 만 두었습니다. 아래 순서대로 작업하면 됩니다.

---

## 이 레벨에서 만들 것

- **목표**: 온톨로지 확장, 그래프/관계형 DB 반영, 쿼리 작성.
- **도메인**: 생물의학 학술 문헌에 보고된 연구 결과와 근거를 구조화하는 지식 그래프.
- **산출물**: 확장 온톨로지(문헌 계층 + 생물의학 개체 + 관계), Neo4j 또는 PostgreSQL 변환·로드, 예제 쿼리(Cypher/SQL).

---

## 필요한 폴더 (뼈대)

| 폴더 | 용도 |
|------|------|
| `ontology/` | 확장 온톨로지 정의 (.ttl / .owl). `domain.md` 참고. |
| `data/` | 중급용 데이터 (추출 또는 시뮬레이션 JSON/CSV, 50~200건 권장). |
| `scripts/` | RDF 또는 JSON → Neo4j/PostgreSQL 변환·로드 스크립트. |
| `queries/` | Cypher 또는 SQL 예제 쿼리. |

---

## 순서대로 할 작업 (Task Order)

아래 번호 순서대로 진행하세요.

### 1. 도메인·스키마 확정

- [ ] **1-1.** `ontology/domain.md` 확인 또는 수정 — 문헌 계층(Document, EvidenceChunk), 생물의학 개체(Gene, Protein, Disease, Drug, Pathway, Phenotype, Assay), 관계(MENTIONS, ASSOCIATED_WITH, INHIBITS/ACTIVATES 스키마만).
- [ ] **1-2.** 클래스·속성 설계표 작성 — 각 클래스의 식별자, 속성(데이터 속성/객체 속성), 도메인/범위. 산출물: `ontology/design.md` 또는 별도 표.

### 2. 확장 온톨로지 작성

- [ ] **2-1.** RDF(Turtle) 또는 OWL로 온톨로지 파일 작성. 위치: `ontology/` (예: `evidence_kg_ontology.ttl` 또는 `.owl`).
- [ ] **2-2.** 정의할 내용: Document, EvidenceChunk, Gene, Protein, Disease, Drug, Compound, Pathway, Phenotype, Assay 클래스; MENTIONS, ASSOCIATED_WITH, INHIBITS, ACTIVATES 속성(객체 속성); 필요 시 데이터 속성(제목, 식별자 등).

### 3. 저장소 선택 및 스키마 반영

- [x] **3-1.** 저장소 결정: **Neo4j** 선택.
- [x] **3-2.** 선택한 저장소에 맞는 스키마/그래프 모델 설계 — 아래 "3-2 설계안(Neo4j)" 참조.

#### 3-2 설계안 (Neo4j)

온톨로지 `02-intermediate/ontology/evidence_kg_ontology.ttl` 기준으로 매핑합니다.

노드 레이블(클래스 매핑):

| 레이블 | 키 속성(권장 유니크) | 주요 속성 |
|--------|-----------------------|-----------|
| `Document` | `document_id` | `pmid`, `title` |
| `EvidenceChunk` | `chunk_id` | `chunk_type`, `text` |
| `Gene` | `entity_id` | `name`, `source_id` |
| `Protein` | `entity_id` | `name`, `source_id` |
| `Disease` | `entity_id` | `name`, `source_id` |
| `Drug` | `entity_id` | `name`, `source_id` |
| `Pathway` | `entity_id` | `name`, `source_id` |
| `Phenotype` | `entity_id` | `name`, `source_id` |
| `Assay` | `entity_id` | `name`, `source_id` |

관계 타입(객체 속성 매핑):

| 관계 타입 | 시작 노드 | 끝 노드 | 관계 속성(선택) |
|-----------|-----------|---------|-----------------|
| `HAS_EVIDENCE_CHUNK` | `Document` | `EvidenceChunk` | `order`(0=abstract, 1=body) |
| `MENTIONS` | `Document` or `EvidenceChunk` | `Gene/Protein/Disease/Drug/Pathway/Phenotype/Assay` | `evidence_score`, `extractor` |
| `ASSOCIATED_WITH` | 엔티티 7종 | 엔티티 7종 | `confidence`, `source` |
| `INHIBITS` | `Drug` or `Protein` | `Protein` or `Pathway` | `confidence`, `source` |
| `ACTIVATES` | `Drug` or `Protein` | `Protein` or `Pathway` | `confidence`, `source` |

속성 컬럼 매핑(데이터 속성):

| 온톨로지 속성 | Neo4j 대상 |
|---------------|------------|
| `hasDocumentId` | `(:Document {document_id})` |
| `hasTitle` | `(:Document {title})` |
| `hasChunkText` | `(:EvidenceChunk {text})` |
| `chunkType` | `(:EvidenceChunk {chunk_type})` |

권장 제약/인덱스(Cypher):

```cypher
CREATE CONSTRAINT document_id_unique IF NOT EXISTS
FOR (d:Document) REQUIRE d.document_id IS UNIQUE;

CREATE CONSTRAINT chunk_id_unique IF NOT EXISTS
FOR (c:EvidenceChunk) REQUIRE c.chunk_id IS UNIQUE;

CREATE INDEX entity_id_idx IF NOT EXISTS
FOR (g:Gene) ON (g.entity_id);
CREATE INDEX protein_id_idx IF NOT EXISTS
FOR (p:Protein) ON (p.entity_id);
CREATE INDEX disease_id_idx IF NOT EXISTS
FOR (d:Disease) ON (d.entity_id);
CREATE INDEX drug_id_idx IF NOT EXISTS
FOR (d:Drug) ON (d.entity_id);
CREATE INDEX pathway_id_idx IF NOT EXISTS
FOR (p:Pathway) ON (p.entity_id);
CREATE INDEX phenotype_id_idx IF NOT EXISTS
FOR (p:Phenotype) ON (p.entity_id);
CREATE INDEX assay_id_idx IF NOT EXISTS
FOR (a:Assay) ON (a.entity_id);
```

### 4. 변환·로드 스크립트

- [ ] **4-1.** 입력 데이터 형식 정의 — 추출기 출력 JSON 또는 시뮬레이션 CSV/JSON (Document, EvidenceChunk, 개체, MENTIONS/ASSOCIATED_WITH 등).
- [x] **4-2.** 변환 스크립트 작성 — JSON → Neo4j. 위치: `scripts/load_to_neo4j.py`.
- [ ] **4-3.** 데이터 로드 실행 — 50~200건 수준 권장. 로드 후 노드/관계 수 확인.

`4-2` 스크립트 실행 예:

```bash
# 1) PubMed JSON -> documents_with_evidence_chunks.json 생성
python scripts/build_documents_with_evidence_chunks.py data/pubmed_cancer_biology_oncology_50_4.json -o data/documents_with_evidence_chunks.json

# 2) Neo4j 적재 (요약만 확인)
python scripts/load_to_neo4j.py --documents-json data/documents_with_evidence_chunks.json --dry-run

# 3) Neo4j 실제 적재
python scripts/load_to_neo4j.py \
  --documents-json data/documents_with_evidence_chunks.json \
  --uri bolt://localhost:7687 \
  --user neo4j \
  --password "neo4j1234"
```

### 5. 예제 쿼리 작성·실행

- [ ] **5-1.** 쿼리 1: Document 중 특정 Gene(또는 Disease/Drug)을 MENTIONS하는 문서 조회. 저장: `queries/mentions_by_entity.cypher` 또는 `.sql`.
- [ ] **5-2.** 쿼리 2: 특정 Disease와 ASSOCIATED_WITH인 Drug 조회. 저장: `queries/associated_drugs.cypher` 또는 `.sql`.
- [ ] **5-3.** 쿼리 3: EvidenceChunk별 MENTIONS 집계(또는 문서별 개체 수). 저장: `queries/mentions_aggregate.cypher` 또는 `.sql`.
- [ ] **5-4.** 각 쿼리 실행해 결과 확인.

---

## 사용 도구

- **저장소**: Neo4j 또는 PostgreSQL.
- **언어**: Python (rdflib, py2neo 또는 psycopg2 등).
- **참고**: `../docs/domain-evidence-kg-level-mapping.md` — 중급 범위 요약.

---

## 데이터

- **종류**: 추출 파이프라인 출력 또는 시뮬레이션 JSON/CSV.
- **내용**: Document, EvidenceChunk, Gene/Protein/Disease/Drug/Pathway/Phenotype/Assay 인스턴스, MENTIONS·ASSOCIATED_WITH 관계.
- **건수**: 50~200건 권장.

### Document + EvidenceChunk(초록/비초록) 분리

- **스크립트**: `scripts/build_documents_with_evidence_chunks.py`
- **입력**: PubMed JSON(필수) + PMC 섹션 인덱스 JSON(선택).
- **출력**: `data/documents_with_evidence_chunks.json` — 문서당 `evidence_chunks` 두 개: `chunk_type: "abstract"`(위), `chunk_type: "body"`(아래, PMC 본문 합친 텍스트), 각 chunk의 `mentions`, 문서 단위 `mentions`.
- **실행 예**: `python scripts/build_documents_with_evidence_chunks.py data/pubmed_cancer_biology_oncology_50.json -o data/documents_with_evidence_chunks.json`
- PMC 본문을 넣을 때: `--pmc-sections` 에 `[{ "pmid": "...", "sections": [...] }]` 형태 JSON 지정.

### Mentions 추출 로직 분리

- **스크립트**: `scripts/extract_mentions.py`
- **역할**: 제목/초록/본문 텍스트에서 생물의학 엔티티 멘션(`Gene`, `Protein`, `Disease`, `Drug`, `Pathway`, `Phenotype`, `Assay`) 후보 추출.
- **추출 방식**: scispaCy/spaCy NER + 보조 키워드/정규식.
- **사용 모델명(기본값)**: `en_ner_bionlp13cg_md`
- **모델 변경 방법**: 환경변수 `EBKG_NER_MODEL` 지정 (예: `EBKG_NER_MODEL=en_core_sci_sm`)
- **연결 방식**: `build_documents_with_evidence_chunks.py`가 abstract/body 텍스트 각각에 `extract_mentions()`를 호출해 `chunk.mentions`를 만들고, 이를 합쳐 `document.mentions`를 구성.
- **mentions 필드 의미**:
  - `entity_id`: 그래프 내부 고유 식별자(중복 병합 키). 예: `disease:cancer` -> 노드 중복생성 방지
  - `source_id`: 외부 표준 식별자(HGNC/MeSH/DOID/DrugBank 등). 링크가 없으면 빈 문자열 가능.

모델 특징 (`en_ner_bionlp13cg_md`):

    - 생물의학 NER용(scispaCy) 중간 크기 모델로 PubMed류 텍스트에 적합.
    - 엔티티 라벨(예: `GENE_OR_GENE_PRODUCT`, `DISEASE`, `SIMPLE_CHEMICAL`)을 추출하며, 프로젝트에서는 온톨로지 클래스(`Gene`, `Disease`, `Drug` 등)로 매핑.
    - 장점: 규칙 기반보다 재현율/일반화가 좋고 신규 용어 탐지가 가능.
    - 한계: 완전한 엔티티 링크(UMLS/HGNC/DOID 등)까지 자동 보장하지 않으므로 후처리/정규화가 추가로 필요.

설치(가상환경 설치 후):

    ```bash
    uv pip install -r requirements.txt
    uv pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_ner_bionlp13cg_md-0.5.4.tar.gz
    ```

권장 파이프라인:

1. `build_documents_with_evidence_chunks.py` 실행 (청크 생성 + mentions 추출)
2. `load_to_neo4j.py` 실행 (Document/EvidenceChunk/MENTIONS/관계 적재)
