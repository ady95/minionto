"""YAML 파일 → Ontology 객체"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from .metamodel import Ontology


class OntologyLoadError(Exception):
    def __init__(self, path: Path, problems: list[str]):
        self.path, self.problems = path, problems
        super().__init__(f"{path}: 정의 오류 {len(problems)}건\n" + "\n".join(f"  - {p}" for p in problems))


def load(path: str | Path) -> Ontology:
    path = Path(path)
    try:
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f)
    except yaml.YAMLError as e:                              # YAML 문법 오류도 같은 형식으로 알린다
        mark = getattr(e, "problem_mark", None)
        where = f"{mark.line + 1}행 {mark.column + 1}열: " if mark else ""
        raise OntologyLoadError(path, [f"{where}YAML 문법 오류 — {getattr(e, 'problem', None) or e}"]) from None
    try:
        return Ontology.model_validate(raw)
    except ValidationError as e:
        problems = []
        for err in e.errors():
            loc = ".".join(str(x) for x in err["loc"])
            problems.append(f"{loc}: {err['msg']}")
        raise OntologyLoadError(path, problems) from None
