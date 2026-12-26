"""Expected failures; the command line of a publisher turns them into exit code 1."""


class AppError(Exception):
    """Base of all expected failures."""


class PublishError(AppError):
    """Files or links could not be selected, posted or shared."""
