# Markdown Renderer Service Design

## Overview

The Markdown Renderer Service is a flexible, extensible system for processing enhanced markdown documents with custom blocks, LaTeX equations, and user-defined transformations. The service consists of two main components:

- **SDK**: A Python library that provides APIs for creating custom markdown processors
- **Launcher**: An execution engine that orchestrates the processing pipeline

### Key Features

- AST-based markdown processing with forward traversal
- Support for custom blocks (commands and environments)
- Three-stage processing pipeline: Preprocess → Process → Finish
- LaTeX equation support
- Decorator-based API similar to Click library
- Multiple output formats (HTML, LaTeX, custom)

---

## Enhanced Markdown Syntax

### Standard Extensions

```markdown
## Title

Regular markdown text with **bold** and *italic*.

LaTeX equations:
\[
    a + b \leq c
\]
```

### Custom Blocks

#### Commands

Single-line directives that execute and return a value:

```markdown
{% calc 120 + 20^2 %}
{% include "path/to/file.md" %}
{% image src="photo.jpg" width=500 %}
```

**Syntax**: `{% <command_name> <arguments> %}`

#### Environments

Multi-line blocks with content:

```markdown
{% note title="Important" level="warning" %}
This is the content of the note.

It can contain **markdown** and other blocks.
{% endnote %}
```

**Syntax**:
```markdown
{% <env_name> <arguments> %}
  ... content ...
{% end<env_name> %}
```

**Rules**:
- Environment must end with `{% end<name> %}`
- Environments can be nested
- Environment content is processed recursively

---

## Architecture

### High-Level Overview

```
┌─────────────────────────────────────────────────────────────┐
│                         User Code                           │
│  (Processor Class with @mr.* decorated methods)             │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      │ uses
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                           SDK                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Decorators │  │    Parser    │  │  AST Builder │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Registry   │  │   Executor   │  │   Renderer   │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      │ orchestrated by
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                         Launcher                            │
│  (CLI tool that runs the processing pipeline)               │
└─────────────────────────────────────────────────────────────┘
```

### Processing Pipeline

```
Input Markdown
      │
      ▼
┌──────────────────┐
│  1. Preprocess   │  ← Execute @mr.pre_command() and @mr.pre_environment()
│                  │    (e.g., {% include %}, {% if %} blocks)
└────────┬─────────┘
         │
         ▼
    Preprocessed Text
         │
         ▼
┌──────────────────┐
│   2. Parse       │  ← Convert to AST (markdown + custom blocks)
└────────┬─────────┘
         │
         ▼
       AST
         │
         ▼
┌──────────────────┐
│  3. Process      │  ← Traverse AST, execute @mr.command() and @mr.environment()
│   (Forward)      │    Transform AST nodes
└────────┬─────────┘
         │
         ▼
   Processed AST
         │
         ▼
┌──────────────────┐
│   4. Render      │  ← Convert AST to output format
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│   5. Finish      │  ← Execute finish hooks, save files, generate logs
└────────┬─────────┘
         │
         ▼
    Output Files
```

---

## SDK Components

### 1. Decorator API

The SDK provides decorators to mark processor methods:

#### Block Type Decorators

```python
@mr.command()           # Preprocess stage command
@mr.environment()       # Process stage environment
@mr.pre_command()       # Preprocess stage command  
@mr.pre_environment()   # Preprocess stage environment
```

#### Argument Decorators

```python
@mr.argument(name, type=str, required=True, default=None)
@mr.option(name, type=str, default=None, help="...")
@mr.freeargs(name, type=str, default=None)
```

**Differences**:
- `@mr.argument()`: Positional argument, parsed individually, required by default
- `@mr.option()`: Named argument (key=value), optional by default
- `@mr.freeargs()`: All remaining text as a single string (no parsing), useful for expressions, equations, or free-form text

**Important**: `@mr.freeargs()` is mutually exclusive with `@mr.argument()` and `@mr.option()`. If `@mr.freeargs()` is used, all text after command/environment name is passed as-is to the decorated parameter.

### 2. Processor Base Class

