"""Código común de los servicios de EcoRAEE Cloud (versionado: ver CHANGELOG.md).
Cada servicio lo instala como una dependencia más; la versión que usa queda fija en su imagen."""
from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("ecoraee-comun")
except PackageNotFoundError:          # ejecutado desde el código fuente sin instalar
    __version__ = "0+local"
