from typing import Any, Dict, List, Optional

from .ast_nodes import (
    AST, ASTNode, BlockquoteNode, CodeBlockNode, CustomCommandNode,
    CustomEnvironmentNode, EmphasisNode, HeadingNode, HorizontalRuleNode,
    ImageNode, InlineCodeNode, LatexNode, LinkNode, ListItemNode, ListNode,
    ParagraphNode, RawHTMLNode, RawLatexNode, StrongNode, TableNode, TextNode,
)
from .renderer import HTMLRenderer, LaTeXRenderer


class MarkdownProcessor:
    """Base class for all markdown processors."""

    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.output_format: str = 'html'
        self.output_path: str = ''
        self._html_renderer = HTMLRenderer()
        self._latex_renderer = LaTeXRenderer()

    # ------------------------------------------------------------------
    # Lifecycle hooks (override in subclasses)
    # ------------------------------------------------------------------

    def on_preprocess_start(self, source: str) -> None:
        pass

    def on_preprocess_end(self, text: str) -> None:
        pass

    def on_process_start(self, ast: AST) -> None:
        pass

    def on_process_end(self, ast: AST) -> None:
        pass

    def on_finish(self, output: str) -> None:
        """Write rendered output to self.output_path. Override to customise."""
        if not self.output_path:
            return
        import os
        os.makedirs(os.path.dirname(self.output_path) or '.', exist_ok=True)
        with open(self.output_path, 'w', encoding='utf-8') as f:
            f.write(output)

    # ------------------------------------------------------------------
    # Rendering (override to customise standard markdown rendering)
    # ------------------------------------------------------------------

    def render_heading(self, node: HeadingNode) -> str:
        content = self.render_children(node.children)
        return f'<h{node.level}>{content}</h{node.level}>\n'

    def render_paragraph(self, node: ParagraphNode) -> str:
        return f'<p>{self.render_children(node.children)}</p>\n'

    def render_code_block(self, node: CodeBlockNode) -> str:
        import html as _h
        lang_attr = f' class="language-{_h.escape(node.language)}"' if node.language else ''
        return f'<pre><code{lang_attr}>{_h.escape(node.code)}</code></pre>\n'

    def render_inline_code(self, node: InlineCodeNode) -> str:
        import html as _h
        return f'<code>{_h.escape(node.code)}</code>'

    def render_list(self, node: ListNode) -> str:
        tag = 'ol' if node.ordered else 'ul'
        start = f' start="{node.start}"' if node.ordered and node.start != 1 else ''
        items = self.render_children(node.children)
        return f'<{tag}{start}>\n{items}</{tag}>\n'

    def render_list_item(self, node: ListItemNode) -> str:
        content = self.render_children(node.children)
        if node.checked is True:
            content = '<input type="checkbox" checked disabled> ' + content
        elif node.checked is False:
            content = '<input type="checkbox" disabled> ' + content
        return f'<li>{content}</li>\n'

    def render_blockquote(self, node: BlockquoteNode) -> str:
        return f'<blockquote>\n{self.render_children(node.children)}</blockquote>\n'

    def render_link(self, node: LinkNode) -> str:
        import html as _h
        title = f' title="{_h.escape(node.title)}"' if node.title else ''
        content = self.render_children(node.children)
        return f'<a href="{_h.escape(node.url)}"{title}>{content}</a>'

    def render_image(self, node: ImageNode) -> str:
        import html as _h
        title = f' title="{_h.escape(node.title)}"' if node.title else ''
        return f'<img src="{_h.escape(node.url)}" alt="{_h.escape(node.alt)}"{title}>'

    def render_emphasis(self, node: EmphasisNode) -> str:
        return f'<em>{self.render_children(node.children)}</em>'

    def render_strong(self, node: StrongNode) -> str:
        return f'<strong>{self.render_children(node.children)}</strong>'

    def render_horizontal_rule(self, node: HorizontalRuleNode) -> str:
        return '<hr>\n'

    def render_table(self, node: TableNode) -> str:
        return self._html_renderer._render_table(node, self)

    def render_latex(self, node: LatexNode) -> str:
        if node.inline:
            return f'\\({node.equation}\\)'
        return f'<div class="math">\\[{node.equation}\\]</div>\n'

    def render_text(self, node: TextNode) -> str:
        import html as _h
        return _h.escape(node.text)

    # ------------------------------------------------------------------
    # Rendering dispatch
    # ------------------------------------------------------------------

    def render_node(self, node: ASTNode) -> str:
        type_to_method = {
            'heading': self.render_heading,
            'paragraph': self.render_paragraph,
            'code_block': self.render_code_block,
            'inline_code': self.render_inline_code,
            'list': self.render_list,
            'list_item': self.render_list_item,
            'blockquote': self.render_blockquote,
            'link': self.render_link,
            'image': self.render_image,
            'emphasis': self.render_emphasis,
            'strong': self.render_strong,
            'horizontal_rule': self.render_horizontal_rule,
            'table': self.render_table,
            'latex': self.render_latex,
            'text': self.render_text,
        }
        method = type_to_method.get(node.type)
        if method:
            return method(node)
        if isinstance(node, RawHTMLNode):
            return node.html
        if isinstance(node, RawLatexNode):
            if node.inline:
                return f'\\({node.latex}\\)'
            return f'\\[{node.latex}\\]\n'
        if isinstance(node, (CustomCommandNode, CustomEnvironmentNode)):
            return f'<!-- unhandled: {node.name} -->'
        return ''

    def render_children(self, children: List[ASTNode]) -> str:
        return ''.join(self.render_node(c) for c in children)

    def render_nodes(self, nodes: List[ASTNode]) -> str:
        return self.render_children(nodes)

    def render_document(self, ast: AST) -> str:
        return self.render_children(ast.root.children)

    # ------------------------------------------------------------------
    # Factory methods for use in handlers
    # ------------------------------------------------------------------

    def create_html_node(self, html: str) -> RawHTMLNode:
        return RawHTMLNode(html=html)

    def create_text_node(self, text: str) -> TextNode:
        return TextNode(text=text)

    def create_latex_node(self, latex: str, inline: bool = False) -> RawLatexNode:
        return RawLatexNode(latex=latex, inline=inline)
