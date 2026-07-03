import feedparser
import json
from datetime import datetime
from typing import List, Dict, Optional
from anthropic import Anthropic

from semiconductor_ontology import SemiconductorOntology


class NewsAlert:
    def __init__(self, ontology: SemiconductorOntology, api_key: Optional[str] = None):
        self.ontology = ontology
        self.processed_items = set()
        try:
            self.client = Anthropic(api_key=api_key)
        except Exception:
            self.client = None

    def fetch_rss_feeds(self, feed_urls: List[str]) -> List[Dict]:
        """RSS 피드에서 뉴스 수집"""
        import requests

        all_items = []

        for url in feed_urls:
            try:
                # requests로 피드 다운로드
                response = requests.get(url, timeout=5)
                response.raise_for_status()

                # feedparser로 파싱
                feed = feedparser.parse(response.content)

                for entry in feed.entries[:5]:
                    item = {
                        'title': entry.get('title', ''),
                        'summary': entry.get('summary', ''),
                        'link': entry.get('link', ''),
                        'published': entry.get('published', datetime.now().isoformat()),
                        'source': feed.feed.get('title', 'Unknown')
                    }
                    item_hash = hash((item['title'], item['source']))
                    if item_hash not in self.processed_items:
                        all_items.append(item)
                        self.processed_items.add(item_hash)
            except Exception as e:
                print(f"Error fetching {url}: {e}")

        return all_items

    def filter_by_ontology(self, items: List[Dict]) -> List[Dict]:
        """온톨로지 엔티티 매칭으로 필터링"""
        filtered = []

        for item in items:
            text = f"{item['title']} {item['summary']}"
            detected = self.ontology.detect_entities(text)

            if detected:
                item['detected_entities'] = detected
                item['impact'] = self.ontology.propagate_impact(detected)
                filtered.append(item)

        return filtered

    def score_with_claude(self, item: Dict) -> Dict:
        """Claude API로 관련성/방향성 스코어링"""
        if not self.client:
            item['claude_score'] = {
                'relevance': 0.5,
                'sentiment': 'neutral',
                'impact_strength': 0.5,
                'key_insight': 'API 미설정'
            }
            return item

        title = item['title']
        summary = item['summary'][:400]
        detected = item.get('detected_entities', [])
        entity_names = [self.ontology.get_node_info(eid).get('name', eid) for eid in detected]

        prompt = f"""다음 반도체 산업 뉴스를 분석해주세요.

제목: {title}
요약: {summary}
감지된 엔티티: {', '.join(entity_names)}

다음을 JSON 형식으로 응답해주세요:
1. relevance: 0~1 범위의 관련성 점수
2. sentiment: "positive", "negative", "neutral" 중 하나
3. impact_strength: 0~1 범위의 영향 강도
4. key_insight: 한 줄 핵심 요약 (한국어, 30자 이내)

응답은 오직 JSON만 포함해주세요."""

        try:
            message = self.client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=256,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            response_text = message.content[0].text.strip()
            # JSON 블록 추출
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()

            score = json.loads(response_text)
            item['claude_score'] = score
        except Exception as e:
            print(f"Claude API error: {e}")
            item['claude_score'] = {
                'relevance': 0.5,
                'sentiment': 'neutral',
                'impact_strength': 0.5,
                'key_insight': 'API 오류'
            }

        return item

    def generate_alert(self, item: Dict) -> str:
        """알림 메시지 생성"""
        score = item.get('claude_score', {})
        sentiment = score.get('sentiment', 'neutral')
        impact = score.get('impact_strength', 0.5)
        insight = score.get('key_insight', 'N/A')
        entities = item.get('detected_entities', [])

        # 감정 아이콘
        emoji = {"positive": "🔺", "negative": "🔻", "neutral": "➖"}.get(sentiment, "❓")

        entity_names = [self.ontology.get_node_info(eid).get('name', eid) for eid in entities]
        entity_str = ", ".join(entity_names) if entity_names else "Unknown"

        alert = f"""{emoji} [{int(impact*100)}%] {item['title'][:60]}
   기업: {entity_str}
   요약: {insight}
   출처: {item['source']} | {item['link']}
"""
        return alert
