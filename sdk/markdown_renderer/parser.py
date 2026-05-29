import re
from typing import List, Optional, Tuple

from .ast_nodes import (
    AST, ASTNode, BlockquoteNode, CodeBlockNode, CustomCommandNode,
    CustomEnvironmentNode, DocumentNode, EmphasisNode, HeadingNode,
    HorizontalRuleNode, ImageNode, InlineCodeNode, LatexNode, LinkNode,
    ListItemNode, ListNode, ParagraphNode, StrongNode, TableCellNode,
    TableNode, TextNode,
)

# Combined inline pattern with named groups
_INLINE_RE = re.compile(
    r'`(?P<icode>[^`]+)`'
    r'|(?P<bold_s>\*\*(?P<bold_s_c>.+?)\*\*)'
    r'|(?P<bold_u>__(?P<bold_u_c>.+?)__)'
    r'|(?P<ital_s>\*(?P<ital_s_c>.+?)\*)'
    r'|(?P<ital_u>_(?P<ital_u_c>.+?)_)'
    r'|!\[(?P<img_alt>[^\]]*)\]\((?P<img_url>[^)\s]+)(?:\s+"(?P<img_title>[^"]*)")?\)'
    r'|\[(?P<lnk_text>[^\]]+)\]\((?P<lnk_url>[^)\s]+)(?:\s+"(?P<lnk_title>[^"]*)")?\)'
    r'|\\\((?P<latex_i>.+?)\\\)'
    r'|\$\$(?P<latex_dd>[^\n]+?)\$\$'
    r'|\$(?P<latex_s>[^\$\n]+)\$'
    r'|\{%\s*(?P<cmd_name>\w+)\s*(?P<cmd_args>.*?)\s*%\}',
    re.DOTALL,
)

_BLOCK_CUSTOM_RE = re.compile(r'^\s*\{%\s*(\w+)\s*(.*?)\s*%\}\s*$')
_HEADING_RE = re.compile(r'^(#{1,6})\s+(.*)')
_HR_RE = re.compile(r'^(-{3,}|\*{3,}|_{3,})\s*$')
_FENCE_RE = re.compile(r'^(`{3,}|~{3,})(.*)')
_LIST_RE = re.compile(r'^(\s*)(\d+\.\s|-\s|\*\s|\+\s)(.*)')
_BLOCKQUOTE_RE = re.compile(r'^>\s?(.*)')
_TABLE_SEP_RE = re.compile(r'^\|?[-:| ]+\|[-:| ]+\|?\s*$')


