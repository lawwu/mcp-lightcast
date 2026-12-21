"""The project mark, served as the MCP server icon.

Kept in the package so the wheel needs no data files; a test keeps it equal to
``docs/assets/mark.svg``. It is this project's own mark, not Lightcast's logo.
"""

from base64 import b64encode

ICON_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="18" fill="#153d3a"/><path d="M18 17v30h28" fill="none" stroke="#e9f0cf" stroke-width="7" stroke-linecap="round"/><path d="m28 33 9-9 9 9" fill="none" stroke="#f2ae72" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
ICON_DATA_URI = "data:image/svg+xml;base64," + b64encode(ICON_SVG.encode()).decode()
