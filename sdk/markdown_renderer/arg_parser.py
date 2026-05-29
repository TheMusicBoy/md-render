import re
from typing import Any, Dict

from .exceptions import ArgumentError


def convert_type(value: str, target_type: type) -> Any:
    if target_type == str:
        return value
    if target_type == int:
        try:
            return int(value)
        except ValueError:
            raise ArgumentError(f"Cannot convert '{value}' to int")
    if target_type == float:
        try:
            return float(value)
        except ValueError:
            raise ArgumentError(f"Cannot convert '{value}' to float")
    if target_type == bool:
        return value.lower() in ('true', '1', 'yes')
    return value


def _parse_value(value: str) -> Any:
    if value.lower() in ('true', 'false'):
        return value.lower() == 'true'
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        pass
    return value


# Matches: key="val", key='val', key=val
_NAMED_ARG_RE = re.compile(
    r'(\w+)=(?:"([^"]*)"|\047([^\047]*)\047|(\S+))'
)


def parse_args(args_str: str, handler) -> Dict[str, Any]:
    """Parse raw argument string according to handler's decorator spec."""
    freeargs_spec = getattr(handler, '_mr_freeargs', None)

    if freeargs_spec:
        value = args_str
        target_type = freeargs_spec.get('type', str)
        if target_type != str:
            value = convert_type(value, target_type)
        return {freeargs_spec['name']: value}

    mr_args = getattr(handler, '_mr_args', [])
    positional_specs = [a for a in mr_args if a['kind'] == 'argument']
    option_specs = {a['name']: a for a in mr_args if a['kind'] == 'option'}

    result: Dict[str, Any] = {}

    # Defaults
    for spec in mr_args:
        if spec.get('default') is not None:
            result[spec['name']] = spec['default']

    # Named options
    remaining = args_str
    named_matches = list(_NAMED_ARG_RE.finditer(remaining))

    for match in reversed(named_matches):
        key = match.group(1)
        raw_value = match.group(2) if match.group(2) is not None else (
            match.group(3) if match.group(3) is not None else match.group(4)
        )
        if key in option_specs:
            spec = option_specs[key]
            result[key] = convert_type(raw_value, spec.get('type', str))
        remaining = remaining[:match.start()] + remaining[match.end():]

    # Positional
    remaining = remaining.strip()
    if remaining:
        tokens = remaining.split()
        for i, spec in enumerate(positional_specs):
            if i < len(tokens):
                result[spec['name']] = convert_type(tokens[i], spec.get('type', str))

    # Required check
    for spec in mr_args:
        if spec.get('required', False) and spec.get('default') is None and spec['name'] not in result:
            raise ArgumentError(f"Required argument '{spec['name']}' not provided")

    return result