```python
from markdown_renderer import MarkdownProcessor

class MyProcessor(MarkdownProcessor):
    """Base class for all processors."""
    
    def __init__(self, config=None):
        self.config = config or {}
    
    # Users override these lifecycle methods:
    
    def on_preprocess_start(self, source: str) -> None:
        """Called before preprocessing starts."""
        pass
    
    def on_preprocess_end(self, text: str) -> None:
        """Called after preprocessing completes."""
        pass
    
    def on_process_start(self, ast: AST) -> None:
        """Called before AST processing starts."""
        pass
    
    def on_process_end(self, ast: AST) -> None:
        """Called after AST processing completes."""
        pass
    
    def on_finish(self, output: str) -> None:
        """Called at the end of processing."""
        pass
    
    # Standard Markdown rendering methods:
    # Users can override these to customize rendering of standard elements
    
    def render_heading(self, node: HeadingNode) -> str:
        """Render heading node."""
        pass
    
    def render_paragraph(self, node: ParagraphNode) -> str:
        """Render paragraph node."""
        pass
    
    def render_code_block(self, node: CodeBlockNode) -> str:
        """Render code block node."""
        pass
    
    def render_inline_code(self, node: InlineCodeNode) -> str:
        """Render inline code node."""
        pass
    
    def render_list(self, node: ListNode) -> str:
        """Render list node (ordered or unordered)."""
        pass
    
    def render_list_item(self, node: ListItemNode) -> str:
        """Render list item node."""
        pass
    
    def render_blockquote(self, node: BlockquoteNode) -> str:
        """Render blockquote node."""
        pass
    
    def render_link(self, node: LinkNode) -> str:
        """Render link node."""
        pass
    
    def render_image(self, node: ImageNode) -> str:
        """Render image node."""
        pass
    
    def render_emphasis(self, node: EmphasisNode) -> str:
        """Render emphasis (italic) node."""
        pass
    
    def render_strong(self, node: StrongNode) -> str:
        """Render strong (bold) node."""
        pass
    
    def render_horizontal_rule(self, node: HorizontalRuleNode) -> str:
        """Render horizontal rule node."""
        pass
    
    def render_table(self, node: TableNode) -> str:
        """Render table node."""
        pass
    
    def render_latex(self, node: LatexNode) -> str:
        """Render LaTeX equation node."""
        pass
    
    def render_text(self, node: TextNode) -> str:
        """Render plain text node."""
        pass
```

### 3. AST Structure

```python
class ASTNode:
    """Base class for all AST nodes."""
    type: str  # 'heading', 'paragraph', 'code', 'custom_block', etc.
    children: List[ASTNode]
    metadata: Dict[str, Any]

# Standard Markdown Nodes

class HeadingNode(ASTNode):
    level: int  # 1-6
    text: str
    children: List[ASTNode]  # Inline elements
    
class ParagraphNode(ASTNode):
    children: List[ASTNode]  # Inline elements
    
class CodeBlockNode(ASTNode):
    language: str
    code: str
    info: str  # Additional info string

class InlineCodeNode(ASTNode):
    code: str
    
class ListNode(ASTNode):
    ordered: bool  # True for ordered, False for unordered
    start: int  # Starting number for ordered lists
    children: List[ListItemNode]

class ListItemNode(ASTNode):
    children: List[ASTNode]
    checked: Optional[bool]  # For task lists: True/False/None

class BlockquoteNode(ASTNode):
    children: List[ASTNode]

class LinkNode(ASTNode):
    url: str
    title: Optional[str]
    children: List[ASTNode]  # Link text

class ImageNode(ASTNode):
    url: str
    alt: str
    title: Optional[str]

class EmphasisNode(ASTNode):
    children: List[ASTNode]

class StrongNode(ASTNode):
    children: List[ASTNode]

class HorizontalRuleNode(ASTNode):
    pass

class TableNode(ASTNode):
    header: List[TableCellNode]
    rows: List[List[TableCellNode]]
    alignments: List[str]  # 'left', 'center', 'right', None

class TableCellNode(ASTNode):
    children: List[ASTNode]
    
class LatexNode(ASTNode):
    equation: str
    inline: bool  # True for \(...\), False for \[...\]

class TextNode(ASTNode):
    text: str

# Custom Block Nodes
    
class CustomCommandNode(ASTNode):
    name: str
    args: Dict[str, Any]
    
class CustomEnvironmentNode(ASTNode):
    name: str
    args: Dict[str, Any]
    body: List[ASTNode]  # Nested AST
```

### 4. Parser

The parser converts markdown text into an AST:

```python
class MarkdownParser:
    def __init__(self, extensions=None):
        self.extensions = extensions or []
    
    def parse(self, text: str) -> AST:
        """Parse markdown text into AST."""
        # 1. Tokenize markdown
        # 2. Identify custom blocks ({% ... %})
        # 3. Build AST tree
        # 4. Handle nesting
        pass
    
    def register_extension(self, extension):
        """Register custom syntax extensions."""
        pass
```

### 5. Executor

Executes processor methods on AST nodes:

```python
class Executor:
    def __init__(self, processor: MarkdownProcessor):
        self.processor = processor
        self.registry = ProcessorRegistry(processor)
    
    def execute_preprocess(self, text: str) -> str:
        """Execute preprocessing commands."""
        # Find all {% ... %} blocks
        # Execute pre_command and pre_environment handlers
        # Replace blocks with results
        pass
    
    def execute_process(self, ast: AST) -> AST:
        """Execute processing on AST (forward traversal)."""
        def traverse(node: ASTNode) -> ASTNode:
            # 1. Process current node
            if isinstance(node, CustomCommandNode):
                handler = self.registry.get_command(node.name)
                result = handler(node, ast)
                return result
            
            elif isinstance(node, CustomEnvironmentNode):
                handler = self.registry.get_environment(node.name)
                # Process children first (forward traversal)
                processed_children = [traverse(child) for child in node.children]
                result = handler(node, processed_children, ast)
                return result
            
            # 2. Process children
            node.children = [traverse(child) for child in node.children]
            return node
        
        return traverse(ast.root)
```

