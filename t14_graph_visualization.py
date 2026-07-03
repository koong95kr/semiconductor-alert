#!/usr/bin/env python3
"""
T14. 온톨로지 그래프 시각화
인터랙티브 네트워크 그래프로 온톨로지 구조 시각화
"""

import json
import networkx as nx
from typing import Dict, Tuple


class OntologyGraphVisualizer:
    """온톨로지를 시각화하는 클래스"""

    def __init__(self, ontology):
        """
        Args:
            ontology: SemiconductorOntology 인스턴스
        """
        self.ontology = ontology
        self.graph = ontology.graph
        self.nodes_by_id = ontology.nodes_by_id

        # 노드 타입별 색상 및 크기
        self.node_colors = {
            'company': '#FF6B6B',           # 빨강
            'memory': '#4ECDC4',            # 청록
            'foundry': '#45B7D1',           # 파랑
            'fabless': '#FFA07A',           # 주황
            'equipment': '#98D8C8',         # 민트
            'concept': '#F7DC6F',           # 노랑
            'person': '#BB8FCE',            # 보라
            'market_index': '#85C1E2',      # 하늘
            'neocloudcompute': '#FFB347'    # 귀리색
        }

        self.node_sizes = {
            'company': 40,
            'memory': 35,
            'foundry': 35,
            'fabless': 30,
            'equipment': 30,
            'concept': 25,
            'person': 25,
            'market_index': 20,
            'neocloudcompute': 30
        }

    def get_node_info(self, node_id: str) -> Dict:
        """노드 정보 반환"""
        node = self.nodes_by_id.get(node_id, {})
        node_type = node.get('type', 'unknown')

        return {
            'id': node_id,
            'name': node.get('name', node_id),
            'type': node_type,
            'color': self.node_colors.get(node_type, '#CCCCCC'),
            'size': self.node_sizes.get(node_type, 25),
            'aliases': node.get('aliases', [])
        }

    def get_edge_info(self, source: str, target: str) -> Dict:
        """엣지 정보 반환"""
        edge_data = self.graph.get_edge_data(source, target)

        if edge_data:
            return {
                'source': source,
                'target': target,
                'relation': edge_data.get('relation', ''),
                'weight': edge_data.get('weight', 0.5),
                'reasoning': edge_data.get('reasoning', '')
            }
        return None

    def export_for_visualization(self) -> Dict:
        """시각화용 JSON 형식으로 변환"""
        nodes_data = []
        edges_data = []

        # 노드 정보
        for node_id in self.graph.nodes():
            node_info = self.get_node_info(node_id)
            nodes_data.append({
                'id': node_info['id'],
                'label': node_info['name'],
                'title': f"{node_info['name']} ({node_info['type']})",
                'color': node_info['color'],
                'size': node_info['size'],
                'font': {'size': 14}
            })

        # 엣지 정보
        for source, target in self.graph.edges():
            edge_info = self.get_edge_info(source, target)
            if edge_info:
                # 가중치에 따라 선 굵기 조정
                width = max(1, edge_info['weight'] * 4)

                # 관계 타입에 따라 색상 조정
                relation = edge_info['relation']
                if 'negative' in relation or 'threatens' in relation:
                    color = '#FF6B6B'  # 빨강 (부정적)
                elif 'positive' in relation or 'demand' in relation:
                    color = '#4ECDC4'  # 청록 (긍정적)
                else:
                    color = '#999999'  # 회색 (중립)

                edges_data.append({
                    'from': source,
                    'to': target,
                    'label': relation,
                    'title': f"{edge_info['relation']} (강도: {edge_info['weight']:.2f})\n{edge_info['reasoning']}",
                    'color': color,
                    'width': width,
                    'arrows': 'to',
                    'smooth': {'type': 'continuous'}
                })

        return {
            'nodes': nodes_data,
            'edges': edges_data,
            'physics': {
                'enabled': True,
                'stabilization': {
                    'iterations': 200
                },
                'barnesHut': {
                    'gravitationalConstant': -40000,
                    'centralGravity': 0.3,
                    'springLength': 200,
                    'springConstant': 0.04
                }
            }
        }

    def get_statistics(self) -> Dict:
        """온톨로지 통계"""
        type_counts = {}
        for node in self.nodes_by_id.values():
            node_type = node.get('type', 'unknown')
            type_counts[node_type] = type_counts.get(node_type, 0) + 1

        relation_counts = {}
        for source, target, data in self.graph.edges(data=True):
            relation = data.get('relation', 'unknown')
            relation_counts[relation] = relation_counts.get(relation, 0) + 1

        # 중심성 계산 (영향력이 큰 노드)
        betweenness = nx.betweenness_centrality(self.graph)
        degree = nx.degree_centrality(self.graph)

        top_nodes = sorted(
            [(node_id, betweenness[node_id])
             for node_id in self.graph.nodes()],
            key=lambda x: x[1],
            reverse=True
        )[:5]

        return {
            'total_nodes': len(self.nodes_by_id),
            'total_edges': self.graph.number_of_edges(),
            'average_degree': sum(dict(self.graph.degree()).values()) / len(self.nodes_by_id) if self.nodes_by_id else 0,
            'node_types': type_counts,
            'relation_types': relation_counts,
            'top_central_nodes': [
                {
                    'name': self.nodes_by_id[node_id].get('name', node_id),
                    'type': self.nodes_by_id[node_id].get('type', 'unknown'),
                    'centrality': score
                }
                for node_id, score in top_nodes
            ]
        }

    def find_paths(self, source_id: str, target_id: str, max_length: int = 5) -> list:
        """두 노드 사이의 모든 경로 찾기"""
        try:
            paths = list(nx.all_simple_paths(
                self.graph,
                source_id,
                target_id,
                cutoff=max_length
            ))

            result = []
            for path in paths:
                path_strength = 1.0
                for i in range(len(path) - 1):
                    edge_data = self.graph.get_edge_data(path[i], path[i + 1])
                    if edge_data:
                        path_strength *= edge_data.get('weight', 0.5)

                result.append({
                    'path': [self.nodes_by_id[nid].get('name', nid) for nid in path],
                    'strength': path_strength,
                    'length': len(path)
                })

            return sorted(result, key=lambda x: x['strength'], reverse=True)
        except nx.NetworkXNoPath:
            return []

    def get_node_neighborhood(self, node_id: str, depth: int = 1) -> Dict:
        """노드의 이웃 네트워크 (depth만큼)"""
        neighbors = {node_id}
        current_level = {node_id}

        for _ in range(depth):
            next_level = set()
            for node in current_level:
                # 입/출력 모두 포함
                next_level.update(self.graph.predecessors(node))
                next_level.update(self.graph.successors(node))
            neighbors.update(next_level)
            current_level = next_level

        # 서브그래프 생성
        subgraph = self.graph.subgraph(neighbors)

        nodes_data = []
        edges_data = []

        for node_id in subgraph.nodes():
            node_info = self.get_node_info(node_id)
            nodes_data.append({
                'id': node_info['id'],
                'label': node_info['name'],
                'title': f"{node_info['name']} ({node_info['type']})",
                'color': node_info['color'],
                'size': node_info['size']
            })

        for source, target in subgraph.edges():
            edge_info = self.get_edge_info(source, target)
            if edge_info:
                edges_data.append({
                    'from': source,
                    'to': target,
                    'label': edge_info['relation'],
                    'title': f"{edge_info['relation']} ({edge_info['weight']:.2f})",
                    'width': max(1, edge_info['weight'] * 3),
                    'arrows': 'to'
                })

        return {
            'nodes': nodes_data,
            'edges': edges_data,
            'node_count': len(nodes_data),
            'edge_count': len(edges_data)
        }


