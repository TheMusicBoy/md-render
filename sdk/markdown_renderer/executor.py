import re
from typing import List, Optional

from .arg_parser import parse_args
from .ast_nodes import (
    AST, ASTNode, CustomCommandNode, CustomEnvironmentNode, RawHTMLNode, TextNode,
)
from .exceptions import BlockNotFoundError, ProcessingError
from .registry import ProcessorRegistry


class Executor:
    def __init__(self, processor, strict: bool = False, available_plugins: dict = None):
        self.processor = processor
        self.registry = ProcessorRegistry(processor)
        self.strict = strict
        self._available_plugins = available_plugins or {}

    # ------------------------------------------------------------------
    # Preprocess stage: text → text
    # ------------------------------------------------------------------

    def execute_preprocess(self, text: str) -> str:
        """Execute pre_command and pre_environment handlers in document order."""
        return self._process_pre(text)

    # Single-pass pre-processor: commands and environments in document order.
    _TAG_RE = re.compile(r'\{%\s*(\w+)(.*?)%\}', re.DOTALL)

    def _process_pre(self, text: str) -> str:
        parts = []
        i = 0
        while i < len(text):
            m = self._TAG_RE.search(text, i)
            if not m:
                parts.append(text[i:])
                break

            parts.append(text[i:m.start()])
            name = m.group(1)
            args_str = m.group(2).strip()

            # End tags are consumed by environment processing; skip if encountered alone
            if name.startswith('end'):
                parts.append(m.group(0))
                i = m.end()
                continue

            # {% import plugin_name %} — load and merge plugin registry
            if name == 'import':
                plugin_name = args_str.strip()
                if plugin_name in self._available_plugins:
                    plugin_cls, _path = self._available_plugins[plugin_name]
                    plugin_instance = plugin_cls(config=self.processor.config)
                    self.registry.merge(ProcessorRegistry(plugin_instance))
                i = m.end()
                continue

            env_handler = self.registry.get_pre_environment(name)
            if env_handler is not None:
                found = self._find_pre_end(text, m.end(), name)
                if found is not None:
                    body_end, tag_end = found
                    body = text[m.end():body_end]
                    try:
                        kwargs = parse_args(args_str, env_handler)
                        kwargs['body'] = body
                        out = env_handler(**kwargs)
                        parts.append(out if out is not None else '')
                    except ProcessingError as e:
                        if self.strict:
                            raise
                        parts.append(f'<!-- Error in {name}: {e} -->')
                    i = tag_end
                    continue

            cmd_handler = self.registry.get_pre_command(name)
            if cmd_handler is not None:
                try:
                    kwargs = parse_args(args_str, cmd_handler)
                    out = cmd_handler(**kwargs)
                    parts.append(out if out is not None else '')
                except ProcessingError as e:
                    if self.strict:
                        raise
                    parts.append(f'<!-- Error in {name}: {e} -->')
                i = m.end()
                continue

            # Unknown tag — keep as-is
            parts.append(m.group(0))
            i = m.end()

        return ''.join(parts)

    def _find_pre_end(self, text: str, start: int, name: str):
        """Find matching end tag, respecting nesting. Returns (body_end, tag_end) or None."""
        depth = 1
        pat = re.compile(
            r'\{%\s*(' + re.escape(name) + r')\b.*?%\}'
            r'|\{%\s*(end' + re.escape(name) + r')\s*%\}',
            re.DOTALL,
        )
        for m in pat.finditer(text, start):
            if m.group(1):
                depth += 1
            else:
                depth -= 1
                if depth == 0:
                    return m.start(), m.end()
        return None

    # ------------------------------------------------------------------
    # Process stage: AST → AST (forward traversal)
    # ------------------------------------------------------------------

    def execute_process(self, ast: AST) -> AST:
        """Traverse AST and execute command/environment handlers."""
        new_children = []
        for child in ast.root.children:
            result = self._traverse(child, ast)
            if isinstance(result, list):
                new_children.extend(result)
            elif result is not None:
                new_children.append(result)
        ast.root.children = new_children
        return ast

    def _traverse(self, node: ASTNode, ast: AST) -> Optional[ASTNode]:
        if isinstance(node, CustomCommandNode):
            handler = self.registry.get_command(node.name)
            if handler is None:
                if self.strict:
                    raise BlockNotFoundError(f"No handler for command '{node.name}'")
                return RawHTMLNode(html=f'<!-- Unknown command: {node.name} -->')
            try:
                kwargs = parse_args(node.raw_args, handler)
                kwargs['ast'] = ast
                result = handler(**kwargs)
                return result if result is not None else TextNode(text='')
            except ProcessingError as e:
                if self.strict:
                    raise
                return RawHTMLNode(html=f'<!-- Error in {node.name}: {e} -->')

        if isinstance(node, CustomEnvironmentNode):
            # Forward traversal: process children first
            processed_body = self._traverse_list(node.body, ast)

            handler = self.registry.get_environment(node.name)
            if handler is None:
                if self.strict:
                    raise BlockNotFoundError(f"No handler for environment '{node.name}'")
                return RawHTMLNode(html=f'<!-- Unknown environment: {node.name} -->')
            try:
                kwargs = parse_args(node.raw_args, handler)
                kwargs['body'] = processed_body
                kwargs['ast'] = ast
                result = handler(**kwargs)
                return result if result is not None else TextNode(text='')
            except ProcessingError as e:
                if self.strict:
                    raise
                return RawHTMLNode(html=f'<!-- Error in {node.name}: {e} -->')

        # Recurse into standard nodes' children
        if hasattr(node, 'children') and node.children:
            node.children = self._traverse_list(node.children, ast)
        if hasattr(node, 'body') and node.body:
            node.body = self._traverse_list(node.body, ast)

        return node

    def _traverse_list(self, nodes: List[ASTNode], ast: AST) -> List[ASTNode]:
        result = []
        for node in nodes:
            out = self._traverse(node, ast)
            if isinstance(out, list):
                result.extend(out)
            elif out is not None:
                result.append(out)
        return result
