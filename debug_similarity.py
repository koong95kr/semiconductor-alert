#!/usr/bin/env python3
from dedup_clustering import DuplicateDetector

detector = DuplicateDetector(threshold=0.40)

test_news = [
    {'title': 'Meta Cloud Entry Sparks Semiconductor Supply Glut Concerns', 'source': 'Bloomberg'},
    {'title': 'Meta Cloud Computing Entry Triggers Supply Glut Fears in Chip Market', 'source': 'Reuters'},
]

# find_similar_pairs 테스트
pairs = detector.find_similar_pairs(test_news)
print(f'find_similar_pairs 결과: {pairs}')
print()

# 직접 유사도 계산
titles = [item.get('title', '') for item in test_news]
embeddings = detector.embed_texts(titles)

print(f'Title 1: {titles[0]}')
print(f'Words 1: {embeddings[0]}')
print()

print(f'Title 2: {titles[1]}')
print(f'Words 2: {embeddings[1]}')
print()

sim = detector.compute_similarity(embeddings[0], embeddings[1])
print(f'유사도: {sim:.4f}')
print(f'임계값: {detector.threshold}')
print(f'감지됨: {sim >= detector.threshold}')
