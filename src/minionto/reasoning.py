"""OWL 추론: 운영 데이터 → RDF → OWL-RL → 정의 클래스 소속

    운영 DB ──(매핑, 엔진 경유)──▶ RDF ──(+ TBox, OWL-RL)──▶ 정의 클래스 소속 (Inference)

엔진은 추론 결과(어떤 객체가 어떤 정의 클래스에 속하는지와 그 근거)까지만 만든다.
결과를 운영 데이터에 반영하는 일은 도메인 쪽에서, 시스템 실행자의 Action 으로 한다.
- 모순(Inference.errors)이 있으면 아무것도 반영하지 않는다.
- 해제는 완전한 그래프(Inference.complete)에서만. 열린 세계 가정에서 "추론되지 않음"은 "아님"이 아니다.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

import owlrl
from rdflib import OWL, RDF, Graph, Namespace, URIRef
from rdflib.collection import Collection

from .semantic import Mapping, export_rdf

ERR = Namespace("http://www.daml.org/2002/03/agents/agent-ont#")     # owlrl 이 모순을 남기는 어휘
SYSTEM = {"id": "reasoner", "role": "시스템", "type": "system"}


@dataclass
class Inference:
    source: str                                           # 추론에 쓴 모델 (근거 모델로 남는다)
    members: dict[URIRef, dict[str, list[str]]]          # 정의 클래스 → {객체 키: 근거 ID}
    errors: list[str]                                     # OWL-RL 이 찾은 모순
    triples: tuple[int, int]                              # (추론 전, 추론 후)
    seconds: float
    complete: bool                                        # 시스템 권한으로 전부 내보낸 그래프인가
    graph: Graph = field(repr=False, default=None)        # 추론 후 그래프 (질의용)

    def count(self) -> dict[URIRef, int]:
        return {c: len(v) for c, v in self.members.items()}


def _restrictions(owl: Graph, cls: URIRef) -> list[tuple[URIRef, URIRef]]:
    """정의 클래스의 someValuesFrom 조건 → [(속성, 채움 클래스)] — 근거를 찾는 데 쓴다"""
    out = []
    for eq in owl.objects(cls, OWL.equivalentClass):
        for lst in owl.objects(eq, OWL.intersectionOf):
            for part in Collection(owl, lst):
                p, f = owl.value(part, OWL.onProperty), owl.value(part, OWL.someValuesFrom)
                if p is not None and f is not None:
                    out.append((p, f))
    return out


def _pk(m: Mapping, object_type: str, node: URIRef) -> str | None:
    tpl = m.base + m.types[object_type].iri
    pattern = "^" + re.escape(tpl).replace(re.escape("{"), "{").replace(re.escape("}"), "}")
    pattern = re.sub(r"{\w+}", "([^/]+)", pattern) + "$"
    hit = re.match(pattern, str(node))
    return hit.group(1) if hit else None


def infer(client, m: Mapping, actor: dict | None = None, extra: Graph | None = None) -> Inference:
    """운영 데이터를 내보내 OWL-RL 로 추론하고, 매핑의 inferred 클래스마다 소속 객체와 근거를 구한다

    extra: 추론 전에 덧붙일 트리플 (예제·테스트에서 모순을 일부러 넣을 때)"""
    actor = actor or SYSTEM
    t0 = time.perf_counter()
    g = export_rdf(client, m, actor=actor)
    n0 = len(g)
    g += m.owl
    if extra is not None:
        g += extra
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics, axiomatic_triples=False, datatype_axioms=False).expand(g)
    errors = sorted(str(o) for s in g.subjects(RDF.type, ERR.ErrorMessage) for o in g.objects(s, ERR.error))
    members: dict[URIRef, dict[str, list[str]]] = {}
    for cls, spec in m.inferred.items():
        conds = _restrictions(m.owl, cls)
        found = {}
        for s in set(g.subjects(RDF.type, cls)):
            pk = _pk(m, spec["object_type"], s)
            if pk is None:
                continue
            found[pk] = sorted({str(o).rsplit("/", 1)[-1] for p, f in conds for o in g.objects(s, p)
                                if (o, RDF.type, f) in g})
        members[cls] = dict(sorted(found.items()))
    version = next((str(v) for v in m.owl.objects(None, OWL.versionInfo)), "")
    source = f"OWL-RL {m.name or 'mapping'} {version}".strip()
    return Inference(source, members, errors, (n0, len(g)), round(time.perf_counter() - t0, 2),
                     actor.get("type") == "system", g)


__all__ = ["Inference", "infer", "SYSTEM"]
