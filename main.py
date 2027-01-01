"""Git 변경사항을 OpenAI/Gemini에 보내 커밋 메시지와 PR 초안을 만든다.

명령: commit, pr, checklist(과제 요구사항 점검), monitor(변경 감시)
"""

import argparse
import json
import os
import re
import ssl
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib import error, request

import certifi
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI

DEFAULT_OPENAI_MODEL = "gpt-4.1-mini"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash"
DEFAULT_MODEL = DEFAULT_OPENAI_MODEL

# gh pr list 결과를 한 건씩 글로 바꾸는 템플릿
PR_LIST_TEMPLATE = (
    '{{range .}}{{printf "#%v [%s] %s (%s -> %s)\\n%s\\n" '
    ".number .state .title .headRefName .baseRefName .url}}"
    "{{else}}열린/닫힌 PR이 없습니다.{{end}}"
)


@dataclass
class RuntimeConfig:
    """실행 중 도구 함수들이 함께 보는 설정."""

    staged: bool = False
    safe_mode: bool = False
    max_files: int = 10
    max_diff_lines: int = 200
    repo_path: str | None = None


CONFIG = RuntimeConfig()


def run_git(args: list[str]) -> str:
    """명령을 CONFIG.repo_path에서 git으로 실행하고 출력을 반환한다.

    실패하면 RuntimeError를 낸다.
    """
    try:
        result = subprocess.run(
            ["git", *args],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=CONFIG.repo_path,
        )
        return result.stdout.strip()
    except FileNotFoundError as exc:
        raise RuntimeError(
            "git 명령을 찾을 수 없습니다. Git 설치를 확인해 주세요."
        ) from exc
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.strip() or exc.stdout.strip() or str(exc)
        raise RuntimeError(
            f"git {' '.join(args)} 실행 실패: {detail}"
        ) from exc


def ensure_git_repository() -> None:
    """Git 저장소 안이 아니면 안내하고 종료한다."""
    try:
        subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            check=True,
            capture_output=True,
            text=True,
            cwd=CONFIG.repo_path,
        )
    except subprocess.CalledProcessError:
        target = CONFIG.repo_path or "현재 폴더"
        print(
            "[ERROR] Git 저장소 루트 또는 하위 "
            f"폴더에서 실행해 주세요: {target}"
        )
        sys.exit(1)


def changed_files_from_status(status: str) -> list[str]:
    """짧은 형식의 git status에서 파일 경로만 뽑는다.

    이름이 바뀐 파일은 새 이름을 쓴다.
    """
    files: list[str] = []
    for line in status.splitlines():
        if not line.strip():
            continue
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1].strip()
        files.append(path)
    return files


