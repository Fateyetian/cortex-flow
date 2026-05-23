from __future__ import annotations

import hashlib
from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class FragmentType(str, Enum):
    paper = "paper"
    xhs = "xhs"
    mp = "mp"
    text = "text"
    link = "link"


class Fragment(BaseModel):
    id: str                          # SHA256[:16]
    type: FragmentType
    domain: Optional[str] = None     # agentic_rl / world_model / strategy_game_benchmark
    title: str
    content: str
    url: Optional[str] = None
    source_file: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    language: str = "zh"
    quality_score: float = 0.0
    created_at: datetime = Field(default_factory=datetime.now)
    processed: bool = False

    @staticmethod
    def make_id(content: str) -> str:
        return hashlib.sha256(content.encode()).hexdigest()[:16]


class IdeaNote(BaseModel):
    id: str
    title: str
    insight: str
    elaboration: str
    score: float                     # 0-10
    domain: str
    source_fragments: List[str] = Field(default_factory=list)
    related_wiki_pages: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    exported_to_wiki: bool = False


class WikiPage(BaseModel):
    path: str
    domain: str
    title: str
    tags: List[str] = Field(default_factory=list)
    content: str
    sections: dict = Field(default_factory=dict)  # heading -> text
