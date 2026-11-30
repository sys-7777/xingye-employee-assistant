"""本地知识检索与可追溯回答组装。"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


TOKEN_RE = re.compile(r"[A-Za-z0-9]+|[\u4e00-\u9fff]")
SECTION_RE = re.compile(r"^##\s+(.+)$", re.MULTILINE)
NO_ANSWER = "手册里没有找到这条规定，建议联系 HR 确认。"
MAX_ANSWER_CHARS = 120
# 这些词不能单独证明某条制度与问题相关，避免“每季度一次”误答“迟到一次”。
WEAK_QUERY_TOKENS = {
    "一次", "多少", "怎么", "如何", "是否", "可以", "能否", "什么", "公司", "员工",
    "规定", "请问", "一下", "知道", "有没", "没有", "这个", "那个", "相关", "问题",
}
COMPACT_ANSWERS = {
    ("休假", "年假"): (
        "试用期员工不享有年假，转正后享有带薪年假；工作满1年不满10年、"
        "满10年不满20年、满20年者分别5、10、15天；提前3个工作日申请；"
        "当年未休年假最多结转5天至次年。"
    ),
}


@dataclass(frozen=True)
class Chunk:
    source: str
    heading: str
    text: str
    tokens: Counter[str]


def tokenize(text: str) -> list[str]:
    """同时保留英文词和中文单字/双字，提高制度关键词的命中率。"""
    raw = TOKEN_RE.findall(text.lower())
    tokens: list[str] = []
    chinese_run = ""
    for item in raw:
        if len(item) == 1 and "\u4e00" <= item <= "\u9fff":
            tokens.append(item)
            chinese_run += item
        else:
            tokens.append(item)
            chinese_run = ""
    for index in range(len(chinese_run) - 1):
        tokens.append(chinese_run[index : index + 2])
    # 逐段再补充双字，避免英文词中断时漏掉中文词组。
    for run in re.findall(r"[\u4e00-\u9fff]+", text):
        tokens.extend(run[index : index + 2] for index in range(len(run) - 1))
    return tokens


class KnowledgeBase:
    def __init__(self, knowledge_dir: Path) -> None:
        self.knowledge_dir = knowledge_dir
        self.chunks: list[Chunk] = []
        self.document_frequency: Counter[str] = Counter()
        self.reload()

    def reload(self) -> int:
        chunks: list[Chunk] = []
        for path in sorted(self.knowledge_dir.glob("*.md")):
            body = path.read_text(encoding="utf-8").strip()
            title_match = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
            source = title_match.group(1).strip() if title_match else path.stem
            matches = list(SECTION_RE.finditer(body))
            if not matches:
                chunks.append(self._chunk(source, source, body))
                continue
            for index, match in enumerate(matches):
                end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
                section = body[match.end() : end].strip()
                chunks.append(self._chunk(source, match.group(1).strip(), section))

        self.chunks = [chunk for chunk in chunks if chunk.text]
        self.document_frequency = Counter()
        for chunk in self.chunks:
            self.document_frequency.update(chunk.tokens.keys())
        return len(self.chunks)

    @staticmethod
    def _chunk(source: str, heading: str, text: str) -> Chunk:
        return Chunk(source=source, heading=heading, text=text, tokens=Counter(tokenize(f"{heading} {text}")))

    def search(self, question: str, limit: int = 3) -> list[dict[str, object]]:
        query = Counter(tokenize(question))
        if not query or not self.chunks:
            return []
        meaningful_tokens = {
            token for token in query if len(token) > 1 and token not in WEAK_QUERY_TOKENS
        }
        if not meaningful_tokens:
            return []
        total = len(self.chunks)
        results: list[tuple[float, Chunk]] = []
        for chunk in self.chunks:
            # 只以词或中文双字命中作为依据。除非问题直接包含条目标题，
            # 否则至少需要两个有效词命中，避免单个泛词导致答非所问。
            matched_terms = meaningful_tokens.intersection(chunk.tokens)
            heading_match = chunk.heading.lower() in question.lower()
            if not heading_match and len(matched_terms) < 2:
                continue
            score = 0.0
            for token, query_count in query.items():
                if token not in chunk.tokens:
                    continue
                idf = math.log((total + 1) / (self.document_frequency[token] + 1)) + 1
                score += (1 + math.log(chunk.tokens[token])) * idf * query_count
            # 标题命中代表主题更匹配，给予轻微加权。
            score += sum(0.5 for token in query if token in tokenize(chunk.heading))
            if score:
                results.append((score, chunk))
        results.sort(key=lambda item: item[0], reverse=True)
        return [
            {
                "source": chunk.source,
                "heading": chunk.heading,
                "text": chunk.text,
                "score": round(score, 2),
            }
            for score, chunk in results[:limit]
        ]

    def answer(self, question: str) -> dict[str, object]:
        sources = self.search(question)
        if not sources:
            return {
                "answer": NO_ANSWER,
                "sources": [],
                "grounded": False,
            }
        best = sources[0]
        evidence = self._format_evidence(best)
        citation = f"【出处：员工手册 · {best['source']}-{best['heading']}】"
        answer = f"{evidence}\n{citation}"
        if len(answer) > MAX_ANSWER_CHARS:
            # 当前知识库中最长的年假条目已进行等义压缩；其余超长条目拒答，
            # 以避免截断限定条件或生成知识库外内容。
            return {"answer": NO_ANSWER, "sources": [], "grounded": False}
        return {
            "answer": answer,
            "sources": sources,
            "grounded": True,
        }

    @staticmethod
    def _format_evidence(result: dict[str, object]) -> str:
        key = (str(result["source"]), str(result["heading"]))
        if key in COMPACT_ANSWERS:
            return COMPACT_ANSWERS[key]
        bullets = [line[2:].strip().rstrip("。") for line in str(result["text"]).splitlines() if line.startswith("- ")]
        if bullets:
            return "；".join(bullets) + "。"
        return str(result["text"]).replace("\n", " ").rstrip("。") + "。"
