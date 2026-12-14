"""Pone la contraseña de una cuenta (o de las cuentas de demostración) sin guardarla en el repositorio.

Uso, desde la carpeta backend/ (o dentro del contenedor de la API):
    python -m app.establecer_clave correo@ecoraee.test        # pide la clave por teclado (no se muestra)
    python -m app.establecer_clave --demo                      # todas las cuentas que siguen con 'hash_demo'
La clave se puede dar en la variable de entorno ECORAEE_CLAVE_DEMO (para --demo) o NUEVA_CLAVE (para una cuenta);
si no, se pide por teclado. Mínimo 10 caracteres. En el despliegue en AWS se usa solo la forma de una cuenta."""
import argparse
import getpass
import os
import sys

from ecoraee_comun import seguridad
from ecoraee_comun.db import conectar

MINIMO = 10


def _clave(variable: str) -> str:
    clave = os.environ.get(variable) or getpass.getpass("Nueva contraseña: ")
    if len(clave) < MINIMO:
        sys.exit(f"La contraseña debe tener al menos {MINIMO} caracteres.")
    if not os.environ.get(variable) and getpass.getpass("Repítala: ") != clave:
        sys.exit("Las contraseñas no coinciden.")
    return clave


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("correo", nargs="?", help="correo institucional de la cuenta")
    ap.add_argument("--demo", action="store_true", help="aplica la misma clave a todas las cuentas con 'hash_demo' (solo local)")
    a = ap.parse_args()
    if bool(a.correo) == a.demo:
        ap.error("indique un correo o --demo, pero no ambos.")
    cn = conectar()
    cur = cn.cursor()
    if a.demo:
        cur.execute("UPDATE usuario SET hash_password = ? WHERE hash_password = 'hash_demo'", (seguridad.hash_password(_clave("ECORAEE_CLAVE_DEMO")),))
    else:
        cur.execute("UPDATE usuario SET hash_password = ?, activo = 1 WHERE LOWER(correo_institucional) = ?",
                    (seguridad.hash_password(_clave("NUEVA_CLAVE")), a.correo.strip().lower()))
    print(f"Cuentas actualizadas: {cur.rowcount}")
    if not cur.rowcount:
        sys.exit(1)


if __name__ == "__main__":
    main()
