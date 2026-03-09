온톨로지 스파클 문법 설명

```
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
@prefix ex:   <http://example.org/pubmed-ontology#> .
```

- 공통 부분:
    @prefix 접두사: <URI기본주소#> . 형태로,
    뒤에 나오는 rdf:type, rdfs:label, owl:Class 같은 걸 줄여 쓰기 위한 별칭(alias) 을 정의하는 구문입니다.
    예: rdf:type 는 사실 http://www.w3.org/1999/02/22-rdf-syntax-ns#type 의 축약형.

- 각 줄 의미
    rdf:
        RDF 표준 네임스페이스 (트리플의 기본 타입 등)
    rdfs:
        클래스/속성에 label, comment, domain, range 등을 붙이는 RDF Schema 네임스페이스
    owl:
        온톨로지(클래스, ObjectProperty, DatatypeProperty 등)를 정의하는 OWL 네임스페이스
    xsd:
        xsd:string, xsd:integer, xsd:date 같은 데이터 타입 네임스페이스
    ex:
        이 온톨로지에서 내가 정의하는 것들(Article, Author, hasTitle …)의 기본 URI
        예: ex:Article → http://example.org/pubmed-ontology#Article

요약하면, 1–5줄은 “이 파일에서 쓸 축약어 사전” 을 미리 선언해 둔 거라 보면 됩니다.


# 클래스-데이터속성-객체속성 순서로 정의하는 이유

    클래스 자체에는 리터럴 “내용”이 들어가지 않습니다.

    클래스: 개념/타입 정의 (Document, EvidenceChunk 등)
    인스턴스(개체): 실제 데이터
    리터럴: 인스턴스의 데이터 속성 값 (hasTitle "...", hasChunkText "...")
    즉 리터럴은 보통 클래스가 아니라 인스턴스에 붙습니다.

## rdf:type 의미 : “이 리소스가 어떤 타입(클래스)에 속한다

    예
    :doc1 rdf:type ebkg:Document
    의미: doc1은 Document 클래스의 인스턴스다.
    TTL에서 a는 rdf:type의 축약형이라,

    :doc1 a ebkg:Document
    와 완전히 같습니다.

# 클래스 정의

```turtle
ex:Article a owl:Class ;  
    rdfs:label "Article" ;
    rdfs:comment "학술 논문 메타데이터를 표현하는 클래스." .
```

- ex:Article a owl:Class ;
    ex:Article 라는 클래스(개념) 를 정의한다는 뜻입니다.
    a 는 rdf:type 의 축약형 → “ex:Article의 타입은 owl:Class다” = 온톨로지의 클래스임을 선언.

- rdfs:label "Article" ;
    이 클래스의 사람이 읽는 이름(label) 을 "Article" 로 붙입니다.
    UI나 디버깅할 때 이 텍스트가 표시될 수 있음.

- rdfs:comment "학술 논문 메타데이터를 표현하는 클래스." .
    이 클래스가 무엇을 의미하는지 설명(comment) 을 달아 둡니다.
    
요약하면, 이 네 줄은:
> “ex:Article라는 이름의 OWL 클래스가 있고, 그 이름은 Article, 의미는 ‘학술 논문 메타데이터를 표현하는 클래스’이다”
라고 선언하는 Turtle 문법입니다.


# 데이터 속성 정의
```
ex:hasTitle a owl:DatatypeProperty ;
    rdfs:label "has title" ;
    rdfs:comment "논문의 제목." ;
    rdfs:domain ex:Article ;
    rdfs:range xsd:string .
```

- ex:hasTitle a owl:DatatypeProperty ;
    ex:hasTitle 라는 데이터 속성(DataProperty) 을 정의한다는 뜻입니다.
    “값이 다른 개체가 아니라, 문자열·숫자 같은 리터럴”인 속성.

- rdfs:label "has title" ;
    이 속성의 사람이 읽는 이름을 "has title" 로 붙임.