def mask_sensitive_text(text: str) -> str:
    """비밀번호, API 키, 이메일로 보이는 부분을 가린다."""
    patterns = [
        (r"AIza[0-9A-Za-z\-_]{20,}", "[MASKED_GOOGLE_API_KEY]"),
        (r"sk-[0-9A-Za-z\-_]{20,}", "[MASKED_API_KEY]"),
        (
            r"(?i)(api[_-]?key|token|secret|password)\s*[:=]\s*['\"]?[^'\"\s]+",
            r"\1=[MASKED_SECRET]",
        ),
        (r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[MASKED_EMAIL]"),
    ]
    masked = text
    for pattern, replacement in patterns:
        masked = re.sub(pattern, replacement, masked)
    return masked


def limit_lines(text: str, max_lines: int) -> str:
    """앞에서 max_lines줄만 남기고 몇 줄을 뺐는지 덧붙인다."""
    lines = text.splitlines()
    if len(lines) <= max_lines:
        return text
    omitted = len(lines) - max_lines
    return (
        "\n".join(lines[:max_lines])
        + f"\n\n[TRUNCATED] safe-mode로 {omitted}줄 제외"
    )


def _read_diff(staged: bool) -> str:
    """Git diff를 읽는다. staged가 아닌데 비어 있으면 staged diff를 읽는다."""
    diff = "" if staged else run_git(["diff", "--no-ext-diff"])
    return diff or run_git(["diff", "--no-ext-diff", "--cached"])


@tool
def get_git_status() -> str:
    """Return git status --short output and changed file list."""
    status = run_git(["status", "--short"])
    if not status:
        return "변경 사항이 없습니다."

    files = changed_files_from_status(status)
    if CONFIG.safe_mode:
        status = mask_sensitive_text(status)
        files = files[: CONFIG.max_files]

    return (
        f"changed_file_count: {len(files)}\n"
        f"changed_files:\n" + "\n".join(f"- {file}" for file in files) + "\n\n"
        f"git_status:\n{status}"
    )


@tool
def get_git_diff() -> str:
    """Return git diff text. Uses staged diff when --staged is enabled."""
    diff = _read_diff(CONFIG.staged)
    if not diff:
        return (
            "git diff 결과가 비어 있습니다. 새 파일만 있다면 git add 후 "
            "--staged 옵션으로 실행해 주세요."
        )

    if CONFIG.safe_mode:
        diff = mask_sensitive_text(diff)
        diff = limit_lines(diff, CONFIG.max_diff_lines)

    return f"diff_line_count: {len(diff.splitlines())}\n\n{diff}"


def build_llm(args: argparse.Namespace) -> ChatGoogleGenerativeAI:
    """Gemini 모델 객체를 만든다. API 키가 없으면 종료한다."""
    api_key = (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
        or os.getenv("AI_API_KEY")
    )
    if not api_key:
        print("[ERROR] GEMINI_API_KEY 환경변수가 설정되지 않았습니다.")
        print('예) export GEMINI_API_KEY="YOUR_KEY"')
        sys.exit(1)

    return ChatGoogleGenerativeAI(
        model=args.model,
        api_key=api_key,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
        timeout=args.timeout,
        max_retries=0,
    )


def build_provider(args: argparse.Namespace) -> str:
    """사용할 AI를 정한다. auto면 OpenAI 키가 있을 때 openai."""
    if args.provider != "auto":
        return args.provider
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    return "gemini"


def resolve_model(args: argparse.Namespace) -> str:
    """모델 이름을 정한다. 옵션, 환경변수, 기본값 순서로 본다."""
    if args.model:
        return args.model
    if build_provider(args) == "openai":
        return os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL)
    return os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)


def build_openai_prompt(command: str) -> str:
    """지시문에 git status와 diff를 붙여 프롬프트를 만든다."""
    status = get_git_status.invoke({})
    diff = get_git_diff.invoke({})
    return (
        f"{build_system_prompt(command)}\n\n"
        "아래는 실제 Git 명령 결과다. 이 정보만 근거로 최종 결과를 "
        "생성하라.\n\n"
        f"--- git status ---\n{status}\n\n"
        f"--- git diff ---\n{diff}\n"
    )


def extract_openai_text(data: dict[str, Any]) -> str:
    """OpenAI 응답 JSON에서 텍스트만 모아 반환한다."""
    if isinstance(data.get("output_text"), str):
        return data["output_text"].strip()

    parts: list[str] = []
    for item in data.get("output", []):
        for content in item.get("content", []):
            text = content.get("text")
            if text:
                parts.append(text)
    return "\n".join(parts).strip()


def call_openai(command: str, args: argparse.Namespace) -> str:
    """OpenAI Responses API를 한 번 호출하고 검증한 결과를 반환한다."""
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("AI_API_KEY")
    if not api_key:
        print("[ERROR] OPENAI_API_KEY 환경변수가 설정되지 않았습니다.")
        print('예) export OPENAI_API_KEY="YOUR_KEY"')
        sys.exit(1)

    payload = {
        "model": resolve_model(args),
        "input": build_openai_prompt(command),
        "temperature": args.temperature,
        "max_output_tokens": args.max_tokens,
    }
    req = request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        with request.urlopen(
            req, timeout=args.timeout, context=ssl_context
        ) as response:
            data = json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"OpenAI API 요청 실패({exc.code}): {detail}"
        ) from exc
    except error.URLError as exc:
        raise RuntimeError(f"OpenAI API 네트워크 오류: {exc.reason}") from exc

    text = extract_openai_text(data)
    if not text:
        raise RuntimeError(
            f"OpenAI API 응답에서 텍스트를 찾지 못했습니다: {data}"
        )
    return validate_output(command, text)


