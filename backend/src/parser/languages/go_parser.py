from __future__ import annotations

import tree_sitter_go as tsgo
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

GO_LANGUAGE = Language(tsgo.language())


class GoParser(BaseLanguageParser):
    language_name = "go"
    supported_extensions = [".go"]

    def _build_parser(self) -> Parser:
        return Parser(GO_LANGUAGE)

    def parse(self, file_path: str, content: str) -> ParsedFile:
        tree = self._ts_parser.parse(content.encode())
        root = tree.root_node
        errors = ["Go parse errors"] if root.has_error else []

        entities: list[CodeEntity] = []
        imports: list[ImportInfo] = []

        for child in root.children:
            self._visit(child, content, file_path, entities, imports)

        return ParsedFile(
            file_path=file_path,
            language="go",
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
    ) -> None:
        t = node.type

        if t in ("import_declaration", "import_spec"):
            imports.append(self._parse_import(node, source))

        elif t == "function_declaration":
            e = self._parse_function(node, source, file_path, None)
            if e:
                entities.append(e)

        elif t == "method_declaration":
            e = self._parse_method(node, source, file_path)
            if e:
                entities.append(e)

        elif t == "type_declaration":
            for child in node.children:
                if child.type == "type_spec":
                    e = self._parse_type_spec(child, source, file_path)
                    if e:
                        entities.append(e)

        for child in node.children:
            self._visit(child, source, file_path, entities, imports)

    def _parse_import(self, node: Node, source: str) -> ImportInfo:
        text = self._text(node, source)
        module = text.strip().strip('"').strip("import").strip()
        return ImportInfo(module=module)

    def _parse_function(
        self,
        node: Node,
        source: str,
        file_path: str,
        receiver: str | None,
    ) -> CodeEntity | None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None
        name = self._text(name_node, source)
        params = self._get_params(node, source)
        return_type = ""
        result = node.child_by_field_name("result")
        if result:
            return_type = self._text(result, source)
        qualified = f"({receiver}).{name}" if receiver else name
        return CodeEntity(
            entity_type=EntityType.METHOD if receiver else EntityType.FUNCTION,
            name=name,
            qualified_name=qualified,
            location=self._location(node, file_path),
            language="go",
            source_code=self._text(node, source),
            parameters=params,
            return_type=return_type,
        )

    def _parse_method(self, node: Node, source: str, file_path: str) -> CodeEntity | None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None
        name = self._text(name_node, source)
        receiver = ""
        receiver_node = node.child_by_field_name("receiver")
        if receiver_node:
            for child in receiver_node.children:
                if child.type == "parameter_declaration":
                    for c in child.children:
                        if c.type == "type_identifier":
                            receiver = self._text(c, source)
        params = self._get_params(node, source)
        return CodeEntity(
            entity_type=EntityType.METHOD,
            name=name,
            qualified_name=f"({receiver}).{name}" if receiver else name,
            location=self._location(node, file_path),
            language="go",
            source_code=self._text(node, source),
            parameters=params,
        )

    def _parse_type_spec(self, node: Node, source: str, file_path: str) -> CodeEntity | None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None
        name = self._text(name_node, source)
        type_node = node.child_by_field_name("type")
        entity_type = EntityType.CLASS
        if type_node and type_node.type == "interface_type":
            entity_type = EntityType.INTERFACE
        return CodeEntity(
            entity_type=entity_type,
            name=name,
            qualified_name=name,
            location=self._location(node, file_path),
            language="go",
            source_code=self._text(node, source),
        )

    def _get_params(self, node: Node, source: str) -> list[ParameterInfo]:
        params: list[ParameterInfo] = []
        params_node = node.child_by_field_name("parameters")
        if not params_node:
            return params
        for child in params_node.children:
            if child.type == "parameter_declaration":
                names: list[str] = []
                ptype = ""
                for c in child.children:
                    if c.type == "identifier":
                        names.append(self._text(c, source))
                    elif c.type not in (",",):
                        ptype = self._text(c, source)
                for pname in names:
                    params.append(ParameterInfo(name=pname, type_hint=ptype))
        return params