- rdfs:comment "논문의 제목." ;
    이 속성이 무엇을 의미하는지 설명: “논문의 제목”이라는 주석.

- rdfs:domain ex:Article ;
    이 속성의 도메인(주체) = ex:Article
    즉, hasTitle 은 Article에 붙는 속성이다.
    예: 어떤_Article ex:hasTitle "~~제목~~".

- rdfs:range xsd:string .
    이 속성의 레인지(값의 타입) = xsd:string
    즉, hasTitle 의 값은 문자열 리터럴이다.



# 객체와 객체 속성 정의
```
ex:hasAuthor a owl:ObjectProperty ;
    rdfs:label "has author" ;
    rdfs:comment "논문과 저자를 연결하는 관계." ;
    rdfs:domain ex:Article ;
    rdfs:range ex:Author .
```

- ex:hasAuthor a owl:ObjectProperty ;
    ex:hasAuthor 를 객체 속성(ObjectProperty) 으로 정의.
    즉, 한 개체(Article)를 다른 개체(Author)와 이어주는 관계라는 뜻.
    owl:ObjectProperty = “값이 문자/숫자가 아니라, 다른 개체(URI) 인 속성”
    즉, A가 B를 가리키는 링크(관계) '논문 → 저자' 를 만드는 속성입니다.

- rdfs:label "has author" ;
    사람이 읽는 이름: “has author”.

- rdfs:comment "논문과 저자를 연결하는 관계." ;
    이 속성의 의미 설명: “논문과 저자를 연결하는 관계”.

- rdfs:domain ex:Article ;
    주체(도메인): Article
    즉, “어떤 것의 저자를 나타내는가?” → 논문(Article).

- rdfs:range ex:Author .
    대상(레인지): Author
    즉, 이 관계의 끝은 Author 개체다.

그래서 인스턴스 수준에서는:
    ex:Article/34813064 ex:hasAuthor ex:Author/Wongnate_Preecha .
처럼 “PMID 34813064인 논문은 Wongnate Preecha라는 저자를 가진다”라는 트리플을 만들게 됩니다.


# 온톨로지 작성 시 ex:와 같은 접두사(Prefix)를 붙이는 이유
    "이 단어가 어디에 소속된 것인지"를 명확히 밝히는 주소 역할

    1. 전 세계적인 "중복 방지" (이름표 역할)
    온톨로지는 웹을 통해 서로 연결되는 것을 목표로 합니다. 만약 내가 만든 Author(저자)라는 단어와 다른 사람이 만든 Author라는 단어가 단순히 글자만 같다면, 컴퓨터는 두 개념이 같은 것인지 다른 것인지 구분할 수 없습니다.
    해결: ex:는 보통 http://example.org라는 고유한 주소를 대신합니다.
    ex:Author라고 쓰면 "example.org라는 주소 시스템 안에 있는 저자"라는 고유한 신분이 생겨서 전 세계의 다른 데이터와 섞이지 않습니다.

    2. 코드의 "가독성과 효율성" (줄임말 역할)
    원래 온톨로지에서 모든 요소는 전체 주소(URI)를 다 적어줘야 합니다. 하지만 매번 주소를 적으면 코드가 너무 길어집니다.
    원래 코드: <http://example.org> <http://www.w3.org> <http://www.w3.org> .
    줄인 코드: ex:Article a owl:Class .
    이렇게 ex: (Example), owl: (Web Ontology Language), rdf: 등을 사용해 긴 주소를 짧은 별명으로 바꿔서 관리하는 것입니다.

    3. "의미의 출처" 명시
    그림에서 보신 owl:Class나 rdfs:label처럼 이미 전 세계적으로 약속된 단어들이 있습니다.
    owl:로 시작하면 "이건 국제 표준인 OWL 규칙을 따르는 단어야"라는 뜻이고,
    ex:로 시작하면 "이건 내가 이 온톨로지에서 직접 정의한 단어야"라는 뜻입니다.
    즉, 표준 규격과 내가 만든 규격을 구분하기 위해 접두사를 사용합니다.
