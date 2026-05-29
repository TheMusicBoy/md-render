import html as _html
from typing import List, Optional

from .ast_nodes import (
    ASTNode, BlockquoteNode, CodeBlockNode, CustomCommandNode,
    CustomEnvironmentNode, DocumentNode, EmphasisNode, HeadingNode,
    HorizontalRuleNode, ImageNode, InlineCodeNode, LatexNode, LinkNode,
    ListItemNode, ListNode, ParagraphNode, RawHTMLNode, RawLatexNode,
    StrongNode, TableCellNode, TableNode, TextNode,
)


class HTMLRenderer:
    """Default HTML renderer. Called by MarkdownProcessor for each node type."""

    def render(self, node: ASTNode) -> str:
        return self._render_node(node)

    def render_document(self, node: DocumentNode, processor=None) -> str:
        return self._render_children(node.children, processor)

    def _render_node(self, node: ASTNode, processor=None) -> str:
        # Delegate to processor's render_* if available
        if processor is not None:
            method_name = f'render_{node.type}'
            method = getattr(processor, method_name, None)
            if method is not None and method.__func__ is not getattr(type(processor), method_name, None):
                return method(node)

        return self._default_render(node, processor)

    def _default_render(self, node: ASTNode, processor=None) -> str:
        if isinstance(node, DocumentNode):
            return self._render_children(node.children, processor)
        if isinstance(node, HeadingNode):
            content = self._render_children(node.children, processor)
            return f'<h{node.level}>{content}</h{node.level}>\n'
        if isinstance(node, ParagraphNode):
            content = self._render_children(node.children, processor)
            return f'<p>{content}</p>\n'
        if isinstance(node, CodeBlockNode):
            lang_attr = f' class="language-{_html.escape(node.language)}"' if node.language else ''
            code = _html.escape(node.code)
            return f'<pre><code{lang_attr}>{code}</code></pre>\n'
        if isinstance(node, InlineCodeNode):
            return f'<code>{_html.escape(node.code)}</code>'
        if isinstance(node, StrongNode):
            return f'<strong>{self._render_children(node.children, processor)}</strong>'
        if isinstance(node, EmphasisNode):
            return f'<em>{self._render_children(node.children, processor)}</em>'
        if isinstance(node, LinkNode):
            title = f' title="{_html.escape(node.title)}"' if node.title else ''
            content = self._render_children(node.children, processor)
            return f'<a href="{_html.escape(node.url)}"{title}>{content}</a>'
        if isinstance(node, ImageNode):
            title = f' title="{_html.escape(node.title)}"' if node.title else ''
            return f'<img src="{_html.escape(node.url)}" alt="{_html.escape(node.alt)}"{title}>'
        if isinstance(node, HorizontalRuleNode):
            return '<hr>\n'
        if isinstance(node, BlockquoteNode):
            content = self._render_children(node.children, processor)
            return f'<blockquote>\n{content}</blockquote>\n'
        if isinstance(node, ListNode):
            tag = 'ol' if node.ordered else 'ul'
            start = f' start="{node.start}"' if node.ordered and node.start != 1 else ''
            items = self._render_children(node.children, processor)
            return f'<{tag}{start}>\n{items}</{tag}>\n'
        if isinstance(node, ListItemNode):
            check = ''
            if node.checked is True:
                check = '<input type="checkbox" checked disabled> '
            elif node.checked is False:
                check = '<input type="checkbox" disabled> '
            inline_nodes = [c for c in node.children if not isinstance(c, ParagraphNode)]
            block_nodes = [c for c in node.children if isinstance(c, ParagraphNode)]
            if block_nodes:
                first = f'<p>{check}{self._render_children(inline_nodes, processor)}</p>\n'
                rest = ''.join(
                    f'<p>{self._render_children(p.children, processor)}</p>\n'
                    for p in block_nodes
                )
                return f'<li>\n{first}{rest}</li>\n'
            return f'<li>{check}{self._render_children(node.children, processor)}</li>\n'
        if isinstance(node, TableNode):
            return self._render_table(node, processor)
        if isinstance(node, LatexNode):
            if node.inline:
                return f'\\({node.equation}\\)'
            return f'<div class="math">\\[{node.equation}\\]</div>\n'
        if isinstance(node, TextNode):
            return _html.escape(node.text)
        if isinstance(node, RawHTMLNode):
            return node.html
        if isinstance(node, RawLatexNode):
            if node.inline:
                return f'\\({node.latex}\\)'
            return f'\\[{node.latex}\\]\n'
        if isinstance(node, (CustomCommandNode, CustomEnvironmentNode)):
            # Unprocessed custom block — render as comment
            return f'<!-- unhandled: {node.name} -->'
        return ''

    def _render_children(self, children: List[ASTNode], processor=None) -> str:
        return ''.join(self._render_node(c, processor) for c in children)

    def _render_table(self, node: TableNode, processor=None) -> str:
        def align_style(a: Optional[str]) -> str:
            return f' style="text-align:{a}"' if a else ''

        header_html = ''.join(
            f'<th{align_style(node.alignments[i] if i < len(node.alignments) else None)}>'
            f'{self._render_children(cell.children, processor)}</th>'
            for i, cell in enumerate(node.header)
        )
        rows_html = ''
        for row in node.rows:
            cells_html = ''.join(
                f'<td{align_style(node.alignments[i] if i < len(node.alignments) else None)}>'
                f'{self._render_children(cell.children, processor)}</td>'
                for i, cell in enumerate(row)
            )
            rows_html += f'<tr>{cells_html}</tr>\n'

        return (
            f'<table>\n'
            f'<thead><tr>{header_html}</tr></thead>\n'
            f'<tbody>\n{rows_html}</tbody>\n'
            f'</table>\n'
        )


