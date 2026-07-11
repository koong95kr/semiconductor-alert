"""
온톨로지 엣지(관계) 자동 제안 파이프라인
기존 노드들 사이에 새 인과관계를 기사 텍스트에서 추론해 제안한다.
ANTHROPIC_API_KEY가 있으면 Claude로 추론하고, 없으면 노드 타입 기반 규칙으로 대체한다.
"""

import json
import hashlib
from itertools import combinations
from typing import List, Dict, Optional
from datetime import datetime
from anthropic import Anthropic

from semiconductor_ontology import SemiconductorOntology

VALID_RELATIONS = [
    "may_trigger",
    "demand_driver_of",
    "negative_pressure_on",
    "positive_pressure_on",
    "supplies_from",
    "competes_with",
    "threatens_demand",
    "enables",
]

SUPPLY_CHAIN_TYPES = {"memory", "foundry", "fabless", "equipment", "neocloudcompute"}


class EdgeProposalPipeline:
    """기존 노드 사이의 새 관계(엣지)를 추론해 제안 큐에 쌓는다 (Claude 또는 규칙 기반)"""

    def __init__(self, ontology: SemiconductorOntology, api_key: Optional[str] = None):
        self.ontology = ontology
        try:
            self.client = Anthropic(api_key=api_key) if api_key else None
        except Exception:
            self.client = None

        self.proposal_queue: List[Dict] = []
        self.load_proposals_from_file()

    def load_proposals_from_file(self):
        try:
            with open("data/edge_proposals.json", "r", encoding="utf-8") as f:
                self.proposal_queue = json.load(f)
        except FileNotFoundError:
            self.proposal_queue = []

    def save_proposals_to_file(self):
        with open("data/edge_proposals.json", "w", encoding="utf-8") as f:
            json.dump(self.proposal_queue, f, ensure_ascii=False, indent=2)

    def is_available(self) -> bool:
        return self.client is not None

    def suggest_edges(self, article_title: str, article_summary: str,
                       detected_node_ids: List[str], article_url: str = "") -> Dict:
        """
        기사 텍스트와 이미 감지된 노드들을 바탕으로 새 엣지를 제안받는다.
        Claude API 키가 있으면 Claude로, 없으면 노드 타입 기반 규칙으로 추론한다.

        Returns:
            {'status': 'ok'|'error', 'added': N, 'message': str}
        """
        if not detected_node_ids:
            return {"status": "ok", "added": 0, "message": "감지된 노드가 없어 제안할 대상이 없습니다."}

        if self.client:
            return self._suggest_edges_llm(article_title, article_summary, detected_node_ids, article_url)
        return self._suggest_edges_rule_based(article_title, article_summary, detected_node_ids, article_url)

    def _suggest_edges_llm(self, article_title: str, article_summary: str,
                            detected_node_ids: List[str], article_url: str = "") -> Dict:
        """Claude API로 새 엣지를 추론한다."""

        detected_catalog = [
            {"id": nid, "name": self.ontology.get_node_info(nid).get("name", nid),
             "type": self.ontology.get_node_info(nid).get("type", "")}
            for nid in detected_node_ids
        ]

        # 감지된 노드와 이미 연결된 이웃 노드까지 후보에 포함 (엣지가 완전히 동떨어지지 않도록)
        neighbor_ids = set(detected_node_ids)
        for nid in detected_node_ids:
            if nid in self.ontology.graph:
                neighbor_ids.update(self.ontology.graph.successors(nid))
                neighbor_ids.update(self.ontology.graph.predecessors(nid))

        candidate_catalog = [
            {"id": nid, "name": self.ontology.get_node_info(nid).get("name", nid),
             "type": self.ontology.get_node_info(nid).get("type", "")}
            for nid in neighbor_ids
        ]

        prompt = f"""당신은 반도체 산업 온톨로지 그래프를 관리하는 애널리스트입니다.

다음 뉴스 기사를 분석해서, 이미 등록된 노드들 사이에 새로 추가할 만한 인과관계(엣지)를 제안해주세요.

제목: {article_title}
요약: {article_summary[:600]}

기사에서 감지된 노드:
{json.dumps(detected_catalog, ensure_ascii=False)}

참고용 후보 노드 목록 (감지된 노드 + 그 이웃, source/target은 반드시 이 목록의 id만 사용):
{json.dumps(candidate_catalog, ensure_ascii=False)}

사용 가능한 relation 종류: {', '.join(VALID_RELATIONS)}

지침:
- source, target은 반드시 위 후보 노드 목록의 "id" 값만 사용하세요 (새 이름 만들지 마세요).
- 기사 내용상 명확한 인과관계가 없으면 빈 배열을 반환하세요.
- 최대 3개까지만 제안하세요.
- weight는 0.0~1.0 사이 (관계 강도).
- reasoning은 한국어로 1문장, 왜 이 관계를 제안하는지.

다음 JSON 배열 형식으로만 응답하세요:
[{{"source": "node_id", "target": "node_id", "relation": "relation_type", "weight": 0.5, "reasoning": "설명"}}]

관계가 없으면 빈 배열 []만 응답하세요."""

        try:
            message = self.client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=512,
                messages=[{"role": "user", "content": prompt}],
            )
            response_text = message.content[0].text.strip()
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()

            suggestions = json.loads(response_text)
        except Exception as e:
            return {"status": "error", "added": 0, "message": f"Claude 응답 처리 오류: {e}"}

        valid_ids = {c["id"] for c in candidate_catalog}
        existing_edges = {
            (e["source"], e["target"], e["relation"])
            for e in self._load_ontology_edges()
        }
        already_proposed = {
            (p["source"], p["target"], p["relation"])
            for p in self.proposal_queue if p["status"] == "pending"
        }

        added = 0
        for s in suggestions:
            source, target = s.get("source"), s.get("target")
            relation = s.get("relation")
            if source not in valid_ids or target not in valid_ids:
                continue
            if relation not in VALID_RELATIONS:
                continue
            key = (source, target, relation)
            if key in existing_edges or key in already_proposed:
                continue

            proposal_id = hashlib.md5(f"{source}_{target}_{relation}_{article_url}".encode()).hexdigest()
            self.proposal_queue.append({
                "id": proposal_id,
                "source": source,
                "target": target,
                "relation": relation,
                "weight": float(s.get("weight", 0.5)),
                "reasoning": s.get("reasoning", ""),
                "source_article": {"title": article_title, "url": article_url},
                "timestamp": datetime.now().isoformat(),
                "status": "pending",
            })
            already_proposed.add(key)
            added += 1

        self.save_proposals_to_file()
        return {"status": "ok", "added": added, "message": f"{added}개 관계 제안 생성"}

    def _suggest_edges_rule_based(self, article_title: str, article_summary: str,
                                   detected_node_ids: List[str], article_url: str = "") -> Dict:
        """
        API 키 없이 동작하는 규칙 기반 대체 로직.
        기사에 함께 언급된 노드 쌍마다, 노드 타입 조합에 따라 온톨로지에 이미 쓰인
        패턴(개념→기업, 인물→기업, 하이퍼스케일러→공급망 등)을 적용해 관계를 추정한다.
        정확도는 Claude 기반보다 낮으므로 사용자 검증을 거쳐야 한다.
        """
        if len(detected_node_ids) < 2:
            return {"status": "ok", "added": 0, "message": "감지된 노드가 2개 미만이라 관계를 추정할 수 없습니다."}

        nodes = [
            {"id": nid, "name": self.ontology.get_node_info(nid).get("name", nid),
             "type": self.ontology.get_node_info(nid).get("type", "")}
            for nid in detected_node_ids
        ]

        existing_edges = {
            (e["source"], e["target"], e["relation"])
            for e in self._load_ontology_edges()
        }
        already_proposed = {
            (p["source"], p["target"], p["relation"])
            for p in self.proposal_queue if p["status"] == "pending"
        }

        added = 0
        for a, b in combinations(nodes, 2):
            edge = self._infer_rule_based_edge(a, b)
            if not edge:
                continue

            key = (edge["source"], edge["target"], edge["relation"])
            if key in existing_edges or key in already_proposed:
                continue

            proposal_id = hashlib.md5(
                f"{edge['source']}_{edge['target']}_{edge['relation']}_{article_url}".encode()
            ).hexdigest()
            self.proposal_queue.append({
                "id": proposal_id,
                "source": edge["source"],
                "target": edge["target"],
                "relation": edge["relation"],
                "weight": edge["weight"],
                "reasoning": edge["reasoning"] + " (규칙 기반 추정 — 검증 필요)",
                "source_article": {"title": article_title, "url": article_url},
                "timestamp": datetime.now().isoformat(),
                "status": "pending",
            })
            already_proposed.add(key)
            added += 1

        self.save_proposals_to_file()
        return {"status": "ok", "added": added, "message": f"{added}개 관계 제안 생성 (규칙 기반)"}

    @staticmethod
    def _infer_rule_based_edge(a: Dict, b: Dict) -> Optional[Dict]:
        """두 노드의 타입 조합을 보고 온톨로지에 이미 쓰인 관계 패턴을 적용한다."""
        ta, tb = a["type"], b["type"]

        if ta == "concept" and tb != "concept":
            return {"source": a["id"], "target": b["id"], "relation": "may_trigger", "weight": 0.4,
                    "reasoning": f"{a['name']}과(와) {b['name']}이(가) 같은 기사에 함께 언급됨"}
        if tb == "concept" and ta != "concept":
            return {"source": b["id"], "target": a["id"], "relation": "may_trigger", "weight": 0.4,
                    "reasoning": f"{b['name']}과(와) {a['name']}이(가) 같은 기사에 함께 언급됨"}

        if ta == "person" and tb != "person":
            return {"source": a["id"], "target": b["id"], "relation": "speaks_for", "weight": 0.5,
                    "reasoning": f"{a['name']}이(가) {b['name']} 관련 기사에서 함께 언급됨"}
        if tb == "person" and ta != "person":
            return {"source": b["id"], "target": a["id"], "relation": "speaks_for", "weight": 0.5,
                    "reasoning": f"{b['name']}이(가) {a['name']} 관련 기사에서 함께 언급됨"}

        if ta == "market_index" and tb != "market_index":
            return {"source": b["id"], "target": a["id"], "relation": "positive_pressure_on", "weight": 0.3,
                    "reasoning": f"{b['name']} 관련 기사가 {a['name']}와 함께 언급됨"}
        if tb == "market_index" and ta != "market_index":
            return {"source": a["id"], "target": b["id"], "relation": "positive_pressure_on", "weight": 0.3,
                    "reasoning": f"{a['name']} 관련 기사가 {b['name']}와 함께 언급됨"}

        if ta == "hyperscaler" and tb in SUPPLY_CHAIN_TYPES:
            return {"source": a["id"], "target": b["id"], "relation": "demand_driver_of", "weight": 0.4,
                    "reasoning": f"{a['name']}(하이퍼스케일러)의 수요가 {b['name']}에 영향을 줄 수 있음"}
        if tb == "hyperscaler" and ta in SUPPLY_CHAIN_TYPES:
            return {"source": b["id"], "target": a["id"], "relation": "demand_driver_of", "weight": 0.4,
                    "reasoning": f"{b['name']}(하이퍼스케일러)의 수요가 {a['name']}에 영향을 줄 수 있음"}

        if ta == tb and ta in SUPPLY_CHAIN_TYPES | {"hyperscaler"}:
            return {"source": a["id"], "target": b["id"], "relation": "competes_with", "weight": 0.35,
                    "reasoning": f"같은 업종({ta})인 {a['name']}과(와) {b['name']}이(가) 함께 언급됨"}

        return {"source": a["id"], "target": b["id"], "relation": "may_trigger", "weight": 0.3,
                "reasoning": f"{a['name']}과(와) {b['name']}이(가) 같은 기사에서 함께 언급됨 (관계 성격 불명확)"}

    def _load_ontology_edges(self) -> List[Dict]:
        with open("data/ontology.json", "r", encoding="utf-8") as f:
            return json.load(f)["edges"]

    def get_pending_proposals(self) -> List[Dict]:
        return [p for p in self.proposal_queue if p["status"] == "pending"]

    def approve_proposal(self, proposal_id: str) -> Dict:
        proposal = next((p for p in self.proposal_queue if p["id"] == proposal_id), None)
        if not proposal:
            return {"status": "error", "message": "제안을 찾을 수 없습니다"}

        with open("data/ontology.json", "r", encoding="utf-8") as f:
            data = json.load(f)

        data["edges"].append({
            "source": proposal["source"],
            "target": proposal["target"],
            "relation": proposal["relation"],
            "weight": proposal["weight"],
            "reasoning": proposal.get("reasoning", ""),
        })

        with open("data/ontology.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        proposal["status"] = "approved"
        proposal["approved_at"] = datetime.now().isoformat()
        self.save_proposals_to_file()

        return {"status": "success", "message": "엣지가 온톨로지에 추가되었습니다."}

    def reject_proposal(self, proposal_id: str, reason: str = "") -> Dict:
        proposal = next((p for p in self.proposal_queue if p["id"] == proposal_id), None)
        if not proposal:
            return {"status": "error", "message": "제안을 찾을 수 없습니다"}

        proposal["status"] = "rejected"
        proposal["rejected_at"] = datetime.now().isoformat()
        proposal["rejection_reason"] = reason
        self.save_proposals_to_file()

        return {"status": "success", "message": "제안이 거부되었습니다."}