def friendly_error(exc: Exception) -> str:
    """예외를 사용자가 이해하기 쉬운 안내 문구로 바꾼다."""
    message = str(exc)
    if (
        "OpenAI API 요청 실패" in message
        or "OpenAI API 네트워크 오류" in message
    ):
        return message
    if "RESOURCE_EXHAUSTED" in message or "429" in message:
        retry_match = re.search(
            r"retry in ([0-9.]+)s|retryDelay': '([0-9]+)s", message
        )
        retry_seconds = (
            next((value for value in retry_match.groups() if value), None)
            if retry_match
            else None
        )
        wait_text = (
            f" 약 {retry_seconds}초 후 다시 시도하세요."
            if retry_seconds
            else " 잠시 후 다시 시도하세요."
        )
        return (
            "Gemini API 무료 사용량 또는 요청 제한을 초과했습니다."
            + wait_text
            + " 계속 막히면 사이드바/CLI의 --model 옵션에서 다른 사용 가능한 "
            "Gemini 모델로 바꾸거나, Google AI Studio에서 "
            "quota/billing 상태를 확인하세요."
        )
    if (
        "API key" in message
        or "authentication" in message.lower()
        or "401" in message
        or "403" in message
    ):
        return (
            "Gemini API Key 인증에 실패했습니다. .env의 "
            "GEMINI_API_KEY 값을 확인하세요."
        )
    return message


def build_system_prompt(command: str) -> str:
    """명령(commit, checklist, pr)에 맞는 지시문을 반환한다."""
    if command == "commit":
        return """
너는 Git 커밋 메시지 자동 생성 LangChain agent다.
반드시 get_git_status 도구와 get_git_diff 도구를 호출해 실제 변경사항을 확인한 뒤 답한다.

출력 규칙:
- 커밋 제목 1줄은 필수다.
- 커밋 제목은 72자 이하로 작성한다.
- 가능하면 Conventional Commits 형식(feat/fix/docs/refactor/test/chore)을 사용한다.
- 본문에는 변경 파일 또는 핵심 변경사항을 1~3개 불릿으로 요약한다.
- 과장하지 말고 git status/git diff에 있는 내용만 근거로 작성한다.
- 최종 답변은 아래 형식만 사용한다.

--- Commit Message ---
커밋 제목

- 본문 불릿 1
- 본문 불릿 2
----------------------
""".strip()  # noqa: E501

    if command == "checklist":
        return """
너는 AI 기반 Git 커밋 & PR 자동 생성기 과제 검수 LangChain agent다.
반드시 get_git_status 도구와 get_git_diff 도구를 호출해 실제 프로젝트 변경사항을 확인한 뒤 답한다.

출력 규칙:
- 과제 요구사항 충족 여부를 10개 항목으로 정리한다.
- 각 항목은 한 줄만 쓴다.
- 각 항목은 120자 이내로 짧게 쓴다.
- 각 항목은 번호, 상태, 요구사항 이름, 짧은 구현 근거를 포함한다.
- 상태는 [OK], [PARTIAL], [TODO] 중 하나로 표시한다.
- git status/git diff에서 확인 가능한 내용만 구현 근거로 쓴다.
- 최종 답변은 아래 형식을 사용한다.

--- Requirement Checklist ---
1. [상태] 요구사항: 짧은 근거
2. [상태] 요구사항: 짧은 근거
...
10. [상태] 요구사항 이름: 구현 근거
-----------------------------
""".strip()  # noqa: E501

    return """
너는 Pull Request 초안 자동 생성 LangChain agent다.
반드시 get_git_status 도구와 get_git_diff 도구를 호출해 실제 변경사항을 확인한 뒤 답한다.

출력 규칙:
- PR 제목은 1줄이며 80자 이하로 작성한다.
- PR 본문은 반드시 ## Why, ## What, ## How to Test 섹션을 포함한다.
- 각 섹션에는 최소 1개 이상의 불릿을 포함한다.
- 과장하지 말고 git status/git diff에 있는 내용만 근거로 작성한다.
- 최종 답변은 아래 형식만 사용한다.

--- PR Title ---
PR 제목

--- PR Body ---
## Why
- 변경 배경

## What
- 핵심 변경 사항

## How to Test
- 테스트 방법
----------------
""".strip()  # noqa: E501


def extract_text(result: dict[str, Any]) -> str:
    """LangChain agent 결과에서 마지막 메시지의 텍스트를 꺼낸다."""
    messages = result.get("messages", [])
    if not messages:
        return str(result)

    content = getattr(messages[-1], "content", messages[-1])
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and block.get("text"):
                parts.append(block["text"])
            elif isinstance(block, str):
                parts.append(block)
        return "\n".join(parts).strip()
    return str(content).strip()


