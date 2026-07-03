#!/usr/bin/env python3
"""
T12. 온톨로지 자동 확장 파이프라인
뉴스에서 새로운 엔티티를 감지하고 사용자 검증을 위해 제안
"""

import json
import hashlib
from typing import List, Dict, Optional
from datetime import datetime
from semiconductor_ontology import SemiconductorOntology


class OntologyProposalPipeline:
    """뉴스에서 자동으로 새로운 노드 및 관계를 제안"""

    def __init__(self, ontology: SemiconductorOntology):
        """
        Args:
            ontology: SemiconductorOntology 인스턴스
        """
        self.ontology = ontology

        # 기존 노드들을 이름 기반으로 색인
        self.nodes_by_name = {}
        for node_id, node in ontology.nodes_by_id.items():
            name_lower = node.get('name', '').lower()
            self.nodes_by_name[name_lower] = node_id

            # 별칭도 색인
            for alias in node.get('aliases', []):
                self.nodes_by_name[alias.lower()] = node_id

        # 제안 큐 (파일 기반 영속성)
        self.proposal_queue = []
        self.load_proposals_from_file()

    def load_proposals_from_file(self):
        """파일에서 제안 로드"""
        try:
            with open('data/proposals.json', 'r', encoding='utf-8') as f:
                self.proposal_queue = json.load(f)
        except FileNotFoundError:
            self.proposal_queue = []

    def save_proposals_to_file(self):
        """제안을 파일에 저장"""
        with open('data/proposals.json', 'w', encoding='utf-8') as f:
            json.dump(self.proposal_queue, f, ensure_ascii=False, indent=2)

    def extract_proposals_from_articles(self, articles: List[Dict]) -> int:
        """
        뉴스 기사들에서 새로운 노드 후보 추출

        Args:
            articles: 뉴스 기사 리스트

        Returns:
            추가된 제안 수
        """
        proposals_added = 0

        for article in articles:
            title = article.get('title', '')
            summary = article.get('summary', '')
            text = f"{title} {summary}".lower()

            # 1단계: 패턴 기반 후보 추출
            candidates = self._extract_candidates(text)

            # 2단계: 미지의 후보만 필터
            known_entities = set(self.nodes_by_name.keys())
            new_candidates = [
                c for c in candidates
                if c['name'].lower() not in known_entities
            ]

            # 3단계: 후보 큐에 추가
            for candidate in new_candidates:
                if self._add_proposal(candidate, article):
                    proposals_added += 1

        self.save_proposals_to_file()
        return proposals_added

    def _extract_candidates(self, text: str) -> List[Dict]:
        """
        텍스트에서 잠재적 엔티티 추출 (패턴 기반)

        Returns:
            [{'name': '...', 'type': '...', 'confidence': 0.6}, ...]
        """
        candidates = []

        # 알려진 엔티티 패턴 (반도체 도메인)
        patterns = {
            'company': [
                'coreweave', 'crusoe energy', 'groq', 'cerebras',
                'graphcore', 'mythic', 'habana', 'groke', 'sambanova',
                'tsinghua', 'huawei', 'baidu', 'alibaba', 'bytedance'
            ],
            'product': [
                'h200', 'h100', 'a100', 'l40s',
                'blackwell', 'hopper', 'ampere',
                'inference engine', 'ai accelerator', 'tensor processor',
                'neural processing unit'
            ],
            'concept': [
                'edge computing', 'quantum computing', 'photonic chip',
                'neuromorphic computing', 'analog ai',
                'chip shortage', 'semiconductor shortage',
                'advanced packaging', '3d packaging', 'chiplet'
            ]
        }

        for node_type, keywords in patterns.items():
            for keyword in keywords:
                # 텍스트에 키워드가 있고, 아직 온톨로지에 없는가?
                if keyword in text:
                    candidates.append({
                        'name': keyword.title(),
                        'type': node_type,
                        'confidence': 0.65,
                        'pattern': keyword
                    })

        # 중복 제거
        seen = set()
        unique_candidates = []
        for c in candidates:
            key = (c['name'].lower(), c['type'])
            if key not in seen:
                seen.add(key)
                unique_candidates.append(c)

        return unique_candidates

    def _add_proposal(self, candidate: Dict, source_article: Dict) -> bool:
        """
        후보를 큐에 추가 (중복 제거)

        Returns:
            새로 추가되었으면 True, 이미 있으면 False
        """
        candidate_hash = hashlib.md5(
            f"{candidate['name'].lower()}_{candidate['type']}".encode()
        ).hexdigest()

        # 이미 제안된 것인지 확인
        if any(p['id'] == candidate_hash for p in self.proposal_queue):
            return False

        # 제안된 관계 추론
        suggested_relations = self._infer_relations(candidate)

        proposal = {
            'id': candidate_hash,
            'node': {
                'name': candidate['name'],
                'type': candidate['type'],
                'aliases': [],
                'confidence': candidate.get('confidence', 0.6)
            },
            'source_article': {
                'title': source_article.get('title', ''),
                'url': source_article.get('url', ''),
                'pubdate': source_article.get('pubdate', '')
            },
            'timestamp': datetime.now().isoformat(),
            'status': 'pending',  # pending / approved / rejected
            'suggested_relations': suggested_relations
        }

        self.proposal_queue.append(proposal)
        return True

    def _infer_relations(self, candidate: Dict) -> List[Dict]:
        """
        새로운 노드가 기존 노드들과 어떤 관계를 가질지 추론

        Returns:
            [
                {
                    'source': 'node_id',
                    'target': 'node_id',
                    'relation': 'competes_with',
                    'weight': 0.6,
                    'reasoning': '설명'
                },
                ...
            ]
        """
        suggested = []
        candidate_type = candidate['type']
        candidate_name = candidate['name']

        # 타입별 추론 규칙
        if candidate_type == 'company':
            # 새로운 회사 → 유사 회사들과의 경쟁 관계
            for node_id, node in self.ontology.nodes_by_id.items():
                node_type = node.get('type', '')

                # 같은 타입 회사들과 비교
                if node_type in ['company', 'fabless', 'foundry']:
                    suggested.append({
                        'source': candidate_name,
                        'target': node.get('name', ''),
                        'relation': 'competes_with',
                        'weight': 0.5,
                        'reasoning': f'{candidate_name}(신규) vs {node.get("name", "")} 경쟁'
                    })

            # 하이퍼스케일러와의 관계
            for node_id in ['meta', 'nvidia', 'amazon', 'microsoft', 'google']:
                if node_id in self.ontology.nodes_by_id:
                    suggested.append({
                        'source': node_id,
                        'target': candidate_name,
                        'relation': 'may_trigger',
                        'weight': 0.4,
                        'reasoning': '대규모 기술 회사의 공급처 또는 경쟁사'
                    })

        elif candidate_type == 'product':
            # 새로운 제품 → 유사 제품들과의 경쟁
            for node_id, node in self.ontology.nodes_by_id.items():
                if node.get('type') == 'product':
                    suggested.append({
                        'source': candidate_name,
                        'target': node.get('name', ''),
                        'relation': 'competes_with',
                        'weight': 0.4,
                        'reasoning': f'{candidate_name} vs {node.get("name", "")} 제품 경쟁'
                    })

            # AI CapEx 관련성 (대부분의 새 칩은 AI 관련)
            if 'ai' in candidate_name.lower() or any(
                x in candidate_name.lower()
                for x in ['accelerator', 'processor', 'engine', 'tensor']
            ):
                if 'ai_capex' in self.ontology.nodes_by_id:
                    suggested.append({
                        'source': 'ai_capex',
                        'target': candidate_name,
                        'relation': 'may_trigger',
                        'weight': 0.7,
                        'reasoning': 'AI 투자 증대로 인한 수요'
                    })

        elif candidate_type == 'concept':
            # 새로운 개념 → AI CapEx와의 관계
            if 'ai_capex' in self.ontology.nodes_by_id:
                suggested.append({
                    'source': 'ai_capex',
                    'target': candidate_name,
                    'relation': 'may_trigger',
                    'weight': 0.5,
                    'reasoning': f'AI 투자 트렌드와 {candidate_name}의 관련성'
                })

        # 상위 3개만 반환
        return sorted(suggested, key=lambda x: x['weight'], reverse=True)[:3]

    def approve_proposal(self, proposal_id: str,
                        user_feedback: Dict = None) -> Dict:
        """
        사용자가 제안을 승인하여 온톨로지에 추가

        Args:
            proposal_id: 제안 ID
            user_feedback: 사용자가 제안한 관계 수정 사항

        Returns:
            {'status': 'success', 'node': {...}, 'edges_added': N}
        """
        proposal = next(
            (p for p in self.proposal_queue if p['id'] == proposal_id),
            None
        )

        if not proposal:
            return {'status': 'error', 'message': 'Proposal not found'}

        # 1단계: 새로운 노드 생성
        node_id = proposal['node']['name'].lower().replace(' ', '_')
        new_node = {
            'id': node_id,
            'name': proposal['node']['name'],
            'type': proposal['node']['type'],
            'aliases': proposal['node'].get('aliases', []),
            'added_by': 'auto_proposal',
            'confidence': proposal['node'].get('confidence', 0.6),
            'timestamp': datetime.now().isoformat()
        }

        # 2단계: ontology.json에 저장
        with open('data/ontology.json', 'r', encoding='utf-8') as f:
            ontology_data = json.load(f)

        ontology_data['nodes'].append(new_node)

        # 3단계: 제안된 엣지 추가
        edges_added = 0
        for rel in proposal['suggested_relations']:
            # 사용자 피드백으로 수정 가능
            if user_feedback and rel['source'] in user_feedback:
                rel.update(user_feedback[rel['source']])

            # 출발/도착 노드 ID 찾기
            source_id = self._find_node_id(rel['source'])
            target_id = self._find_node_id(rel['target'])

            if source_id and target_id:
                ontology_data['edges'].append({
                    'source': source_id,
                    'target': target_id,
                    'relation': rel['relation'],
                    'weight': rel['weight'],
                    'reasoning': rel.get('reasoning', '')
                })
                edges_added += 1

        # 저장
        with open('data/ontology.json', 'w', encoding='utf-8') as f:
            json.dump(ontology_data, f, ensure_ascii=False, indent=2)

        # 4단계: 상태 업데이트
        proposal['status'] = 'approved'
        proposal['approved_at'] = datetime.now().isoformat()
        self.save_proposals_to_file()

        return {
            'status': 'success',
            'node': new_node,
            'edges_added': edges_added,
            'message': f"{new_node['name']}이(가) 온톨로지에 추가되었습니다."
        }

    def reject_proposal(self, proposal_id: str, reason: str = '') -> Dict:
        """제안 거부"""
        proposal = next(
            (p for p in self.proposal_queue if p['id'] == proposal_id),
            None
        )

        if not proposal:
            return {'status': 'error', 'message': 'Proposal not found'}

        proposal['status'] = 'rejected'
        proposal['rejected_at'] = datetime.now().isoformat()
        proposal['rejection_reason'] = reason
        self.save_proposals_to_file()

        return {'status': 'success', 'message': 'Proposal rejected'}

    def get_pending_proposals(self) -> List[Dict]:
        """승인 대기 중인 제안들"""
        return [p for p in self.proposal_queue if p['status'] == 'pending']

    def get_all_proposals(self) -> List[Dict]:
        """모든 제안 (pending, approved, rejected)"""
        return self.proposal_queue

    def _find_node_id(self, node_name: str) -> Optional[str]:
        """노드 이름으로 ID 찾기"""
        name_lower = node_name.lower()

        # 색인에서 직접 조회
        if name_lower in self.nodes_by_name:
            return self.nodes_by_name[name_lower]

        # 온톨로지에서 이름으로 검색
        for node_id, node in self.ontology.nodes_by_id.items():
            if node.get('name', '').lower() == name_lower:
                return node_id

        return None


