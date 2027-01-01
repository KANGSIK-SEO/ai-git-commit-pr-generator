"""AI Git 커밋 & PR 생성기의 Streamlit 화면 (streamlit run app.py)."""

import argparse
import os
import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import main as git_ai  # noqa: E402  # 위에서 경로를 추가한 뒤 불러온다

COMMAND_HINTS = {
    "commit": "커밋 메시지 생성",
    "pr": "PR 제목/본문 생성",
    "checklist": "과제 요구사항 10개 점검",
}


def make_args(
    repo_path: str,
    provider: str,
    model: str,
    temperature: float,
    max_tokens: int,
    timeout: int,
    staged: bool,
    safe_mode: bool,
    max_files: int,
    max_diff_lines: int,
) -> argparse.Namespace:
    """화면 입력값을 main.py가 쓰는 argparse 형식으로 묶는다."""
    return argparse.Namespace(
        repo_path=str(Path(repo_path).expanduser()) if repo_path else None,
        provider=provider,
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=timeout,
        staged=staged,
        safe_mode=safe_mode,
        max_files=max_files,
        max_diff_lines=max_diff_lines,
    )


def classify_request(text: str) -> str:
    """자연어 요청을 pr, checklist, commit 중 하나로 분류한다."""
    lowered = text.lower()
    if any(
        keyword in lowered
        for keyword in ["pr", "pull request", "풀리퀘", "피알"]
    ):
        return "pr"
    if any(
        keyword in lowered
        for keyword in ["check", "체크", "점검", "요구사항", "검수"]
    ):
        return "checklist"
    if any(keyword in lowered for keyword in ["commit", "커밋"]):
        return "commit"
    return "checklist"


def configure_runtime(args: argparse.Namespace) -> None:
    """화면 설정을 main.py의 공용 CONFIG에 반영한다."""
    git_ai.CONFIG.staged = args.staged
    git_ai.CONFIG.safe_mode = args.safe_mode
    git_ai.CONFIG.max_files = args.max_files
    git_ai.CONFIG.max_diff_lines = args.max_diff_lines
    git_ai.CONFIG.repo_path = args.repo_path


def run_ui_agent(command: str, args: argparse.Namespace) -> str:
    """변경사항이 있으면 AI를 실행하고 결과 문자열을 반환한다."""
    configure_runtime(args)
    git_ai.ensure_git_repository()
    status = git_ai.run_git(["status", "--short"])
    if not status:
        return (
            "[INFO] 변경 사항이 없습니다. 커밋/PR "
            "초안을 생성하지 않고 종료합니다."
        )
    return git_ai.run_agent(command, args)


load_dotenv(PROJECT_DIR / ".env", override=True)

st.set_page_config(page_title="AI Git Commit & PR Agent", layout="wide")
st.title("AI 기반 Git 커밋 & PR 자동 생성기")

default_repo = Path("/Users/kangsikseo/p-a")
if not default_repo.exists():
    default_repo = PROJECT_DIR

with st.sidebar:
    st.subheader("실행 설정")
    repo_path = st.text_input(
        "감시할 Git 저장소 경로", value=str(default_repo)
    )
    provider = st.selectbox(
        "AI provider", options=["auto", "openai", "gemini"], index=0
    )
    default_model = (
        os.getenv("OPENAI_MODEL")
        or os.getenv("GEMINI_MODEL")
        or git_ai.DEFAULT_MODEL
    )
    model = st.text_input("모델", value=default_model)
    temperature = st.slider(
        "temperature", min_value=0.0, max_value=1.0, value=0.2, step=0.1
    )
    max_tokens = st.number_input(
        "max tokens", min_value=300, max_value=8000, value=1800, step=100
    )
    timeout = st.number_input(
        "timeout", min_value=5, max_value=120, value=30, step=5
    )
    staged = st.checkbox("staged diff 분석", value=True)
    safe_mode = st.checkbox("safe mode", value=True)
    max_files = st.number_input(
        "safe mode 최대 파일 수", min_value=1, max_value=100, value=10
    )
    max_diff_lines = st.number_input(
        "safe mode 최대 diff 줄 수", min_value=20, max_value=2000, value=200
    )
    st.divider()
    auto_refresh = st.checkbox("Git 변경사항 자동 새로고침", value=False)
    refresh_seconds = st.number_input(
        "새로고침 간격(초)", min_value=3, max_value=60, value=5
    )

