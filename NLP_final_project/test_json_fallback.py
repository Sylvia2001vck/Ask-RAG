"""测试JSON后备方案"""
from retrieval import search_top_matches_parallel

# 测试香港数据
print("=" * 60)
print("测试1: 搜索'香港天气'")
print("=" * 60)
results = search_top_matches_parallel('香港天气', top_k=3, use_hk=True, use_fictional=False)
print(f"找到 {len(results)} 条结果")
for i, r in enumerate(results[:3], 1):
    title = r.get('metadata', {}).get('title', 'N/A')
    content = r.get('content', '')[:80]
    print(f"{i}. {title}")
    print(f"   {content}...")
    print()

# 测试虚构数据
print("=" * 60)
print("测试2: 搜索'Sereleia'")
print("=" * 60)
results = search_top_matches_parallel('Sereleia', top_k=3, use_hk=False, use_fictional=True)
print(f"找到 {len(results)} 条结果")
for i, r in enumerate(results[:3], 1):
    title = r.get('metadata', {}).get('title', 'N/A')
    content = r.get('content', '')[:80]
    print(f"{i}. {title}")
    print(f"   {content}...")
    print()

print("✅ 测试完成！")