### 6. Renderer

Converts AST to output format:

```python
class Renderer:
    def render(self, ast: AST, format: str) -> str:
        """Render AST to specified format."""
        if format == 'html':
            return self.render_html(ast)
        elif format == 'latex':
            return self.render_latex(ast)
        else:
            raise ValueError(f"Unknown format: {format}")
    
    def render_html(self, ast: AST) -> str:
        pass
    
    def render_latex(self, ast: AST) -> str:
        pass
```

---

## Launcher

The launcher is a CLI tool that runs the processing pipeline:

```python
# mr-launcher
import argparse
from markdown_renderer import launch

def main():
    parser = argparse.ArgumentParser(description='Markdown Renderer Launcher')
    parser.add_argument('input', help='Input markdown file or directory')
    parser.add_argument('-o', '--output', help='Output directory')
    parser.add_argument('-f', '--format', default='html', 
                        choices=['html', 'latex', 'pdf'])
    parser.add_argument('-p', '--processor', required=True,
                        help='Processor class (module:ClassName)')
    parser.add_argument('-c', '--config', help='Config file (JSON/YAML)')
    parser.add_argument('-v', '--verbose', action='store_true')
    
    args = parser.parse_args()
    
    # Load processor class
    processor_class = load_class(args.processor)
    
    # Run pipeline
    launch(
        input_path=args.input,
        output_path=args.output,
        processor_class=processor_class,
        format=args.format,
        config=args.config,
        verbose=args.verbose
    )

if __name__ == '__main__':
    main()
```

**Usage**:

```bash
# Process single file
mr-launcher input.md -o output/ -f html -p myprocessor:MyProcessor

# Process directory
mr-launcher docs/ -o build/ -f latex -p myprocessor:DocProcessor -c config.yaml

# With verbose logging
mr-launcher input.md -o output/ -f html -p myprocessor:MyProcessor -v
```

---

## User API Examples

### Example 1: Basic Processor

```python
from markdown_renderer import MarkdownProcessor
import markdown_renderer as mr

class MyProcessor(MarkdownProcessor):
    """Simple processor with note and calc blocks."""
    
    @mr.environment()
    @mr.option("title", type=str, default="Note")
    @mr.option("level", type=str, default="info")
    def note(self, title, level, body, ast):
        """
        Process note environment.
        
        Args:
            title: Note title
            level: Note level (info, warning, error)
            body: Processed body content (list of AST nodes)
            ast: Full document AST for context
        
        Returns:
            CustomEnvironmentNode with transformed content
        """
        # Render body to HTML
        body_html = self.render_nodes(body)
        
        # Create note HTML
        html = f'''
        <div class="note note-{level}">
            <div class="note-title">{title}</div>
            <div class="note-body">{body_html}</div>
        </div>
        '''
        
        return self.create_html_node(html)
    
    @mr.command()
    @mr.freeargs("expression", type=str)
    def calc(self, expression, ast):
        """
        Evaluate mathematical expression.
        
        Usage: {% calc 1 + 123 - 20 * 2 %}
        
        Args:
            expression: Math expression to evaluate (all text after 'calc')
            ast: Full document AST for context
        
        Returns:
            Text node with result
        """
        try:
            result = eval(expression.strip())  # WARNING: Use safe_eval in production!
            return self.create_text_node(str(result))
        except Exception as e:
            return self.create_text_node(f"Error: {e}")
```

### Example 2: Preprocessing with Include and Conditionals

```python
class AdvancedProcessor(MarkdownProcessor):
    """Processor with preprocessing capabilities."""
    
    @mr.pre_command()
    @mr.freeargs("path", type=str)
    def include(self, path):
        """
        Include another markdown file (preprocessing stage).
        
        Usage: {% include path/to/file.md %}
        
        Args:
            path: Path to file to include (entire argument string)
        
        Returns:
            Content of the included file
        """
        # Strip whitespace from path
        path = path.strip()
        
        # Support both quoted and unquoted paths
        if path.startswith('"') and path.endswith('"'):
            path = path[1:-1]
        elif path.startswith("'") and path.endswith("'"):
            path = path[1:-1]
        
        with open(path, 'r') as f:
            return f.read()
    
    @mr.pre_environment()
    @mr.argument("condition", type=str)
    def if_block(self, condition, body):
        """
        Conditional block (preprocessing stage).
        
        Syntax:
            {% if condition %}
                ... content if true ...
            {% elif other_condition %}
                ... content if other_condition true ...
            {% else %}
                ... content if all false ...
            {% endif %}
        
        Args:
            condition: Python expression to evaluate
            body: Raw body text (not processed yet)
        
        Returns:
            Text of the matching branch, or empty string
        """
        # Parse body to extract elif/else branches
        branches = self.parse_conditional_branches(body)
        
        # Evaluate conditions
        for cond, content in branches:
            if cond is None or self.eval_condition(cond):
                return content
        
        return ""
    
    def eval_condition(self, condition: str) -> bool:
        """Safely evaluate condition."""
        # Use safe evaluation with allowed variables
        allowed_vars = {
            'config': self.config,
            'env': os.environ,
        }
        return eval(condition, {"__builtins__": {}}, allowed_vars)
```

