"""
Processor/plugin discovery from ~/.markdown_render.yaml.

Config format (~/.markdown_render.yaml):
    processors:
      - ~/Workspace/MyProcessor

    plugins:
      - ~/Workspace/MyPlugin

Backward-compatible: a plain list is treated as processors only.

Each listed path must be a directory containing __init__.py.
The directory name becomes the processor/plugin name.
The __init__.py must define at least one MarkdownProcessor subclass.
"""

import importlib
import inspect
import sys
import warnings
from pathlib import Path
from typing import Dict, Tuple, Type

from ._processor import MarkdownProcessor

_CONFIG_PATH = Path.home() / '.markdown_render.yaml'


def load_global_config() -> dict:
    """Read ~/.markdown_render.yaml and return {'processors': [...], 'plugins': [...]}."""
    empty = {'processors': [], 'plugins': []}
    if not _CONFIG_PATH.exists():
        return empty
    try:
        import yaml
    except ImportError:
        raise ImportError(
            "PyYAML is required to read ~/.markdown_render.yaml: pip install pyyaml"
        )
    with open(_CONFIG_PATH) as f:
        data = yaml.safe_load(f)
    if not data:
        return empty
    if isinstance(data, list):
        return {'processors': [str(p) for p in data], 'plugins': []}
    if isinstance(data, dict):
        return {
            'processors': [str(p) for p in (data.get('processors') or [])],
            'plugins':    [str(p) for p in (data.get('plugins') or [])],
        }
    raise ValueError(
        f"{_CONFIG_PATH} must be a YAML mapping or list, got {type(data).__name__}"
    )


def discover_processors(
    paths: list,
) -> Dict[str, Tuple[Type[MarkdownProcessor], Path]]:
    """
    Load MarkdownProcessor subclasses from a list of processor package directories.

    Returns:
        {processor_name: (ProcessorClass, package_path)}

    For each path in *paths*:
    - path must be a directory
    - path/__init__.py must exist and define MarkdownProcessor subclass(es)
    - processor name = directory basename
    - if multiple subclasses defined, the first one in definition order is used
    - paths are processed in order; first path wins on name collision
    """
    result: Dict[str, Tuple[Type[MarkdownProcessor], Path]] = {}

    for path_str in paths:
        path = Path(str(path_str)).expanduser().resolve()

        if not path.is_dir():
            warnings.warn(f"Processor path does not exist or is not a directory: {path}")
            continue

        if not (path / '__init__.py').exists():
            warnings.warn(f"Processor path has no __init__.py: {path}")
            continue

        name = path.name
        parent = str(path.parent)
        if parent not in sys.path:
            sys.path.insert(0, parent)

        try:
            module = importlib.import_module(name)
        except Exception as e:
            warnings.warn(f"Failed to import processor '{name}' from {path}: {e}")
            continue

        processor_class = _find_processor_class(module)
        if processor_class is None:
            warnings.warn(
                f"No MarkdownProcessor subclass found in {path / '__init__.py'}"
            )
            continue

        # Use @mr.processor("name") if present, otherwise fall back to dir name
        registered_name = getattr(processor_class, '_mr_processor_name', name)
        if registered_name in result:
            continue  # first path wins
        result[registered_name] = (processor_class, path)

    return result


def _find_processor_class(module) -> Type[MarkdownProcessor] | None:
    """Return the first MarkdownProcessor subclass defined in *module*."""
    for _attr, obj in inspect.getmembers(module, inspect.isclass):
        if (
            obj is not MarkdownProcessor
            and issubclass(obj, MarkdownProcessor)
            and obj.__module__ == module.__name__
        ):
            return obj
    return None
