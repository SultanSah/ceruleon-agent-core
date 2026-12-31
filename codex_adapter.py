"""Example CLI adapter. Use only with an already isolated, authenticated profile."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    if os.getenv("CAC_ISOLATED") != "1" or not os.getenv("CODEX_HOME"):
        sys.exit("Use a separate profile, check its isolation first and set CAC_ISOLATED=1.")
    home = Path(os.environ["CODEX_HOME"]).resolve()
    if not home.is_dir() or any((home/n).exists() for n in
                                ("config.toml","AGENTS.md","AGENTS.override.md","memories","skills")):
        sys.exit("Expected a dedicated clean profile without custom instructions or skills")
    if any((p/"SKILL.md").exists() for p in (Path.home()/".agents"/"skills").glob("*")):
        sys.exit("Run in a clean user environment")
    cli = shutil.which("codex")
    if not cli:
        sys.exit("CLI not found")
    flags = []
    for feature in ("plugins","apps","hooks","shell_tool","multi_agent","multi_agent_v2",
                    "unified_exec","shell_snapshot"):
        flags.extend(["--disable",feature])
    flags.extend(["-c","project_doc_max_bytes=0","-c","skills.bundled.enabled=false","-c","notify=[]"])
    req = json.load(sys.stdin.buffer)
    Path("answer.json").write_text(json.dumps(req["schema"]),encoding="utf8")
    args = [cli,"exec","--json","--ephemeral","--ignore-user-config","--no-read-memories",
            "--no-subagents","--sandbox","read-only","--web-search","disabled","--skip-git-repo-check",
            "--effort",req["effort"],"--model",req["model"],*flags,"--output-schema","answer.json","-"]
    try:
        r = subprocess.run(args,input=req["prompt"].encode(),capture_output=True,timeout=115)
    except subprocess.TimeoutExpired:
        sys.exit("Local adapter timeout")
    messages, usage = [], None
    for line in r.stdout.splitlines():
        event = json.loads(line)
        item = event.get("item",{})
        kind = item.get("type")
        if kind and kind not in ("agent_message","reasoning"):
            sys.exit("Unexpected tool action")
        if event["type"] == "turn.completed":
            usage = event.get("usage")
        if event["type"] == "item.completed" and kind=="agent_message":
            messages.append(item["text"])
    if r.returncode or not messages or usage is None:
        sys.exit("Provider or transport error. Inspect the environment before trying again.")
    try:
        answer = json.loads(messages[-1])
    except ValueError:
        answer = None
    print(json.dumps(dict(answer=answer,usage=usage,tool_calls=0,isolated=True)))


if __name__ == "__main__":
    main()