### Example 3: Complex Processing with State

```python
class DocumentProcessor(MarkdownProcessor):
    """Processor that maintains state across processing."""
    
    def __init__(self, config=None):
        super().__init__(config)
        self.figures = []  # Track figures for Table of Figures
        self.references = {}  # Track references
    
    @mr.environment()
    @mr.option("caption", type=str, required=True)
    @mr.option("label", type=str, required=True)
    @mr.option("width", type=int, default=100)
    def figure(self, caption, label, width, body, ast):
        """
        Create a figure with caption and label.
        
        Args:
            caption: Figure caption
            label: Label for references
            width: Width in percentage
            body: Figure content (image, code, etc.)
            ast: Full document AST
        
        Returns:
            Figure node with metadata
        """
        # Register figure
        fig_num = len(self.figures) + 1
        self.figures.append({
            'number': fig_num,
            'label': label,
            'caption': caption
        })
        self.references[label] = fig_num
        
        # Render body
        body_html = self.render_nodes(body)
        
        # Create figure HTML
        html = f'''
        <figure id="{label}" style="width: {width}%">
            {body_html}
            <figcaption>Figure {fig_num}: {caption}</figcaption>
        </figure>
        '''
        
        return self.create_html_node(html)
    
    @mr.command()
    @mr.argument("label", type=str)
    def ref(self, label, ast):
        """
        Create reference to a labeled figure/section.
        
        Args:
            label: Label to reference
            ast: Full document AST
        
        Returns:
            Reference link
        """
        if label in self.references:
            num = self.references[label]
            return self.create_html_node(f'<a href="#{label}">{num}</a>')
        else:
            return self.create_text_node(f"[?{label}]")
    
    @mr.command()
    def list_of_figures(self, ast):
        """
        Generate list of all figures.
        
        Returns:
            HTML list of figures
        """
        html = '<h2>List of Figures</h2><ol>'
        for fig in self.figures:
            html += f'<li><a href="#{fig["label"]}">{fig["caption"]}</a></li>'
        html += '</ol>'
        
        return self.create_html_node(html)
    
    def on_finish(self, output: str):
        """Generate additional files on finish."""
        # Save figures metadata
        with open('figures.json', 'w') as f:
            json.dump(self.figures, f, indent=2)
        
        # Log statistics
        print(f"Processed {len(self.figures)} figures")
        print(f"Total references: {len(self.references)}")
```

### Example 4: Multi-Format Renderer

```python
class MultiFormatProcessor(MarkdownProcessor):
    """Processor that renders to multiple formats."""
    
    @mr.environment()
    @mr.option("language", type=str, default="python")
    @mr.option("title", type=str, default=None)
    def code(self, language, title, body, ast):
        """
        Enhanced code block.
        
        Renders differently for HTML and LaTeX.
        """
        # Get code text from body
        code_text = self.extract_code(body)
        
        # Render based on output format
        if self.output_format == 'html':
            html = f'<pre><code class="language-{language}">'
            if title:
                html = f'<div class="code-title">{title}</div>' + html
            html += self.highlight_code(code_text, language)
            html += '</code></pre>'
            return self.create_html_node(html)
        
        elif self.output_format == 'latex':
            latex = f'\\begin{{lstlisting}}[language={language}]\n'
            if title:
                latex += f'[caption={{{title}}}]\n'
            latex += code_text
            latex += '\\end{lstlisting}'
            return self.create_latex_node(latex)
    
    def on_finish(self, output: str):
        """Save output to appropriate file."""
        if self.output_format == 'html':
            # Wrap in HTML template
            full_html = self.wrap_html_template(output)
            with open('output.html', 'w') as f:
                f.write(full_html)
        
        elif self.output_format == 'latex':
            # Wrap in LaTeX template
            full_latex = self.wrap_latex_template(output)
            with open('output.tex', 'w') as f:
                f.write(full_latex)
            
            # Compile to PDF
            os.system('pdflatex output.tex')
```

### Example 5: Free Args Use Cases

