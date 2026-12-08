#!/usr/bin/env python3
"""Build docs/index.html, the catalog of this session setup, from the files that define it.

Usage: scripts/build-catalog.py [--check] [repo-root]

Inputs: skills-lock.json and each .claude/skills/*/SKILL.md (skills), scripts/setup-tools.sh
(pinned tools), the README tools table (run commands), .claude/settings.json (plugins) and
.mcp.json (MCP servers). --check exits 1 if docs/index.html differs from what would be built.
"""
import json
import re
import sys
from collections import defaultdict
from html import escape
from pathlib import Path


def description(skill_md: str) -> str:
    """The frontmatter description as one line ("" if absent). Handles plain, quoted and block scalars."""
    lines = skill_md.split("\n")
    if not lines or lines[0].strip() != "---":
        return ""
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            return ""
        m = re.match(r"description:\s*(.*)$", line)
        if not m:
            continue
        value = m.group(1).strip()
        if value[:1] in ("|", ">"):
            block = []
            for nxt in lines[i + 1:]:
                if nxt and not nxt[0].isspace():
                    break
                block.append(nxt.strip())
            return " ".join(b for b in block if b)
        if len(value) >= 2 and value[0] == value[-1] == '"':
            return re.sub(r'\\(["\\])', r"\1", value[1:-1])
        if len(value) >= 2 and value[0] == value[-1] == "'":
            return value[1:-1].replace("''", "'")
        return value
    return ""


def summary(text: str, limit: int = 150) -> str:
    """First sentence, cut at a word boundary when it runs past limit. Dashes become commas."""
    text = re.sub(r"\s*[—–]\s*", ", ", text)
    first = re.split(r"(?<=[.!?])\s", text, maxsplit=1)[0]
    if len(first) <= limit:
        return first
    return first[:limit].rsplit(" ", 1)[0].rstrip(",;:—-") + "…"


def pinned_tools(setup_sh: str) -> list[tuple[str, str, str]]:
    """(name, owner/repo, sha) for every entry of setup-tools.sh's REPO table, in file order."""
    return re.findall(r'^\s*\[([A-Za-z0-9-]+)\]="([^"@]+)@([0-9a-f]{40})"', setup_sh, re.M)


def run_commands(readme: str) -> dict[str, tuple[str, str]]:
    """owner/repo -> (display name, run cell) from the table under the README's "## 도구" heading."""
    section = re.search(r"^## 도구\b.*?(?=^## |\Z)", readme, re.M | re.S)
    rows = {}
    for name, repo, run in re.findall(r"^\| ([^|]+?) \| ([\w.-]+/[\w.-]+) \| (.+?) \|$",
                                      section.group(0) if section else "", re.M):
        if repo in rows:
            raise SystemExit(f"README tools table lists {repo} twice")
        rows[repo] = (name, run)
    return rows


def inline_code(cell: str) -> str:
    """Escape a README cell, keeping `code` spans as <code>."""
    parts = cell.split("`")
    return "".join(f"<code>{escape(p)}</code>" if i % 2 else escape(p) for i, p in enumerate(parts))


def gather(root: Path) -> dict:
    lock = json.loads((root / "skills-lock.json").read_text())["skills"]
    by_source = defaultdict(list)
    for name, entry in lock.items():
        md = root / ".claude" / "skills" / name.replace("::", "-") / "SKILL.md"
        text = md.read_text() if md.is_file() else ""
        by_source[entry["source"]].append((name, summary(description(text))))
    sources = sorted(by_source.items(), key=lambda kv: (-len(kv[1]), kv[0].lower()))

    readme = run_commands((root / "README.md").read_text())
    tools, missing = [], []
    for key, repo, sha in pinned_tools((root / "scripts" / "setup-tools.sh").read_text()):
        if repo not in readme:
            missing.append(f"{key} ({repo})")
            continue
        tools.append((readme[repo][0], repo, sha, readme[repo][1]))
    if missing:
        raise SystemExit("README tools table has no row for: " + ", ".join(missing))

    settings = json.loads((root / ".claude" / "settings.json").read_text())
    markets = {k: v["source"]["repo"] for k, v in settings.get("extraKnownMarketplaces", {}).items()}
    plugins = defaultdict(list)
    for key, on in settings.get("enabledPlugins", {}).items():
        if on:
            plugin, _, market = key.partition("@")
            plugins[market].append(plugin)
    mcp = json.loads((root / ".mcp.json").read_text()).get("mcpServers", {})
    return {"lock": lock, "sources": sources, "tools": tools, "markets": markets,
            "plugins": plugins, "mcp": mcp}