def validate_output(command: str, text: str) -> str:
    """결과 형식을 확인한다.

    72자를 넘는 커밋 제목은 줄이고, PR 필수 섹션이 빠지면 경고를 붙인다.
    """
    if command == "commit":
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        title_index = next(
            (
                i
                for i, line in enumerate(lines)
                if line == "--- Commit Message ---"
            ),
            None,
        )
        if title_index is not None and title_index + 1 < len(lines):
            title = lines[title_index + 1]
            if len(title) > 72:
                text = text.replace(title, title[:71].rstrip() + "…", 1)
        return text

    if command == "checklist":
        return text

    required = ["## Why", "## What", "## How to Test"]
    missing = [header for header in required if header not in text]
    if missing:
        text += "\n\n[WARN] PR 본문 필수 섹션 누락: " + ", ".join(missing)
    return text


def run_agent(command: str, args: argparse.Namespace) -> str:
    """선택한 AI로 결과를 생성한다. Gemini는 LangChain agent를 쓴다."""
    if build_provider(args) == "openai":
        return call_openai(command, args)

    llm = build_llm(args)
    agent = create_agent(
        model=llm,
        tools=[get_git_status, get_git_diff],
        system_prompt=build_system_prompt(command),
    )
    result = agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": (
                        f"{command} 결과를 생성해 주세요. "
                        "도구로 git status와 git diff를 확인한 "
                        "뒤 최종 결과만 출력하세요."
                    ),
                }
            ]
        }
    )
    return validate_output(command, extract_text(result))


def get_monitor_snapshot(
    args: argparse.Namespace,
) -> tuple[str, str, list[str]]:
    """현재 status, diff, 변경 파일 목록을 한 번에 읽는다."""
    CONFIG.staged = args.staged
    CONFIG.safe_mode = args.safe_mode
    CONFIG.max_files = args.max_files
    CONFIG.max_diff_lines = args.max_diff_lines
    CONFIG.repo_path = args.repo_path

    status = run_git(["status", "--short"])
    files = changed_files_from_status(status)
    diff = _read_diff(args.staged)

    if args.safe_mode:
        status = mask_sensitive_text(status)
        diff = limit_lines(mask_sensitive_text(diff), args.max_diff_lines)
        files = files[: args.max_files]

    return status, diff, files


def run_gh(args: list[str]) -> str:
    """GitHub CLI(gh)를 실행한다. 실패하면 경고 문구를 반환한다."""
    env = os.environ.copy()
    github_token = os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")
    if github_token:
        env["GH_TOKEN"] = github_token

    try:
        result = subprocess.run(
            ["gh", *args],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=CONFIG.repo_path,
            env=env,
        )
        return result.stdout.strip()
    except FileNotFoundError:
        return "[WARN] GitHub CLI(gh)를 찾을 수 없습니다."
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.strip() or exc.stdout.strip() or str(exc)
        return f"[WARN] GitHub PR 조회 실패: {detail}"


def get_github_prs(limit: int = 10) -> str:
    """원격 origin 저장소의 PR 목록을 문자열로 반환한다."""
    remote_url = run_git(["remote", "get-url", "origin"])
    repo_match = re.search(r"github\.com[:/](.+?)(?:\.git)?$", remote_url)
    if not repo_match:
        return "[INFO] origin remote가 GitHub 저장소가 아닙니다."

    repo = repo_match.group(1)
    output = run_gh(
        [
            "pr",
            "list",
            "--repo",
            repo,
            "--state",
            "all",
            "--limit",
            str(limit),
            "--json",
            "number,title,state,headRefName,baseRefName,url",
            "--template",
            PR_LIST_TEMPLATE,
        ]
    )
    return output or "열린/닫힌 PR이 없습니다."


def print_monitor_snapshot(status: str, diff: str, files: list[str]) -> None:
    """변경 파일, status, diff 앞부분(80줄)을 출력한다."""
    print("\n--- Git Monitor ---")
    if not status:
        print("[INFO] 변경 사항이 없습니다.")
        print("-------------------")
        return

    print(f"[INFO] 변경 파일: {len(files)}개")
    for file in files:
        print(f"- {file}")
    print(f"[INFO] diff 줄 수: {len(diff.splitlines())}")
    print("\n--- git status --short ---")
    print(status)
    print("\n--- git diff preview ---")
    print(
        "\n".join(diff.splitlines()[:80]) if diff else "diff가 비어 있습니다."
    )
    print("-------------------")


