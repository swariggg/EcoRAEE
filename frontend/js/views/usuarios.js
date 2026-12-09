import { catalogo } from "../api.js?v=20261207c";
import { esc, estado, opciones } from "../ui.js?v=20261207c";
import { crud } from "./crud.js?v=20261207c";

export async function render(v, ctx) {
  return crud(v, {
    titulo: "Usuarios", sub: "Personas que usan la aplicación y su rol. Eliminar = desactivar: el historial y la auditoría se conservan.",
    ruta: "/api/usuarios", pk: "id_usuario", puedeEditar: true, nombre: (f) => `${f.nombres} ${f.apellidos}`, textoBorrar: "Desactivar",
    avisoBorrar: "No podrá iniciar sesión; sus registros se conservan.", sinBorrar: (f) => !f.activo || f.id_usuario === ctx.usuario.id_usuario,
    columnas: [{ t: "Usuario", v: (f) => `<b>${esc(f.nombres)} ${esc(f.apellidos)}</b><div class="small muted">${esc(f.correo_institucional)}</div>` },
      { t: "Rol", v: (f) => esc(f.nombre_rol) }, { t: "Organización", v: (f) => esc(f.organizacion) },
      { t: "Estado", v: (f) => estado(f.activo ? "Activo" : "Inactivo", f.activo ? "verde" : "gris") }],
    desplegable: {
      icono: (f) => `<span class="iniciales">${esc((f.nombres[0] || "") + (f.apellidos[0] || ""))}</span>`,
      titulo: (f) => `${f.nombres} ${f.apellidos}`, sub: (f) => f.correo_institucional,
      meta: (f) => `<span class="small">${esc(f.nombre_rol)}</span>${estado(f.activo ? "Activo" : "Inactivo", f.activo ? "verde" : "gris")}`,
      detalle: (f) => `<dl class="datos desp-datos">
          <div><dt>Correo institucional</dt><dd>${esc(f.correo_institucional)}</dd></div>
          <div><dt>Rol</dt><dd>${esc(f.nombre_rol)}</dd></div>
          <div><dt>Organización</dt><dd>${esc(f.organizacion)}</dd></div>
          <div><dt>Estado</dt><dd>${estado(f.activo ? "Activo" : "Inactivo", f.activo ? "verde" : "gris")}</dd></div>
          <div><dt>Código</dt><dd class="mono">${esc(f.id_usuario)}</dd></div>
        </dl>`,
    },
    campos: async (fila) => [
      { n: "nombres", l: "Nombres", req: true, minlength: 2, maxlength: 100 }, { n: "apellidos", l: "Apellidos", req: true, minlength: 2, maxlength: 100 },
      { n: "correo_institucional", l: "Correo institucional", tipo: "email", req: true, maxlength: 150, completo: true },
      { n: "id_rol", l: "Rol", tipo: "select", req: true, opciones: opciones(await catalogo("/api/catalogos/roles"), "id_rol", "nombre_rol") },
      { n: "id_organizacion", l: "Organización", tipo: "select", req: true, opciones: opciones(await catalogo("/api/catalogos/organizaciones"), "id_organizacion", "nombre") },
      { n: "password", l: fila ? "Nueva contraseña (opcional)" : "Contraseña", tipo: "password", req: !fila, minlength: 8, maxlength: 100, ayuda: "Mínimo 8 caracteres. Se guarda con bcrypt." },
      ...(fila ? [{ n: "activo", l: "Usuario activo", tipo: "checkbox" }] : []),
    ],
  });
}
