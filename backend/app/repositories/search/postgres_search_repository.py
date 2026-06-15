from typing import List, Dict, Any

from app.repositories.search import ISearchRepository


class PostgreSQLFTSSearchRepository(ISearchRepository):

    def __init__(self, database_url: str):
        self.database_url = database_url

    async def search(
        self,
        query: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        return []