```python
class FreeArgsProcessor(MarkdownProcessor):
    """Examples of various @mr.freeargs use cases."""
    
    @mr.command()
    @mr.freeargs("expression", type=str)
    def calc(self, expression, ast):
        """
        Mathematical expression calculator.
        
        Usage: {% calc 1 + 2 * (3 + 4) / 5 %}
        """
        try:
            result = eval(expression.strip())
            return self.create_text_node(str(result))
        except Exception as e:
            return self.create_text_node(f"[Error: {e}]")
    
    @mr.command()
    @mr.freeargs("code", type=str)
    def python(self, code, ast):
        """
        Execute Python code inline.
        
        Usage: {% python datetime.now().strftime('%Y-%m-%d') %}
        """
        try:
            # Safe execution context
            import datetime
            import math
            
            context = {
                'datetime': datetime,
                'math': math,
            }
            
            result = eval(code.strip(), {"__builtins__": {}}, context)
            return self.create_text_node(str(result))
        except Exception as e:
            return self.create_text_node(f"[Error: {e}]")
    
    @mr.command()
    @mr.freeargs("search_query", type=str)
    def search(self, search_query, ast):
        """
        Search in documentation.
        
        Usage: {% search how to configure the server %}
        """
        # Perform search with the entire query
        results = self.search_docs(search_query.strip())
        
        html = '<div class="search-results">'
        for result in results:
            html += f'<a href="{result["url"]}">{result["title"]}</a>'
        html += '</div>'
        
        return self.create_html_node(html)
    
    @mr.environment()
    @mr.freeargs("title", type=str)
    def note(self, title, body, ast):
        """
        Note block with free-form title.
        
        Usage:
            {% note This is a very long title with special chars! %}
            Note content here.
            {% endnote %}
        """
        body_html = self.render_nodes(body)
        
        return self.create_html_node(f'''
        <div class="note">
            <div class="note-title">{title.strip()}</div>
            <div class="note-body">{body_html}</div>
        </div>
        ''')
    
    @mr.command()
    @mr.freeargs("latex", type=str)
    def eq(self, latex, ast):
        """
        Inline equation shorthand.
        
        Usage: {% eq E = mc^2 %}
        """
        return self.create_latex_node(f'\\({latex.strip()}\\)', inline=True)
    
    @mr.command()
    @mr.freeargs("message", type=str)
    def warning(self, message, ast):
        """
        Warning message.
        
        Usage: {% warning Make sure to backup your data before proceeding! %}
        """
        return self.create_html_node(f'''
        <div class="warning-box">
            <strong>⚠️ Warning:</strong> {message.strip()}
        </div>
        ''')
    
    @mr.pre_command()
    @mr.freeargs("variable_def", type=str)
    def set(self, variable_def):
        """
        Set a variable (preprocessing stage).
        
        Usage: {% set author = John Doe %}
        """
        # Parse variable definition
        parts = variable_def.strip().split('=', 1)
        if len(parts) == 2:
            var_name = parts[0].strip()
            var_value = parts[1].strip()
            
            # Store in config
            if not hasattr(self, 'variables'):
                self.variables = {}
            self.variables[var_name] = var_value
        
        # Return empty string (this is preprocessing)
        return ""
    
    @mr.command()
    @mr.freeargs("var_name", type=str)
    def get(self, var_name, ast):
        """
        Get a variable value.
        
        Usage: {% get author %}
        """
        if not hasattr(self, 'variables'):
            self.variables = {}
        
        value = self.variables.get(var_name.strip(), f"[Undefined: {var_name}]")
        return self.create_text_node(value)
    
    @mr.environment()
    @mr.freeargs("condition", type=str)
    def when(self, condition, body, ast):
        """
        Conditional block with free-form condition.
        
        Usage:
            {% when config.get('debug') == True %}
            Debug information here
            {% endwhen %}
        """
        # Evaluate condition
        try:
            context = {
                'config': self.config,
                'variables': getattr(self, 'variables', {}),
            }
            
            if eval(condition.strip(), {"__builtins__": {}}, context):
                return self.render_nodes(body)
            else:
                # Return empty node
                return self.create_text_node("")
        except Exception as e:
            return self.create_html_node(f'<span class="error">[Condition error: {e}]</span>')
    
    @mr.command()
    @mr.freeargs("sql", type=str)
    def sql_query(self, sql, ast):
        """
        Execute SQL query and display results.
        
        Usage: {% sql_query SELECT * FROM users WHERE age > 18 %}
        """
        # Execute query (implement according to your needs)
        results = self.execute_sql(sql.strip())
        
        # Render as table
        return self.render_query_results(results)
```

**Comparison: `@mr.freeargs` vs `@mr.argument`/`@mr.option`**

