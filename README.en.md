# AI-based Git Commit & PR Auto-Generator

A Python CLI tool that reads Git changes and generates commit messages and Pull Request drafts using the OpenAI/Gemini APIs.

## Installation

```bash
pip install -r requirements.txt
```

## Setting Environment Variables

Refer to `.env.example` and put your OpenAI API Key in the `.env` file.

```bash
OPENAI_API_KEY=YOUR_OPENAI_API_KEY_HERE
OPENAI_MODEL=gpt-4.1-mini
AI_PROVIDER=openai
```

You can also set it as a terminal environment variable.

```bash
export OPENAI_API_KEY="YOUR_KEY"
```

If you want to use the Gemini API, set it up as follows.

```bash
GEMINI_API_KEY=YOUR_GEMINI_API_KEY_HERE
GEMINI_MODEL=gemini-3.5-flash
```

## Usage

This tool must be run from the root of a project where Git has been initialized.

```bash
python main.py commit
```

```bash
python main.py pr
```

Option examples:

```bash
python main.py commit --provider openai --model gpt-4.1-mini --temperature 0.2 --max-tokens 800
python main.py pr --safe-mode --max-files 10 --max-diff-lines 200
python main.py commit --staged
python main.py checklist --staged --safe-mode
python main.py monitor --safe-mode
python main.py monitor --repo-path /Users/kangsikseo/p-a --safe-mode --github-prs
```

## Streamlit UI

Instead of terminal commands, you can also run it from a screen using buttons or a natural-language ask mode.

```bash
streamlit run app.py
```

UI features:

- Git status monitor
- Git diff monitor
- Commit message generation
- PR title/body generation
- Assignment requirement checklist generation
- Natural-language ask mode execution
- Automatic refresh of Git changes

## LangChain Agent Structure

`main.py` collects the results of `git status` and `git diff`, then passes them to the AI API. The OpenAI provider calls the Responses API once via REST, while the Gemini provider connects the `get_git_status` and `get_git_diff` tools to a LangChain agent to generate results.

Scope of operation:

```text
1. Collect git status results
2. Collect git diff results
3. Mask sensitive information and limit diff length when safe-mode is applied
4. Generate commit message/PR draft via the OpenAI Responses API or Gemini API
5. Print the result to the terminal
```

In line with the assignment's constraints, this tool does not perform `git push`, `git pull`, or call the GitHub PR creation API. The generated text is reviewed by the user and applied manually.

The `checklist` command checks and prints whether the assignment requirements are met, across 10 items.

## Git Monitor

The `monitor` command periodically checks for Git changes and automatically prints a summary of `git status` and `git diff`.

```bash
python main.py monitor --safe-mode
```

To watch a different repository, use `--repo-path`.

```bash
python main.py monitor --repo-path /Users/kangsikseo/p-a --safe-mode
```

To also see the list of GitHub PRs, you need to be logged in via `gh` or have `GITHUB_TOKEN`/`GH_TOKEN` set in `.env`.

```bash
python main.py monitor --repo-path /Users/kangsikseo/p-a --safe-mode --github-prs
```

Note: `git push` itself is not a local file change, so it is not shown as a new change in `git status`/`git diff`. To confirm PR creation/status changes, use the `--github-prs` option to look up the GitHub PR list.

To check just once:

```bash
python main.py monitor --once --safe-mode
```

To also generate an AI commit message draft when a change is detected:

```bash
python main.py monitor --ai --safe-mode
```

The assignment's required functionality is not real-time monitoring, but collecting `git status`/`git diff` and printing the AI result in the `commit`/`pr` commands. `monitor` is an extended feature meant to demonstrate the operating flow during peer review.

## Example Output

Commit message:

```text
--- Commit Message ---
feat: Git diff 기반 커밋 메시지 자동 생성 추가

- git status와 git diff 결과를 수집하는 CLI 로직 추가
- Gemini API 요청 파라미터를 옵션으로 제어하도록 구현
----------------------
```

PR draft:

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

## Safe Mode

Using `--safe-mode` masks sensitive information that may be included in the diff and limits the amount of data sent.

- Masks strings resembling API keys, tokens, secrets, and passwords
- Masks email addresses
- Default maximum number of files: 10
- Default maximum diff lines: 200

```bash
python main.py pr --safe-mode
```

The AI APIs may incur costs depending on the number of requests and token usage. The OpenAI provider uses one API call per `commit`/`pr` command invocation. Limiting the amount of diff sent, e.g. with `--safe-mode --max-diff-lines 200`, can reduce both cost and the risk of exposing sensitive information.
