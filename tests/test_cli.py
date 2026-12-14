"""명령줄 도구: --json 출력과 종료 코드"""

from __future__ import annotations

import json

from conftest import LIBRARY, TODAY

from minionto.cli import main

Y = str(LIBRARY)


def run(capsys, *argv) -> tuple[int, object]:
    code = main(list(argv))
    return code, json.loads(capsys.readouterr().out)


def test_validate_json(db_url, capsys, tmp_path):
    code, out = run(capsys, "validate", Y, "--db", "--json")
    assert code == 0 and out == {"ok": True, "name": "library", "version": "0.2.0", "db_checked": True, "issues": []}
    bad = tmp_path / "ontology.yaml"
    bad.write_text(LIBRARY.read_text(encoding="utf-8").replace("target: Book", "target: Bok", 1), encoding="utf-8")
    code, out = run(capsys, "validate", str(bad), "--json")
    assert code == 1 and out["ok"] is False
    assert any(i["level"] == "error" and "Bok" in i["message"] for i in out["issues"])
    bad.write_text("ontology: [", encoding="utf-8")
    code, out = run(capsys, "validate", str(bad), "--json")
    assert code == 1 and out["stage"] == "syntax"


def test_describe_and_query_json(db_url, capsys):
    code, out = run(capsys, "describe", Y, "--db", "--json")
    assert code == 0 and out["object_types"]["Book"]["rows"] == 8 and "lend_book" in out["object_types"]["Book"]["actions"]
    assert out["actions"]["lend_book"]["approval"] is True and out["object_types"]["Member"]["links"]["loans"]["many"]
    code, out = run(capsys, "query", Y, "Book", "-w", "status=대출가능", "--order", "book_id", "--json")
    assert code == 0 and out["total"] == len(out["rows"]) and out["rows"][0]["status"] == "대출가능"
    code, out = run(capsys, "query", Y, "Book", "-w", "nope=1", "--json")
    assert code == 1 and out["ok"] is False


def test_run_and_available_json(db_url, capsys):
    actor = "U001,사서,human"
    code, out = run(capsys, "run", Y, "lend_book", "B002", "--actor", actor, "-a", "member=M001", "--today", TODAY, "--json")
    assert code == 0 and out["status"] == "completed" and out["dry_run"] is True and len(out["changes"]) == 2
    code, out = run(capsys, "available", Y, "Book", "B002", "--actor", actor, "--today", TODAY, "--json")
    assert code == 0 and {a["action"]: a["status"] for a in out["actions"]}["lend_book"] == "needs_input"   # 미리보기는 바꾸지 않았다
    code, out = run(capsys, "run", Y, "lend_book", "B001", "--actor", actor, "-a", "member=M001", "--today", TODAY, "--json")
    assert code == 1 and out["status"] == "rejected"
    code, out = run(capsys, "approvals", "list", Y, "--json")
    assert code == 0 and out == []
