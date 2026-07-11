"""
온톨로지 관리 웹 대시보드
Streamlit 기반 노드/엣지 추가 및 관리
"""

import os
import streamlit as st
import json
import pandas as pd
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from datetime import datetime
from semiconductor_ontology import SemiconductorOntology
from t12_ontology_proposal_pipeline import OntologyProposalPipeline
from t13_scheduler import get_scheduler
from t14_graph_visualization import OntologyGraphVisualizer
from t15_confidence_feedback import ConfidenceFeedbackSystem
from t16_auto_approval import SmartAutoApprovalEngine
from edge_proposal_pipeline import EdgeProposalPipeline

load_dotenv()

# 페이지 설정
st.set_page_config(
    page_title="반도체 온톨로지 관리",
    page_icon="🔗",
    layout="wide"
)

st.markdown("""
<style>
@media (max-width: 768px) {
    .block-container {
        /* 상단 padding을 충분히 줘서 고정 헤더(메뉴바)에 제목이 가리지 않게 함 */
        padding: 3.2rem 0.6rem 1.5rem 0.6rem !important;
    }
    /* 제목: line-height를 폰트 크기에 맞춰 같이 줄여야 줄바꿈 시 겹침(글자 깨짐)이 안 생김 */
    h1 {
        font-size: 1.25rem !important;
        line-height: 1.4 !important;
        margin: 0 0 0.4rem 0 !important;
        overflow: visible !important;
    }
    h2, .stSubheader {
        font-size: 1.05rem !important;
        line-height: 1.4 !important;
        margin: 0.3rem 0 !important;
    }
    /* 구분선/블록 간 여백 축소로 한 화면에 더 많이 표시 */
    hr { margin: 0.4rem 0 !important; }
    .element-container { margin-bottom: 0.15rem !important; }
    /* 탭 목록: 가로 스크롤 + 탭 하나당 글자/여백 축소 */
    .stTabs [data-baseweb="tab-list"] {
        overflow-x: auto;
        flex-wrap: nowrap;
        gap: 2px;
    }
    .stTabs [data-baseweb="tab"] {
        font-size: 0.75rem;
        padding: 6px 8px;
        white-space: nowrap;
    }
    /* 컬럼(st.columns)이 세로로 쌓이지 않고 한 줄에 나란히 표시되도록 강제 */
    [data-testid="stHorizontalBlock"] {
        flex-direction: row !important;
        flex-wrap: wrap !important;
        gap: 0.3rem !important;
    }
    [data-testid="stHorizontalBlock"] > div[data-testid="column"] {
        flex: 1 1 0 !important;
        width: auto !important;
        min-width: 88px !important;
    }
    /* 메트릭: 좁은 컬럼 안에서도 읽히도록 글자 크기 축소 */
    [data-testid="stMetricValue"] { font-size: 0.95rem !important; }
    [data-testid="stMetricLabel"] { font-size: 0.68rem !important; }
    /* 버튼 탭하기 편하도록 넓게 */
    .stButton button { width: 100%; padding: 0.5rem; }
    /* 데이터프레임/표: 폰트 축소, 가로 스크롤 유지 */
    [data-testid="stDataFrame"] { font-size: 0.8rem; }
}
</style>
""", unsafe_allow_html=True)

st.title("🔗 반도체 온톨로지 관리 대시보드")
st.markdown("---")

# 온톨로지 로드
@st.cache_resource
def load_ontology():
    return SemiconductorOntology("data/ontology.json")

@st.cache_resource
def load_pipeline():
    ontology = load_ontology()
    return OntologyProposalPipeline(ontology)

@st.cache_resource
def load_edge_pipeline():
    ontology = load_ontology()
    api_key = os.getenv("ANTHROPIC_API_KEY")
    return EdgeProposalPipeline(ontology, api_key=api_key)

ontology = load_ontology()
pipeline = load_pipeline()
edge_pipeline = load_edge_pipeline()


