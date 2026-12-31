"""Replay CAC-E01 with an explicit, isolated, user-supplied model adapter."""
import argparse
import json
import subprocess
import tempfile
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import evaluate as ev


def save(path, obj):
    with path.open("x", encoding="utf8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def run_case(row, command, out):
    answers = []
    for step in range(1, 2 + int("follow" in ev.CASES[row["case"]])):
        text = ev.prompt(row["case"], row["arm"], answers[-1] if answers else None)
        request = dict(prompt=text, schema=ev.SCHEMA, model=ev.PLAN["model"], effort=ev.PLAN["effort"])
        record = dict(prompt_sha256=ev.digest(text.encode()), attempts=[])
        for attempt in range(1 + ev.PLAN["infra_retries"]):
            with tempfile.TemporaryDirectory() as cwd:
                start = time.monotonic()
                try:
                    result = subprocess.run(command, input=json.dumps(request, ensure_ascii=False).encode(),
                                            cwd=cwd, capture_output=True, timeout=ev.PLAN["timeout_seconds"])
                except subprocess.TimeoutExpired:
                    record["attempts"].append({"timeout": True})
                    break
            info = dict(exit=result.returncode, elapsed=round(time.monotonic()-start, 3))
            record["attempts"].append(info)
            if result.returncode == 75:  # Adapter certifies no completed inference.
                if not attempt:
                    time.sleep(3)
                continue
            if result.returncode:
                raise RuntimeError("Adapter stopped. Check isolation, quota and adapter configuration.")
            response = json.loads(result.stdout)
            if response.get("tool_calls") != 0 or response.get("isolated") is not True:
                raise RuntimeError("Isolation not verified")
            info["usage"] = response.get("usage", {})
            answer = response.get("answer")
            if (isinstance(answer, dict) and set(answer) == set(ev.SCHEMA["required"])
                    and all(isinstance(x, str) for x in answer.values())):
                answers.append(answer)
                record["answer"] = answer
            else:
                record["invalid"] = True
            break
        save(out / f"{row['blind']}-{step}.json", record)
        if "answer" not in record:
            break
    return dict(blind=row["blind"], case=row["case"], outputs=answers)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("adapter", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.adapter[1:] if args.adapter[:1] == ["--"] else args.adapter
    if not command or not Path(command[0]).is_absolute():
        parser.error("Specify the adapter's absolute executable path after --")
    out = args.out.resolve()
    if out.is_relative_to(ev.BASE) or out.exists():
        parser.error("Output must be a new folder outside the repository")
    if ev.frozen() != ev.study("freeze")["sha256"]:
        raise ValueError("Frozen study has changed")
    out.mkdir(parents=True)
    rows = []
    jobs = ev.order()
    workers = ev.PLAN["parallel"]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i in range(0, len(jobs), workers):
            futures = [pool.submit(run_case, r, command, out) for r in jobs[i:i+workers]]
            rows.extend(f.result() for f in futures)
    rows.sort(key=lambda r: r["blind"])
    save(out / "blinded.json", rows)
    save(out / "masked_scores.json", ev.score(rows, {r["id"]: r["keys"] for r in ev.study("keys")}))
    print("Complete. Review masked evidence before decoding the groups.")


if __name__ == "__main__":
    main()
