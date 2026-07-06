from __future__ import annotations

import tree_sitter_typescript as tsts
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

TS_LANGUAGE = Language(tsts.language_typescript())
TSX_LANGUAGE = Language(tsts.language_tsx())


class TypeScriptParser(BaseLanguageParser):
    language_name = "typescript"
    supported_extensions = [".ts", ".tsx", ".d.ts"]

    def _build_parser(self) -> Parser:
        return Parser(TS_LANGUAGE)

    def parse(self, file_path: str, content: str) -> ParsedFile:
        lang = TSX_LANGUAGE if file_path.endswith(".tsx") else TS_LANGUAGE
        parser = Parser(lang)
        tree = parser.parse(content.encode())
        root = tree.root_node
        errors = ["TS parse errors"] if root.has_error else []

        entities: list[CodeEntity] = []
        imports: list[ImportInfo] = []
        exports: list[str] = []

        for child in root.children:
            self._visit(child, content, file_path, entities, imports, exports, None)

        return ParsedFile(
            file_path=file_path,
            language="typescript",
            content=content,
            entities=entities,
            imports=imports,
            exports=exports,
            parse_errors=errors,
        )

    def _text(self, node: Node, source: str) -> str:
        return source[node.start_byte:node.end_byte]

    def _location(self, node: Node, file_path: str) -> CodeLocation:
        return CodeLocation(
            file_path=file_path,
            start_line=node.start_point[0] + 1,
            end_line=node.end_point[0] + 1,
            start_col=node.start_point[1],
            end_col=node.end_point[1],
        )

    def _visit(
        self,
        node: Node,
        source: str,
        file_path: str,
        entities: list[CodeEntity],
        imports: list[ImportInfo],
        exports: list[str],
        parent_class: str | None,
    ) -> None:
        t = node.type

        if t == "import_statement":
            imports.append(self._parse_import(node, source))
            return

        if t in ("function_declaration", "generator_function_declaration"):
            e = self._parse_function(node, source, file_path, parent_class)
            if e:
                entities.append(e)
            return

        if t == "class_declaration":
            e = self._parse_class(node, source, file_path)
            if e:
                entities.append(e)
                body = node.child_by_field_name("body")
                if body:
                    for child in body.children:
                        self._visit(child, source, file_path, entities, imports, exports, e.name)
            return

        if t in ("method_definition", "public_field_definition"):
            e = self._parse_method(node, source, file_path, parent_class)
            if e:
                entities.append(e)
            return

        if t == "interface_declaration":
            e = self._parse_interface(node, source, file_path)
            if e:
                entities.append(e)
            return

        if t == "enum_declaration":
            e = self._parse_enum(node, source, file_path)
            if e:
                entities.append(e)
            return

        if t in ("export_statement",):
            for child in node.children:
                self._visit(child, source, file_path, entities, imports, exports, parent_class)
            return

        for child in node.children:
            self._visit(child, source, file_path, entities, imports, exports, parent_class)

    def _parse_import(self, node: Node, source: str) -> ImportInfo:
        names: list[str] = []
        module = ""
        for child in node.children:
            if child.type == "string":
                module = self._text(child, source).strip("'\"")
            elif child.type == "import_clause":
                for c in child.children:
                    if c.type == "identifier":
                        names.append(self._text(c, source))
                    elif c.type == "named_imports":
                        for nc in c.children:
                            if nc.type == "import_specifier":
                                names.append(self._text(nc, source))
        return ImportInfo(module=module, names=names)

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
        return_type = self._text(ret_node, source).lstrip(":").strip() if ret_node else ""
        return CodeEntity(
            entity_type=EntityType.METHOD if parent else EntityType.FUNCTION,
            name=name,
            qualified_name=f"{parent}.{name}" if parent else name,
            location=self._location(node, file_path),
            language="typescript",
            source_code=self._text(node, source),
            is_async=is_async,
            parameters=params,
            return_type=return_type,
        )

    def _parse_method(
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
        is_static = any(c.type == "static" for c in node.children)
        visibility = "public"
        for child in node.children:
            if child.type in ("private", "protected", "public"):
                visibility = child.type
                break
        params = self._get_params(node, source)
        return CodeEntity(
            entity_type=EntityType.METHOD,
            name=name,
            qualified_name=f"{parent}.{name}" if parent else name,
            location=self._location(node, file_path),
            language="typescript",
            source_code=self._text(node, source),
            is_static=is_static,
            visibility=visibility,
            parameters=params,
        )

    def _parse_class(self, node: Node, source: str, file_path: str) -> CodeEntity | None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None
        name = self._text(name_node, source)
        bases: list[str] = []
        interfaces: list[str] = []
        for child in node.children:
            if child.type == "class_heritage":
                for c in child.children:
                    if c.type == "extends_clause":
                        for cc in c.children:
                            if cc.type == "identifier":
                                bases.append(self._text(cc, source))
                    elif c.type == "implements_clause":
                        for cc in c.children:
                            if cc.type == "type_identifier":
                                interfaces.append(self._text(cc, source))
        return CodeEntity(
            entity_type=EntityType.CLASS,
            name=name,
            qualified_name=name,
            location=self._location(node, file_path),
            language="typescript",
            source_code=self._text(node, source),
            base_classes=bases,
            interfaces=interfaces,
        )

    def _parse_interface(self, node: Node, source: str, file_path: str) -> CodeEntity | None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None
        name = self._text(name_node, source)
        return CodeEntity(
            entity_type=EntityType.INTERFACE,
            name=name,
            qualified_name=name,
            location=self._location(node, file_path),
            language="typescript",
            source_code=self._text(node, source),
        )

    def _parse_enum(self, node: Node, source: str, file_path: str) -> CodeEntity | None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None
        name = self._text(name_node, source)
        return CodeEntity(
            entity_type=EntityType.ENUM,
            name=name,
            qualified_name=name,
            location=self._location(node, file_path),
            language="typescript",
            source_code=self._text(node, source),
        )

    def _get_params(self, node: Node, source: str) -> list[ParameterInfo]:
        params: list[ParameterInfo] = []
        formal = node.child_by_field_name("parameters")
        if not formal:
            return params
        for child in formal.children:
            if child.type in ("required_parameter", "optional_parameter"):
                pname = ""
                ptype = ""
                is_optional = child.type == "optional_parameter"
                for c in child.children:
                    if c.type == "identifier" and not pname:
                        pname = self._text(c, source)
                    elif c.type == "type_annotation":
                        ptype = self._text(c, source).lstrip(":").strip()
                if pname:
                    params.append(ParameterInfo(name=pname, type_hint=ptype, is_optional=is_optional))
            elif child.type == "identifier":
                params.append(ParameterInfo(name=self._text(child, source)))
        return params