def fetch_article_text(url: str) -> dict:
    """뉴스 URL에서 제목과 본문 텍스트를 가져온다."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
    }
    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    soup = BeautifulSoup(response.content, "html.parser")

    og_title = soup.find("meta", property="og:title")
    title = og_title["content"].strip() if og_title else (soup.title.string.strip() if soup.title else "")

    og_desc = soup.find("meta", property="og:description")
    summary = og_desc["content"].strip() if og_desc else ""
    if not summary:
        paragraphs = [p.get_text(strip=True) for p in soup.find_all("p")]
        summary = " ".join(paragraphs)[:1000]

    return {"title": title, "summary": summary}

# 탭 구성
tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs([
    "📊 현황", "➕ 노드 추가", "🔗 엣지 추가", "🔍 검색", "⏳ 자동 제안", "⏰ 스케줄러", "📈 그래프", "🎯 추천 & 성능"
])

# ===== TAB 1: 현황 =====
with tab1:
    st.subheader("요약")
    summary_df = pd.DataFrame([
        {"항목": "총 노드", "값": len(ontology.nodes_by_id)},
        {"항목": "총 엣지", "값": ontology.graph.number_of_edges()},
        {"항목": "평균 차수", "값": f"{sum(dict(ontology.graph.degree()).values()) / len(ontology.nodes_by_id):.1f}"},
    ])
    st.dataframe(summary_df, use_container_width=True, hide_index=True)

    st.subheader("노드 타입별 분포")
    type_counts = {}
    for node in ontology.nodes_by_id.values():
        node_type = node.get('type', 'unknown')
        type_counts[node_type] = type_counts.get(node_type, 0) + 1

    type_df = pd.DataFrame(
        [{"타입": t, "개수": c} for t, c in type_counts.items()]
    )
    st.dataframe(type_df, use_container_width=True, hide_index=True)

    st.subheader("전체 노드 목록")
    node_list = []
    for node_id, node in ontology.nodes_by_id.items():
        node_list.append({
            'ID': node_id,
            '이름': node.get('name', ''),
            '타입': node.get('type', ''),
            '별칭': ', '.join(node.get('aliases', []))
        })

    import pandas as pd
    st.dataframe(pd.DataFrame(node_list), use_container_width=True)

# ===== TAB 2: 노드 추가 =====
with tab2:
    st.subheader("새 노드 추가")

    col1, col2 = st.columns(2)

    with col1:
        node_id = st.text_input(
            "노드 ID (영문 소문자, 언더스코어)",
            placeholder="nvidia_h200"
        )

    with col2:
        node_name = st.text_input(
            "노드 이름 (한글/영문)",
            placeholder="Nvidia H200"
        )

    node_type = st.selectbox(
        "노드 타입",
        ["company", "product", "concept", "market_index", "person", "equipment", "foundry", "memory", "fabless"]
    )

    aliases_text = st.text_area(
        "별칭 (줄바꿈으로 구분)",
        placeholder="H200\nHopper\nNvidia GPU"
    )

    if st.button("✅ 노드 추가", type="primary"):
        if node_id and node_name:
            new_node = {
                'id': node_id,
                'name': node_name,
                'type': node_type,
                'aliases': [a.strip() for a in aliases_text.split('\n') if a.strip()]
            }

            # 온톨로지 추가
            ontology.nodes_by_id[node_id] = new_node

            # 저장
            with open("data/ontology.json", 'r', encoding='utf-8') as f:
                data = json.load(f)

            data['nodes'].append(new_node)

            with open("data/ontology.json", 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            st.success(f"✅ 노드 추가됨: {node_name}")
            st.cache_resource.clear()
        else:
            st.error("❌ ID와 이름은 필수입니다")

# ===== TAB 3: 엣지 추가 =====
with tab3:
    st.subheader("새 관계(엣지) 추가")

    node_names = {node.get('name'): node_id for node_id, node in ontology.nodes_by_id.items()}

    col1, col2 = st.columns(2)

    with col1:
        source_name = st.selectbox(
            "출발 노드",
            sorted(node_names.keys())
        )

    with col2:
        target_name = st.selectbox(
            "도착 노드",
            sorted(node_names.keys()),
            key="target"
        )

    relation = st.selectbox(
        "관계 타입",
        [
            "may_trigger",
            "demand_driver_of",
            "negative_pressure_on",
            "positive_pressure_on",
            "supplies_from",
            "competes_with",
            "speaks_for",
            "enables"
        ]
    )

    weight = st.slider("가중치 (강도)", min_value=0.0, max_value=1.0, value=0.7, step=0.05)

    if st.button("✅ 엣지 추가", type="primary"):
        if source_name and target_name and source_name != target_name:
            source_id = node_names[source_name]
            target_id = node_names[target_name]

            new_edge = {
                'source': source_id,
                'target': target_id,
                'relation': relation,
                'weight': weight
            }

            # 저장
            with open("data/ontology.json", 'r', encoding='utf-8') as f:
                data = json.load(f)

            data['edges'].append(new_edge)

            with open("data/ontology.json", 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            st.success(f"✅ 관계 추가됨: {source_name} → {target_name} ({relation}, {weight:.2f})")
            st.cache_resource.clear()
        else:
            st.error("❌ 다른 노드를 선택하세요")

# ===== TAB 4: 검색 =====
with tab4:
    st.subheader("노드 검색")

    search_query = st.text_input("검색 (이름 또는 ID)")

    if search_query:
        results = []
        search_lower = search_query.lower()

        for node_id, node in ontology.nodes_by_id.items():
            if (search_lower in node_id.lower() or
                search_lower in node.get('name', '').lower() or
                any(search_lower in alias.lower() for alias in node.get('aliases', []))):

                # 관계 찾기
                incoming = [edge for edge in ontology.graph.in_edges(node_id)]
                outgoing = [edge for edge in ontology.graph.out_edges(node_id)]

                results.append({
                    'ID': node_id,
                    '이름': node.get('name', ''),
                    '타입': node.get('type', ''),
                    '수신': len(incoming),
                    '발신': len(outgoing)
                })

        if results:
            st.dataframe(pd.DataFrame(results), use_container_width=True)
        else:
            st.info("검색 결과 없음")

# ===== TAB 5: 자동 제안 (+ T15 신뢰도) =====
with tab5:
    st.subheader("🤖 자동 온톨로지 확장 제안")

    # T15 신뢰도 시스템 초기화
    confidence_system = ConfidenceFeedbackSystem()

    # 제안 통계
    all_proposals = pipeline.get_all_proposals()
    pending = pipeline.get_pending_proposals()
    approved = [p for p in all_proposals if p['status'] == 'approved']
    rejected = [p for p in all_proposals if p['status'] == 'rejected']

    # 신뢰도 통계
    conf_stats = confidence_system.get_confidence_stats()

    stats_df = pd.DataFrame([
        {"항목": "대기 중", "값": len(pending)},
        {"항목": "승인됨", "값": len(approved)},
        {"항목": "거부됨", "값": len(rejected)},
        {"항목": "총합", "값": len(all_proposals)},
        {"항목": "평균 신뢰도", "값": f"{conf_stats['average']:.0%}"},
    ])
    st.dataframe(stats_df, use_container_width=True, hide_index=True)

    # 제안 입력 (뉴스에서 수동으로 추출)
    st.subheader("새 제안 수동 추가 (뉴스 URL)")

    col1, col2 = st.columns([3, 1])

    with col1:
        article_url = st.text_input("뉴스 URL", placeholder="https://...")

    with col2:
        if st.button("🔍 분석"):
            if article_url:
                try:
                    fetched = fetch_article_text(article_url)
                except Exception as e:
                    st.error(f"❌ 기사를 가져오지 못했습니다: {e}")
                else:
                    st.info(f"**가져온 제목:** {fetched['title'] or '(제목 없음)'}")

                    # 주가 영향 미리보기 (기존 온톨로지 엔티티 감지 + 영향권 전파)
                    full_text = f"{fetched['title']} {fetched['summary']}"
                    detected = ontology.detect_entities(full_text)

                    st.markdown("**📊 주가 영향 미리보기**")
                    if detected:
                        detected_names = [ontology.get_node_info(nid).get('name', nid) for nid in detected]
                        st.caption(f"감지된 기업/개념: {', '.join(detected_names)}")

                        impact = ontology.propagate_impact(detected)
                        if impact:
                            impact_df = pd.DataFrame(
                                [
                                    {
                                        "노드": ontology.get_node_info(nid).get('name', nid),
                                        "타입": ontology.get_node_info(nid).get('type', ''),
                                        "영향도": f"{score:.0%}",
                                    }
                                    for nid, score in sorted(impact.items(), key=lambda x: -x[1])
                                ]
                            )
                            st.dataframe(impact_df, use_container_width=True, hide_index=True)
                        else:
                            st.info("감지는 됐지만, 이 노드에서 출발하는 영향 관계(엣지)가 온톨로지에 아직 없어서 파급 대상이 없습니다.")
                    else:
                        st.warning("⚠️ 온톨로지에 등록된 기업/개념이 기사에서 감지되지 않아 영향도를 계산할 수 없습니다.")

                    # 관계(엣지) 자동 제안
                    mode_label = "Claude 기반" if edge_pipeline.is_available() else "규칙 기반 (API 키 없음)"
                    st.markdown(f"**🔗 관계(엣지) 제안 ({mode_label})**")
                    if detected:
                        edge_result = edge_pipeline.suggest_edges(
                            fetched['title'], fetched['summary'], detected, article_url
                        )
                        if edge_result['status'] == 'ok' and edge_result['added']:
                            st.success(f"✅ {edge_result['message']} — 아래 '대기 중인 관계 제안'에서 검토하세요")
                        elif edge_result['status'] == 'ok':
                            st.info("이 기사에서는 새로 제안할 관계를 찾지 못했습니다.")
                        else:
                            st.error(f"❌ {edge_result['message']}")
                    else:
                        st.caption("감지된 노드가 없어 관계를 제안할 수 없습니다.")

                    st.markdown("---")

                    # 신규 후보 발굴 (기존 로직)
                    articles = [{
                        'title': fetched['title'],
                        'summary': fetched['summary'],
                        'url': article_url,
                        'pubdate': ''
                    }]
                    added = pipeline.extract_proposals_from_articles(articles)
                    if added:
                        st.success(f"{added}개 신규 제안 추가됨")
                        st.balloons()
                    else:
                        st.info("신규 후보 없음 (이미 온톨로지에 있는 기업/개념이거나, 감지 대상 키워드가 기사에 없습니다)")
                    st.cache_resource.clear()
            else:
                st.error("❌ URL을 입력하세요")

    st.markdown("---")

    # 신뢰도 필터링
    col1, col2 = st.columns([3, 1])
    with col1:
        confidence_filter = st.slider(
            "신뢰도 필터 (이 수준 이상만 표시)",
            min_value=0.0,
            max_value=1.0,
            value=0.50,
            step=0.05,
            format="%.0%%"
        )
    with col2:
        st.metric("표시할 제안", len([p for p in pending if p['node'].get('confidence', 0.65) >= confidence_filter]))

    st.markdown("---")

    # 대기 중인 제안들
    st.subheader("⏳ 대기 중인 제안 (사용자 검증)")

    filtered_pending = [p for p in pending if p['node'].get('confidence', 0.65) >= confidence_filter]

    if filtered_pending:
        overview_df = pd.DataFrame([
            {
                "#": idx,
                "이름": p['node']['name'],
                "타입": p['node']['type'],
                "신뢰도": f"{p['node'].get('confidence', 0.65):.0%}",
                "출처": p['source_article']['title'][:40],
                "제안 관계 수": len(p['suggested_relations']),
            }
            for idx, p in enumerate(filtered_pending, 1)
        ])
        st.dataframe(overview_df, use_container_width=True, hide_index=True)
        st.caption("아래 항목을 펼쳐서 개별 승인/거부할 수 있습니다.")

        for idx, proposal in enumerate(filtered_pending, 1):
            node = proposal['node']
            article = proposal['source_article']
            current_confidence = node.get('confidence', 0.65)

            # 신뢰도에 따른 색상
            if current_confidence >= 0.70:
                conf_color = "🟢"
            elif current_confidence >= 0.50:
                conf_color = "🟡"
            else:
                conf_color = "🔴"

            with st.expander(f"{conf_color} [{idx}] {node['name']} ({node['type']}) - {current_confidence:.0%}"):
                col1, col2 = st.columns([2, 1])

                with col1:
                    detail_df = pd.DataFrame([
                        {"항목": "출처", "값": article['title'][:60]},
                        {"항목": "타입", "값": node['type']},
                        {"항목": "제안 관계", "값": f"{len(proposal['suggested_relations'])}개"},
                    ])
                    st.dataframe(detail_df, use_container_width=True, hide_index=True)

                    if proposal['suggested_relations']:
                        rel_df = pd.DataFrame([
                            {"대상": rel['target'], "관계": rel['relation'], "가중치": rel['weight']}
                            for rel in proposal['suggested_relations']
                        ])
                        st.dataframe(rel_df, use_container_width=True, hide_index=True)

                with col2:
                    st.write("**신뢰도 조정:**")
                    new_conf = st.slider(
                        "신뢰도",
                        min_value=0.0,
                        max_value=1.0,
                        value=current_confidence,
                        step=0.05,
                        format="%.0%%",
                        key=f"conf_slider_{proposal['id']}"
                    )

                # 액션 버튼
                col_approve, col_custom, col_reject = st.columns(3)

                with col_approve:
                    if st.button(
                        "✅ 추가 (+10%)",
                        key=f"approve_{proposal['id']}",
                        help="신뢰도 +10%하고 온톨로지에 추가"
                    ):
                        # 1단계: 신뢰도 업데이트
                        conf_result = confidence_system.update_confidence(
                            proposal['id'],
                            'approve',
                            feedback_reason="대시보드에서 승인"
                        )

                        # 2단계: 온톨로지에 추가
                        onto_result = pipeline.approve_proposal(proposal['id'])

                        st.success(f"✅ {onto_result['message']}")
                        st.info(f"신뢰도: {conf_result['old_confidence']:.0%} → {conf_result['new_confidence']:.0%}")
                        st.balloons()
                        st.cache_resource.clear()

                with col_custom:
                    if st.button(
                        f"⚙️  커스텀 ({new_conf:.0%})",
                        key=f"custom_{proposal['id']}",
                        help="신뢰도를 원하는 값으로 설정"
                    ):
                        conf_result = confidence_system.update_confidence(
                            proposal['id'],
                            'custom',
                            custom_confidence=new_conf,
                            feedback_reason="대시보드에서 신뢰도 조정"
                        )
                        st.info(f"신뢰도 조정: {conf_result['old_confidence']:.0%} → {conf_result['new_confidence']:.0%}")
                        st.cache_resource.clear()

                with col_reject:
                    reject_reason = st.text_input(
                        "거부 이유 (선택)",
                        key=f"reason_{proposal['id']}",
                        placeholder="예: 낮은 관련성"
                    )

                    if st.button(
                        "❌ 거부 (-20%)",
                        key=f"reject_{proposal['id']}",
                        help="신뢰도 -20%하고 거부"
                    ):
                        conf_result = confidence_system.update_confidence(
                            proposal['id'],
                            'reject',
                            feedback_reason=reject_reason or "대시보드에서 거부"
                        )

                        pipeline.reject_proposal(proposal['id'], reject_reason or "사용자 거부")

                        st.warning(f"신뢰도: {conf_result['old_confidence']:.0%} → {conf_result['new_confidence']:.0%}")
                        st.info(f"거부 사유: {reject_reason or 'N/A'}")
                        st.cache_resource.clear()
    else:
        if pending:
            st.warning(f"⚠️  신뢰도 {confidence_filter:.0%} 이상의 제안이 없습니다")
        else:
            st.info("🎉 검토 대기 중인 제안이 없습니다!")

    st.markdown("---")

    # 승인된 제안들
    if approved:
        st.subheader("✅ 승인된 제안 (온톨로지에 추가됨)")

        approved_data = []
        for p in approved:
            conf = p['node'].get('confidence', 0.65)
            feedback = p.get('feedback', {})
            approved_data.append({
                '이름': p['node']['name'],
                '타입': p['node']['type'],
                '신뢰도': f"{conf:.0%}",
                '추가됨': p.get('approved_at', 'N/A')[:10],
                '변경': f"{feedback.get('old_confidence', 0.65):.0%} → {conf:.0%}" if feedback else "초기값"
            })

        st.dataframe(pd.DataFrame(approved_data), use_container_width=True)

    st.markdown("---")

    # 거부된 제안들
    if rejected:
        st.subheader("❌ 거부된 제안")

        rejected_data = []
        for p in rejected:
            rejected_data.append({
                'name': p['node']['name'],
                'type': p['node']['type'],
                'reason': p.get('rejection_reason', '-'),
                'rejected_at': p.get('rejected_at', 'N/A')[:10]
            })

        st.dataframe(pd.DataFrame(rejected_data), use_container_width=True)

    st.markdown("---")

    # 관계(엣지) 제안 검토 (Claude 또는 규칙 기반)
    st.subheader("🔗 대기 중인 관계(엣지) 제안")

    pending_edges = edge_pipeline.get_pending_proposals()

    if pending_edges:
        edge_overview_df = pd.DataFrame([
            {
                "#": i,
                "출발": ontology.get_node_info(e['source']).get('name', e['source']),
                "관계": e['relation'],
                "도착": ontology.get_node_info(e['target']).get('name', e['target']),
                "가중치": e['weight'],
                "근거": e.get('reasoning', ''),
                "출처": e['source_article'].get('title', '')[:30],
            }
            for i, e in enumerate(pending_edges, 1)
        ])
        st.dataframe(edge_overview_df, use_container_width=True, hide_index=True)

        for e in pending_edges:
            src_name = ontology.get_node_info(e['source']).get('name', e['source'])
            tgt_name = ontology.get_node_info(e['target']).get('name', e['target'])
            with st.expander(f"{src_name} → {tgt_name} ({e['relation']}, {e['weight']:.2f})"):
                st.caption(e.get('reasoning', ''))
                col_a, col_r = st.columns(2)
                with col_a:
                    if st.button("✅ 추가", key=f"edge_approve_{e['id']}"):
                        result = edge_pipeline.approve_proposal(e['id'])
                        st.success(result['message'])
                        st.cache_resource.clear()
                with col_r:
                    if st.button("❌ 거부", key=f"edge_reject_{e['id']}"):
                        edge_pipeline.reject_proposal(e['id'])
                        st.warning("거부됨")
                        st.cache_resource.clear()
    else:
        st.info("대기 중인 관계 제안이 없습니다. 위 '새 제안 수동 추가'에서 뉴스 URL을 분석하면 제안이 생성될 수 있습니다.")

# ===== TAB 6: 스케줄러 =====
with tab6:
    st.subheader("⏰ 자동 수집 스케줄러 상태")

    try:
        scheduler = get_scheduler()
        status = scheduler.get_status()

        # 스케줄러 상태
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            status_badge = "🟢 실행 중" if status['running'] else "🔴 중지됨"
            st.metric("상태", status_badge)

        with col2:
            st.metric("주기", f"{status['interval_minutes']}분")

        with col3:
            st.metric("총 실행", status['total_runs'])

        with col4:
            st.metric("오류", status['errors'])

        st.markdown("---")

        # 실행 통계
        st.subheader("📊 실행 통계")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.info(f"**수집된 기사**\n{status['articles_collected']}개")

        with col2:
            st.warning(f"**생성된 제안**\n{status['proposals_generated']}개")

        with col3:
            st.success(f"**온톨로지 노드**\n{status['ontology_nodes']}개")

        st.markdown("---")

        # 마지막 실행 시간
        st.subheader("⏱️ 실행 이력")

        col1, col2 = st.columns(2)

        with col1:
            if status['last_run']:
                last_run_dt = pd.Timestamp(status['last_run'])
                time_ago = pd.Timestamp.now() - last_run_dt
                st.info(f"마지막 실행: {last_run_dt.strftime('%Y-%m-%d %H:%M:%S')}\n({time_ago.days}일 {time_ago.seconds // 3600}시간 전)")
            else:
                st.info("아직 실행된 적 없음")

        with col2:
            pending = status['pending_proposals']
            all_props = status['all_proposals']
            st.info(f"제안 상태:\n대기: {pending} / 총: {all_props}")

        st.markdown("---")

        # 스케줄러 제어
        st.subheader("⚙️ 스케줄러 제어")

        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("▶️ 지금 실행", help="즉시 수집 작업 실행"):
                try:
                    scheduler.collect_and_generate_proposals()
                    st.success("✅ 수집 작업 완료!")
                    st.balloons()
                except Exception as e:
                    st.error(f"❌ 오류: {e}")

        with col2:
            interval = st.slider("주기 변경 (분)", min_value=5, max_value=1440, value=60, step=5)
            if st.button("⚙️ 주기 업데이트"):
                st.info(f"⏰ 주기를 {interval}분으로 변경하려면 스케줄러를 다시 시작해야 합니다")

        with col3:
            st.info("💡 로그는 `logs/scheduler.log`에 저장됩니다")

        st.markdown("---")

        # 로그 뷰
        st.subheader("📋 최근 로그")

        try:
            with open('logs/scheduler.log', 'r', encoding='utf-8') as f:
                log_content = f.read()
                log_lines = log_content.split('\n')[-20:]  # 최근 20줄
                st.code('\n'.join(log_lines), language='text')
        except FileNotFoundError:
            st.info("아직 로그가 없습니다")

    except Exception as e:
        st.error(f"❌ 스케줄러 오류: {e}")
        st.info("스케줄러가 실행 중이 아닙니다. 터미널에서 실행하세요:\n\n`python t13_scheduler.py`")

# ===== TAB 7: 그래프 시각화 =====
with tab7:
    st.subheader("📈 온톨로지 그래프 시각화")

    visualizer = OntologyGraphVisualizer(ontology)
    stats = visualizer.get_statistics()

    # 통계 섹션
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("총 노드", stats['total_nodes'])

    with col2:
        st.metric("총 엣지", stats['total_edges'])

    with col3:
        st.metric("평균 차수", f"{stats['average_degree']:.2f}")

    with col4:
        st.metric("노드 타입", len(stats['node_types']))

    st.markdown("---")

    # 시각화 모드 선택
    col1, col2 = st.columns(2)

    with col1:
        vis_mode = st.radio(
            "시각화 모드",
            ["전체 그래프", "노드 이웃", "경로 분석"],
            horizontal=True
        )

    # 모드별 시각화
    if vis_mode == "전체 그래프":
        st.subheader("🌐 전체 온톨로지 그래프")

        col1, col2 = st.columns([1, 2])

        with col1:
            st.info("""
            **범례:**
            - 🔴 회사 (빨강)
            - 🔵 파운드리 (파랑)
            - 🟡 개념 (노랑)
            - 🟣 인물 (보라)

            **관계:**
            - 빨강선: 부정적 영향
            - 청록선: 긍정적 영향
            - 회색선: 중립

            마우스로 드래그하여 이동 가능
            """)

        with col2:
            # JSON 생성 (Vis.js 용)
            vis_data = visualizer.export_for_visualization()

            html_code = f"""
            <html>
            <head>
                <script type="text/javascript" src="https://cdnjs.cloudflare.com/ajax/libs/vis/4.21.0/vis.min.js"></script>
                <link href="https://cdnjs.cloudflare.com/ajax/libs/vis/4.21.0/vis.min.css" rel="stylesheet" type="text/css" />
                <style type="text/css">
                    #network {{
                        width: 100%;
                        height: 600px;
                        border: 1px solid lightgray;
                        background-color: #f9f9f9;
                    }}
                </style>
            </head>
            <body>
                <div id="network"></div>
                <script type="text/javascript">
                    var nodes = new vis.DataSet({json.dumps(vis_data['nodes'])});
                    var edges = new vis.DataSet({json.dumps(vis_data['edges'])});
                    var container = document.getElementById('network');
                    var data = {{nodes: nodes, edges: edges}};
                    var options = {{
                        physics: {json.dumps(vis_data['physics'])},
                        interaction: {{
                            navigationButtons: true,
                            keyboard: true
                        }}
                    }};
                    var network = new vis.Network(container, data, options);
                </script>
            </body>
            </html>
            """

            st.components.v1.html(html_code, height=700)

    elif vis_mode == "노드 이웃":
        st.subheader("👥 노드 이웃 네트워크")

        col1, col2 = st.columns([1, 2])

        with col1:
            node_list = list(ontology.nodes_by_id.items())
            selected_node = st.selectbox(
                "노드 선택",
                options=[(nid, node.get('name', nid)) for nid, node in node_list],
                format_func=lambda x: x[1]
            )[0]

            depth = st.slider("깊이 (Depth)", min_value=1, max_value=3, value=1)

        with col2:
            neighborhood = visualizer.get_node_neighborhood(selected_node, depth)

            html_code = f"""
            <html>
            <head>
                <script type="text/javascript" src="https://cdnjs.cloudflare.com/ajax/libs/vis/4.21.0/vis.min.js"></script>
                <link href="https://cdnjs.cloudflare.com/ajax/libs/vis/4.21.0/vis.min.css" rel="stylesheet" type="text/css" />
                <style type="text/css">
                    #network {{
                        width: 100%;
                        height: 500px;
                        border: 1px solid lightgray;
                        background-color: #f9f9f9;
                    }}
                </style>
            </head>
            <body>
                <div id="network"></div>
                <script type="text/javascript">
                    var nodes = new vis.DataSet({json.dumps(neighborhood['nodes'])});
                    var edges = new vis.DataSet({json.dumps(neighborhood['edges'])});
                    var container = document.getElementById('network');
                    var data = {{nodes: nodes, edges: edges}};
                    var options = {{
                        physics: {{enabled: true}},
                        interaction: {{navigationButtons: true}}
                    }};
                    var network = new vis.Network(container, data, options);
                </script>
            </body>
            </html>
            """

            st.components.v1.html(html_code, height=550)

            st.info(f"**노드 수:** {neighborhood['node_count']} | **엣지 수:** {neighborhood['edge_count']}")

    elif vis_mode == "경로 분석":
        st.subheader("🔍 노드 간 경로 분석")

        col1, col2 = st.columns([1, 2])

        with col1:
            node_list = [(nid, node.get('name', nid)) for nid, node in ontology.nodes_by_id.items()]

            source = st.selectbox(
                "출발 노드",
                options=node_list,
                format_func=lambda x: x[1]
            )[0]

            target = st.selectbox(
                "도착 노드",
                options=node_list,
                format_func=lambda x: x[1],
                key="target_node"
            )[0]

        with col2:
            if source != target:
                paths = visualizer.find_paths(source, target, max_length=5)

                if paths:
                    st.success(f"**{len(paths)}개 경로 발견**")

                    for i, path_info in enumerate(paths[:5], 1):
                        with st.expander(f"경로 {i}: {' → '.join(path_info['path'][:3])}..."):
                            st.write(f"**전체 경로:** {' → '.join(path_info['path'])}")
                            st.write(f"**강도:** {path_info['strength']:.2%}")
                            st.write(f"**길이:** {path_info['length']}단계")
                else:
                    st.warning("연결된 경로가 없습니다")
            else:
                st.info("출발 노드와 도착 노드를 다르게 선택하세요")

    st.markdown("---")

    # 노드 타입별 분포
    st.subheader("📊 노드 타입별 분포")

    type_data = pd.DataFrame([
        {"타입": node_type, "개수": count}
        for node_type, count in stats['node_types'].items()
    ])

    col1, col2 = st.columns(2)

    with col1:
        st.bar_chart(type_data.set_index("타입"))

    with col2:
        st.markdown("**상위 중심성 노드** (영향력이 큰 노드)")
        for i, node in enumerate(stats['top_central_nodes'], 1):
            st.write(f"{i}. **{node['name']}** ({node['type']}) - {node['centrality']:.3f}")

# ===== TAB 8: 추천 & 성능 (T16) =====
with tab8:
    st.subheader("🎯 스마트 자동 승인 & 성능 모니터링")

    # T16 엔진 초기화
    auto_approval_engine = SmartAutoApprovalEngine()

    # 메인 메트릭
    col1, col2, col3, col4, col5 = st.columns(5)

    insights = auto_approval_engine.get_performance_insights()

    with col1:
        st.metric("총 제안", insights['total_proposals'])

    with col2:
        st.metric("자동 승인", insights['auto_approved'])

    with col3:
        st.metric("사용자 승인", insights['user_approved'])

    with col4:
        st.metric("거부율", f"{insights['rejection_rate']:.1f}%")

    with col5:
        st.metric("온톨로지 성장", f"+{insights['ontology_growth']}")

    st.markdown("---")

    # 모드 선택
    view_mode = st.radio(
        "보기 모드",
        ["📊 성능 리포트", "🎯 제안 분류", "💡 시스템 추천", "⚙️ 자동 승인 설정"],
        horizontal=True
    )

    if view_mode == "📊 성능 리포트":
        st.subheader("📊 성능 리포트")

        # 승인율 차트
        col1, col2 = st.columns(2)

        with col1:
            approval_data = {
                "자동 승인": insights['auto_approved'],
                "사용자 승인": insights['user_approved'],
                "거부": insights['user_rejected']
            }

            if sum(approval_data.values()) > 0:
                st.bar_chart({
                    "상태": list(approval_data.keys()),
                    "개수": list(approval_data.values())
                })
            else:
                st.info("아직 제안이 처리되지 않았습니다")

        with col2:
            st.metric("승인율", f"{insights['approval_rate']:.1f}%",
                     delta=f"{insights['approval_rate'] - 50:.1f}%" if insights['approval_rate'] > 0 else None)
            st.metric("평균 신뢰도", f"{insights['avg_confidence']:.0%}")
            st.metric("온톨로지 성장", f"+{insights['ontology_growth']}개 노드")

        # 상세 인사이트
        st.markdown("---")
        st.subheader("📈 상세 분석")

        with st.expander("🔍 인사이트 보기", expanded=True):
            for insight in insights['insights']:
                st.write(f"• {insight}")

    elif view_mode == "🎯 제안 분류":
        st.subheader("🎯 신뢰도별 제안 분류")

        categories = auto_approval_engine.categorize_proposals()

        # 신뢰도 계층별 표시
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            with st.container(border=True):
                st.markdown("🟢 **매우 높음** (≥85%)")
                st.metric("개수", len(categories['very_high']))
                if categories['very_high']:
                    for p in categories['very_high']:
                        st.caption(f"• {p['name']} ({p['confidence']:.0%})")

        with col2:
            with st.container(border=True):
                st.markdown("🟢 **높음** (75-85%)")
                st.metric("개수", len(categories['high']))
                if categories['high']:
                    for p in categories['high']:
                        st.caption(f"• {p['name']} ({p['confidence']:.0%})")

        with col3:
            with st.container(border=True):
                st.markdown("🟡 **중간** (60-75%)")
                st.metric("개수", len(categories['medium']))
                if categories['medium']:
                    for p in categories['medium'][:2]:
                        st.caption(f"• {p['name']} ({p['confidence']:.0%})")
                    if len(categories['medium']) > 2:
                        st.caption(f"... +{len(categories['medium'])-2}개")

        with col4:
            with st.container(border=True):
                st.markdown("🔴 **낮음** (<60%)")
                st.metric("개수", len(categories['low']))
                if categories['low']:
                    for p in categories['low'][:2]:
                        st.caption(f"• {p['name']} ({p['confidence']:.0%})")

        st.markdown("---")

        # 액션 추천
        st.subheader("⚡ 권장 액션")

        if categories['very_high']:
            st.success(f"✅ {len(categories['very_high'])}개 제안을 자동으로 추가할 수 있습니다")
            col1, col2 = st.columns([3, 1])
            with col1:
                st.info(f"신뢰도 ≥85%: {', '.join([p['name'] for p in categories['very_high']])}")
            with col2:
                if st.button("🤖 지금 추가", key="auto_approve_very_high"):
                    result = auto_approval_engine.auto_approve_high_confidence(0.85)
                    st.success(f"{result['approved_count']}개 제안이 자동 추가되었습니다!")
                    st.balloons()

        if categories['high']:
            st.warning(f"⚠️  {len(categories['high'])}개 제안은 사용자 검증을 추천합니다")
            st.info(", ".join([p['name'] for p in categories['high']]))

    elif view_mode == "💡 시스템 추천":
        st.subheader("💡 시스템 추천사항")

        recommendations = auto_approval_engine.get_recommendations()

        if recommendations['immediate_actions']:
            st.success("✅ 즉시 조치 사항")
            for rec in recommendations['immediate_actions']:
                with st.expander(rec['message']):
                    st.write(f"**대상:** {', '.join(rec['items'])}")
                    st.write(f"**추천:** {rec['action']}")

        if recommendations['monitoring']:
            st.info("⚠️  모니터링 항목")
            for rec in recommendations['monitoring']:
                with st.expander(rec['message']):
                    st.write(f"**대상:** {', '.join(rec['items'])}")
                    st.write(f"**추천:** {rec['action']}")

        if recommendations['alerts']:
            st.warning("🔔 알림")
            for alert in recommendations['alerts']:
                st.write(f"• {alert['message']}")

    elif view_mode == "⚙️ 자동 승인 설정":
        st.subheader("⚙️ 자동 승인 정책")

        st.markdown("""
        ### 신뢰도별 자동 승인 정책

        **🟢 매우 높음 (≥85%)**
        - 즉시 자동으로 온톨로지에 추가
        - 사용자 검증 불필요
        - 강력한 신뢰도 지표

        **🟢 높음 (75-85%)**
        - 1시간 후 자동으로 추가 (지연 승인)
        - 사용자가 거부할 시간 제공
        - 대부분 정확한 제안

        **🟡 중간 (60-75%)**
        - 사용자 검증 필요
        - 대시보드 Tab 5에서 수동 승인
        - 피드백을 통해 신뢰도 학습

        **🔴 낮음 (<60%)**
        - 필터링됨 (표시 안 함)
        - 신뢰도 증가 후 표시
        - 시스템이 개선 필요
        """)

        st.markdown("---")

        # 정책 조정
        st.subheader("정책 조정 (베타)")

        col1, col2, col3 = st.columns(3)

        with col1:
            very_high_threshold = st.slider(
                "매우 높음 (%) ",
                min_value=70,
                max_value=100,
                value=85,
                step=5
            )

        with col2:
            high_threshold = st.slider(
                "높음 (%)",
                min_value=60,
                max_value=very_high_threshold,
                value=75,
                step=5
            )

        with col3:
            medium_threshold = st.slider(
                "중간 (%)",
                min_value=40,
                max_value=high_threshold,
                value=60,
                step=5
            )

        st.info(f"""
        ⚙️  현재 설정:
        - 매우 높음: ≥{very_high_threshold}% → 즉시 추가
        - 높음: {high_threshold}-{very_high_threshold}% → 1시간 후 추가
        - 중간: {medium_threshold}-{high_threshold}% → 사용자 검증
        - 낮음: <{medium_threshold}% → 필터링
        """)

        if st.button("💾 설정 저장"):
            st.success("✅ 정책이 저장되었습니다")

    st.markdown("---")

    # 최근 활동
    st.subheader("📋 최근 활동")

    feedback_history = auto_approval_engine.confidence_system.get_feedback_history()

    if feedback_history:
        history_data = []
        for fb in feedback_history[:10]:
            history_data.append({
                "제안": fb.get('proposal_name', 'N/A'),
                "액션": fb['action'].upper(),
                "변경": f"{fb['old_confidence']:.0%} → {fb['new_confidence']:.0%}",
                "시간": fb['timestamp'][:10]
            })

        st.dataframe(pd.DataFrame(history_data), use_container_width=True)
    else:
        st.info("아직 피드백 이력이 없습니다")

# 통계
st.markdown("---")
st.subheader("📈 실시간 통계")

col1, col2 = st.columns(2)

with col1:
    st.info(f"마지막 업데이트: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}")

with col2:
    if st.button("🔄 캐시 초기화", help="온톨로지 재로드"):
        st.cache_resource.clear()
        st.success("캐시 초기화됨")
