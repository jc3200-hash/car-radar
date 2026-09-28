"""通病知识库：RAG + 向量数据库（Chroma，本地持久化）。

检索流程：
1. 元数据过滤：按底盘、车型、年份筛出这台车适用的通病
2. 与卖家描述交叉比对：描述逐句检索（关键词命中 或 向量距离足够近）→ 标记"已处理 / 提到 / 未提及"
3. 生成：有 Claude 时，把检索结果和描述交给 LLM 写一段针对这台车的总结；否则用模板
"""
import json
import logging
import re
from pathlib import Path

import chromadb
from pydantic import BaseModel

from app import llm
from app.condition.rules import split_clauses
from app.config import DATA_DIR
from app.schemas import KnownIssue, KnownIssuesReport

log = logging.getLogger(__name__)

SEED_DIR = Path(__file__).parent / "data"
COLLECTION = "known_issues"
# 余弦距离阈值：小于它才算语义命中（all-MiniLM-L6-v2，按 W211 样例描述调出来的经验值）
MAX_DISTANCE = 0.5

_FIX = (r"(replaced|replacement|repaired|fixed|rebuilt|new|updated|upgraded|resolved|done|serviced|"
        r"service|flush(ed)?|refreshed|performed|installed|addressed|corrected|completed)")
FIX_WORDS = re.compile(rf"\b{_FIX}\b")
# "has not been replaced" / "needs to be replaced" 这类说法不算已处理
NEGATED_FIX = re.compile(rf"\b(not|never|n't|yet to be|needs? to be|due to be|will need)\b[\w\s]{{0,15}}\b{_FIX}\b")
# "no rust" / "rust-free" 这类说法视为卖家称无此问题
NEGATION = re.compile(r"\b(no|free of|without|never had|zero)\b|[- ]free\b")


def _addresses(clause: str) -> bool:
    lower = clause.lower()
    if NEGATED_FIX.search(lower):
        return False
    return bool(FIX_WORDS.search(lower) or NEGATION.search(lower))

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}
STATUS_ORDER = {"mentioned": 0, "unknown": 1, "addressed": 2}

SUMMARY_PROMPT = """你是帮美国二手车买家看车的顾问。下面是一台车适用的已知通病（来自知识库检索），
以及每条通病与卖家描述交叉比对的结果（addressed = 卖家称已处理或无此问题，mentioned = 描述中出现了相关迹象，unknown = 描述未提及）。
请用简体中文写 2–4 句总结：这台车最该优先确认哪些通病、卖家描述已经覆盖了哪些。只依据给出的资料，不要编造。"""


class _Summary(BaseModel):
    summary: str


