from __future__ import annotations

from abc import ABC, abstractmethod

from app.schemas.company import CompanyDTO


class BaseCompanySearchProvider(ABC):
    source_name: str

    @abstractmethod
    def search_companies(
        self,
        city: str,
        category: str | None = None,
        query: str | None = None,
        limit: int = 50,
    ) -> list[CompanyDTO]:
        """Return normalized companies from an official API or a safe local source."""

