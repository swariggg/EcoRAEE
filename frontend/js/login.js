import { api, ErrorApi, guardarSesion, sesion } from "./api.js?v=20261122k";
import { icono, LOGO } from "./ilustraciones.js?v=20261122k";
import { FOTOS } from "./historia.js?v=20261122k";

if (sesion()?.token) location.href = "index.html";

document.getElementById("logo").innerHTML = LOGO.replace('class="logo"', 'width="34" height="34"');
document.getElementById("c-correo").insertAdjacentHTML("afterbegin", icono("correo"));
document.getElementById("c-pass").insertAdjacentHTML("afterbegin", icono("candado"));
// Fondo: la misma franja de fotos del inicio (dos copias para que el bucle no se corte). Es decorativa.
const tarjetas = FOTOS.map((f, i) => `<figure class="hz-tarjeta hz-t${i + 1}"><div class="hz-foto"><img src="${f.src}" alt="" decoding="async"></div></figure>`).join("");
document.getElementById("pista").innerHTML = tarjetas + tarjetas;
document.querySelectorAll("#pista img").forEach((im) => im.addEventListener("error", () => im.closest(".hz-foto").classList.add("sin-foto"), { once: true }));

// Fecha de hoy en la tarjeta blanca.
const hoy = new Date();
const mes = hoy.toLocaleDateString("es-EC", { month: "short" }).replace(".", "");
document.getElementById("fecha").innerHTML = `<b>${mes.charAt(0).toUpperCase() + mes.slice(1)}</b><span>${hoy.getFullYear()}</span>`;
const dia = hoy.toLocaleDateString("es-EC", { weekday: "long", day: "numeric", month: "long" });
document.getElementById("dia").innerHTML = `${dia.charAt(0).toUpperCase() + dia.slice(1)}<br>Quito · UIDE`;

const ver = document.getElementById("ver");
const pass = document.getElementById("password");
ver.innerHTML = icono("ojoNo");
ver.onclick = () => {
  const visible = pass.type === "text";
  pass.type = visible ? "password" : "text";
  ver.innerHTML = icono(visible ? "ojoNo" : "ojo");
  ver.setAttribute("aria-label", visible ? "Mostrar contraseña" : "Ocultar contraseña");
};

document.getElementById("olvido").onclick = () => {
  mostrarError("Por seguridad, la contraseña la restablece el administrador del sistema (Usuarios > Editar).", "info");
};
function mostrarError(texto, tipo = "error") {
  const caja = document.getElementById("error");
  caja.className = `aviso ${tipo}`;
  caja.textContent = texto;
  caja.hidden = false;
}

const form = document.getElementById("form-login");
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  document.getElementById("error").hidden = true;
  let ok = true;
  for (const el of form.querySelectorAll("input")) {
    const msg = el.closest(".campo").querySelector(".msg");
    msg.textContent = "";
    el.closest(".campo").classList.remove("error");
    if (!el.checkValidity()) {
      ok = false;
      el.closest(".campo").classList.add("error");
      msg.textContent = el.validity.valueMissing ? "Este campo es obligatorio." : "Escriba un correo válido.";
    }
  }
  if (!ok) return;
  const boton = document.getElementById("entrar");
  boton.disabled = true;
  boton.firstElementChild.textContent = "Ingresando…";
  try {
    const r = await api.post("/api/auth/login", { correo: form.correo.value.trim(), password: pass.value });
    guardarSesion(r);
    location.href = "index.html";
  } catch (err) {
    mostrarError(err instanceof ErrorApi ? err.message : "No se pudo iniciar sesión.");
  } finally {
    boton.disabled = false;
    boton.firstElementChild.textContent = "Ingresar";
  }
});
