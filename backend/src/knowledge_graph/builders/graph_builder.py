from __future__ import annotations

import uuid
from typing import Any

from src.core.logging import get_logger
from src.db.connections.neo4j_conn import get_neo4j_session
from src.knowledge_graph.schema import graph_schema as schema
from src.parser.models.code_entity import CodeEntity, EntityType, ParsedFile

logger = get_logger(__name__)


class GraphBuilder:
    """Builds and updates the Neo4j knowledge graph from parsed code."""

    async def setup_schema(self) -> None:
        async with get_neo4j_session() as session:
            for query in schema.CONSTRAINTS + schema.INDEXES:
                try:
                    await session.run(query)
                except Exception as exc:
                    logger.warning("Schema setup warning", query=query[:60], error=str(exc))
        logger.info("Neo4j schema setup complete")

    async def upsert_repository(self, repo_id: str, name: str, full_name: str, **props: Any) -> None:
        cypher = f"""
        MERGE (r:{schema.REPOSITORY} {{id: $id}})
        SET r += $props
        """
        async with get_neo4j_session() as session:
            await session.run(cypher, {
                "id": repo_id,
                "props": {"name": name, "full_name": full_name, **props},
            })

    async def upsert_file(
        self,
        file_id: str,
        repo_id: str,
        path: str,
        language: str,
        **props: Any,
    ) -> None:
        cypher = f"""
        MERGE (f:{schema.FILE} {{id: $id}})
        SET f += $props
        WITH f
        MATCH (r:{schema.REPOSITORY} {{id: $repo_id}})
        MERGE (r)-[:{schema.CONTAINS}]->(f)
        """
        async with get_neo4j_session() as session:
            await session.run(cypher, {
                "id": file_id,
                "repo_id": repo_id,
                "props": {"path": path, "language": language, **props},
            })

    async def upsert_entities(
        self,
        parsed_file: ParsedFile,
        file_id: str,
        repo_id: str,
    ) -> None:
        async with get_neo4j_session() as session:
            for entity in parsed_file.entities:
                await self._upsert_entity(session, entity, file_id, repo_id)

            for imp in parsed_file.imports:
                await self._upsert_import(session, imp.module, file_id)

    async def _upsert_entity(
        self,
        session: Any,
        entity: CodeEntity,
        file_id: str,
        repo_id: str,
    ) -> None:
        label = self._entity_label(entity.entity_type)
        entity_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, entity.node_id))

        cypher = f"""
        MERGE (e:{label} {{id: $id}})
        SET e += $props
        WITH e
        MATCH (f:{schema.FILE} {{id: $file_id}})
        MERGE (f)-[:{schema.CONTAINS}]->(e)
        """
        props = {
            "name": entity.name,
            "qualified_name": entity.qualified_name,
            "signature": entity.signature,
            "docstring": entity.docstring,
            "language": entity.language,
            "start_line": entity.location.start_line,
            "end_line": entity.location.end_line,
            "is_async": entity.is_async,
            "is_static": entity.is_static,
            "visibility": entity.visibility,
            "decorators": entity.decorators,
            "return_type": entity.return_type,
        }
        await session.run(cypher, {"id": entity_id, "file_id": file_id, "props": props})

        for base in entity.base_classes:
            await self._upsert_inheritance(session, entity_id, base, schema.EXTENDS)

        for iface in entity.interfaces:
            await self._upsert_inheritance(session, entity_id, iface, schema.IMPLEMENTS)

        for call in entity.calls:
            await self._upsert_call(session, entity_id, call)

    async def _upsert_inheritance(
        self, session: Any, from_id: str, target_name: str, rel_type: str
    ) -> None:
        cypher = f"""
        MATCH (from {{id: $from_id}})
        MERGE (to {{name: $target_name}})
        MERGE (from)-[:{rel_type}]->(to)
        """
        await session.run(cypher, {"from_id": from_id, "target_name": target_name})

    async def _upsert_call(self, session: Any, caller_id: str, callee_name: str) -> None:
        cypher = f"""
        MATCH (caller {{id: $caller_id}})
        MERGE (callee {{name: $callee_name}})
        MERGE (caller)-[:{schema.CALLS}]->(callee)
        """
        await session.run(cypher, {"caller_id": caller_id, "callee_name": callee_name})

    async def _upsert_import(self, session: Any, module: str, file_id: str) -> None:
        if not module:
            return
        cypher = f"""
        MATCH (f:{schema.FILE} {{id: $file_id}})
        MERGE (lib:{schema.LIBRARY} {{name: $module}})
        MERGE (f)-[:{schema.IMPORTS}]->(lib)
        """
        await session.run(cypher, {"file_id": file_id, "module": module})

    def _entity_label(self, entity_type: EntityType) -> str:
        mapping = {
            EntityType.CLASS: schema.CLASS,
            EntityType.FUNCTION: schema.FUNCTION,
            EntityType.METHOD: schema.METHOD,
            EntityType.INTERFACE: schema.INTERFACE,
            EntityType.ENUM: schema.ENUM,
            EntityType.VARIABLE: schema.VARIABLE,
            EntityType.API_ENDPOINT: schema.API_ENDPOINT,
            EntityType.MODULE: schema.MODULE,
            EntityType.PACKAGE: schema.PACKAGE,
        }
        return mapping.get(entity_type, schema.FUNCTION)
