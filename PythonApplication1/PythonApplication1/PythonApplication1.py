
"""在 Visual Studio 中运行此文件，验证星野员工小助手的本地 RAG 检索。"""

from pathlib import Path
import json
import sys


WORKSPACE = Path(__file__).resolve().parents[2]
APP_DIR = WORKSPACE / "星野员工小助手"
KNOWLEDGE_DIR = WORKSPACE / "员工手册知识库" / "知识条目"
INDEX_PATH = WORKSPACE / "员工手册知识库" / "知识库索引.json"
sys.path.insert(0, str(APP_DIR))

from rag import KnowledgeBase  # noqa: E402


def main() -> None:
    knowledge_base = KnowledgeBase(KNOWLEDGE_DIR)
    expected_chunks = json.loads(INDEX_PATH.read_text(encoding="utf-8"))["条目数量"]
    assert len(knowledge_base.chunks) == expected_chunks, "知识片段数量与索引不一致。"

    result = knowledge_base.answer("忘记打卡可以补几次？")
    assert result["grounded"], "未找到与考勤补卡相关的知识。"
    assert "每月最多补卡 3 次" in result["answer"], "检索结果与员工手册不一致。"
    assert result["answer"].endswith("【出处：员工手册 · 考勤-补卡】"), "回答未附正确出处。"
    assert len(result["answer"]) <= 120, "回答超过 120 字。"

    annual_leave = knowledge_base.answer("我试用期能休年假吗？")
    assert annual_leave["grounded"], "未找到年假规定。"
    assert "试用期员工不享有年假" in annual_leave["answer"], "遗漏试用期限制。"
    assert len(annual_leave["answer"]) <= 120, "年假回答超过 120 字。"

    unknown = knowledge_base.answer("公司有婚假规定吗？")
    assert unknown["answer"] == "手册里没有找到这条规定，建议联系 HR 确认。", "未命中回复不符合规则。"

    late = knowledge_base.answer("考勤迟到一次罚多少钱？")
    assert late["answer"] == "手册里没有找到这条规定，建议联系 HR 确认。", "无关词命中导致了错误回答。"

    print("RAG 验证通过")
    print(f"已加载知识片段：{len(knowledge_base.chunks)}")
    print(f"示例回答：{result['answer']}")
    print(f"首个来源：{result['sources'][0]['source']} / {result['sources'][0]['heading']}")


if __name__ == "__main__":
    main()
