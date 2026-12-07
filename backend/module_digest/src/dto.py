from pydantic import BaseModel, Field


class ArticleSummary(BaseModel):
    article_id: str
    summary: str = Field(min_length=1, max_length=800)


class DigestSummary(BaseModel):
    overview: str = Field(min_length=1, max_length=1600)
    articles: list[ArticleSummary] = Field(min_length=1, max_length=20)
