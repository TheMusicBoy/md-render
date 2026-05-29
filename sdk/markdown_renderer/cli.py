"""
Command-line interface for markdown-renderer.

This module contains all CLI logic so it works regardless of
how the entry point is invoked (pip-installed, direct script, symlink).
"""

import argparse
import sys
from pathlib import Path


def _build_parser(processors: dict) -> argparse.ArgumentParser:
    if processors:
        rows = '\n'.join(
            f'  {name:<24} {str(path)}'
            for name, (_cls, path) in sorted(processors.items())
        )
        epilog = 'available processors:\n' + rows
    else:
        epilog = (
            'no processors found.\n'
            'add processor package paths to ~/.markdown_render.yaml:\n\n'
            '    - /path/to/my_latex_processor\n'
            '    - ~/processors/html_processor\n\n'
            'each path must be a directory containing __init__.py with a\n'
            'MarkdownProcessor subclass.'
        )

    parser = argparse.ArgumentParser(
        prog='mr-launcher',
        description='Markdown Renderer Launcher',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=epilog,
    )
    parser.add_argument(
        'processor',
        nargs='?',
        metavar='PROCESSOR',
        help='processor name (see available processors below)',
    )
    parser.add_argument(
        'input',
        nargs='?',
        metavar='INPUT',
        help='input markdown file or directory',
    )
    parser.add_argument(
        'output',
        nargs='?',
        metavar='OUTPUT',
        help='output path (passed to processor on_finish)',
    )
    parser.add_argument(
        '-f', '--format',
        default='html',
        choices=['html', 'latex', 'pdf'],
        metavar='FORMAT',
        help='output format: html, latex, pdf (default: html)',
    )
    parser.add_argument(
        '-c', '--config',
        metavar='FILE',
        help='extra config file for the processor (JSON or YAML)',
    )
    parser.add_argument('-v', '--verbose', action='store_true')
    return parser


def main() -> None:
    from markdown_renderer.discovery import discover_processors, load_global_config
    from markdown_renderer.launcher import launch, load_config

    try:
        config = load_global_config()
    except Exception as e:
        print(f'warning: could not read ~/.markdown_render.yaml: {e}', file=sys.stderr)
        config = {'processors': [], 'plugins': []}

    processors = discover_processors(config['processors'])
    available_plugins = discover_processors(config['plugins'])
    parser = _build_parser(processors)
    args = parser.parse_args()

    if args.processor is None and args.input is None:
        parser.print_help()
        sys.exit(0)

    if not args.processor:
        parser.error('PROCESSOR is required')
    if args.processor not in processors:
        available = ', '.join(sorted(processors)) or 'none'
        parser.error(f"unknown processor '{args.processor}'  (available: {available})")
    if not args.input:
        parser.error('INPUT is required')
    if not args.output:
        parser.error('OUTPUT is required')

    processor_class, _path = processors[args.processor]

    cfg: dict = {}
    if args.config:
        try:
            cfg = load_config(args.config)
        except Exception as e:
            print(f'error loading config {args.config!r}: {e}', file=sys.stderr)
            sys.exit(1)

    sys.path.insert(0, str(Path.cwd()))

    try:
        launch(
            input_path=args.input,
            output_path=args.output,
            processor_class=processor_class,
            fmt=args.format,
            config=cfg,
            verbose=args.verbose,
            available_plugins=available_plugins,
        )
    except Exception as e:
        print(f'processing failed: {e}', file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)