```python
# With @mr.argument - requires proper parsing
# {% calc expression="1 + 2 * 3" %}
@mr.command()
@mr.option("expression", type=str)
def calc(self, expression, ast):
    return eval(expression)

# With @mr.freeargs - everything after command name
# {% calc 1 + 2 * 3 %}
@mr.command()
@mr.freeargs("expression", type=str)
def calc(self, expression, ast):
    return eval(expression)

# With @mr.argument - each word is parsed separately
# {% warning level="high" message="Danger!" %}
@mr.command()
@mr.option("level", type=str)
@mr.option("message", type=str)
def warning(self, level, message, ast):
    return f"[{level}] {message}"

# With @mr.freeargs - entire message as-is
# {% warning This is a very important warning message! %}
@mr.command()
@mr.freeargs("message", type=str)
def warning(self, message, ast):
    return f"[Warning] {message}"
```

**When to use `@mr.freeargs`:**
- Mathematical expressions: `{% calc 1 + 2 * 3 %}`
- Search queries: `{% search how to install packages %}`
- Free-form text: `{% warning Remember to save your work! %}`
- SQL/code snippets: `{% sql SELECT * FROM users %}`
- File paths: `{% include docs/intro.md %}`
- Conditions: `{% if user.age > 18 %}`

**When NOT to use `@mr.freeargs`:**
- When you need multiple named parameters: `{% image src="photo.jpg" width=500 %}`
- When you need type validation for each parameter separately
- When argument order matters and you want explicit names

### Example 6: Customizing Standard Markdown Rendering

```python
class CustomMarkdownProcessor(MarkdownProcessor):
    """Processor with customized standard markdown rendering."""
    
    def __init__(self, config=None):
        super().__init__(config)
        self.heading_counter = {}
        self.toc_entries = []
    
    def render_heading(self, node: HeadingNode) -> str:
        """
        Custom heading renderer with automatic IDs and TOC generation.
        """
        text = self.render_children(node.children)
        heading_id = self.generate_id(text)
        
        self.toc_entries.append({
            'level': node.level,
            'text': text,
            'id': heading_id
        })
        
        return f'<h{node.level} id="{heading_id}"><a href="#{heading_id}">#</a>{text}</h{node.level}>'
    
    def render_code_block(self, node: CodeBlockNode) -> str:
        """Code block with syntax highlighting and copy button."""
        highlighted = self.highlight_code(node.code, node.language)
        copy_btn = '<button class="copy-btn">Copy</button>'
        
        return f'''
        <div class="code-block">
            <div class="code-header">
                <span>{node.language}</span>{copy_btn}
            </div>
            <pre><code class="language-{node.language}">{highlighted}</code></pre>
        </div>
        '''
    
    def render_link(self, node: LinkNode) -> str:
        """Link with automatic external link detection."""
        text = self.render_children(node.children)
        title = f' title="{node.title}"' if node.title else ''
        
        if self.is_external_link(node.url):
            return f'<a href="{node.url}"{title} target="_blank" rel="noopener">{text}</a>'
        return f'<a href="{node.url}"{title}>{text}</a>'
    
    def render_table(self, node: TableNode) -> str:
        """Table with proper alignment support."""
        header_cells = ''
        for i, cell in enumerate(node.header):
            align = node.alignments[i]
            style = f' style="text-align:{align}"' if align else ''
            content = self.render_children(cell.children)
            header_cells += f'<th{style}>{content}</th>'
        
        rows_html = ''
        for row in node.rows:
            row_cells = ''
            for i, cell in enumerate(row):
                align = node.alignments[i]
                style = f' style="text-align:{align}"' if align else ''
                content = self.render_children(cell.children)
                row_cells += f'<td{style}>{content}</td>'
            rows_html += f'<tr>{row_cells}</tr>'
        
        return f'<table><thead><tr>{header_cells}</tr></thead><tbody>{rows_html}</tbody></table>'
    
    @mr.command()
    def toc(self, ast):
        """Generate table of contents."""
        html = '<nav class="toc"><h2>Table of Contents</h2><ul>'
        for entry in self.toc_entries:
            html += f'<li><a href="#{entry["id"]}">{entry["text"]}</a></li>'
        html += '</ul></nav>'
        return self.create_html_node(html)
```

---

## Implementation Details

### 1. Block Parsing Algorithm

```python
def parse_blocks(text: str) -> List[Block]:
    """
    Parse custom blocks from markdown text.
    
    Handles:
    - Command blocks: {% cmd args %}
    - Environment blocks: {% env args %} ... {% endenv %}
    - Nested environments
    - Escaping: \{% not a block %\}
    """
    blocks = []
    stack = []  # Stack for nested environments
    pos = 0
    
    while pos < len(text):
        # Find next block start
        match = re.search(r'(?<!\\){%\s*(\w+)\s*([^%]*)%}', text[pos:])
        if not match:
            break
        
        name = match.group(1)
        args = match.group(2)
        start_pos = pos + match.start()
        end_pos = pos + match.end()
        
        # Check if it's an end tag
        if name.startswith('end'):
            env_name = name[3:]  # Remove 'end' prefix
            if stack and stack[-1]['name'] == env_name:
                # Close environment
                env = stack.pop()
                env['body'] = text[env['body_start']:start_pos]
                env['end'] = end_pos
                blocks.append(env)
        else:
            # Check if it's an environment or command
            # Look ahead for matching end tag
            end_tag = f'{{%\s*end{name}\s*%}}'
            end_match = re.search(end_tag, text[end_pos:])
            
            if end_match:
                # It's an environment
                env = {
                    'type': 'environment',
                    'name': name,
                    'args': parse_args(args),
                    'start': start_pos,
                    'body_start': end_pos,
                }
                stack.append(env)
            else:
                # It's a command
                blocks.append({
                    'type': 'command',
                    'name': name,
                    'args': parse_args(args),
                    'start': start_pos,
                    'end': end_pos,
                })
        
        pos = end_pos
    
    return blocks
```