def run_monitor(args: argparse.Namespace) -> None:
    """일정 간격으로 저장소를 확인하고 바뀌었을 때만 출력한다."""
    ensure_git_repository()
    print(f"[INFO] Git monitor 시작: {args.interval}초마다 status/diff 확인")
    print("[INFO] 종료하려면 Ctrl+C를 누르세요.")

    previous = None
    try:
        while True:
            status, diff, files = get_monitor_snapshot(args)
            pr_output = (
                get_github_prs(args.pr_limit) if args.github_prs else ""
            )
            current = (status, diff, pr_output)
            if current != previous:
                print_monitor_snapshot(status, diff, files)
                if args.github_prs:
                    print("\n--- GitHub PR Monitor ---")
                    print(pr_output)
                    print("--------------------------")
                if args.ai and status:
                    print("[INFO] 변경 감지: AI 커밋 메시지 초안 생성")
                    try:
                        print(run_agent("commit", args))
                    except Exception as exc:
                        print(f"[ERROR] {friendly_error(exc)}")
                previous = current
            if args.once:
                break
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\n[INFO] Git monitor 종료")


def build_parser() -> argparse.ArgumentParser:
    """명령줄 옵션을 정의한 파서를 만든다."""
    parser = argparse.ArgumentParser(
        description=(
            "OpenAI/Gemini API로 Git 변경사항 기반 커밋 "
            "메시지/PR 초안을 생성합니다."
        )
    )
    parser.add_argument(
        "command", choices=["commit", "pr", "checklist", "monitor"]
    )
    parser.add_argument(
        "--provider",
        choices=["auto", "openai", "gemini"],
        default=os.getenv("AI_PROVIDER", "auto"),
    )
    parser.add_argument("--model", "-model", default=None)
    parser.add_argument(
        "--temperature", "-temperature", type=float, default=0.2
    )
    parser.add_argument("--max-tokens", "-max-tokens", type=int, default=1200)
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument(
        "--staged", action="store_true", help="staged diff를 분석합니다."
    )
    parser.add_argument(
        "--safe-mode",
        "-safe-mode",
        action="store_true",
        help="민감정보 마스킹과 diff 길이 제한을 적용합니다.",
    )
    parser.add_argument("--max-files", type=int, default=10)
    parser.add_argument("--max-diff-lines", type=int, default=200)
    parser.add_argument(
        "--repo-path", default=None, help="감시하거나 분석할 Git 저장소 경로"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=5,
        help="monitor 모드 새로고침 간격(초)",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="monitor 모드에서 한 번만 출력합니다.",
    )
    parser.add_argument(
        "--ai",
        action="store_true",
        help="monitor 모드에서 변경 감지 시 커밋 메시지 초안도 생성합니다.",
    )
    parser.add_argument(
        "--github-prs",
        action="store_true",
        help="monitor 모드에서 GitHub PR 목록도 출력합니다.",
    )
    parser.add_argument(
        "--pr-limit",
        type=int,
        default=10,
        help="monitor 모드에서 조회할 PR 개수",
    )
    return parser


def main() -> None:
    """옵션을 읽어 monitor를 시작하거나 AI 초안을 만들어 출력한다."""
    load_dotenv(Path(__file__).with_name(".env"), override=True)
    parser = build_parser()
    args = parser.parse_args()

    CONFIG.staged = args.staged
    CONFIG.safe_mode = args.safe_mode
    CONFIG.max_files = args.max_files
    CONFIG.max_diff_lines = args.max_diff_lines
    CONFIG.repo_path = (
        str(Path(args.repo_path).expanduser()) if args.repo_path else None
    )
    args.model = resolve_model(args)

    ensure_git_repository()
    if args.command == "monitor":
        run_monitor(args)
        return

    status = run_git(["status", "--short"])
    if not status:
        print(
            "[INFO] 변경 사항이 없습니다. 커밋/PR "
            "초안을 생성하지 않고 종료합니다."
        )
        return

    changed_files = changed_files_from_status(status)
    print(
        f"[INFO] Git status 수집 가능: {len(changed_files)}개 파일 변경 감지"
    )
    provider = build_provider(args)
    if provider == "openai":
        print(
            "[INFO] OpenAI Responses API 요청 중... 명령 "
            "1회당 API 호출 1회 발생합니다."
        )
    else:
        print(
            "[INFO] LangChain agent 실행 중... Gemini API "
            "호출은 보통 1~2회 발생합니다."
        )

    try:
        output = run_agent(args.command, args)
    except Exception as exc:
        print(
            "[ERROR] AI API 또는 LangChain agent 실행 실패: "
            f"{friendly_error(exc)}"
        )
        sys.exit(1)

    print("[DONE] 생성 완료")
    print()
    print(output)


if __name__ == "__main__":
    main()
