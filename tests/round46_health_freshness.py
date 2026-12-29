"""Health gate must fail when index.json updated is older than two collect intervals."""
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "collector"))
import collect as c  # noqa: E402

NOW = datetime(2026, 12, 29, 12, 0, 0, tzinfo=timezone.utc)


def health_doc():
    return {
        "status": "ok",
        "healthy": 1,
        "total": 1,
        "flagged": 0,
        "rejected": 0,
        "outlets": [{
            "outlet": "smh",
            "name": "The Sydney Morning Herald",
            "status": "ok",
            "healthy": True,
            "issues": [],
            "items": 10,
            "new": 1,
            "rejected": 0,
        }],
    }


def run(updated, now=NOW):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        health_path = root / "health.json"
        data_path = root / "index.json"
        health_path.write_text(json.dumps(health_doc()), encoding="utf-8")
        data_path.write_text(json.dumps({"updated": updated, "articles": [], "shards": []}), encoding="utf-8")
        return c.check_health_cli(health_path=health_path, data_path=data_path, now=now)


def main():
    fresh = (NOW - timedelta(minutes=25)).strftime("%Y-%m-%dT%H:%M:%SZ")
    boundary = (NOW - timedelta(minutes=60)).strftime("%Y-%m-%dT%H:%M:%SZ")
    stale = (NOW - timedelta(minutes=61)).strftime("%Y-%m-%dT%H:%M:%SZ")
    frozen = "2026-12-29T07:32:30Z"
    assert run(fresh) == 0, "fresh index must pass with healthy feeds"
    assert run(boundary) == 0, "exactly two collect intervals old is not stale yet"
    assert run(stale) == 1, "index older than 60 minutes must fail even when feeds are healthy"
    assert run(frozen) == 1, "frozen live index must exit non-zero"
    assert run("") == 1, "missing updated must fail"
    assert run("not-a-date") == 1, "invalid updated must fail"
    print("PASS round46 health freshness: frozen index exits non-zero")
    return 0


if __name__ == "__main__":
    sys.exit(main())