### 2. Argument Parsing

Arguments can be:
- **Positional**: `{% cmd arg1 arg2 %}`
- **Named**: `{% cmd key1=value1 key2="value 2" %}`
- **Mixed**: `{% cmd arg1 key1=value1 %}`
- **Free args**: `{% cmd everything after cmd is passed as-is %}`

```python
def parse_args(args_str: str, handler_spec: Dict) -> Dict[str, Any]:
    """
    Parse arguments from block.
    
    Supports:
    - Positional: arg1 arg2
    - Named: key=value key2="quoted value"
    - Free args: entire string (when handler uses @mr.freeargs)
    - Types: strings, numbers, booleans
    
    Args:
        args_str: Raw argument string from block
        handler_spec: Handler metadata including argument specifications
    
    Returns:
        Dictionary with parsed arguments
    """
    # Check if handler uses freeargs
    if handler_spec.get('freeargs'):
        freeargs_name = handler_spec['freeargs']['name']
        freeargs_type = handler_spec['freeargs'].get('type', str)
        
        # Return entire string as-is
        value = args_str
        if freeargs_type != str:
            value = convert_type(value, freeargs_type)
        
        return {freeargs_name: value}
    
    # Regular argument parsing
    # Regex to match key=value or value
    pattern = r'(\w+)=(["\']?)([^"\'\ ]+)\2|([^\s=]+)'
    matches = re.findall(pattern, args_str)
    
    result = {'_positional': []}
    
    for match in matches:
        if match[0]:  # Named argument
            key = match[0]
            value = match[2]
            result[key] = parse_value(value)
        else:  # Positional argument
            result['_positional'].append(parse_value(match[3]))
    
    return result

def parse_value(value: str) -> Any:
    """Parse string value to appropriate type."""
    # Boolean
    if value.lower() in ('true', 'false'):
        return value.lower() == 'true'
    
    # Number
    try:
        if '.' in value:
            return float(value)
        return int(value)
    except ValueError:
        pass
    
    # String
    return value

def convert_type(value: str, target_type: type) -> Any:
    """Convert string to target type."""
    if target_type == str:
        return value
    elif target_type == int:
        return int(value)
    elif target_type == float:
        return float(value)
    elif target_type == bool:
        return value.lower() in ('true', '1', 'yes')
    else:
        return value
```

### 3. Decorator Implementation

```python
class DecoratorRegistry:
    """Registry for decorated processor methods."""
    
    def __init__(self):
        self.commands = {}  # name -> handler info
        self.environments = {}
        self.pre_commands = {}
        self.pre_environments = {}
    
    def command(self, **options):
        """Decorator for command handlers."""
        def decorator(func):
            # Store metadata
            func._mr_type = 'command'
            func._mr_options = options
            func._mr_args = getattr(func, '_mr_args', [])
            return func
        return decorator
    
    def environment(self, **options):
        """Decorator for environment handlers."""
        def decorator(func):
            func._mr_type = 'environment'
            func._mr_options = options
            func._mr_args = getattr(func, '_mr_args', [])
            return func
        return decorator
    
    def argument(self, name, **kwargs):
        """Decorator for argument definition."""
        def decorator(func):
            if not hasattr(func, '_mr_args'):
                func._mr_args = []
            func._mr_args.append({
                'name': name,
                'type': 'argument',
                **kwargs
            })
            return func
        return decorator
    
    def option(self, name, **kwargs):
        """Decorator for option definition."""
        def decorator(func):
            if not hasattr(func, '_mr_args'):
                func._mr_args = []
            func._mr_args.append({
                'name': name,
                'type': 'option',
                **kwargs
            })
            return func
        return decorator
    
    def freeargs(self, name, **kwargs):
        """Decorator for free arguments (entire argument string as-is)."""
        def decorator(func):
            # Mark that this handler uses freeargs
            func._mr_freeargs = {
                'name': name,
                **kwargs
            }
            return func
        return decorator
```

### 4. Error Handling

