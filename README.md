# 논문 분석 실습

논문 PDF를 저장하고, 연구하고 싶은 내용과 가까운 부분을 찾고, 글자 수 안에서 초안 틀을 만드는 실습입니다.

화면은 위 헤더와 왼쪽 사이드바로 나뉩니다. 헤더에는 로그인, 회원가입, 로그아웃이 있습니다. 사이드바에는 논문 등록, 연구 분석, 논문·해결이 있습니다. 회원가입과 로그인은 이메일과 비밀번호만 받습니다. 로그인하면 JWT를 만들어 Redis에 저장하고, 로그아웃하면 Redis에서 지웁니다. 로그인하기 전에는 페이지가 열리지 않습니다.

1. 논문 등록. 여러 편, 편마다 요약
2. 연구 분석. 한계와 해결 방법에 맞는 근거
3. 논문·해결. 분석 결과로 논문 또는 해결 방안

서버는 Web, Service, Repository로 나뉩니다. 오고 가는 양식은 Schema, 저장 표는 Model입니다.
화면은 API, Query, Pages, Components로 나뉩니다.

## 실행

논문은 여러 편을 등록합니다. 영어 논문은 영어 문장으로 저장하고, 분석 요청은 영어로 바꿔 그 저장본을 검색합니다.
편마다 기법, 독립변수, 구조방정식, 목적함수, 그래프 요약을 논문 등록 화면에서 펼쳐 봅니다.
분석 화면은 고객이 적은 한계와 해결 방법에 맞춰 기법, 구조방정식, 상관계수, 목적함수, 그래프를 찾습니다.
논문·해결 화면은 그 분석만 가지고 논문 한 편 또는 해결 방안을 씁니다. 논문에 없는 상관계수와 실험 숫자는 만들지 않습니다.

```bash
cd thesis_agent_project
cp .env.example .env
docker compose up -d --build
```

브라우저 주소는 http://127.0.0.1:8080 입니다.

PostgreSQL의 사용자, 비밀번호, 데이터베이스 이름, 호스트 포트는 `.env`의 `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_PORT`를 읽습니다. 컨테이너 안에서 서버는 `postgres`의 5432로 접속합니다.

Python 패키지는 백엔드 이미지를 만들 때 컨테이너 안에서 `pip install -r requirements.txt`로 설치됩니다. 가상환경은 만들지 않습니다. 화면 이미지는 `nginx/Dockerfile`이 프론트를 빌드한 뒤 Nginx로 제공합니다.

## Jenkins로 로컬 배포 연습

저장소에 올라가는 파일은 `backend/Dockerfile`, `nginx/Dockerfile`, `nginx/nginx.conf`, `docker-compose.yml`, `Jenkinsfile`입니다. `.env`는 프로젝트 루트에 두고 저장소에는 넣지 않습니다.

Jenkins Credentials에 두 값을 등록합니다.

1. Username with password. ID는 `github-pat`. Username은 GitHub 사용자 이름이고, Password는 GitHub에서 발급한 Personal Access Token입니다.
2. Secret file. ID는 `research-backend-env`. 파일은 값을 채운 프로젝트 루트의 `.env`입니다.

작업은 Pipeline script from SCM으로 만들고 Script Path는 `Jenkinsfile`입니다. Jenkins는 9090 포트, 배포된 화면은 8080 포트를 사용합니다. 같은 컴퓨터의 Jenkins는 GitHub 웹훅을 받을 수 없으므로 Build Now로 실행합니다. 파이프라인이 비밀 파일을 프로젝트 루트의 `.env`로 복사한 뒤 `docker compose up -d --build`를 실행합니다.

OpenAI로 수식, 그래프, 논문 요약을 읽으려면 `.env`의 `OPENAI_API_KEY`에 키를 넣고 컨테이너를 다시 띄웁니다.

```bash
docker compose up -d --build
```

키가 없으면 문장 저장과 가까운 문장 검색, 작성 틀까지만 동작합니다.
키를 나중에 넣으면 검색 방향이 달라지므로, 논문을 다시 등록합니다.

## 수업에서 올릴 파일

실제 실습에서는 읽을 수 있는 논문 PDF를 올립니다. 수업 기본값은 앞 8페이지입니다.
