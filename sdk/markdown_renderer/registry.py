from typing import Callable, Dict, Optional


class ProcessorRegistry:
    def __init__(self, processor):
        self._commands: Dict[str, Callable] = {}
        self._environments: Dict[str, Callable] = {}
        self._pre_commands: Dict[str, Callable] = {}
        self._pre_environments: Dict[str, Callable] = {}
        self._scan(processor)

    def _scan(self, processor):
        for attr_name in dir(processor):
            method = getattr(processor, attr_name, None)
            if not callable(method):
                continue
            mr_type = getattr(method, '_mr_type', None)
            if mr_type is None:
                continue
            if mr_type == 'command':
                self._commands[attr_name] = method
            elif mr_type == 'environment':
                self._environments[attr_name] = method
            elif mr_type == 'pre_command':
                self._pre_commands[attr_name] = method
            elif mr_type == 'pre_environment':
                self._pre_environments[attr_name] = method

    def get_command(self, name: str) -> Optional[Callable]:
        return self._commands.get(name)

    def get_environment(self, name: str) -> Optional[Callable]:
        return self._environments.get(name)

    def get_pre_command(self, name: str) -> Optional[Callable]:
        return self._pre_commands.get(name)

    def get_pre_environment(self, name: str) -> Optional[Callable]:
        return self._pre_environments.get(name)

    def has_command(self, name: str) -> bool:
        return name in self._commands

    def has_environment(self, name: str) -> bool:
        return name in self._environments

    def has_pre_command(self, name: str) -> bool:
        return name in self._pre_commands

    def has_pre_environment(self, name: str) -> bool:
        return name in self._pre_environments

    def merge(self, other: 'ProcessorRegistry') -> None:
        """Merge another registry's handlers into this one (other wins on name collision)."""
        self._commands.update(other._commands)
        self._environments.update(other._environments)
        self._pre_commands.update(other._pre_commands)
        self._pre_environments.update(other._pre_environments)
