"""
markdown_renderer — extensible markdown processing SDK.

Quick start:
    import markdown_renderer as mr
    from markdown_renderer import MarkdownProcessor, parse, execute

    class MyProcessor(MarkdownProcessor):
        @mr.command()
        @mr.freeargs("expr")
        def calc(self, expr, ast):
            return self.create_text_node(str(eval(expr)))
"""

from . import decorators as _deco

# Re-export decorator functions at package level (import markdown_renderer as mr)
command = _deco.command
environment = _deco.environment
pre_command = _deco.pre_command
pre_environment = _deco.pre_environment
argument = _deco.argument
option = _deco.option
freeargs = _deco.freeargs
processor = _deco.processor

from .ast_nodes import (
    AST,
    ASTNode,
    BlockquoteNode,
    CodeBlockNode,
    CustomCommandNode,
    CustomEnvironmentNode,
    DocumentNode,
    EmphasisNode,
    HeadingNode,
    HorizontalRuleNode,
    ImageNode,
    InlineCodeNode,
    LatexNode,
    LinkNode,
    ListItemNode,
    ListNode,
    ParagraphNode,
    RawHTMLNode,
    RawLatexNode,
    StrongNode,
    TableCellNode,
    TableNode,
    TextNode,
)
from .exceptions import ArgumentError, BlockNotFoundError, MarkdownSyntaxError, ProcessingError
from .executor import Executor
from .launcher import launch, load_class, process_file
from .discovery import discover_processors, load_global_config
from .parser import MarkdownParser
from ._processor import MarkdownProcessor
from .registry import ProcessorRegistry


def parse(text: str) -> AST:
    """Parse markdown text into an AST."""
    return MarkdownParser().parse(text)


def execute(ast: AST, processor: MarkdownProcessor) -> str:
    """Execute processor on AST and return rendered output."""
    executor = Executor(processor)
    ast = executor.execute_process(ast)
    return processor.render_document(ast)


__all__ = [
    'MarkdownProcessor',
    'MarkdownParser',
    'Executor',
    'ProcessorRegistry',
    'AST',
    'ASTNode',
    'DocumentNode',
    'HeadingNode',
    'ParagraphNode',
    'CodeBlockNode',
    'InlineCodeNode',
    'ListNode',
    'ListItemNode',
    'BlockquoteNode',
    'LinkNode',
    'ImageNode',
    'EmphasisNode',
    'StrongNode',
    'HorizontalRuleNode',
    'TableNode',
    'TableCellNode',
    'LatexNode',
    'TextNode',
    'CustomCommandNode',
    'CustomEnvironmentNode',
    'RawHTMLNode',
    'RawLatexNode',
    'ProcessingError',
    'BlockNotFoundError',
    'ArgumentError',
    'MarkdownSyntaxError',
    'command',
    'environment',
    'pre_command',
    'pre_environment',
    'argument',
    'option',
    'freeargs',
    'processor',
    'parse',
    'execute',
    'launch',
    'load_class',
    'process_file',
    'discover_processors',
    'load_global_config',
]
