"""模型筛选结果及完整生成聚合。"""

from dataclasses import dataclass

from pydantic import BaseModel, Field

from module_article import Article
from module_digest_item import DigestItem
from module_task import GenerationTask

from .model import Digest


class ArticleSummary(BaseModel):
    article_id: str
    summary: str = Field(min_length=1, max_length=800)
    reason: str = Field(min_length=1, max_length=400)
    score: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False, strict=True)


class DigestSummary(BaseModel):
    overview: str = Field(min_length=1, max_length=1600)
    articles: list[ArticleSummary] = Field(max_length=20)


@dataclass
class DigestGeneration:
    task: GenerationTask
    digest: Digest
    articles: list[Article]
    items: list[DigestItem]
    sources: list[dict]
    warnings: list[str]
    mode: str
    demo: bool
