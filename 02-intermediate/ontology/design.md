# 확장 온톨로지 설계 (중급) — 여기에 클래스·속성 표를 채우세요

## 기본 NS
: http://example.org/ebkg# (evidence-based knowledge graph의 약자라고 가정)

## 클래스 

| 클래스 | 설명 | 식별자 |
|--------|------|--------|
| Document | 논문 | ebkg:Document |
| EvidenceChunk | abstract/section 단위 | ebkg:EvidenceChunk |
| Gene | 유전자 | ebkg:Gene |
| Protein | 단백질 | ebkg:Protein |
| Disease | 질병 | ebkg:Disease |
| Drug | 약물 | ebkg:Drug |
| Pathway | 경로 | ebkg:Pathway |
| Phenotype | 표현형 | ebkg:Phenotype |
| Assay | assay | ebkg:Assay |

## 데이터 속성 
- 실제 데이터의 내용이 입력되기 위해서 필요

| 속성 | 도메인 | 범위 | 설명 |
|------|--------|------|------|
| hasDocumentId | Document | xsd:string | 문서 외부 식별자(PMID 등) |
| hasTitle | Document | xsd:string | 문서 제목 |
| hasChunkText | EvidenceChunk | xsd:string | 근거 청크 원문 텍스트 |
| chunkType | EvidenceChunk | xsd:string | 청크 종류(예: abstract, body) |

## 객체 속성 (관계)

| 속성 | 도메인 | 범위 |
|------|--------|------|
| hasEvidenceChunk | Document | EvidenceChunk |
| mentions | Document, EvidenceChunk | Gene, Protein, Disease, Drug, Pathway, Phenotype, Assay |
| associatedWith | Gene, Protein, Disease, Drug, Pathway, Phenotype, Assay | Gene, Protein, Disease, Drug, Pathway, Phenotype, Assay |
| inhibits | Drug, Protein | Protein, Pathway |
| activates | Drug, Protein | Protein, Pathway |



```mermaid
classDiagram
direction LR

class Document {
  +hasDocumentId: string
  +hasTitle: string
}
class EvidenceChunk {
  +hasChunkText: string
  +chunkType: string
}

class Gene
class Protein
class Disease
class Drug
class Pathway
class Phenotype
class Assay

class Entity {
  <<group>>
}

Gene --|> Entity
Protein --|> Entity
Disease --|> Entity
Drug --|> Entity
Pathway --|> Entity
Phenotype --|> Entity
Assay --|> Entity

Document "1" --> "0..*" EvidenceChunk : hasEvidenceChunk

Document ..> Entity : mentions
EvidenceChunk ..> Entity : mentions

Entity ..> Entity : associatedWith

Drug ..> Protein : inhibits / activates
Drug ..> Pathway : inhibits / activates
Protein ..> Protein : inhibits / activates
Protein ..> Pathway : inhibits / activates

```
> 네모박스 = class, 점선=속성(관계)표현, entity group= Document와 EvidenceChunk제외한 7가지 class
> entity group 끼리 관계가 있으면 associated with로 표시한다. 연관성은 표시하나, 방향이 제시되어있지 않음. 
> inhibits와 activates는 연관성에 더해 방향이 제시되어 있음. 보통 Drug/Protein -> Protein/Pathway 이런 방향으로 영향을 미치는 것
