# AI 기반 Git 커밋 & PR 자동 생성기

Git 변경사항을 읽어 OpenAI/Gemini API로 커밋 메시지와 Pull Request 초안을 생성하는 Python CLI 도구입니다.

## 설치

```bash
pip install -r requirements.txt
```

## 환경변수 설정

`.env.example`을 참고해 `.env` 파일에 OpenAI API Key를 넣습니다.

```bash
OPENAI_API_KEY=YOUR_OPENAI_API_KEY_HERE
OPENAI_MODEL=gpt-4.1-mini
AI_PROVIDER=openai
```

터미널 환경변수로 설정해도 됩니다.

```bash
export OPENAI_API_KEY="YOUR_KEY"
```

Gemini API를 사용할 경우에는 아래처럼 설정합니다.

```bash
GEMINI_API_KEY=YOUR_GEMINI_API_KEY_HERE
GEMINI_MODEL=gemini-3.5-flash
```

## 사용법

이 도구는 Git이 초기화된 프로젝트 루트에서 실행해야 합니다.

```bash
python main.py commit
```

```bash
python main.py pr
```

옵션 예시:

```bash
python main.py commit --provider openai --model gpt-4.1-mini --temperature 0.2 --max-tokens 800
python main.py pr --safe-mode --max-files 10 --max-diff-lines 200
python main.py commit --staged
python main.py checklist --staged --safe-mode
python main.py monitor --safe-mode
python main.py monitor --repo-path /Users/kangsikseo/p-a --safe-mode --github-prs
```

## Streamlit UI

터미널 명령 대신 화면에서 버튼이나 자연어 ask mode로 실행할 수도 있습니다.

```bash
streamlit run app.py
```

UI 기능:

- Git status 모니터
- Git diff 모니터
- 커밋 메시지 생성
- PR 제목/본문 생성
- 과제 요구사항 checklist 생성
- 자연어 ask mode 실행
- Git 변경사항 자동 새로고침

## LangChain Agent 구조

`main.py`는 `git status`, `git diff` 결과를 수집한 뒤 AI API에 전달합니다. OpenAI provider는 Responses API를 REST 방식으로 1회 호출하고, Gemini provider는 LangChain agent에 `get_git_status`, `get_git_diff` 도구를 연결해 결과를 생성합니다.

동작 범위:

```text
1. git status 결과 수집
2. git diff 결과 수집
3. safe-mode 적용 시 민감정보 마스킹 및 diff 길이 제한
4. OpenAI Responses API 또는 Gemini API로 커밋 메시지/PR 초안 생성
5. 터미널에 결과 출력
```

이 도구는 과제 제약에 맞춰 `git push`, `git pull`, GitHub PR 생성 API 호출을 수행하지 않습니다. 생성된 텍스트를 사용자가 검토한 뒤 직접 적용합니다.

`checklist` 명령은 과제 요구사항 충족 여부를 10개 항목으로 점검해 출력합니다.

## Git Monitor

`monitor` 명령은 Git 변경사항을 주기적으로 확인해 `git status`와 `git diff` 요약을 자동으로 출력합니다.

```bash
python main.py monitor --safe-mode
```

다른 저장소를 감시하려면 `--repo-path`를 사용합니다.

```bash
python main.py monitor --repo-path /Users/kangsikseo/p-a --safe-mode
```

GitHub PR 목록까지 같이 보려면 `gh` 로그인 또는 `.env`의 `GITHUB_TOKEN`/`GH_TOKEN`이 필요합니다.

```bash
python main.py monitor --repo-path /Users/kangsikseo/p-a --safe-mode --github-prs
```

참고: `git push` 자체는 로컬 파일 변경이 아니므로 `git status`/`git diff`에는 새 변경으로 표시되지 않습니다. PR 생성/상태 변화는 `--github-prs` 옵션으로 GitHub PR 목록을 조회해 확인합니다.

한 번만 확인하려면:

```bash
python main.py monitor --once --safe-mode
```

변경이 감지될 때 AI 커밋 메시지 초안까지 생성하려면:

```bash
python main.py monitor --ai --safe-mode
```

과제의 필수 요구사항은 실시간 감시가 아니라 `commit`/`pr` 명령에서 `git status`, `git diff`를 수집하고 AI 결과를 출력하는 것입니다. `monitor`는 동료평가 시 동작 흐름을 보여주기 위한 확장 기능입니다.

## 출력 예시

커밋 메시지:

```text
--- Commit Message ---
feat: Git diff 기반 커밋 메시지 자동 생성 추가

- git status와 git diff 결과를 수집하는 CLI 로직 추가
- Gemini API 요청 파라미터를 옵션으로 제어하도록 구현
----------------------
```

PR 초안:

```text
--- PR Title ---
feat: Git 변경사항 기반 PR 초안 생성 기능 추가

--- PR Body ---
## Why
- 변경사항을 일관된 PR 설명으로 정리하기 위해 자동화가 필요했습니다.

## What
- git status와 git diff 결과를 수집하는 기능을 추가했습니다.
- Gemini API로 PR 제목과 본문을 생성하도록 구현했습니다.

## How to Test
- python main.py pr 명령을 실행합니다.
- Why, What, How to Test 섹션이 출력되는지 확인합니다.
----------------
```

## 안전 모드

`--safe-mode`를 사용하면 diff에 포함될 수 있는 민감정보를 마스킹하고, 전송량을 제한합니다.

- API Key, token, secret, password 형태 문자열 마스킹
- 이메일 주소 마스킹
- 기본 최대 파일 수: 10개
- 기본 최대 diff 줄 수: 200줄

```bash
python main.py pr --safe-mode
```

AI API는 요청 횟수와 토큰 사용량에 따라 비용이 발생할 수 있습니다. OpenAI provider는 `commit`/`pr` 명령 1회당 API 호출 1회를 사용합니다. `--safe-mode --max-diff-lines 200`처럼 diff 전송량을 제한하면 비용과 민감정보 노출 위험을 줄일 수 있습니다.

## 제출 전 확인

- `.env` 파일은 Git에 커밋하지 않습니다.
- `python main.py commit --safe-mode`로 커밋 메시지 생성을 확인합니다.
- `python main.py pr --safe-mode`로 PR 초안 생성을 확인합니다.
