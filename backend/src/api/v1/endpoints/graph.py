from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from src.api.v1.schemas.common import APIResponse
from src.core.logging import get_logger
from src.knowledge_graph.queries.graph_queries import GraphQueryEngine

logger = get_logger(__name__)
router = APIRouter(prefix="/graph", tags=["graph"])


def get_graph_engine() -> GraphQueryEngine:
    return GraphQueryEngine()


@router.get("/function/{name}")
async def find_function(
    name: str,
    repo_id: str | None = Query(default=None),
) -> APIResponse[list]:
    engine = get_graph_engine()
    results = await engine.find_function(name, repo_id)
    return APIResponse(data=results)


@router.get("/function/{function_id}/callers")
async def get_callers(
    function_id: str,
    depth: int = Query(default=2, ge=1, le=5),
) -> APIResponse[list]:
    engine = get_graph_engine()
    results = await engine.get_callers(function_id, depth)
    return APIResponse(data=results)


@router.get("/function/{function_id}/callees")
async def get_callees(
    function_id: str,
    depth: int = Query(default=2, ge=1, le=5),
) -> APIResponse[list]:
    engine = get_graph_engine()
    results = await engine.get_callees(function_id, depth)
    return APIResponse(data=results)


@router.get("/class/{class_name}/hierarchy")
async def get_class_hierarchy(class_name: str) -> APIResponse[list]:
    engine = get_graph_engine()
    results = await engine.get_class_hierarchy(class_name)
    return APIResponse(data=results)


@router.get("/repository/{repo_id}/overview")
async def get_repo_overview(repo_id: str) -> APIResponse[dict]:
    engine = get_graph_engine()
    result = await engine.get_repository_overview(repo_id)
    if not result:
        raise HTTPException(status_code=404, detail="Repository not found in graph")
    return APIResponse(data=result)


@router.get("/repository/{repo_id}/orphan-functions")
async def get_orphan_functions(repo_id: str) -> APIResponse[list]:
    engine = get_graph_engine()
    results = await engine.get_orphan_functions(repo_id)
    return APIResponse(data=results, message=f"Found {len(results)} potentially dead functions")


@router.get("/file/impact")
async def get_impact_analysis(
    file_path: str = Query(),
    depth: int = Query(default=3, ge=1, le=5),
) -> APIResponse[list]:
    engine = get_graph_engine()
    results = await engine.get_impact_analysis(file_path, depth)
    return APIResponse(data=results)
