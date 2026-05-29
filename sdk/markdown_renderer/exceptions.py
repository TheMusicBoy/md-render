class ProcessingError(Exception):
    pass


class BlockNotFoundError(ProcessingError):
    pass


class ArgumentError(ProcessingError):
    pass


class MarkdownSyntaxError(ProcessingError):
    pass
