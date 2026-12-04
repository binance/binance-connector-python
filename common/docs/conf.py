# Sphinx configuration for binance-common.
# Build locally from the common/ directory:
#   pip install -r docs/requirements.txt -e .
#   sphinx-build -W -b html docs docs/build/html

from importlib.metadata import version as _pkg_version

project = "binance-common"
author = "Binance"
copyright = "2025, Binance"
release = _pkg_version("binance-common")
version = ".".join(release.split(".")[:2])

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",  # docstrings use Google style (Args:/Returns:)
    "sphinx.ext.viewcode",
    "sphinx.ext.intersphinx",
    "myst_parser",
]

source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
exclude_patterns = ["build", "Thumbs.db", ".DS_Store"]

# Docstrings write `name` meaning inline code, so render it that way.
default_role = "code"

autodoc_default_options = {
    "members": True,
    "undoc-members": True,
    "show-inheritance": True,
    "member-order": "bysource",
}
autodoc_typehints = "description"
napoleon_google_docstring = True
napoleon_numpy_docstring = False

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "requests": ("https://requests.readthedocs.io/en/latest/", None),
    "aiohttp": ("https://docs.aiohttp.org/en/stable/", None),
    "pydantic": ("https://docs.pydantic.dev/latest/", None),
}

html_theme = "furo"
html_title = f"binance-common {release}"
html_theme_options = {
    "source_repository": "https://github.com/binance/binance-connector-python/",
    "source_branch": "master",
    "source_directory": "common/docs/",
}
