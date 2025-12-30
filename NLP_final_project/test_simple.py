"""
简单测试脚本 - 验证程序基本功能
"""
from rag_main import rag_answer

print("=" * 60)
print("RAG系统简单测试")
print("=" * 60)
print()

# 测试1: 简单问候
print("测试1: 简单问候")
print("-" * 60)
result1 = rag_answer("你好")
print(f"回答: {result1[:200]}...")
print()

# 测试2: 实时信息查询
print("测试2: 实时信息查询")
print("-" * 60)
result2 = rag_answer("今天香港的天气怎么样？")
print(f"回答: {result2[:300]}...")
print()

print("=" * 60)
print("✅ 测试完成！")
print("=" * 60)

