import json
import networkx as nx
from typing import List, Dict, Set, Tuple
from pathlib import Path


class SemiconductorOntology:
    def __init__(self, ontology_path: str = "data/ontology.json"):
        self.ontology_path = ontology_path
        self.graph = nx.DiGraph()
        self.nodes_by_id = {}
        self.aliases = {}
        self._load_ontology()

    def _load_ontology(self):
        with open(self.ontology_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        for node in data['nodes']:
            self.nodes_by_id[node['id']] = node
            self.graph.add_node(node['id'], **node)
            for alias in node.get('aliases', []):
                self.aliases[alias.lower()] = node['id']

        for edge in data['edges']:
            self.graph.add_edge(
                edge['source'],
                edge['target'],
                relation=edge['relation'],
                weight=edge['weight']
            )

    def detect_entities(self, text: str) -> List[str]:
        """텍스트에서 온톨로지 엔티티 감지"""
        detected = set()
        text_lower = text.lower()

        for alias, node_id in sorted(self.aliases.items(), key=lambda x: -len(x[0])):
            if alias in text_lower:
                detected.add(node_id)

        return list(detected)

    def propagate_impact(self, source_nodes: List[str], depth: int = 3) -> Dict[str, float]:
        """
        소스 노드에서 출발하여 영향권 전파 계산
        반환: {target_node_id: max_impact_strength}
        """
        impact = {}

        for source in source_nodes:
            if source not in self.graph:
                continue

            visited = {source: 1.0}
            queue = [(source, 1.0, 0)]

            while queue:
                current, strength, dist = queue.pop(0)

                if dist >= depth:
                    continue

                for neighbor in self.graph.successors(current):
                    edge_data = self.graph.get_edge_data(current, neighbor)
                    edge_weight = edge_data.get('weight', 0.5)
                    new_strength = strength * edge_weight

                    if neighbor not in visited or visited[neighbor] < new_strength:
                        visited[neighbor] = new_strength
                        queue.append((neighbor, new_strength, dist + 1))

            for node, strength in visited.items():
                if node != source:
                    impact[node] = max(impact.get(node, 0), strength)

        return impact

    def get_impact_paths(self, source_nodes: List[str], target_node: str, depth: int = 3) -> List[List[str]]:
        """소스에서 타겟까지의 경로 찾기"""
        paths = []

        for source in source_nodes:
            try:
                all_paths = nx.all_simple_paths(self.graph, source, target_node, cutoff=depth)
                paths.extend(all_paths)
            except nx.NetworkXNoPath:
                pass

        return paths

    def get_node_info(self, node_id: str) -> Dict:
        """노드 정보 조회"""
        return self.nodes_by_id.get(node_id, {})

    def get_edge_info(self, source: str, target: str) -> Dict:
        """엣지 정보 조회"""
        if self.graph.has_edge(source, target):
            return self.graph.get_edge_data(source, target)
        return {}
