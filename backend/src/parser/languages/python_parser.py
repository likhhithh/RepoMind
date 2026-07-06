from __future__ import annotations

import re
from typing import Any

import tree_sitter_python as tspython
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

PY_LANGUAGE = Language(tspython.language())


class PythonParser(BaseLanguageParser):
    language_name = "python"
    supported_extensions = [".py", ".pyw", ".pyi"]

    def _build_parser(self) -> Parser:
        parser = Parser(PY_LANGUAGE)
        return parser

    def parse(self, file_path: str, content: str) -> ParsedFile:
        tree = self._ts_parser.parse(content.encode())
        root = tree.root_node
        errors: list[str] = []

        if root.has_error:
            errors.append("Tree-sitter parse errors detected")

        entities: list[CodeEntity] = []
        imports: list[ImportInfo] = []
        exports: list[str] = []

        for child in root.children:
            self._visit_node(child, content, file_path, entities, imports, None)

        return ParsedFile(
            file_path=file_path,
            language="python",
            content=content,
            entities=entities,
            imports=imports,
            exports=exports,
            parse_errors=errors,
        )

    def _visit_node(
        self,
        node: Node,
        source: str,
        file_path: str,
        entities: list[CodeEntity],
        imports: list[ImportInfo],
        parent_class: str | None,
    ) -> None:
        if node.type == "import_statement":
            imports.append(self._extract_import(node, source))

        elif node.type == "import_from_statement":
            imports.append(self._extract_from_import(node, source))

        elif node.type in ("function_definition", "async_function_def"):
            entity = self._extract_function(node, source, file_path, parent_class)
            if entity:
                entities.append(entity)

        elif node.type == "class_definition":
            entity = self._extract_class(node, source, file_path)
            if entity:
                entities.append(entity)
                for child in node.children:
                    if child.type == "block":
                        for stmt in child.children:
                            self._visit_node(
                                stmt, source, file_path, entities, imports, entity.qualified_name
                            )
            return  # already visited children above

        for child in node.children:
            self._visit_node(child, source, file_path, entities, imports, parent_class)

    def _node_text(self, node: Node, source: str) -> str:
        return source[node.start_byte:node.end_byte]

    def _extract_import(self, node: Node, source: str) -> ImportInfo:
        text = self._node_text(node, source).strip()
        names = [n.strip() for n in text.replace("import ", "").split(",")]
        return ImportInfo(module=names[0] if names else "", names=names)

    def _extract_from_import(self, node: Node, source: str) -> ImportInfo:
        text = self._node_text(node, source).strip()
        match = re.match(r"from\s+(\.*)(\S+)?\s+import\s+(.+)", text)
        if match:
            dots, module, names_str = match.groups()
            names = [n.strip().strip("()") for n in names_str.split(",") if n.strip()]
            return ImportInfo(
                module=module or "",
                names=names,
                is_relative=bool(dots),
            )
        return ImportInfo(module="", names=[])

    def _extract_function(
        self,
        node: Node,
        source: str,
        file_path: str,
        parent_class: str | None,
    ) -> CodeEntity | None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None

        name = self._node_text(name_node, source)
        is_async = node.type == "async_function_def" or self._node_text(node, source).startswith("async")
        params = self._extract_parameters(node, source)
        return_type = ""
        return_node = node.child_by_field_name("return_type")
        if return_node:
            return_type = self._node_text(return_node, source).lstrip("->").strip()

        docstring = self._extract_docstring(node, source)
        decorators = self._extract_decorators(node, source)
        calls = self._extract_calls(node, source)

        entity_type = EntityType.METHOD if parent_class else EntityType.FUNCTION
        qualified_name = f"{parent_class}.{name}" if parent_class else name

        return CodeEntity(
            entity_type=entity_type,
            name=name,
            qualified_name=qualified_name,
            location=CodeLocation(
                file_path=file_path,
                start_line=node.start_point[0] + 1,
                end_line=node.end_point[0] + 1,
                start_col=node.start_point[1],
                end_col=node.end_point[1],
            ),
            language="python",
            source_code=self._node_text(node, source),
            docstring=docstring,
            signature=self._build_signature(name, params, return_type, is_async),
            is_async=is_async,
            parameters=params,
            return_type=return_type,
            decorators=decorators,
            calls=calls,
        )

    def _extract_class(self, node: Node, source: str, file_path: str) -> CodeEntity | None:
        name_node = node.child_by_field_name("name")
        if not name_node:
            return None

        name = self._node_text(name_node, source)
        base_classes = self._extract_base_classes(node, source)
        docstring = self._extract_docstring(node, source)
        decorators = self._extract_decorators(node, source)

        return CodeEntity(
            entity_type=EntityType.CLASS,
            name=name,
            qualified_name=name,
            location=CodeLocation(
                file_path=file_path,
                start_line=node.start_point[0] + 1,
                end_line=node.end_point[0] + 1,
                start_col=node.start_point[1],
                end_col=node.end_point[1],
            ),
            language="python",
            source_code=self._node_text(node, source),
            docstring=docstring,
            base_classes=base_classes,
            decorators=decorators,
        )

    def _extract_parameters(self, func_node: Node, source: str) -> list[ParameterInfo]:
        params: list[ParameterInfo] = []
        params_node = func_node.child_by_field_name("parameters")
        if not params_node:
            return params

        for child in params_node.children:
            if child.type in ("identifier",):
                params.append(ParameterInfo(name=self._node_text(child, source)))
            elif child.type == "typed_parameter":
                pname = ""
                ptype = ""
                for c in child.children:
                    if c.type == "identifier" and not pname:
                        pname = self._node_text(c, source)
                    elif c.type == "type":
                        ptype = self._node_text(c, source)
                if pname:
                    params.append(ParameterInfo(name=pname, type_hint=ptype))
            elif child.type == "default_parameter":
                pname = ""
                pdefault = ""
                for c in child.children:
                    if c.type == "identifier" and not pname:
                        pname = self._node_text(c, source)
                    elif c.type not in ("identifier", "=") and pname:
                        pdefault = self._node_text(c, source)
                if pname:
                    params.append(
                        ParameterInfo(name=pname, default_value=pdefault, is_optional=True)
                    )
        return params

    def _extract_docstring(self, node: Node, source: str) -> str:
        body = node.child_by_field_name("body")
        if not body:
            return ""
        for child in body.children:
            if child.type == "expression_statement":
                for c in child.children:
                    if c.type == "string":
                        raw = self._node_text(c, source)
                        return raw.strip('"""').strip("'''").strip('"').strip("'").strip()
        return ""

    def _extract_decorators(self, node: Node, source: str) -> list[str]:
        decorators: list[str] = []
        for child in node.children:
            if child.type == "decorator":
                decorators.append(self._node_text(child, source).lstrip("@").strip())
        return decorators

    def _extract_base_classes(self, node: Node, source: str) -> list[str]:
        bases: list[str] = []
        args_node = node.child_by_field_name("superclasses")
        if args_node:
            for child in args_node.children:
                if child.type not in ("(", ")", ","):
                    bases.append(self._node_text(child, source))
        return bases

    def _extract_calls(self, node: Node, source: str) -> list[str]:
        calls: list[str] = []

        def walk(n: Node) -> None:
            if n.type == "call":
                func_node = n.child_by_field_name("function")
                if func_node:
                    calls.append(self._node_text(func_node, source))
            for child in n.children:
                walk(child)

        walk(node)
        return list(set(calls))

    def _build_signature(
        self,
        name: str,
        params: list[ParameterInfo],
        return_type: str,
        is_async: bool,
    ) -> str:
        prefix = "async def " if is_async else "def "
        params_str = ", ".join(
            f"{p.name}: {p.type_hint}" if p.type_hint else p.name for p in params
        )
        ret = f" -> {return_type}" if return_type else ""
        return f"{prefix}{name}({params_str}){ret}"
