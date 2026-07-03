"""
T11. Impact Path Analyzer
온톨로지 기반 영향 경로 분석 및 Reasoning 자동 생성
"""

from typing import List, Dict, Tuple, Set
from collections import deque


class ImpactPathAnalyzer:
    """온톨로지 그래프에서 영향 경로를 추출하여 Reasoning을 생성"""

    def __init__(self, ontology):
        """
        Args:
            ontology: SemiconductorOntology 인스턴스
        """
        self.ontology = ontology
        self.graph = ontology.graph
        self.nodes_by_id = ontology.nodes_by_id

    def find_entity_node(self, entity_name: str):
        """엔티티 이름으로 온톨로지 노드 찾기"""
        entity_lower = entity_name.lower()

        # 정확한 매칭
        for node_id, node in self.nodes_by_id.items():
            if node.get('name', '').lower() == entity_lower:
                return node_id, node
            # 별칭 확인
            if entity_lower in [a.lower() for a in node.get('aliases', [])]:
                return node_id, node

        return None, None

    def extract_impact_paths(self, entities: List[str], max_depth: int = 3) -> List[Dict]:
        """
        엔티티들의 영향 경로 추출

        Args:
            entities: 감지된 엔티티 리스트 (예: ['Meta', 'Nvidia'])
            max_depth: 최대 경로 깊이

        Returns:
            [
                {
                    'source': 'meta',
                    'path': ['meta', 'cloud_entry', 'supply_glut', 'micron'],
                    'weights': [0.9, 0.85, 0.64],
                    'strength': 0.49,
                    'sentiment': 'negative'
                },
                ...
            ]
        """
        all_paths = []

        for entity in entities:
            node_id, node = self.find_entity_node(entity)
            if not node_id:
                continue

            # BFS로 모든 경로 찾기
            paths = self._bfs_paths(node_id, max_depth)
            all_paths.extend(paths)

        return all_paths

    def _bfs_paths(self, start_node_id: str, max_depth: int) -> List[Dict]:
        """
        BFS로 start_node에서 출발하는 모든 경로 추출

        Returns:
            경로 정보 리스트
        """
        paths = []
        queue = deque([(start_node_id, [start_node_id], [], 0)])
        visited = set()

        while queue:
            current_id, path, weights, depth = queue.popleft()

            # 중복 경로 제거
            path_key = tuple(path)
            if path_key in visited or depth >= max_depth:
                continue
            visited.add(path_key)

            # 경로 저장 (길이 2 이상)
            if len(path) > 1:
                strength = self._calculate_path_strength(weights)
                sentiment = self._infer_sentiment_from_path(path)

                paths.append({
                    'source': start_node_id,
                    'path': path,
                    'weights': weights,
                    'strength': strength,
                    'sentiment': sentiment
                })

            # 다음 노드로 확장
            if depth < max_depth:
                if current_id in self.graph.nodes():
                    for neighbor in self.graph.neighbors(current_id):
                        if neighbor not in path:  # 사이클 방지
                            edge_data = self.graph.get_edge_data(current_id, neighbor)
                            edge_weight = edge_data.get('weight', 0.5) if edge_data else 0.5

                            queue.append((
                                neighbor,
                                path + [neighbor],
                                weights + [edge_weight],
                                depth + 1
                            ))

        return paths

    def _calculate_path_strength(self, weights: List[float]) -> float:
        """경로 강도 계산 (edge weights 곱셈)"""
        if not weights:
            return 0.0

        strength = 1.0
        for w in weights:
            strength *= w

        return min(0.99, strength)

    def _infer_sentiment_from_path(self, path: List[str]) -> str:
        """경로의 관계들을 분석하여 감정 추론"""
        negative_relations = {'negative_pressure_on', 'may_trigger', 'threatens_demand'}
        positive_relations = {'positive_pressure_on', 'demand_driver_of'}

        negative_count = 0
        positive_count = 0

        for i in range(len(path) - 1):
            current = path[i]
            next_node = path[i + 1]

            if self.graph.has_edge(current, next_node):
                edge_data = self.graph.get_edge_data(current, next_node)
                relation = edge_data.get('relation', '')

                if relation in negative_relations:
                    negative_count += 1
                elif relation in positive_relations:
                    positive_count += 1

        if negative_count > positive_count:
            return 'negative'
        elif positive_count > negative_count:
            return 'positive'
        else:
            return 'neutral'

    def generate_reasoning_from_paths(self, paths: List[Dict]) -> str:
        """
        추출된 경로들로부터 Reasoning 생성

        Returns:
            인간 친화적인 판단 기준 문장
        """
        if not paths:
            return "• 온톨로지 매칭 정보 없음"

        # 강도 순으로 정렬
        sorted_paths = sorted(paths, key=lambda x: x['strength'], reverse=True)

        reasoning_lines = []

        for path_info in sorted_paths[:3]:  # 상위 3개 경로만
            reasoning = self._path_to_reasoning(path_info)
            if reasoning:
                reasoning_lines.append(reasoning)

        return "\n".join(reasoning_lines) if reasoning_lines else "• 온톨로지 기반 분석 완료"

    def _path_to_reasoning(self, path_info: Dict) -> str:
        """경로 정보 → 인간 언어 Reasoning 변환"""
        path = path_info['path']
        strength = path_info['strength']
        sentiment = path_info['sentiment']

        if len(path) < 2:
            return None

        # 노드 이름 추출
        node_names = []
        for node_id in path:
            node = self.nodes_by_id.get(node_id, {})
            node_names.append(node.get('name', node_id))

        # 경로 강도별 표현
        if strength > 0.7:
            strength_desc = "강한"
        elif strength > 0.4:
            strength_desc = "중간"
        else:
            strength_desc = "약한"

        # 감정별 설명
        if len(node_names) == 2:
            reasoning = f"• {node_names[0]} → {node_names[1]} ({sentiment.upper()}, 강도: {strength:.1%})"
        else:
            # 긴 경로: 시작과 끝만 강조
            intermediate = " → ".join(node_names[1:-1])
            reasoning = f"• {node_names[0]} → ({intermediate}) → {node_names[-1]} ({sentiment.upper()}, 강도: {strength:.1%})"

        return reasoning

    def analyze_news_entities(self, title: str, summary: str = "") -> Dict:
        """
        뉴스 제목에서 엔티티를 찾고 영향 경로 분석

        Returns:
            {
                'entities_found': ['Meta', 'Nvidia'],
                'paths': [...],
                'dominant_sentiment': 'negative',
                'reasoning': '...'
            }
        """
        # 엔티티 감지 (온톨로지 기반)
        text = f"{title} {summary}".lower()
        entities_found = []

        for node_id, node in self.nodes_by_id.items():
            node_name = node.get('name', '')
            if node_name.lower() in text:
                entities_found.append(node_name)
            else:
                # 별칭도 확인
                for alias in node.get('aliases', []):
                    if alias.lower() in text:
                        entities_found.append(node_name)
                        break

        # 중복 제거
        entities_found = list(set(entities_found))

        # 경로 추출
        paths = self.extract_impact_paths(entities_found)

        # 감정 결정 (경로들의 평균)
        if paths:
            negative_count = sum(1 for p in paths if p['sentiment'] == 'negative')
            positive_count = sum(1 for p in paths if p['sentiment'] == 'positive')
            dominant_sentiment = 'negative' if negative_count > positive_count else 'positive'
        else:
            dominant_sentiment = 'neutral'

        # Reasoning 생성
        reasoning = self.generate_reasoning_from_paths(paths)

        return {
            'entities_found': entities_found,
            'paths': paths,
            'dominant_sentiment': dominant_sentiment,
            'reasoning': reasoning,
            'path_count': len(paths)
        }
