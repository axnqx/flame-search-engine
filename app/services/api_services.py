"""Wire real search and document services into API handlers."""
from app.models import FindRequest, FindResponse, InspectRequest, InspectResponse
from app.services.search_service import SearchService
from app.services.document_service import InspectionService

search_service = SearchService()
inspection_service = InspectionService()

class SearchFacade:
    async def find(self, request: FindRequest) -> FindResponse:
        return await search_service.find(request)

class InspectionFacade:
    async def inspect(self, request: InspectRequest) -> InspectResponse:
        return await inspection_service.inspect(request)
