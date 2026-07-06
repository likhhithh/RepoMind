from __future__ import annotations

import tree_sitter_javascript as tsjs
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

JS_LANGUAGE = Language(tsjs.language())


class JavaScriptParser(BaseLanguageParser):
    language_name = "javascript"
    supported_extensions = [".js", ".jsx", ".mjs", ".cjs"]

    def _build_parser(self) -> Parser:
        return Parser(JS_LANGUAGE)

    def parse(self, file_path: str, content: str) -> ParsedFile:
        tree = self._ts_parser.parse(content.encode())
        root = tree.root_node
        errors: list[str] = ["Tree-sitter parse errors"] if root.has_error else []

        entities: list[CodeEntity] = []
        imports: list[ImportInfo] = []
        exports: list[str] = []

        for child in root.children:
            self._visit(child, content, file_path, entities, imports, exports, None)

        return ParsedFile(
            file_path=file_path,
            language="javascript",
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

        if t in ("export_statement", "export_default_declaration"):
            name = self._extract_export_name(node, source)
            if name:
                exports.append(name)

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

        if t == "method_definition":
            e = self._parse_method(node, source, file_path, parent_class)
            if e:
                entities.append(e)
            return

        if t in ("variable_declaration", "lexical_declaration"):
            for child in node.children:
                if child.type == "variable_declarator":
                    fn_child = child.child_by_field_name("value")
                    if fn_child and fn_child.type in (
                        "arrow_function", "function", "function_expression"
                    ):
                        name_node = child.child_by_field_name("name")
                        if name_node:
                            name = self._text(name_node, source)
                            e = self._parse_arrow_function(
                                fn_child, source, file_path, name, parent_class
                            )
                            if e:
                                entities.append(e)

        for child in node.children:
            self._visit(child, source, file_path, entities, imports, exports, parent_class)

    def _parse_import(self, node: Node, source: str) -> ImportInfo:
        text = self._text(node, source)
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

    def _extract_export_name(self, node: Node, source: str) -> str | None:
        for child in node.children:
            if child.type in ("function_declaration", "class_declaration"):
                name_node = child.child_by_field_name("name")
                if name_node:
                    return self._text(name_node, source)
            if child.type == "identifier":
                return self._text(child, source)
        return None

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
        return CodeEntity(
            entity_type=EntityType.METHOD if parent else EntityType.FUNCTION,
            name=name,
            qualified_name=f"{parent}.{name}" if parent else name,
            location=self._location(node, file_path),
            language="javascript",
            source_code=self._text(node, source),
            is_async=is_async,
            parameters=params,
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
        is_async = any(c.type == "async" for c in node.children)
        is_static = any(c.type == "static" for c in node.children)
        params = self._get_params(node, source)
        return CodeEntity(
            entity_type=EntityType.METHOD,
            name=name,
            qualified_name=f"{parent}.{name}" if parent else name,
            location=self._location(node, file_path),
            language="javascript",
            source_code=self._text(node, source),
            is_async=is_async,
            is_static=is_static,
            parameters=params,
        )

    def _parse_arrow_function(
        self,
        node: Node,
        source: str,
        file_path: str,
        name: str,
        parent: str | None,
    ) -> CodeEntity | None:
        is_async = any(c.type == "async" for c in node.children)
        params = self._get_params(node, source)
        return CodeEntity(
            entity_type=EntityType.METHOD if parent else EntityType.FUNCTION,
            name=name,
            qualified_name=f"{parent}.{name}" if parent else name,
            location=self._location(node, file_path),
            language="javascript",
            source_code=self._text(node, source),
            is_async=is_async,
            parameters=params,
        )

    def _parse_class(self, node: Node, source: str, file_path: str) -> CodeEntity | None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None
        name = self._text(name_node, source)
        bases: list[str] = []
        heritage = node.child_by_field_name("superclass")
        if heritage:
            bases.append(self._text(heritage, source))
        return CodeEntity(
            entity_type=EntityType.CLASS,
            name=name,
            qualified_name=name,
            location=self._location(node, file_path),
            language="javascript",
            source_code=self._text(node, source),
            base_classes=bases,
        )

    def _get_params(self, node: Node, source: str) -> list[ParameterInfo]:
        params: list[ParameterInfo] = []
        formal = node.child_by_field_name("parameters")
        if not formal:
            formal = node.child_by_field_name("parameter")
        if not formal:
            return params
        for child in formal.children:
            if child.type == "identifier":
                params.append(ParameterInfo(name=self._text(child, source)))
            elif child.type == "assignment_pattern":
                pname = ""
                pdefault = ""
                for c in child.children:
                    if c.type == "identifier" and not pname:
                        pname = self._text(c, source)
                    elif c.type not in ("identifier", "=") and pname:
                        pdefault = self._text(c, source)
                if pname:
                    params.append(ParameterInfo(name=pname, default_value=pdefault, is_optional=True))
        return params
