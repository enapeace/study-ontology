# 1. 도메인 정하기 (초급)

## 도메인 한 줄

**PubMed 기반 학술 논문 메타데이터** — 논문(Article), 저자(Author), 저널(Journal), MeSH 주제어(MeSHTerm)를 다룬다.

## 포함하는 것

- 논문: PMID, 제목, 초록, 게재일
- 논문과 저자·저널·MeSH 주제어 간의 관계
    * MeSH (Medical Subject Headings)는 미국 국립의학도서관(NLM)이 만드는 의학·생명과학 분야 표준 주제어(통제 어휘) 용어집이에요. 논문/서지 데이터에 일관된 태그(키워드)를 붙여서 검색을 정확하게 해주는 “분류 체계 + 사전”이라고 보면 됩니다.
        어디에 쓰임?: PubMed/MEDLINE 같은 데이터베이스에서 문헌을 체계적으로 색인(indexing)하고 정밀 검색할 때
        왜 유용함?: 같은 개념을 사람들이 “heart attack / myocardial infarction”처럼 다르게 써도, MeSH로 묶어서 같은 주제 문헌을 잘 찾게 해줌
        구조: 상위–하위로 이어지는 계층(트리) 구조 + 동의어/유사어를 “Entry terms”로 연결 



## 제외하는 것 (초급)

- 논문 원문(본문 전문)
- 인용 관계, 소속 기관, 키워드(MeSH 외), 펀딩 정보 등

## 데이터 출처

- `01-beginner/data/pubmed_protein_structure_enzyme_10_cleansed.json` (10건)