class MarkdownParser:
    def parse(self, text: str) -> AST:
        lines = text.splitlines()
        nodes = self._parse_blocks(lines, 0, len(lines))
        root = DocumentNode(children=nodes)
        return AST(root=root)

    # ------------------------------------------------------------------
    # Block parsing
    # ------------------------------------------------------------------

    def _parse_blocks(self, lines: List[str], start: int, end: int) -> List[ASTNode]:
        nodes: List[ASTNode] = []
        i = start

        while i < end:
            line = lines[i]
            stripped = line.strip()

            if not stripped:
                i += 1
                continue

            # Fenced code block
            fence_m = _FENCE_RE.match(stripped)
            if fence_m:
                node, i = self._parse_code_block(lines, i, end, fence_m.group(1)[0])
                nodes.append(node)
                continue

            # LaTeX block \[ ... \]
            if stripped.startswith('\\['):
                node, i = self._parse_latex_block(lines, i, end)
                nodes.append(node)
                continue

            # Display math $$ ... $$
            if stripped.startswith('$$'):
                node, i = self._parse_dollar_math_block(lines, i, end)
                nodes.append(node)
                continue

            # Custom block {% ... %}
            custom_m = _BLOCK_CUSTOM_RE.match(line)
            if custom_m:
                node, i = self._parse_custom_block(lines, i, end, custom_m)
                if node is not None:
                    nodes.append(node)
                continue

            # Heading
            heading_m = _HEADING_RE.match(stripped)
            if heading_m:
                level = len(heading_m.group(1))
                text = heading_m.group(2).strip()
                inline = self._parse_inline(text)
                nodes.append(HeadingNode(level=level, text=text, children=inline))
                i += 1
                continue

            # Horizontal rule
            if _HR_RE.match(stripped):
                nodes.append(HorizontalRuleNode())
                i += 1
                continue

            # Blockquote
            if _BLOCKQUOTE_RE.match(stripped):
                node, i = self._parse_blockquote(lines, i, end)
                nodes.append(node)
                continue

            # List
            if _LIST_RE.match(line):
                node, i = self._parse_list(lines, i, end)
                nodes.append(node)
                continue

            # Table (check if next line is separator)
            if '|' in stripped and i + 1 < end and _TABLE_SEP_RE.match(lines[i + 1].strip()):
                node, i = self._parse_table(lines, i, end)
                if node is not None:
                    nodes.append(node)
                continue

            # Paragraph
            node, i = self._parse_paragraph(lines, i, end)
            nodes.append(node)

        return nodes

    def _parse_code_block(self, lines: List[str], i: int, end: int, fence_char: str) -> Tuple[CodeBlockNode, int]:
        fence_line = lines[i].strip()
        fence_m = _FENCE_RE.match(fence_line)
        fence = fence_m.group(1)
        info = fence_m.group(2).strip()
        language = info.split()[0] if info else ''

        code_lines = []
        i += 1
        while i < end:
            stripped = lines[i].strip()
            if stripped.startswith(fence_char * len(fence)) and len(stripped.lstrip(fence_char)) == 0:
                i += 1
                break
            code_lines.append(lines[i])
            i += 1

        return CodeBlockNode(language=language, code='\n'.join(code_lines), info=info), i

    def _parse_latex_block(self, lines: List[str], i: int, end: int) -> Tuple[LatexNode, int]:
        eq_lines = []
        line = lines[i].strip()

        # Whole equation may be on one line: \[ E=mc^2 \]
        if '\\]' in line:
            eq = re.sub(r'^\\\[', '', line)
            eq = re.sub(r'\\\].*$', '', eq)
            return LatexNode(equation=eq.strip(), inline=False), i + 1

        i += 1
        while i < end:
            stripped = lines[i].strip()
            if stripped == '\\]':
                i += 1
                break
            eq_lines.append(lines[i])
            i += 1

        return LatexNode(equation='\n'.join(eq_lines), inline=False), i

    def _parse_dollar_math_block(self, lines: List[str], i: int, end: int) -> Tuple[LatexNode, int]:
        stripped = lines[i].strip()
        # Single-line: $$...$$ (content between the two pairs)
        if stripped.startswith('$$') and stripped.endswith('$$') and len(stripped) > 4:
            eq = stripped[2:-2].strip()
            return LatexNode(equation=eq, inline=False), i + 1
        # Multi-line: opening $$ possibly with trailing content
        eq_lines = []
        first = stripped[2:].strip()
        if first:
            eq_lines.append(first)
        i += 1
        while i < end:
            s = lines[i].strip()
            if s == '$$':
                i += 1
                break
            eq_lines.append(lines[i])
            i += 1
        return LatexNode(equation='\n'.join(eq_lines), inline=False), i

    def _parse_custom_block(self, lines: List[str], i: int, end: int, match) -> Tuple[Optional[ASTNode], int]:
        name = match.group(1)
        args_str = match.group(2)

        # End tags should be handled by parent
        if name.startswith('end'):
            return None, i + 1

        env_end = self._find_env_end(lines, i + 1, end, name)

        if env_end is not None:
            body_nodes = self._parse_blocks(lines, i + 1, env_end)
            node = CustomEnvironmentNode(name=name, raw_args=args_str, body=body_nodes)
            return node, env_end + 1
        else:
            return CustomCommandNode(name=name, raw_args=args_str), i + 1

    def _find_env_end(self, lines: List[str], start: int, end: int, name: str) -> Optional[int]:
        """Find matching {% endname %} respecting nesting."""
        depth = 1
        open_re = re.compile(r'\{%\s*' + re.escape(name) + r'\b')
        close_re = re.compile(r'\{%\s*end' + re.escape(name) + r'\s*%\}')

        for j in range(start, end):
            line = lines[j]
            # Process all tokens left to right
            for m in re.finditer(r'\{%\s*(\w+).*?%\}', line):
                tag = m.group(1)
                if tag == name:
                    depth += 1
                elif tag == f'end{name}':
                    depth -= 1
                    if depth == 0:
                        return j

        return None

    def _parse_blockquote(self, lines: List[str], i: int, end: int) -> Tuple[BlockquoteNode, int]:
        bq_lines = []
        while i < end:
            stripped = lines[i].strip()
            m = _BLOCKQUOTE_RE.match(stripped)
            if m:
                bq_lines.append(m.group(1))
                i += 1
            elif not stripped:
                i += 1
                break
            else:
                break

        children = self._parse_blocks(bq_lines, 0, len(bq_lines))
        return BlockquoteNode(children=children), i

    def _parse_list(self, lines: List[str], i: int, end: int) -> Tuple[ListNode, int]:
        first_m = _LIST_RE.match(lines[i])
        ordered = bool(re.match(r'\d+\.', first_m.group(2).strip()))
        start_num = 1
        if ordered:
            start_num = int(re.match(r'(\d+)', first_m.group(2)).group(1))

        items = []
        base_indent = len(first_m.group(1))

        while i < end:
            m = _LIST_RE.match(lines[i])
            if not m:
                if not lines[i].strip():
                    # Skip all consecutive blank lines, then decide
                    j = i + 1
                    while j < end and not lines[j].strip():
                        j += 1
                    if j >= end:
                        break
                    next_m = _LIST_RE.match(lines[j])
                    next_indent = len(lines[j]) - len(lines[j].lstrip())
                    # Next item at the same list level
                    if next_m and len(next_m.group(1)) == base_indent:
                        i = j
                        continue
                    # Indented continuation paragraph for the current item
                    if next_indent > base_indent and items:
                        i = j
                        para_lines = []
                        while i < end:
                            if not lines[i].strip():
                                break
                            if len(lines[i]) - len(lines[i].lstrip()) <= base_indent:
                                break
                            para_lines.append(lines[i].strip())
                            i += 1
                        if para_lines:
                            items[-1].children.append(
                                ParagraphNode(children=self._parse_inline(' '.join(para_lines)))
                            )
                        continue
                    break
                # Indented continuation line (no blank) — attach inline to the last item
                curr_indent = len(lines[i]) - len(lines[i].lstrip())
                if curr_indent > base_indent and items:
                    items[-1].children.extend(
                        self._parse_inline(' ' + lines[i].strip())
                    )
                    i += 1
                    continue
                break

            indent = len(m.group(1))
            if indent > base_indent:
                # Sub-list: attach to last item
                if items:
                    sub_node, i = self._parse_list(lines, i, end)
                    items[-1].children.append(sub_node)
                else:
                    i += 1
                continue

            if indent < base_indent:
                break

            text = m.group(3).strip()
            checked = None
            if text.startswith('[ ] '):
                checked = False
                text = text[4:]
            elif text.startswith('[x] ') or text.startswith('[X] '):
                checked = True
                text = text[4:]

            inline = self._parse_inline(text)
            items.append(ListItemNode(children=inline, checked=checked))
            i += 1

        return ListNode(ordered=ordered, start=start_num, children=items), i

    def _parse_table(self, lines: List[str], i: int, end: int) -> Tuple[Optional[TableNode], int]:
        def split_row(line: str):
            line = line.strip().strip('|')
            return [cell.strip() for cell in line.split('|')]

        header_cells_raw = split_row(lines[i])
        sep_cells = split_row(lines[i + 1])

        alignments: List[Optional[str]] = []
        for cell in sep_cells:
            cell = cell.strip()
            if cell.startswith(':') and cell.endswith(':'):
                alignments.append('center')
            elif cell.endswith(':'):
                alignments.append('right')
            elif cell.startswith(':'):
                alignments.append('left')
            else:
                alignments.append(None)

        header = [TableCellNode(children=self._parse_inline(c)) for c in header_cells_raw]
        i += 2

        rows = []
        while i < end and '|' in lines[i]:
            row_cells_raw = split_row(lines[i])
            row = [TableCellNode(children=self._parse_inline(c)) for c in row_cells_raw]
            rows.append(row)
            i += 1

        return TableNode(header=header, rows=rows, alignments=alignments), i

    def _parse_paragraph(self, lines: List[str], i: int, end: int) -> Tuple[ParagraphNode, int]:
        para_lines = []
        is_caption = False
        while i < end:
            stripped = lines[i].strip()
            if not stripped:
                break
            # Stop at block-level elements
            if _FENCE_RE.match(stripped):
                is_caption = True  # no blank line before fence → caption
                break
            if '|' in stripped and i + 1 < end and _TABLE_SEP_RE.match(lines[i + 1].strip()):
                is_caption = True  # no blank line before table → caption
                break
            if (
                _HEADING_RE.match(stripped)
                or _HR_RE.match(stripped)
                or stripped.startswith('\\[')
                or stripped.startswith('$$')
                or _BLOCK_CUSTOM_RE.match(lines[i])
                or _BLOCKQUOTE_RE.match(stripped)
                or _LIST_RE.match(lines[i])
            ):
                break
            para_lines.append(stripped)
            i += 1

        text = ' '.join(para_lines)
        inline = self._parse_inline(text)
        node = ParagraphNode(children=inline)
        if is_caption:
            node.metadata['is_caption'] = True
        return node, i

    # ------------------------------------------------------------------
    # Inline parsing
    # ------------------------------------------------------------------

    def _parse_inline(self, text: str) -> List[ASTNode]:
        if not text:
            return []

        nodes: List[ASTNode] = []
        last_end = 0

        for m in _INLINE_RE.finditer(text):
            if m.start() > last_end:
                nodes.append(TextNode(text=text[last_end:m.start()]))

            gd = m.groupdict()

            if gd.get('icode') is not None:
                nodes.append(InlineCodeNode(code=gd['icode']))
            elif gd.get('bold_s') is not None:
                nodes.append(StrongNode(children=self._parse_inline(gd['bold_s_c'])))
            elif gd.get('bold_u') is not None:
                nodes.append(StrongNode(children=self._parse_inline(gd['bold_u_c'])))
            elif gd.get('ital_s') is not None:
                nodes.append(EmphasisNode(children=self._parse_inline(gd['ital_s_c'])))
            elif gd.get('ital_u') is not None:
                nodes.append(EmphasisNode(children=self._parse_inline(gd['ital_u_c'])))
            elif gd.get('img_url') is not None:
                nodes.append(ImageNode(
                    url=gd['img_url'],
                    alt=gd.get('img_alt') or '',
                    title=gd.get('img_title'),
                ))
            elif gd.get('lnk_url') is not None:
                nodes.append(LinkNode(
                    url=gd['lnk_url'],
                    title=gd.get('lnk_title'),
                    children=self._parse_inline(gd.get('lnk_text') or ''),
                ))
            elif gd.get('latex_i') is not None:
                nodes.append(LatexNode(equation=gd['latex_i'], inline=True))
            elif gd.get('latex_dd') is not None:
                nodes.append(LatexNode(equation=gd['latex_dd'], inline=False))
            elif gd.get('latex_s') is not None:
                nodes.append(LatexNode(equation=gd['latex_s'], inline=True))
            elif gd.get('cmd_name') is not None:
                nodes.append(CustomCommandNode(name=gd['cmd_name'], raw_args=gd.get('cmd_args') or ''))

            last_end = m.end()

        if last_end < len(text):
            nodes.append(TextNode(text=text[last_end:]))

        return nodes
