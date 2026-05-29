"""
Decorator API for marking MarkdownProcessor methods as block handlers.

Usage:
    @mr.processor("latex")
    class MyProcessor(MarkdownProcessor): ...

    @mr.command()
    @mr.option("title", type=str, default="Note")
    def note(self, title, body, ast): ...
"""


def processor(name: str):
    """Set the CLI name for a MarkdownProcessor subclass.

    Without this decorator the directory name is used as the processor name.
    """
    def decorator(cls):
        cls._mr_processor_name = name
        return cls
    return decorator


def command():
    def decorator(func):
        func._mr_type = 'command'
        if not hasattr(func, '_mr_args'):
            func._mr_args = []
        return func
    return decorator


def environment():
    def decorator(func):
        func._mr_type = 'environment'
        if not hasattr(func, '_mr_args'):
            func._mr_args = []
        return func
    return decorator


def pre_command():
    def decorator(func):
        func._mr_type = 'pre_command'
        if not hasattr(func, '_mr_args'):
            func._mr_args = []
        return func
    return decorator


def pre_environment():
    def decorator(func):
        func._mr_type = 'pre_environment'
        if not hasattr(func, '_mr_args'):
            func._mr_args = []
        return func
    return decorator


def argument(name, type=str, required=True, default=None):
    def decorator(func):
        if not hasattr(func, '_mr_args'):
            func._mr_args = []
        func._mr_args.insert(0, {
            'name': name,
            'kind': 'argument',
            'type': type,
            'required': required,
            'default': default,
        })
        return func
    return decorator


def option(name, type=str, default=None, required=False, help=''):
    def decorator(func):
        if not hasattr(func, '_mr_args'):
            func._mr_args = []
        func._mr_args.insert(0, {
            'name': name,
            'kind': 'option',
            'type': type,
            'required': required,
            'default': default,
            'help': help,
        })
        return func
    return decorator


def freeargs(name, type=str, default=None):
    def decorator(func):
        func._mr_freeargs = {
            'name': name,
            'type': type,
            'default': default,
        }
        if not hasattr(func, '_mr_args'):
            func._mr_args = []
        return func
    return decorator
