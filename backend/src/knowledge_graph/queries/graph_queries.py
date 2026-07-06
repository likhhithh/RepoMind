from __future__ import annotations

from typing import Any

from src.db.connections.neo4j_conn import run_query
from src.knowledge_graph.schema import graph_schema as schema


class GraphQueryEngine:
    """High-level query interface over the knowledge graph."""

    async def find_function(
        self, name: str, repo_id: str | None = None
    ) -> list[dict[str, Any]]:
        repo_filter = "AND r.id = $repo_id" if repo_id else ""
        cypher = f"""
        MATCH (f:{schema.FILE})-[:{schema.CONTAINS}]->(fn)
        WHERE fn.name = $name AND (fn:{schema.FUNCTION} OR fn:{schema.METHOD})
        MATCH (r:{schema.REPOSITORY})-[:{schema.CONTAINS}*1..2]->(f)
        WHERE 1=1 {repo_filter}
        RETURN fn.id AS id, fn.name AS name, fn.qualified_name AS qualified_name,
               fn.signature AS signature, fn.docstring AS docstring,
               fn.start_line AS start_line, fn.end_line AS end_line,
               f.path AS file_path, f.language AS language
        LIMIT 20
        """
        return await run_query(cypher, {"name": name, "repo_id": repo_id})

    async def get_callers(self, function_id: str, depth: int = 2) -> list[dict[str, Any]]:
        cypher = f"""
        MATCH (caller)-[:{schema.CALLS}*1..$depth]->(fn {{id: $fn_id}})
        RETURN DISTINCT caller.id AS id, caller.name AS name,
               caller.qualified_name AS qualified_name,
               labels(caller)[0] AS type
        LIMIT 50
        """
        return await run_query(cypher, {"fn_id": function_id, "depth": depth})

    async def get_callees(self, function_id: str, depth: int = 2) -> list[dict[str, Any]]:
        cypher = f"""
        MATCH (fn {{id: $fn_id}})-[:{schema.CALLS}*1..$depth]->(callee)
        RETURN DISTINCT callee.id AS id, callee.name AS name,
               callee.qualified_name AS qualified_name,
               labels(callee)[0] AS type
        LIMIT 50
        """
        return await run_query(cypher, {"fn_id": function_id, "depth": depth})

    async def get_class_hierarchy(self, class_name: str) -> list[dict[str, Any]]:
        cypher = f"""
        MATCH path = (child:{schema.CLASS})-[:{schema.EXTENDS}*1..5]->(parent)
        WHERE child.name = $class_name OR parent.name = $class_name
        RETURN [n IN nodes(path) | n.name] AS hierarchy,
               length(path) AS depth
        LIMIT 20
        """
        return await run_query(cypher, {"class_name": class_name})

    async def get_file_dependencies(self, file_path: str) -> list[dict[str, Any]]:
        cypher = f"""
        MATCH (f:{schema.FILE} {{path: $path}})-[:{schema.IMPORTS}]->(dep)
        RETURN dep.name AS dependency, labels(dep)[0] AS type
        """
        return await run_query(cypher, {"path": file_path})

    async def get_repository_overview(self, repo_id: str) -> dict[str, Any]:
        cypher = f"""
        MATCH (r:{schema.REPOSITORY} {{id: $repo_id}})
        OPTIONAL MATCH (r)-[:{schema.CONTAINS}*1..2]->(f:{schema.FILE})
        OPTIONAL MATCH (f)-[:{schema.CONTAINS}]->(fn:{schema.FUNCTION})
        OPTIONAL MATCH (f)-[:{schema.CONTAINS}]->(cls:{schema.CLASS})
        RETURN r.name AS name, r.full_name AS full_name,
               count(DISTINCT f) AS file_count,
               count(DISTINCT fn) AS function_count,
               count(DISTINCT cls) AS class_count
        """
        result = await run_query(cypher, {"repo_id": repo_id})
        return result[0] if result else {}

    async def find_similar_functions(
        self, function_name: str, limit: int = 10
    ) -> list[dict[str, Any]]:
        cypher = f"""
        CALL db.index.fulltext.queryNodes('code_search', $query)
        YIELD node, score
        RETURN node.id AS id, node.name AS name,
               node.qualified_name AS qualified_name,
               node.signature AS signature,
               labels(node)[0] AS type,
               score
        ORDER BY score DESC
        LIMIT $limit
        """
        return await run_query(cypher, {"query": function_name, "limit": limit})

    async def get_impact_analysis(
        self, file_path: str, depth: int = 3
    ) -> list[dict[str, Any]]:
        """Find all code that would be affected if this file changes."""
        cypher = f"""
        MATCH (f:{schema.FILE} {{path: $path}})
        MATCH (other:{schema.FILE})-[:{schema.IMPORTS}*1..$depth]->(f)
        RETURN DISTINCT other.path AS affected_file,
               other.language AS language
        LIMIT 100
        """
        return await run_query(cypher, {"path": file_path, "depth": depth})

    async def get_orphan_functions(self, repo_id: str) -> list[dict[str, Any]]:
        """Find functions that are never called (potential dead code)."""
        cypher = f"""
        MATCH (r:{schema.REPOSITORY} {{id: $repo_id}})-[:{schema.CONTAINS}*1..3]->(fn:{schema.FUNCTION})
        WHERE NOT (()-[:{schema.CALLS}]->(fn))
        AND fn.name <> '__init__'
        AND NOT fn.name STARTS WITH 'test_'
        RETURN fn.id AS id, fn.name AS name, fn.qualified_name AS qualified_name,
               fn.start_line AS line
        LIMIT 50
        """
        return await run_query(cypher, {"repo_id": repo_id})
