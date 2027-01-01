"""AI/SW 기초 9개 미션 목록.

각 미션을 Python 코드에서 다루기 쉽도록 구조화한 데이터 파일입니다.
Streamlit 대시보드, CLI 출력, README 생성, 체크리스트 생성 등에
재사용할 수 있습니다.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Problem:
    """미션 한 개의 정보 (제목, 목표, 제출물, 요구사항, 제약)."""

    id: int
    field: str
    category: str
    hours: int
    title: str
    goal: str
    required_outputs: tuple[str, ...]
    core_requirements: tuple[str, ...]
    environment: str
    constraints: tuple[str, ...]


PROBLEMS: list[Problem] = [
    Problem(
        id=1,
        field="AI/SW 기초",
        category="클라우드와 AI API",
        hours=40,
        title="AI 기반 Git 커밋 & PR 자동 생성기 개발",
        goal=(
            "git status와 git diff 결과를 AI API 입력으로 사용해 커밋 "
            "메시지와 PR 초안을 자동 생성한다."
        ),
        required_outputs=(
            "AI API 연동 CLI 프로그램",
            "GitHub 리포지토리",
            "README.md 사용 가이드",
        ),
        core_requirements=(
            "git status 결과 수집",
            "git diff 결과 수집",
            "변경사항이 없으면 안내 후 종료",
            "AI API Key를 환경변수로 관리",
            "commit 명령으로 커밋 메시지 출력",
            "pr 명령으로 PR 제목/본문 출력",
            "PR 본문에 Why, What, How to Test 포함",
            "커밋 제목 72자 이하, PR 제목 80자 이하 검증",
            "model, temperature, max-tokens CLI 옵션 제공",
            "safe-mode로 민감정보 마스킹 또는 diff 제한",
        ),
        environment="Python 3.10 이상, 터미널 CLI",
        constraints=(
            "AI API Key 하드코딩 금지",
            "git push, GitHub PR 생성 자동화는 필수 범위 아님",
            "커밋/PR 생성은 초안 텍스트 출력까지",
        ),
    ),
    Problem(
        id=2,
        field="AI/SW 기초",
        category="클라우드와 AI API",
        hours=40,
        title="클라우드 환경에서 웹 서비스 인프라 구축",
        goal=(
            "AWS에서 VPC, Public Subnet, EC2, Security Group, IAM을 구성해 "
            "외부 접속 가능한 웹 서비스를 구축한다."
        ),
        required_outputs=(
            "docs/architecture.png 또는 docs/architecture.pdf",
            "외부 접속 증빙 및 README.md 접속 정보",
            "docs/troubleshooting.md 또는 docs/troubleshooting.pdf",
            "docs/cleanup-checklist.md",
        ),
        core_requirements=(
            "VPC 1개 생성",
            "Public Subnet 1개 생성",
            "Internet Gateway 연결",
            "0.0.0.0/0 -> Internet Gateway 라우팅",
            "Public Subnet에 EC2 1대 생성",
            "Nginx 등 웹 서버 설치 및 실행",
            "HTTP 80은 0.0.0.0/0 허용",
            "SSH 22는 개인 IP만 허용",
            "AdministratorAccess 없이 최소권한 IAM 사용",
            "실습 종료 후 EC2, EBS, Elastic IP, IGW, VPC 정리",
        ),
        environment="AWS 서울 리전(ap-northeast-2), 프리티어 EC2",
        constraints=(
            "루트 계정 사용 금지",
            "프리 티어 범위 내 진행",
            "전체 포트 0.0.0.0/0 허용 금지",
            "실습 후 리소스 삭제 필수",
        ),
    ),
    Problem(
        id=3,
        field="AI/SW 기초",
        category="데이터베이스와 백엔드",
        hours=40,
        title="SQL로 만드는 나만의 데이터베이스",
        goal=(
            "도메인을 정하고 관계형 테이블, PK/FK, 샘플 데이터, 핵심 SQL "
            "쿼리를 작성한다."
        ),
        required_outputs=(
            "스키마 생성 SQL 1개",
            "샘플 데이터 INSERT SQL 1개",
            "핵심 쿼리 15개 SQL 1개",
            "실행 결과 캡처 또는 텍스트 폴더",
        ),
        core_requirements=(
            "최소 4개 테이블 설계",
            "각 테이블 PK 포함",
            "최소 2개 FK로 1:N 관계 구성",
            "NOT NULL 제약 1개 이상",
            "UNIQUE 제약 1개 이상",
            "각 테이블 최소 10행 샘플 데이터",
            "기본 조회 4개 이상",
            "JOIN 4개 이상",
            "집계 3개 이상",
            "서브쿼리 1개 이상",
            "UPDATE/DELETE 2개 이상",
            "CREATE INDEX 1개 이상 및 이유 작성",
        ),
        environment="SQLite, MySQL, PostgreSQL, H2 중 택1",
        constraints=(
            "백엔드 프레임워크 사용 금지",
            "로컬 실행 가능한 DB만 사용",
            "뷰, 프로시저, 트리거 같은 고급 기능 제외",
        ),
    ),
    Problem(
        id=4,
        field="AI/SW 기초",
        category="웹 기초와 프론트엔드",
        hours=80,
        title="웹 기초 완성, 나만의 포트폴리오 구축",
        goal=(
            "순수 HTML, CSS, JavaScript로 반응형 포트폴리오와 GitHub API 연동 "
            "Projects 섹션을 구현한다."
        ),
        required_outputs=(
            "index.html",
            "css/style.css",
            "js JavaScript 파일",
            "images 폴더",
            "GitHub Pages 배포 URL",
            "README.md 및 스크린샷",
        ),
        core_requirements=(
            "Hero, About, Skills, Projects, Contact, Footer 섹션",
            "시맨틱 태그 사용",
            "Flexbox 네비게이션",
            "Grid Projects 카드",
            "모바일 햄버거 메뉴",
            "다크 모드와 localStorage 저장",
            "부드러운 스크롤과 스크롤 탑 버튼",
            "Intersection Observer 스크롤 애니메이션",
            "문의 폼 필수값/이메일 검증",
            "GitHub API fetch + async/await",
            "로딩/성공/에러/빈 상태 UI",
        ),
        environment="최신 Chrome, VS Code + Live Server",
        constraints=(
            "React, Vue, jQuery, Bootstrap, Tailwind CSS 사용 금지",
            "순수 HTML/CSS/JavaScript만 사용",
            "var 사용 금지",
            "HTML onclick 사용 금지",
            "인라인 style 사용 금지",
        ),
    ),
    Problem(
        id=5,
        field="AI/SW 기초",
        category="자료구조와 알고리즘",
        hours=80,
        title="Mini Git 구축",
        goal=(
            "커밋 그래프, 브랜치, 검색, 정렬, 최단 경로 탐색을 직접 구현해 "
            "Git의 핵심 원리를 이해한다."
        ),
        required_outputs=(
            "CLI 기반 Mini Git 프로그램",
            "main.py",
            "README.md",
        ),
        core_requirements=(
            "INIT, BRANCH, SWITCH, COMMIT 명령",
            "LOG, PATH, ANCESTORS 명령",
            "SEARCH keyword, SEARCH --author 명령",
            "LOG --sort-by=date|author 지원",
            "REPL 프롬프트 mini-git>",
            "커밋 노드 hash, message, author, timestamp, parents 필드",
            "커밋 그래프 DAG 유지",
            "hash 기반 저장소",
            "keyword/author 역색인",
            "Python sorted/list.sort 사용 없이 정렬 직접 구현",
            "PATH는 무방향 간선 기준 최단 경로",
        ),
        environment="Python 3.10 이상",
        constraints=(
            "그래프 전용 라이브러리 금지",
            "정렬 관련 표준 API 금지",
            "파일 내용 추적 제외",
            "네트워크 통신 제외",
            "데이터 영속성 필수 아님",
        ),
    ),
    Problem(
        id=6,
        field="AI/SW 기초",
        category="Python과 Git 심화",
        hours=60,
        title="파일 기반 가계부 콘솔 프로그램 만들기",
        goal=(
            "JSONL 또는 CSV 파일 저장 기반으로 CRUD, 검색, 요약, 예산, "
            "import/export를 갖춘 콘솔 가계부를 만든다."
        ),
        required_outputs=(
            "Python 콘솔 애플리케이션",
            "transactions 저장 파일",
            "categories 저장 파일",
            "budgets 저장 파일",
            "README.md",
        ),
        core_requirements=(
            "add 대화형 거래 추가",
            "list 최신순 조회 및 --limit",
            "search 기간/카테고리/타입/키워드/태그 검색",
            "summary 월별 총수입/총지출/잔액/카테고리 TOP N",
            "budget set 및 예산 초과 경고",
            "category add/list/remove",
            "update/delete 구현",
            "import/export CSV",
            "제너레이터 기반 스트리밍 처리",
            "데코레이터 1개 이상 적용",
            "타입 힌트와 dataclass 사용",
            "최소 3개 모듈 분리",
        ),
        environment="Python 3.10 이상",
        constraints=(
            "표준 라이브러리만 사용",
            "외부 pip 패키지 금지",
            "JSONL 또는 CSV 중 하나 선택",
            "오류 시 스택트레이스 대신 원인과 힌트 출력",
        ),
    ),
    Problem(
        id=7,
        field="AI/SW 기초",
        category="Linux와 OS",
        hours=40,
        title="리눅스 프로세스 및 시스템 리소스 트러블슈팅",
        goal=(
            "OOM Crash, CPU Latency, Deadlock을 관제 데이터와 로그로 분석하고 "
            "GitHub Issue 형식 리포트를 작성한다."
        ),
        required_outputs=(
            "OOM 분석 GitHub Issue 리포트",
            "CPU 과점유 분석 GitHub Issue 리포트",
            "Deadlock 분석 GitHub Issue 리포트",
            "PDF 또는 GitHub Repository 링크",
        ),
        core_requirements=(
            "monitor.sh로 메모리 상승 패턴 관측",
            "MemoryGuard SELF-TERMINATED 로그 식별",
            "MEMORY_LIMIT 변경 전후 비교",
            "CPU 사용률 급상승 구간 캡처",
            "Watchdog SIGTERM 로그 식별",
            "CPU_MAX_OCCUPY 변경 전후 비교",
            "Deadlock PID 존재 확인",
            "CPU/MEM 변화 정체 확인",
            "WAITING/BLOCKED 마지막 로그 근거 제시",
            "MULTI_THREAD_ENABLE 변경 전후 비교",
        ),
        environment="제공 바이너리를 실행할 수 있는 Linux 또는 격리 환경",
        constraints=(
            "바이너리 디컴파일 및 리버스 엔지니어링 금지",
            "monitor.sh, ps, top, htop, pstree, kill 등 표준 도구 사용",
        ),
    ),
    Problem(
        id=8,
        field="AI/SW 기초",
        category="Linux와 OS",
        hours=40,
        title="시스템 관제 자동화 스크립트 개발",
        goal=(
            "Linux 서버 보안 설정, 권한 체계, 앱 실행 환경, monitor.sh 로그 "
            "자동화를 구성한다."
        ),
        required_outputs=(
            "요구사항 수행 내역서",
            "monitor.sh 자동화 스크립트",
        ),
        core_requirements=(
            "SSH 포트 20022 변경",
            "Root 원격 접속 차단",
            "방화벽 20022/tcp, 15034/tcp만 허용",
            "agent-admin/dev/test 계정 생성",
            "agent-common/core 그룹 생성",
            "upload_files, api_keys, log 디렉토리 권한 설정",
            "AGENT_HOME 등 환경 변수 구성",
            "Agent READY 확인",
            "monitor.sh 프로세스/포트/리소스 점검",
            "/var/log/agent-app/monitor.log 기록",
            "agent-admin crontab 매분 실행",
        ),
        environment="Ubuntu 22.04 LTS 또는 동등 Linux",
        constraints=(
            "Bash로만 monitor.sh 작성",
            "가능한 일반 계정으로 진행",
            "필요한 경우에만 sudo 사용",
        ),
    ),
    Problem(
        id=9,
        field="AI/SW 기초",
        category="자료구조와 알고리즘",
        hours=80,
        title="Mini Redis 구축",
        goal=(
            "해시맵, 이중 연결 리스트, 힙을 직접 구현해 Redis 스타일 "
            "In-Memory Key-Value 저장소를 만든다."
        ),
        required_outputs=(
            "CLI 기반 Mini Redis 프로그램",
            "SET/GET/DEL/EXISTS/DBSIZE/KEYS 명령",
            "CONFIG SET maxmemory, INFO memory 명령",
            "EXPIRE, TTL 명령",
            "REPL 인터페이스",
        ),
        core_requirements=(
            "이중 연결 리스트 직접 구현",
            "해시맵 체이닝 방식 직접 구현",
            "로드 팩터 0.75 초과 시 버킷 2배 확장",
            "최소 힙 직접 구현",
            "SET/GET/DEL/EXISTS/DBSIZE/KEYS Redis 스타일 출력",
            "used_memory = len(key) + len(value) 기준 계산",
            "maxmemory 초과 시 LRU 제거",
            "단일 엔트리 maxmemory 초과 시 OOM",
            "EXPIRE seconds와 TTL 구현",
            "만료 키 lazy deletion 허용",
            "exit/quit 종료 가능한 mini-redis> REPL",
            "잘못된 명령/인자/정수 파싱 에러 표준화",
        ),
        environment="Python 3.8 이상",
        constraints=(
            "dict, set, collections 사용 금지",
            "해시맵/캐시를 내장 컬렉션으로 대체 금지",
            "각 자료구조는 독립 모듈로 분리",
            "네트워크 통신 제외",
            "데이터 영속성 제외",
            "멀티스레딩/락 제외",
        ),
    ),
]


def list_titles() -> list[str]:
    """9개 문제 제목만 반환합니다."""
    return [f"{problem.id}. {problem.title}" for problem in PROBLEMS]


def get_problem(problem_id: int) -> Problem:
    """문제 번호로 미션 정보를 찾습니다."""
    for problem in PROBLEMS:
        if problem.id == problem_id:
            return problem
    raise ValueError(f"Unknown problem id: {problem_id}")


def print_summary() -> None:
    """터미널에서 9개 문제 요약을 확인합니다."""
    for problem in PROBLEMS:
        print(f"{problem.id}. {problem.title}")
        print(f"   분야/구분: {problem.field} / {problem.category}")
        print(f"   학습시간: {problem.hours}시간")
        print(f"   목표: {problem.goal}")
        print()


if __name__ == "__main__":
    print_summary()