```python
class ProcessingError(Exception):
    """Base exception for processing errors."""
    pass

class BlockNotFoundError(ProcessingError):
    """Raised when a block handler is not found."""
    pass

class ArgumentError(ProcessingError):
    """Raised when block arguments are invalid."""
    pass

class SyntaxError(ProcessingError):
    """Raised when block syntax is invalid."""
    pass

# Error handling in executor
def execute_block(self, block, ast):
    try:
        handler = self.registry.get_handler(block.name, block.type)
        if not handler:
            raise BlockNotFoundError(f"No handler for {block.type} '{block.name}'")
        
        # Validate arguments
        args = self.validate_args(block.args, handler.args_spec)
        
        # Execute handler
        result = handler(**args, ast=ast)
        return result
        
    except ProcessingError as e:
        # Log error with context
        self.log_error(e, block)
        # Return error node or re-raise
        if self.config.get('strict', False):
            raise
        else:
            return self.create_error_node(str(e))
```

---

## Configuration

### Processor Configuration

Processors can be configured via YAML/JSON:

```yaml
# config.yaml
processor:
  strict: false  # Continue on errors
  verbose: true  # Verbose logging
  
output:
  format: html
  template: templates/default.html
  output_dir: build/
  
extensions:
  - markdown.extensions.extra
  - markdown.extensions.codehilite
  
custom:
  # Processor-specific config
  note_styles:
    info: "blue"
    warning: "yellow"
    error: "red"
  
  figure_numbering: true
  table_numbering: true
```

### Loading Configuration

```python
class MyProcessor(MarkdownProcessor):
    def __init__(self, config=None):
        super().__init__(config)
        
        # Access config
        self.strict = self.config.get('processor', {}).get('strict', False)
        self.note_styles = self.config.get('custom', {}).get('note_styles', {})
```

---

## Testing

### Unit Tests for Processors

```python
import unittest
from markdown_renderer import parse, execute

class TestMyProcessor(unittest.TestCase):
    def setUp(self):
        self.processor = MyProcessor()
    
    def test_note_environment(self):
        """Test note environment processing."""
        markdown = '''
        {% note title="Test" level="info" %}
        This is a test note.
        {% endnote %}
        '''
        
        ast = parse(markdown)
        result = execute(ast, self.processor)
        
        self.assertIn('note-info', result)
        self.assertIn('Test', result)
        self.assertIn('This is a test note', result)
    
    def test_calc_command(self):
        """Test calc command."""
        markdown = 'The result is {% calc 2 + 2 %}.'
        
        ast = parse(markdown)
        result = execute(ast, self.processor)
        
        self.assertIn('The result is 4', result)
    
    def test_nested_environments(self):
        """Test nested environment processing."""
        markdown = '''
        {% note title="Outer" %}
        Outer content
        {% note title="Inner" %}
        Inner content
        {% endnote %}
        {% endnote %}
        '''
        
        ast = parse(markdown)
        result = execute(ast, self.processor)
        
        # Verify both notes are processed
        self.assertIn('Outer', result)
        self.assertIn('Inner', result)
```

---

## Advanced Features

### 1. Caching

Cache processing results for faster rebuilds:

```python
class CachingProcessor(MarkdownProcessor):
    def __init__(self, config=None):
        super().__init__(config)
        self.cache = {}
    
    def process_with_cache(self, block, ast):
        # Generate cache key
        key = self.get_cache_key(block)
        
        # Check cache
        if key in self.cache:
            return self.cache[key]
        
        # Process
        result = self.process_block(block, ast)
        
        # Store in cache
        self.cache[key] = result
        return result
```

### 2. Plugins

Support for plugins to extend functionality:

```python
class PluginProcessor(MarkdownProcessor):
    def __init__(self, config=None):
        super().__init__(config)
        self.plugins = []
    
    def register_plugin(self, plugin):
        """Register a plugin."""
        plugin.init(self)
        self.plugins.append(plugin)
    
    def on_preprocess_start(self, source):
        for plugin in self.plugins:
            source = plugin.on_preprocess_start(source)
        return source
```

### 3. Watch Mode

Auto-rebuild on file changes:

```python
import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class RebuildHandler(FileSystemEventHandler):
    def __init__(self, launcher):
        self.launcher = launcher
    
    def on_modified(self, event):
        if event.src_path.endswith('.md'):
            print(f"Rebuilding {event.src_path}...")
            self.launcher.rebuild(event.src_path)

# Usage:
mr-launcher watch docs/ -o build/ -p myprocessor:MyProcessor
```

---

## Summary

The Markdown Renderer Service provides:

1. **Flexible Processing**: Three-stage pipeline (Preprocess → Process → Finish)
2. **Custom Blocks**: Commands and environments with arguments
3. **AST-Based**: Forward traversal for predictable processing
4. **Decorator API**: Clean, intuitive API similar to Click
5. **Multiple Formats**: HTML, LaTeX, PDF, and custom outputs
6. **Extensible**: Plugins, custom renderers, and processors
7. **Developer-Friendly**: Strong typing, error handling, testing support

This design enables users to create powerful markdown processors for documentation, technical writing, presentations, and more.
