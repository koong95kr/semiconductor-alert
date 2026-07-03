"""
Streamlit 대시보드에 그래프 시각화 추가
pyvis 사용 (대화형 노드-엣지 그래프)
"""

import streamlit as st
import networkx as nx
from pyvis.network import Network
from semiconductor_ontology import SemiconductorOntology
import json
import tempfile
import os

def visualize_ontology_graph():
    """온톨로지를 네트워크 그래프로 시각화"""
    ontology = SemiconductorOntology("data/ontology.json")

    # pyvis Network 생성
    net = Network(
        height="750px",
        width="100%",
        directed=True,
        physics=True
    )

    # 노드 추가 (타입별 색상)
    color_map = {
        'company': '#FF6B6B',
        'memory': '#4ECDC4',
        'foundry': '#45B7D1',
        'fabless': '#FFA07A',
        'equipment': '#98D8C8',
        'concept': '#F7DC6F',
        'person': '#BB8FCE',
        'market_index': '#85C1E2'
    }

    for node_id, node in ontology.nodes_by_id.items():
        node_type = node.get('type', 'unknown')
        color = color_map.get(node_type, '#A9A9A9')
        label = node.get('name', node_id)

        net.add_node(
            node_id,
            label=label,
            color=color,
            title=f"{label} ({node_type})",
            size=25
        )

    # 엣지 추가
    for edge in ontology.graph.edges(data=True):
        source, target, data = edge
        weight = data.get('weight', 0.5)
        relation = data.get('relation', '')

        # 가중치에 따라 두께 조정
        width = weight * 3

        net.add_edge(
            source,
            target,
            title=relation,
            value=weight,
            width=width
        )

    # 파일로 저장 및 Streamlit에 표시
    temp_file = tempfile.NamedTemporaryFile(suffix=".html", delete=False)
    net.show(temp_file.name)

    with open(temp_file.name, 'r', encoding='utf-8') as f:
        html_content = f.read()

    st.components.v1.html(html_content, height=800)

    # 정리
    os.unlink(temp_file.name)


if __name__ == "__main__":
    st.set_page_config(page_title="온톨로지 그래프 시각화", layout="wide")
    st.title("🔗 온톨로지 그래프 시각화")

    col1, col2 = st.columns([1, 3])

    with col1:
        st.info("""
        **노드 색상:**
        - 🔴 회사
        - 🟢 메모리
        - 🔵 파운드리
        - 🟠 팹리스
        - ⚫ 장비
        - 🟡 개념
        - 🟣 인물
        - ⚪ 지수
        """)

    with col2:
        visualize_ontology_graph()

    st.markdown("---")
    st.caption("마우스로 노드를 드래그하여 이동할 수 있습니다. 관계의 두께는 가중치를 나타냅니다.")