def render(d: dict) -> str:
    n_skills, n_tools = len(d["lock"]), len(d["tools"])
    n_repos = len({source for source, _ in d["sources"]} | {repo for _, repo, _, _ in d["tools"]})
    out = []
    w = out.append

    w(f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>brownbanana: 세션 구성 목록</title>
<meta name="description" content="이 저장소로 여는 Claude Code 세션에 들어 있는 스킬 {n_skills}개, 도구 {n_tools}개, 플러그인과 MCP 서버.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Host+Grotesk:wght@400;500&family=Atkinson+Hyperlegible+Mono:wght@400;500&family=Noto+Sans+KR:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="catalog.css">
</head>
<body>
<!-- 이 파일은 scripts/build-catalog.py가 만듭니다. 직접 고치지 말고 스크립트를 다시 돌리세요. -->
<a class="skip" href="#skills">본문으로 건너뛰기</a>
<header class="nav container">
  <a class="wordmark" href="#top">brownbanana</a>
  <nav aria-label="목차">
    <a href="#skills">스킬</a>
    <a href="#tools">도구</a>
    <a href="#plugins">플러그인</a>
    <a href="#architecture">구조</a>
    <a href="#security">보안</a>
  </nav>
</header>
<main id="top">
<section class="hero container">
  <div class="hero-copy">
    <h1>이 세션에 들어 있는 것</h1>
    <p class="lead">스킬과 도구, 플러그인을 출처와 고정 커밋까지 한 쪽에 모았습니다.</p>
    <div class="actions">
      <a class="btn btn--primary" href="#skills">스킬 목록 보기</a>
      <a class="btn" href="#architecture">구조도</a>
    </div>
  </div>
  <dl class="panels readings">
    <div><dt>스킬</dt><dd class="reading">{n_skills}</dd><dd class="from"><code>skills-lock.json</code></dd></div>
    <div><dt>도구</dt><dd class="reading">{n_tools}</dd><dd class="from"><code>scripts/setup-tools.sh</code></dd></div>
    <div><dt>출처 저장소</dt><dd class="reading">{n_repos}</dd><dd class="from">스킬 {len(d["sources"])}곳, 도구 {n_tools}곳{f", 겹침 {len(d['sources']) + n_tools - n_repos}곳" if len(d['sources']) + n_tools > n_repos else ""}</dd></div>
  </dl>
</section>
""")

    w(f"""<section id="skills" class="block container">
  <div class="block-head">
    <h2>스킬 {n_skills}개</h2>
    <p>출처 저장소별로 묶었습니다. 설명은 각 <code>SKILL.md</code>의 첫 문장입니다.</p>
  </div>
""")
    for source, skills in d["sources"]:
        w(f"""  <section class="source" aria-labelledby="src-{escape(source.replace('/', '-'))}">
    <div class="source-head">
      <h3 id="src-{escape(source.replace('/', '-'))}"><a href="https://github.com/{escape(source)}">{escape(source)}</a></h3>
      <p>{len(skills)}개</p>
    </div>
    <ul class="panels rows">
""")
        for name, desc in sorted(skills):
            w(f'      <li><code class="id">{escape(name)}</code><span>{escape(desc) or "설명 없음"}</span></li>\n')
        w("    </ul>\n  </section>\n")
    w("</section>\n")

    w(f"""<section id="tools" class="block container">
  <div class="block-head">
    <h2>도구 {n_tools}개</h2>
    <p><code>scripts/setup-tools.sh [이름]</code>로 받아 빌드합니다. 받은 폴더가 고정 커밋과 다르면 멈춥니다.</p>
  </div>
  <div class="table-wrap">
  <table>
    <thead><tr><th scope="col">도구</th><th scope="col">저장소</th><th scope="col">고정 커밋</th><th scope="col">실행</th></tr></thead>
    <tbody>
""")
    for name, repo, sha, run in d["tools"]:
        w(f'      <tr><th scope="row">{escape(name)}</th><td><a href="https://github.com/{escape(repo)}">{escape(repo)}</a></td>'
          f'<td><code class="sha" title="{sha}">{sha[:12]}</code></td><td>{inline_code(run)}</td></tr>\n')
    w("    </tbody>\n  </table>\n  </div>\n</section>\n")

    w("""<section id="plugins" class="block container">
  <div class="block-head">
    <h2>플러그인과 MCP 서버</h2>
    <p><code>.claude/settings.json</code>과 <code>.mcp.json</code>에서 켠 것만 적었습니다.</p>
  </div>
  <div class="panels split">
""")
    for market, names in d["plugins"].items():
        repo = d["markets"].get(market, market)
        w(f'    <div><h3><a href="https://github.com/{escape(repo)}">{escape(repo)}</a></h3><ul class="ids">'
          + "".join(f"<li><code>{escape(n)}</code></li>" for n in sorted(names)) + "</ul></div>\n")
    for name, spec in d["mcp"].items():
        cmd = " ".join([spec.get("command", "")] + spec.get("args", []))
        w(f'    <div><h3>MCP 서버</h3><ul class="ids"><li><code>{escape(name)}</code></li></ul>'
          f'<p>실행: <code>{escape(cmd)}</code></p></div>\n')
    w("  </div>\n</section>\n")

    w("""<section id="architecture" class="block container">
  <div class="block-head">
    <h2>구조</h2>
    <p>스킬은 잠금 파일로, 도구는 고정 커밋으로 들어옵니다. PR마다 둘 다 검사합니다.</p>
  </div>
  <iframe class="diagram" src="architecture.html" title="저장소 구조도"></iframe>
  <p class="note"><a href="architecture.html">구조도만 따로 열기</a></p>
</section>
<section id="security" class="block container">
  <div class="block-head">
    <h2>보안 검토</h2>
    <p>새로 들인 스킬을 읽고 고친 것과 남은 위험을 적었습니다.</p>
  </div>
  <ul class="panels rows">
    <li><code class="id">media-use</code><span>내부망 주소를 IPv6 안에 숨겨 받는 우회를 막고, 2000::/3 밖의 IPv6는 거부합니다.</span></li>
    <li><code class="id">settings.json</code><span>HyperFrames 원격 수집을 <code>HYPERFRAMES_NO_TELEMETRY</code>, <code>DO_NOT_TRACK</code>으로 끕니다.</span></li>
    <li><code class="id">setup-tools.sh</code><span>도구 저장소를 확인한 커밋에 고정합니다. 그 아래 npm, pip, cargo 의존성은 아직 읽지 않았습니다.</span></li>
    <li><code class="id">skills-lock.json</code><span>스킬을 갱신하면 위 수정이 덮일 수 있습니다. PR마다 잠금과 설치본을 맞춰 봅니다.</span></li>
  </ul>
  <p class="note"><a href="security/2026-12-08-third-party-skills-review.md">검토 문서 전체 읽기</a></p>
</section>
</main>
<footer class="footer container">
  <div>
    <p class="wordmark">brownbanana</p>
    <p>이 쪽은 <code>scripts/build-catalog.py</code>가 만듭니다.</p>
  </div>
  <div>
    <h2>정의 파일</h2>
    <ul>
      <li><a href="../skills-lock.json">skills-lock.json</a></li>
      <li><a href="../scripts/setup-tools.sh">scripts/setup-tools.sh</a></li>
      <li><a href="../.claude/settings.json">.claude/settings.json</a></li>
      <li><a href="../.mcp.json">.mcp.json</a></li>
    </ul>
  </div>
  <div>
    <h2>검사</h2>
    <ul>
      <li><a href="../scripts/check-skills.py">scripts/check-skills.py</a></li>
      <li><a href="../scripts/tests/">scripts/tests/</a></li>
      <li><a href="../.github/workflows/checks.yml">checks.yml</a></li>
    </ul>
  </div>
</footer>
</body>
</html>
""")
    return "".join(out)


def main() -> int:
    args = sys.argv[1:]
    check = "--check" in args
    args = [a for a in args if a != "--check"]
    root = Path(args[0] if args else Path(__file__).resolve().parent.parent)
    page = root / "docs" / "index.html"
    html = render(gather(root))
    if check:
        if not page.is_file() or page.read_text() != html:
            print("docs/index.html is stale: run scripts/build-catalog.py", file=sys.stderr)
            return 1
        print("ok: docs/index.html is current")
        return 0
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(html)
    print(f"wrote {page}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