api_key_exists = bool(
    os.getenv("OPENAI_API_KEY")
    or os.getenv("GEMINI_API_KEY")
    or os.getenv("GOOGLE_API_KEY")
    or os.getenv("AI_API_KEY")
)
if not api_key_exists:
    st.error(".env 파일에 OPENAI_API_KEY 또는 GEMINI_API_KEY를 설정해 주세요.")

if auto_refresh:
    components.html(
        f"<meta http-equiv='refresh' content='{int(refresh_seconds)}'>",
        height=0,
    )

args = make_args(
    repo_path=repo_path,
    provider=provider,
    model=model,
    temperature=temperature,
    max_tokens=int(max_tokens),
    timeout=int(timeout),
    staged=staged,
    safe_mode=safe_mode,
    max_files=int(max_files),
    max_diff_lines=int(max_diff_lines),
)

repo_info_col, pr_col = st.columns(2)
with repo_info_col:
    st.subheader("Repository")
    try:
        configure_runtime(args)
        branch = (
            git_ai.run_git(["branch", "--show-current"]) or "(detached HEAD)"
        )
        remote = git_ai.run_git(["remote", "get-url", "origin"])
        st.code(
            f"path: {args.repo_path}\nbranch: {branch}\norigin: {remote}",
            language="text",
        )
    except Exception as exc:
        st.error(str(exc))

with pr_col:
    st.subheader("GitHub PR Monitor")
    try:
        configure_runtime(args)
        st.code(git_ai.get_github_prs(limit=10), language="text")
    except Exception as exc:
        st.error(str(exc))

status_col, diff_col = st.columns(2)
with status_col:
    st.subheader("Git Status Monitor")
    try:
        configure_runtime(args)
        st.code(git_ai.get_git_status.invoke({}), language="text")
    except Exception as exc:
        st.error(str(exc))

with diff_col:
    st.subheader("Git Diff Monitor")
    try:
        configure_runtime(args)
        diff_preview = git_ai.get_git_diff.invoke({})
        st.code(diff_preview[:5000], language="diff")
    except Exception as exc:
        st.error(str(exc))

st.divider()

st.subheader("버튼 실행")
button_cols = st.columns(3)
for index, command in enumerate(["commit", "pr", "checklist"]):
    with button_cols[index]:
        if st.button(COMMAND_HINTS[command], disabled=not api_key_exists):
            with st.spinner(f"{COMMAND_HINTS[command]} 실행 중"):
                try:
                    st.session_state["last_output"] = run_ui_agent(
                        command, args
                    )
                except Exception as exc:
                    st.session_state["last_output"] = (
                        f"[ERROR] {git_ai.friendly_error(exc)}"
                    )

st.subheader("Ask Mode")
ask_text = st.text_input(
    "자연어 요청",
    placeholder=(
        "예: 지금 변경사항 보고 PR 초안 만들어줘 / 과제 요구사항 10개 점검해줘"
    ),
)
if st.button(
    "자연어로 실행", disabled=not api_key_exists or not ask_text.strip()
):
    command = classify_request(ask_text)
    with st.spinner(f"의도 분류: {COMMAND_HINTS[command]}"):
        try:
            st.session_state["last_output"] = run_ui_agent(command, args)
        except Exception as exc:
            st.session_state["last_output"] = (
                f"[ERROR] {git_ai.friendly_error(exc)}"
            )

st.subheader("출력")
st.code(
    st.session_state.get("last_output", "아직 실행 결과가 없습니다."),
    language="markdown",
)