class KnowledgeBase:
    def __init__(self) -> None:
        self._collection = None
        self._issues: dict[str, dict] = {}

    # ---------- 入库 ----------
    @property
    def collection(self):
        """延迟初始化：第一次用到时连接 Chroma 并导入种子数据。"""
        if self._collection is None:
            client = chromadb.PersistentClient(path=str(DATA_DIR / "chroma"))
            self._collection = client.get_or_create_collection(
                COLLECTION, metadata={"hnsw:space": "cosine"})
            self.ingest(self._load_seed())
        return self._collection

    @staticmethod
    def _load_seed() -> list[dict]:
        docs = []
        for path in sorted(SEED_DIR.glob("*.json")):
            docs += json.loads(path.read_text(encoding="utf-8"))["issues"]
        return docs

    def ingest(self, documents: list[dict]) -> int:
        """导入通病资料（结构见 data/w211_e350.json）。按 id upsert，并删除种子里已不存在的条目。"""
        col = self._collection
        self._issues = {d["id"]: d for d in documents}
        col.upsert(
            ids=[d["id"] for d in documents],
            documents=[d["search_text"] for d in documents],
            metadatas=[{
                "chassis": d["chassis"],
                "models": ",".join(d["models"]),
                "year_from": d["year_from"],
                "year_to": d["year_to"],
                "severity": d["severity"],
            } for d in documents],
        )
        stale = set(col.get(include=[])["ids"]) - self._issues.keys()
        if stale:
            col.delete(ids=list(stale))
        return len(documents)

    # ---------- 检索 ----------
    def query_known_issues(self, chassis: str, model: str, year: int | None,
                           description: str | None = None) -> KnownIssuesReport:
        col = self.collection
        where = {"chassis": chassis}
        if year is not None:
            where = {"$and": [where, {"year_from": {"$lte": year}}, {"year_to": {"$gte": year}}]}
        got = col.get(where=where, include=["metadatas"])
        ids = [i for i, m in zip(got["ids"], got["metadatas"]) if model in m["models"].split(",")]

        issues = [self._to_issue(i) for i in ids]
        if description and description.strip() and issues:
            self._cross_check(issues, description, chassis)
        issues.sort(key=lambda x: (STATUS_ORDER[x.status], SEVERITY_ORDER[x.severity]))

        report = KnownIssuesReport(chassis=chassis, model=model, year=year, issues=issues)
        self._summarize(report, description)
        return report

    def _to_issue(self, issue_id: str) -> KnownIssue:
        d = self._issues[issue_id]
        years = f"{d['year_from']}" if d["year_from"] == d["year_to"] else f"{d['year_from']}–{d['year_to']}"
        return KnownIssue(
            id=d["id"], title=d["title"], component=d["component"], severity=d["severity"],
            years_affected=years, description=d["description"], symptoms=d["symptoms"],
            check_tips=d["check_tips"], typical_repair_cost=d.get("typical_repair_cost"),
        )

    def _cross_check(self, issues: list[KnownIssue], description: str, chassis: str) -> None:
        """描述逐分句与通病匹配：关键词命中，或向量距离 < MAX_DISTANCE。"""
        sentences = split_clauses(description)
        if not sentences:
            return
        by_id = {i.id: i for i in issues}
        hits: dict[str, list[str]] = {i.id: [] for i in issues}

        for sentence in sentences:
            lower = sentence.lower()
            for issue in issues:
                if any(re.search(rf"\b{re.escape(k)}\b", lower) for k in self._issues[issue.id]["keywords"]):
                    hits[issue.id].append(sentence)

        result = self.collection.query(query_texts=sentences, n_results=min(3, len(self._issues)),
                                       where={"chassis": chassis}, include=["distances"])
        for sentence, ids, dists in zip(sentences, result["ids"], result["distances"]):
            for issue_id, dist in zip(ids, dists):
                if dist < MAX_DISTANCE and issue_id in hits and sentence not in hits[issue_id]:
                    hits[issue_id].append(sentence)

        for issue_id, matched in hits.items():
            if not matched:
                continue
            issue = by_id[issue_id]
            addressed = [s for s in matched if _addresses(s)]
            issue.status = "addressed" if addressed else "mentioned"
            issue.evidence = (addressed or matched)[0]

    # ---------- 生成 ----------
    def _summarize(self, report: KnownIssuesReport, description: str | None) -> None:
        if not report.issues:
            report.summary = "知识库里暂时没有这台车适用的通病记录。"
            report.engine = "none"
            return

        if llm.is_available():
            try:
                context = json.dumps([i.model_dump(include={"title", "severity", "description", "status", "evidence"})
                                      for i in report.issues], ensure_ascii=False, indent=1)
                user = (f"车辆：{report.year} {report.model} ({report.chassis})\n\n"
                        f"通病检索结果：\n{context}\n\n卖家描述：\n{description or '（未提供）'}")
                report.summary = llm.parse(SUMMARY_PROMPT, user, _Summary).summary
                report.engine = "llm"
                return
            except llm.LLMError as e:
                log.warning("LLM 通病总结失败，改用模板：%s", e)
                report.engine_note = f"Claude 调用失败（{e}），总结改用模板"
        else:
            report.engine_note = "未配置 ANTHROPIC_API_KEY，总结使用模板；检索与比对不受影响"

        report.engine = "rules"
        report.summary = _template_summary(report, bool(description and description.strip()))


def _template_summary(report: KnownIssuesReport, has_description: bool) -> str:
    high = [i for i in report.issues if i.severity == "high"]
    parts = [f"{report.year} 款 {report.model} 有 {len(report.issues)} 项已知通病，其中高风险 {len(high)} 项"
             + (f"（{'、'.join(i.title for i in high)}）" if high else "") + "。"]
    if not has_description:
        parts.append("填入卖家描述后，可以自动比对哪些通病已经处理过。")
        return "".join(parts)
    addressed = [i.title for i in report.issues if i.status == "addressed"]
    mentioned = [i.title for i in report.issues if i.status == "mentioned"]
    open_high = [i.title for i in high if i.status != "addressed"]
    if addressed:
        parts.append(f"卖家称已处理：{'、'.join(addressed)}。")
    if mentioned:
        parts.append(f"描述中出现相关迹象、需重点确认：{'、'.join(mentioned)}。")
    if open_high:
        parts.append(f"尚未确认的高风险项：{'、'.join(open_high)}，建议购车前向卖家要单据或做 PPI。")
    return "".join(parts)