class LaTeXRenderer:
    """Default LaTeX renderer."""

    def render_document(self, node: DocumentNode, processor=None) -> str:
        return self._render_children(node.children, processor)

    def _render_node(self, node: ASTNode, processor=None) -> str:
        if isinstance(node, DocumentNode):
            return self._render_children(node.children, processor)
        if isinstance(node, HeadingNode):
            cmds = {1: 'section', 2: 'subsection', 3: 'subsubsection',
                    4: 'paragraph', 5: 'subparagraph', 6: 'subparagraph'}
            cmd = cmds.get(node.level, 'paragraph')
            content = self._render_children(node.children, processor)
            return f'\\{cmd}{{{content}}}\n\n'
        if isinstance(node, ParagraphNode):
            return self._render_children(node.children, processor) + '\n\n'
        if isinstance(node, CodeBlockNode):
            lang = node.language or 'text'
            return f'\\begin{{lstlisting}}[language={lang}]\n{node.code}\n\\end{{lstlisting}}\n'
        if isinstance(node, InlineCodeNode):
            return f'\\texttt{{{self._escape(node.code)}}}'
        if isinstance(node, StrongNode):
            return f'\\textbf{{{self._render_children(node.children, processor)}}}'
        if isinstance(node, EmphasisNode):
            return f'\\textit{{{self._render_children(node.children, processor)}}}'
        if isinstance(node, LinkNode):
            content = self._render_children(node.children, processor)
            return f'\\href{{{self._escape(node.url)}}}{{{content}}}'
        if isinstance(node, ImageNode):
            return f'\\includegraphics{{{self._escape(node.url)}}}\n'
        if isinstance(node, HorizontalRuleNode):
            return '\\hrule\n'
        if isinstance(node, BlockquoteNode):
            content = self._render_children(node.children, processor)
            return f'\\begin{{quote}}\n{content}\\end{{quote}}\n'
        if isinstance(node, ListNode):
            env = 'enumerate' if node.ordered else 'itemize'
            items = self._render_children(node.children, processor)
            return f'\\begin{{{env}}}\n{items}\\end{{{env}}}\n'
        if isinstance(node, ListItemNode):
            inline_nodes = [c for c in node.children if not isinstance(c, ParagraphNode)]
            block_nodes = [c for c in node.children if isinstance(c, ParagraphNode)]
            first = self._render_children(inline_nodes, processor)
            if not block_nodes:
                return f'\\item {first}\n'
            cont = '\n\n'.join(
                self._render_children(p.children, processor) for p in block_nodes
            )
            return f'\\item {first}\n\n{cont}\n\n'
        if isinstance(node, LatexNode):
            if node.inline:
                return f'\\({node.equation}\\)'
            return f'\\[\n{node.equation}\n\\]\n'
        if isinstance(node, TextNode):
            return self._escape(node.text)
        if isinstance(node, RawLatexNode):
            if node.inline:
                return f'\\({node.latex}\\)'
            return f'\\[\n{node.latex}\n\\]\n'
        if isinstance(node, RawHTMLNode):
            return f'% [raw HTML skipped]\n'
        if isinstance(node, (CustomCommandNode, CustomEnvironmentNode)):
            return f'% [unhandled: {node.name}]\n'
        return ''

    def _render_children(self, children: List[ASTNode], processor=None) -> str:
        return ''.join(self._render_node(c, processor) for c in children)

    @staticmethod
    def _escape(text: str) -> str:
        replacements = [
            ('\\', '\\textbackslash{}'),
            ('&', '\\&'),
            ('%', '\\%'),
            ('$', '\\$'),
            ('#', '\\#'),
            ('^', '\\^{}'),
            ('_', '\\_'),
            ('{', '\\{'),
            ('}', '\\}'),
            ('~', '\\textasciitilde{}'),
        ]
        for old, new in replacements:
            text = text.replace(old, new)
        return text
