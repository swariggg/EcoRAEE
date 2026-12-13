"""Registro de equipos: peso con unidad, validación de marca e inserción. Lo comparten los servicios que dan de alta
equipos (la solicitud los crea junto con su lote y el detalle de equipos agrega uno suelto), sin que un router importe a otro."""
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal, Optional

from fastapi import HTTPException
from pydantic import BaseModel, Field, model_validator

from ecoraee_comun.db import ejecutar, siguiente_id, uno

# Unidades de peso que acepta la app. La base SIEMPRE guarda kilogramos (peso_kg):
# el flujo máximo, la capacidad de los centros y los indicadores trabajan en kg.
UNIDADES_PESO = {
    "kg": {"nombre": "Kilogramos (kg)", "factor_kg": Decimal("1")},
    "g": {"nombre": "Gramos (g)", "factor_kg": Decimal("0.001")},
    "lb": {"nombre": "Libras (lb)", "factor_kg": Decimal("0.45359237")},
}
PESO_MIN_KG, PESO_MAX_KG = Decimal("0.01"), Decimal("500")


def a_kilogramos(peso: Decimal, unidad: str) -> Decimal:
    """Convierte un peso a kg y lo redondea a 2 decimales (como la columna peso_kg)."""
    return (peso * UNIDADES_PESO[unidad]["factor_kg"]).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class DispositivoNuevo(BaseModel):
    id_categoria: str = Field(min_length=1, max_length=20)
    id_marca: str = Field(min_length=1, max_length=20)
    numero_serie: Optional[str] = Field(None, max_length=100, pattern=r"^[A-Za-z0-9\-_/\.]*$")
    modelo: Optional[str] = Field(None, max_length=100)
    # Forma nueva: peso + unidad (kg, g, lb). Forma anterior (sigue funcionando): peso_kg.
    peso: Optional[Decimal] = Field(None, gt=0, description="Peso en la unidad indicada")
    unidad: Literal["kg", "g", "lb"] = Field("kg", description="Unidad del campo peso")
    peso_kg: Optional[Decimal] = Field(None, gt=0, le=500, max_digits=8, decimal_places=2)

    @model_validator(mode="after")
    def _convertir_a_kg(self):
        if self.peso is not None:
            kg = a_kilogramos(self.peso, self.unidad)
            if not PESO_MIN_KG <= kg <= PESO_MAX_KG:
                raise ValueError(f"El peso equivale a {kg} kg y debe estar entre 0,01 y 500 kg.")
            self.peso_kg = kg
        elif self.peso_kg is None:
            raise ValueError("Indique el peso del equipo.")
        return self


def validar_marca(cn, id_categoria: str, id_marca: str):
    """La marca tiene que pertenecer a la categoría (tabla categoria_marca). La FK compuesta
    de dispositivo también lo exige; aquí se valida antes para dar un mensaje claro."""
    if uno(cn, "SELECT 1 AS x FROM categoria_marca WHERE id_categoria = ? AND id_marca = ?", id_categoria, id_marca):
        return
    cat = uno(cn, "SELECT nombre_categoria FROM categoria WHERE id_categoria = ?", id_categoria)
    mar = uno(cn, "SELECT nombre_marca FROM marca WHERE id_marca = ?", id_marca)
    if not cat or not mar:
        raise HTTPException(400, "La categoría o la marca no existe.")
    raise HTTPException(422, f"La marca {mar['nombre_marca']} no corresponde a la categoría {cat['nombre_categoria']}.")


def insertar_dispositivo(cn, id_lote: str, d: DispositivoNuevo) -> str:
    validar_marca(cn, d.id_categoria, d.id_marca)
    nuevo = siguiente_id(cn, "dispositivo", "id_dispositivo", "DSP-")
    qr = "QR-ECO-" + nuevo.split("-")[1]
    # El trigger tr_dispositivo_registro crea el primer registro del historial (RN-01).
    ejecutar(cn, """INSERT INTO dispositivo (id_dispositivo, id_categoria, id_marca, id_lote, numero_serie, modelo, codigo_qr, peso_kg)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
             nuevo, d.id_categoria, d.id_marca, id_lote, (d.numero_serie or "").strip() or None,
             (d.modelo or "").strip() or None, qr, d.peso_kg)
    return nuevo
