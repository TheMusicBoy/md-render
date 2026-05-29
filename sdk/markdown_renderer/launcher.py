import importlib
import json
import os
import sys
from pathlib import Path
from typing import Type

from .executor import Executor
from .parser import MarkdownParser
from ._processor import MarkdownProcessor


def load_class(spec: str) -> Type[MarkdownProcessor]:
    """Load a processor class from 'module:ClassName' spec."""
    if ':' not in spec:
        raise ValueError(f"Processor spec must be 'module:ClassName', got: {spec!r}")
    module_name, class_name = spec.rsplit(':', 1)
    module = importlib.import_module(module_name)
    cls = getattr(module, class_name)
    if not issubclass(cls, MarkdownProcessor):
        raise TypeError(f"{class_name} is not a subclass of MarkdownProcessor")
    return cls


def load_config(path: str) -> dict:
    """Load YAML or JSON config file."""
    ext = Path(path).suffix.lower()
    with open(path) as f:
        if ext in ('.yaml', '.yml'):
            try:
                import yaml
                return yaml.safe_load(f)
            except ImportError:
                raise ImportError("PyYAML is required for YAML config files: pip install pyyaml")
        return json.load(f)


def process_file(
    input_path: str,
    output_path: str,
    processor: MarkdownProcessor,
    fmt: str,
    verbose: bool = False,
    available_plugins: dict = None,
) -> str:
    if verbose:
        print(f"Processing {input_path}...")

    with open(input_path, 'r', encoding='utf-8') as f:
        source = f.read()

    executor = Executor(
        processor,
        strict=processor.config.get('strict', False),
        available_plugins=available_plugins or {},
    )
    parser = MarkdownParser()

    # 1. Preprocess
    processor.on_preprocess_start(source)
    text = executor.execute_preprocess(source)
    processor.on_preprocess_end(text)

    # 2. Parse
    ast = parser.parse(text)

    # 3. Process
    processor.on_process_start(ast)
    ast = executor.execute_process(ast)
    processor.on_process_end(ast)

    # 4. Render
    processor.output_format = fmt
    output = processor.render_document(ast)

    # 5. Finish — processor is responsible for writing output_path
    processor.output_path = output_path or ''
    processor.on_finish(output)

    if verbose and output_path:
        print(f"Written to {output_path}")

    return output


def launch(
    input_path: str,
    output_path: str = None,
    processor_class: Type[MarkdownProcessor] = None,
    fmt: str = 'html',
    config: dict = None,
    verbose: bool = False,
    available_plugins: dict = None,
) -> None:
    if processor_class is None:
        processor_class = MarkdownProcessor

    cfg = config or {}
    processor = processor_class(config=cfg)
    plugins = available_plugins or {}

    input_path = Path(input_path)

    if input_path.is_dir():
        md_files = list(input_path.rglob('*.md'))
        if verbose:
            print(f"Found {len(md_files)} markdown files")

        for md_file in md_files:
            rel = md_file.relative_to(input_path)
            if output_path:
                ext_map = {'html': '.html', 'latex': '.tex', 'pdf': '.tex'}
                out_file = Path(output_path) / rel.with_suffix(ext_map.get(fmt, '.html'))
            else:
                out_file = md_file.with_suffix('.html')

            process_file(str(md_file), str(out_file), processor, fmt, verbose, plugins)
    else:
        if output_path:
            out = output_path
        else:
            ext_map = {'html': '.html', 'latex': '.tex', 'pdf': '.tex'}
            out = str(input_path.with_suffix(ext_map.get(fmt, '.html')))

        process_file(str(input_path), out, processor, fmt, verbose, plugins)
