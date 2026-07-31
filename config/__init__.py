"""Configuration package.

Everything that reads environment variables lives behind config.settings.Settings.
No other module in this framework should call os.getenv() directly.
"""
