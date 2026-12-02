\# WorkFlow Agent



Python과 SQLite를 활용한 개인 업무 통합 관리 프로젝트입니다.



취업, 학습, 개인 업무를 한곳에서 관리하고 마감일과 중요도를 바탕으로 업무 우선순위를 추천하는 것을 목표로 개발하고 있습니다.



\## 1. 프로젝트 목적



\- 분산된 업무와 일정을 통합 관리

\- 업무 등록 및 수정 과정 간소화

\- 마감일 기반 업무 현황 확인

\- 중요도와 긴급도를 고려한 우선순위 추천

\- 반복적인 업무 관리 과정의 자동화



\## 2. 주요 기능



\- 업무 등록 및 조회

\- 업무 수정 및 삭제

\- 업무 완료 처리

\- SQLite 데이터베이스 연동

\- 업무별 중요도 관리

\- 마감일 임박 및 초과 현황 표시

\- 업무 우선순위 자동 추천



\## 3. 개발 환경



\- Language: Python

\- Database: SQLite

\- Web Framework: Streamlit

\- Data Processing: Pandas

\- Version Control: Git / GitHub



\## 4. 프로젝트 구조



```text

WorkFlowAgent/

├── data/

├── docs/

│   └── test\_log.md

├── modules/

├── tests/

├── .gitignore

├── main.py

├── app.py

└── README.md

```



\## 5. 설치 및 실행 방법



\### 1) 필요한 라이브러리 설치



```bash

pip install -r requirements.txt

```



\### 2) Python 프로그램 실행



```bash

python main.py

```



\### 3) 웹 대시보드 실행



```bash

python -m streamlit run app.py

```