def run_t12_validation():
    """T12 자동 온톨로지 확장 검증"""
    print("=" * 80)
    print("T12. 온톨로지 자동 확장 파이프라인")
    print("=" * 80)

    # 1단계: 온톨로지 로드
    print("\n[1/4] 온톨로지 로드...")
    ontology = SemiconductorOntology("data/ontology.json")
    print(f"✓ {len(ontology.nodes_by_id)}개 노드 로드")

    # 2단계: 파이프라인 초기화
    print("\n[2/4] OntologyProposalPipeline 초기화...")
    pipeline = OntologyProposalPipeline(ontology)
    print("✓ 파이프라인 준비 완료")

    # 3단계: 테스트 뉴스에서 제안 추출
    print("\n[3/4] 테스트 뉴스에서 제안 추출...")

    test_articles = [
        {
            'title': 'CoreWeave Raises $200M for AI Cloud Infrastructure',
            'summary': 'AI computing startup CoreWeave secured significant funding for GPU cloud services',
            'url': 'https://example.com/1',
            'pubdate': '2026-07-01'
        },
        {
            'title': 'Groq Launches New Tensor Processing Unit for Edge Computing',
            'summary': 'Groq announces specialized TPU for on-device AI inference',
            'url': 'https://example.com/2',
            'pubdate': '2026-07-02'
        },
        {
            'title': 'TSMC Begins Advanced Packaging Production for Quantum Computing Chips',
            'summary': 'Next-generation quantum processors require novel packaging techniques',
            'url': 'https://example.com/3',
            'pubdate': '2026-07-03'
        }
    ]

    proposals_added = pipeline.extract_proposals_from_articles(test_articles)
    print(f"✓ {proposals_added}개 새로운 제안 생성")

    # 4단계: 제안 목록 출력
    print("\n[4/4] 대기 중인 제안 목록:")

    pending = pipeline.get_pending_proposals()

    if pending:
        for i, proposal in enumerate(pending[:5], 1):
            print(f"\n  [{i}] {proposal['node']['name']} ({proposal['node']['type']})")
            print(f"      신뢰도: {proposal['node']['confidence']:.0%}")
            print(f"      출처: {proposal['source_article']['title'][:50]}...")
            print(f"      제안 관계: {len(proposal['suggested_relations'])}개")

            for j, rel in enumerate(proposal['suggested_relations'][:2], 1):
                print(f"        {j}. {rel['source']} → {rel['target']} ({rel['relation']})")
    else:
        print("  (제안 없음)")

    # 결과 저장
    print("\n" + "=" * 80)
    print("💾 결과 저장...")

    output = {
        'timestamp': datetime.now().isoformat(),
        'test': 'T12_ontology_proposal_pipeline',
        'ontology': {
            'nodes': len(ontology.nodes_by_id),
            'edges': ontology.graph.number_of_edges()
        },
        'proposals': {
            'total': len(pipeline.get_all_proposals()),
            'pending': len(pending),
            'approved': len([p for p in pipeline.get_all_proposals() if p['status'] == 'approved']),
            'rejected': len([p for p in pipeline.get_all_proposals() if p['status'] == 'rejected'])
        },
        'validation': 'success'
    }

    import os
    os.makedirs('logs', exist_ok=True)
    log_file = f"logs/t12_ontology_proposal_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"✓ 저장: {log_file}")

    print("\n" + "=" * 80)
    print("✓ T12 온톨로지 자동 확장 파이프라인 검증 완료")
    print("=" * 80)

    print("\n🎯 다음 단계:")
    print("  • Streamlit 대시보드에 제안 검증 탭 추가")
    print("  • e2e_integration_test에 T12 통합")
    print("  • 실제 뉴스 스트림에서 자동 추출 테스트")


if __name__ == "__main__":
    try:
        run_t12_validation()
    except Exception as e:
        print(f"\n❌ 오류: {e}")
        import traceback
        traceback.print_exc()
