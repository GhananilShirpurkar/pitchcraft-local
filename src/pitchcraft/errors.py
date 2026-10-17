"""Safe user-facing errors; never include brief or server response content."""


class PitchCraftError(Exception):
    """An actionable error safe to display in the terminal."""


class ConfigError(PitchCraftError):
    pass


class ModelError(PitchCraftError):
    pass


class OutputError(PitchCraftError):
    pass
