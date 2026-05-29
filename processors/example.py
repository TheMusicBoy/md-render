"""
Example processor demonstrating the markdown_renderer SDK.

Usage:
    mr-launcher input.md -o output.html -p processors.example:ExampleProcessor
"""

import json
import os

import markdown_renderer as mr
from markdown_renderer import MarkdownProcessor


class ExampleProcessor(MarkdownProcessor):
    """Processor with note, figure, calc, include, and TOC support."""

    def __init__(self, config=None):
        super().__init__(config)
        self.figures = []
        self.references = {}
        self.toc_entries = []
        self.variables = {}

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def on_finish(self, output: str) -> None:
        if self.figures:
            with open('figures.json', 'w') as f:
                json.dump(self.figures, f, indent=2)
            print(f"Processed {len(self.figures)} figure(s)")

    # ------------------------------------------------------------------
    # Custom rendering
    # ------------------------------------------------------------------

    def render_heading(self, node) -> str:
        content = self.render_children(node.children)
        heading_id = content.lower().replace(' ', '-')
        self.toc_entries.append({'level': node.level, 'text': content, 'id': heading_id})
        return f'<h{node.level} id="{heading_id}">{content}</h{node.level}>\n'

    # ------------------------------------------------------------------
    # Preprocessing commands
    # ------------------------------------------------------------------

    @mr.pre_command()
    @mr.freeargs('path')
    def include(self, path):
        """{% include path/to/file.md %}"""
        path = path.strip().strip('"\'')
        if not os.path.isabs(path):
            path = os.path.join(os.getcwd(), path)
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()

    @mr.pre_command()
    @mr.freeargs('var_def')
    def set(self, var_def):
        """{% set author = John Doe %}"""
        if '=' in var_def:
            k, _, v = var_def.partition('=')
            self.variables[k.strip()] = v.strip()
        return ''

    # ------------------------------------------------------------------
    # Process commands
    # ------------------------------------------------------------------

    @mr.command()
    @mr.freeargs('expression')
    def calc(self, expression, ast):
        """{% calc 2 + 2 * 10 %}"""
        try:
            result = eval(expression.strip(), {'__builtins__': {}}, {})
            return self.create_text_node(str(result))
        except Exception as e:
            return self.create_html_node(f'<span class="error">[calc error: {e}]</span>')

    @mr.command()
    @mr.freeargs('var_name')
    def get(self, var_name, ast):
        """{% get author %}"""
        value = self.variables.get(var_name.strip(), f'[undefined: {var_name.strip()}]')
        return self.create_text_node(value)

    @mr.command()
    @mr.argument('label', type=str)
    def ref(self, label, ast):
        """{% ref fig:photo %}"""
        if label in self.references:
            num = self.references[label]
            return self.create_html_node(f'<a href="#{label}">{num}</a>')
        return self.create_text_node(f'[?{label}]')

    @mr.command()
    def toc(self, ast):
        """{% toc %} — generates table of contents from headings processed so far."""
        if not self.toc_entries:
            return self.create_html_node('<nav class="toc"><em>No headings yet</em></nav>')
        html = '<nav class="toc"><h2>Contents</h2><ul>'
        for entry in self.toc_entries:
            indent = 'margin-left:' + str((entry['level'] - 1) * 16) + 'px'
            html += f'<li style="{indent}"><a href="#{entry["id"]}">{entry["text"]}</a></li>'
        html += '</ul></nav>'
        return self.create_html_node(html)

    @mr.command()
    def list_of_figures(self, ast):
        """{% list_of_figures %}"""
        if not self.figures:
            return self.create_text_node('')
        html = '<section class="lof"><h2>List of Figures</h2><ol>'
        for fig in self.figures:
            html += f'<li><a href="#{fig["label"]}">{fig["caption"]}</a></li>'
        html += '</ol></section>'
        return self.create_html_node(html)

    # ------------------------------------------------------------------
    # Environments
    # ------------------------------------------------------------------

    @mr.environment()
    @mr.option('title', type=str, default='Note')
    @mr.option('level', type=str, default='info')
    def note(self, title, level, body, ast):
        """
        {% note title="Important" level="warning" %}
        Content
        {% endnote %}
        """
        body_html = self.render_nodes(body)
        return self.create_html_node(
            f'<div class="note note-{level}">'
            f'<div class="note-title">{title}</div>'
            f'<div class="note-body">{body_html}</div>'
            f'</div>\n'
        )

    @mr.environment()
    @mr.option('caption', type=str, required=True, default='')
    @mr.option('label', type=str, required=True, default='fig')
    @mr.option('width', type=int, default=100)
    def figure(self, caption, label, width, body, ast):
        """
        {% figure caption="My Figure" label="fig:1" width=80 %}
        ![alt](image.png)
        {% endfigure %}
        """
        fig_num = len(self.figures) + 1
        self.figures.append({'number': fig_num, 'label': label, 'caption': caption})
        self.references[label] = fig_num
        body_html = self.render_nodes(body)
        return self.create_html_node(
            f'<figure id="{label}" style="width:{width}%">'
            f'{body_html}'
            f'<figcaption>Figure {fig_num}: {caption}</figcaption>'
            f'</figure>\n'
        )