if __name__ == "__main__":
    from semiconductor_ontology import SemiconductorOntology

    # 테스트
    print("T14. 온톨로지 그래프 시각화")
    print("=" * 80)

    ontology = SemiconductorOntology("data/ontology.json")
    visualizer = OntologyGraphVisualizer(ontology)

    # 통계 출력
    stats = visualizer.get_statistics()
    print(f"\n📊 온톨로지 통계:")
    print(f"  노드: {stats['total_nodes']}개")
    print(f"  엣지: {stats['total_edges']}개")
    print(f"  평균 차수: {stats['average_degree']:.2f}")

    print(f"\n  노드 타입:")
    for node_type, count in stats['node_types'].items():
        print(f"    {node_type}: {count}개")

    print(f"\n  상위 중심성 노드:")
    for node in stats['top_central_nodes']:
        print(f"    {node['name']} ({node['type']}) - {node['centrality']:.3f}")

    # 경로 분석 샘플
    print(f"\n🔍 경로 분석 (Meta → Memory):")
    paths = visualizer.find_paths('meta', 'micron', max_length=4)
    for i, path_info in enumerate(paths[:3], 1):
        print(f"  {i}. {' → '.join(path_info['path'])} (강도: {path_info['strength']:.2f})")

    print("\n✅ T14 시각화 준비 완료")
    print("   대시보드 Tab 7에서 확인하세요!")
