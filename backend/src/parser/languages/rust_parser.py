from __future__ import annotations

import tree_sitter_rust as tsrust
from tree_sitter import Language, Node, Parser

from src.parser.models.code_entity import (
    CodeEntity,
    CodeLocation,
    EntityType,
    ImportInfo,
    ParameterInfo,
    ParsedFile,
)

from .base_parser import BaseLanguageParser

RUST_LANGUAGE = Language(tsrust.language())


class RustParser(BaseLanguageParser):
    language_name = "rust"
    supported_extensions = [".rs"]

    def _build_parser(self) -> Parser:
        return Parser(RUST_LANGUAGE)

    def parse(self, file_path: str, content: str) -> ParsedFile:
        tree = self._ts_parser.parse(content.encode())
        root = tree.root_node
        errors = ["Rust parse errors"] if root.has_error else []
        entities: list[CodeEntity] = []
        imports: list[ImportInfo] = []
        for child in root.children:
            self._visit(child, content, file_path, entities, imports, None)
        return ParsedFile(
            file_path=file_path,
            language="rust",
            content=content,
            entities=entities,
            imports=imports,
            parse_errors=errors,
        )

    def _text(self, node: Node, source: str) -> str:
        return source[node.start_byte:node.end_byte]

    def _location(self, node: Node, file_path: str) -> CodeLocation:
        return CodeLocation(
            file_path=file_path,
            start_line=node.start_point[0] + 1,
            end_line=node.end_point[0] + 1,
        )

    def _visit(
        self,
        node: Node,
        source: str,
        file_path: str,
        entities: list[CodeEntity],
        imports: list[ImportInfo],
        parent: str | None,
    ) -> None:
        t = node.type

        if t == "use_declaration":
            imports.append(ImportInfo(module=self._text(node, source).replace("use ", "").rstrip(";")))
            return

        if t == "function_item":
            e = self._parse_function(node, source, file_path, parent)
            if e:
                entities.append(e)
            return

        if t in ("struct_item", "enum_item"):
            e = self._parse_struct_or_enum(node, source, file_path, t)
            if e:
                entities.append(e)
            return

        if t == "trait_item":
            e = self._parse_trait(node, source, file_path)
            if e:
                entities.append(e)
                for child in node.children:
                    self._visit(child, source, file_path, entities, imports, e.name)
            return

        if t == "impl_item":
            type_node = node.child_by_field_name("type")
            impl_name = self._text(type_node, source) if type_node else None
            for child in node.children:
                self._visit(child, source, file_path, entities, imports, impl_name)
            return

        for child in node.children:
            self._visit(child, source, file_path, entities, imports, parent)

    def _parse_function(
        self,
        node: Node,
        source: str,
        file_path: str,
        parent: str | None,
    ) -> CodeEntity | None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None
        name = self._text(name_node, source)
        is_async = any(c.type == "async" for c in node.children)
        params = self._get_params(node, source)
        ret_node = node.child_by_field_name("return_type")
        return_type = self._text(ret_node, source).lstrip("->").strip() if ret_node else ""
        return CodeEntity(
            entity_type=EntityType.METHOD if parent else EntityType.FUNCTION,
            name=name,
            qualified_name=f"{parent}::{name}" if parent else name,
            location=self._location(node, file_path),
            language="rust",
            source_code=self._text(node, source),
            is_async=is_async,
            parameters=params,
            return_type=return_type,
        )

    def _parse_struct_or_enum(
        self,
        node: Node,
        source: str,
        file_path: str,
        kind: str,
    ) -> CodeEntity | None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None
        name = self._text(name_node, source)
        etype = EntityType.CLASS if kind == "struct_item" else EntityType.ENUM
        return CodeEntity(
            entity_type=etype,
            name=name,
            qualified_name=name,
            location=self._location(node, file_path),
            language="rust",
            source_code=self._text(node, source),
        )

    def _parse_trait(self, node: Node, source: str, file_path: str) -> CodeEntity | None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None
        name = self._text(name_node, source)
        return CodeEntity(
            entity_type=EntityType.INTERFACE,
            name=name,
            qualified_name=name,
            location=self._location(node, file_path),
            language="rust",
            source_code=self._text(node, source),
        )

    def _get_params(self, node: Node, source: str) -> list[ParameterInfo]:
        params: list[ParameterInfo] = []
        params_node = node.child_by_field_name("parameters")
        if not params_node:
            return params
        for child in params_node.children:
            if child.type == "parameter":
                pname = ""
                ptype = ""
                for c in child.children:
                    if c.type == "identifier" and not pname:
                        pname = self._text(c, source)
                    elif c.type not in ("identifier", ":") and pname:
                        ptype = self._text(c, source)
                if pname:
                    params.append(ParameterInfo(name=pname, type_hint=ptype))
        return params
