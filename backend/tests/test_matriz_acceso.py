"""Matriz de acceso (RNF-03): cada rol contra cada operación, permitido o denegado.

La misma tabla está explicada en docs/MATRIZ_ACCESO.md. Para cada fila se prueba:
- los roles permitidos NO reciben 403 (en escrituras se manda un cuerpo vacío, así que la
  respuesta es 422 por validación y no se cambia ningún dato);
- los demás roles reciben 403;
- sin token se recibe 401.
"""
import pytest

from test_integracion import c, h

USUARIOS = {"ADM": "admin", "GEN": "gen1", "OPE": "ope1", "TEC": "tec1", "COO": "coo1", "REA": "rea1", "BEN": "ben1"}
TODOS = tuple(USUARIOS)
OPERAN = ("OPE", "TEC", "COO", "REA", "BEN")
INTERNOS = ("ADM", "OPE", "TEC", "COO")

# (método, ruta, roles permitidos)
MATRIZ = [
    ("GET", "/api/dispositivos", TODOS),
    ("GET", "/api/centros", TODOS),
    ("GET", "/api/catalogos/categorias", TODOS),
    ("POST", "/api/catalogos/categorias", ("ADM",)),
    ("POST", "/api/centros", ("ADM",)),
    ("GET", "/api/destinos", ("ADM", "COO")),
    ("POST", "/api/destinos", ("ADM",)),
    ("GET", "/api/usuarios", ("ADM", "OPE", "COO")),
    ("POST", "/api/usuarios", ("ADM",)),
    ("GET", "/api/auditoria", ("ADM",)),
    ("GET", "/api/solicitudes", ("GEN", "OPE", "TEC", "COO")),
    ("POST", "/api/solicitudes", ("GEN", "OPE")),
    ("POST", "/api/solicitudes/SOL-001/recibir", ("OPE",)),
    ("GET", "/api/evaluaciones", OPERAN),
    ("POST", "/api/evaluaciones", ("TEC",)),
    ("GET", "/api/movimientos", OPERAN),
    ("POST", "/api/movimientos", ("COO",)),
    ("GET", "/api/transferencias", OPERAN),
    ("POST", "/api/transferencias", ("COO",)),
    ("POST", "/api/tratamientos", ("REA",)),
    ("GET", "/api/evidencias", OPERAN),
    ("POST", "/api/evidencias", ("OPE", "TEC", "COO", "REA", "BEN")),
    ("GET", "/api/indicadores/tablero", INTERNOS),
    ("POST", "/api/indicadores/calcular", ("COO",)),
    ("GET", "/api/alertas", INTERNOS),
    ("GET", "/api/red/escenarios", INTERNOS),
    ("POST", "/api/red/escenarios", ("COO",)),
    ("POST", "/api/dispositivos/DSP-001/cerrar", ("COO",)),
]

CASOS = [(m, r, rol, rol in permitidos) for m, r, permitidos in MATRIZ for rol in TODOS]


def _pedir(metodo, ruta, cabecera):
    if metodo == "GET":
        return c.get(ruta, headers=cabecera)
    if ruta == "/api/evidencias":
        return c.post(ruta, headers=cabecera, data={})            # formulario vacío
    if ruta.endswith(("/recibir", "/cerrar", "/calcular")):
        return None                                                # estas acciones no llevan cuerpo: solo se prueba la negación
    return c.post(ruta, headers=cabecera, json={})


@pytest.mark.parametrize("metodo,ruta,rol,permitido", CASOS,
                         ids=[f"{m} {r} {rol}" for m, r, rol, _ in CASOS])
def test_matriz_de_acceso(metodo, ruta, rol, permitido):
    cab = h(f"{USUARIOS[rol]}@ecoraee.test")
    if permitido:
        r = _pedir(metodo, ruta, cab)
        if r is None:
            pytest.skip("acción sin cuerpo: probarla con un rol permitido cambiaría datos (ya la cubren las pruebas de integración)")
        assert r.status_code != 403, r.text
        assert r.status_code in (200, 422), r.text
    else:
        r = c.request(metodo, ruta, headers=cab, json={} if metodo == "POST" else None)
        assert r.status_code == 403, f"{rol} no debería poder: {r.status_code} {r.text}"


@pytest.mark.parametrize("metodo,ruta", [(m, r) for m, r, _ in MATRIZ])
def test_sin_token_401(metodo, ruta):
    assert c.request(metodo, ruta, json={} if metodo == "POST" else None).status_code == 401
