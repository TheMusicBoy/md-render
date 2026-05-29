from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ASTNode:
    type: str = ''
    children: List['ASTNode'] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DocumentNode(ASTNode):
    type: str = 'document'
    children: List[ASTNode] = field(default_factory=list)


@dataclass
class HeadingNode(ASTNode):
    type: str = 'heading'
    level: int = 1
    text: str = ''
    children: List[ASTNode] = field(default_factory=list)


@dataclass
class ParagraphNode(ASTNode):
    type: str = 'paragraph'
    children: List[ASTNode] = field(default_factory=list)


@dataclass
class CodeBlockNode(ASTNode):
    type: str = 'code_block'
    language: str = ''
    code: str = ''
    info: str = ''


@dataclass
class InlineCodeNode(ASTNode):
    type: str = 'inline_code'
    code: str = ''


@dataclass
class ListNode(ASTNode):
    type: str = 'list'
    ordered: bool = False
    start: int = 1
    children: List['ListItemNode'] = field(default_factory=list)


@dataclass
class ListItemNode(ASTNode):
    type: str = 'list_item'
    children: List[ASTNode] = field(default_factory=list)
    checked: Optional[bool] = None


@dataclass
class BlockquoteNode(ASTNode):
    type: str = 'blockquote'
    children: List[ASTNode] = field(default_factory=list)


@dataclass
class LinkNode(ASTNode):
    type: str = 'link'
    url: str = ''
    title: Optional[str] = None
    children: List[ASTNode] = field(default_factory=list)


@dataclass
class ImageNode(ASTNode):
    type: str = 'image'
    url: str = ''
    alt: str = ''
    title: Optional[str] = None


@dataclass
class EmphasisNode(ASTNode):
    type: str = 'emphasis'
    children: List[ASTNode] = field(default_factory=list)


@dataclass
class StrongNode(ASTNode):
    type: str = 'strong'
    children: List[ASTNode] = field(default_factory=list)


@dataclass
class HorizontalRuleNode(ASTNode):
    type: str = 'horizontal_rule'


@dataclass
class TableCellNode(ASTNode):
    type: str = 'table_cell'
    children: List[ASTNode] = field(default_factory=list)


@dataclass
class TableNode(ASTNode):
    type: str = 'table'
    header: List[TableCellNode] = field(default_factory=list)
    rows: List[List[TableCellNode]] = field(default_factory=list)
    alignments: List[Optional[str]] = field(default_factory=list)


@dataclass
class LatexNode(ASTNode):
    type: str = 'latex'
    equation: str = ''
    inline: bool = False


@dataclass
class TextNode(ASTNode):
    type: str = 'text'
    text: str = ''


@dataclass
class CustomCommandNode(ASTNode):
    type: str = 'custom_command'
    name: str = ''
    raw_args: str = ''
    args: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CustomEnvironmentNode(ASTNode):
    type: str = 'custom_environment'
    name: str = ''
    raw_args: str = ''
    args: Dict[str, Any] = field(default_factory=dict)
    body: List[ASTNode] = field(default_factory=list)


@dataclass
class RawHTMLNode(ASTNode):
    type: str = 'raw_html'
    html: str = ''


@dataclass
class RawLatexNode(ASTNode):
    type: str = 'raw_latex'
    latex: str = ''
    inline: bool = False


class AST:
    def __init__(self, root: DocumentNode = None):
        self.root = root or DocumentNode()
