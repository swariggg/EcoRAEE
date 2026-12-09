// Íconos (trazo) e ilustraciones originales en SVG. No dependen de internet.

const P = {
  panel: '<rect x="3" y="3" width="7" height="9" rx="2"/><rect x="14" y="3" width="7" height="5" rx="2"/><rect x="14" y="12" width="7" height="9" rx="2"/><rect x="3" y="16" width="7" height="5" rx="2"/>',
  solicitud: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>',
  dispositivo: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M2 20h20M9 16v4M15 16v4"/>',
  evaluacion: '<path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>',
  movimiento: '<path d="M1 3h15v13H1zM16 8h4l3 3v5h-7z"/><circle cx="5.5" cy="18.5" r="2.5"/><circle cx="18.5" cy="18.5" r="2.5"/>',
  transferencia: '<path d="M17 1l4 4-4 4"/><path d="M3 11V9a4 4 0 0 1 4-4h14M7 23l-4-4 4-4"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/>',
  evidencia: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="M21 15l-5-5L5 21"/>',
  grafico: '<path d="M3 3v18h18"/><rect x="7" y="12" width="3" height="6" rx="1"/><rect x="12" y="8" width="3" height="10" rx="1"/><rect x="17" y="5" width="3" height="13" rx="1"/>',
  red: '<circle cx="5" cy="12" r="2.5"/><circle cx="19" cy="5" r="2.5"/><circle cx="19" cy="19" r="2.5"/><circle cx="12" cy="12" r="2.5"/><path d="M7.5 12h2M14 10.5l3-4M14 13.5l3 4"/>',
  centro: '<path d="M3 21h18M5 21V8l7-5 7 5v13"/><path d="M9 21v-6h6v6"/>',
  destino: '<path d="M21 10c0 7-9 13-9 13S3 17 3 10a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>',
  catalogo: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
  usuarios: '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"/>',
  auditoria: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/>',
  buscar: '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
  campana: '<path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 0 1-3.4 0"/>',
  luna: '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
  sol: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  salir: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',
  mas: '<path d="M12 5v14M5 12h14"/>',
  editar: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  borrar: '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>',
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
  cerrar: '<path d="M18 6L6 18M6 6l12 12"/>',
  correo: '<rect x="2" y="4" width="20" height="16" rx="3"/><path d="M22 7l-10 6L2 7"/>',
  candado: '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  ojo: '<path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z"/><circle cx="12" cy="12" r="3"/>',
  ojoNo: '<path d="M17.9 17.9A10 10 0 0 1 12 19c-7 0-11-7-11-7a18 18 0 0 1 5.1-5.9M9.9 4.2A9 9 0 0 1 12 4c7 0 11 7 11 7a18 18 0 0 1-2.2 3.2M1 1l22 22"/><path d="M14.1 14.1a3 3 0 1 1-4.2-4.2"/>',
  menu: '<path d="M3 6h18M3 12h18M3 18h18"/>',
  pausa: '<path d="M9 5v14M15 5v14"/>',
  cuadricula: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  lista: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
  abajo: '<path d="M6 9l6 6 6-6"/>',
  flecha: '<path d="M7 17L17 7M8 7h9v9"/>',
  flechaDer: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  subir: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
  bajar: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
  play: '<path d="M6 4l14 8-14 8z"/>',
  check: '<path d="M20 6L9 17l-5-5"/>',
  alerta: '<path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
  hoja: '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.5 19 2c1 2 2 4.2 2 8 0 5.5-4.8 10-10 10z"/><path d="M2 21c0-3 1.9-5.4 5.1-6"/>',
  peso: '<path d="M6 7h12l2 13H4z"/><path d="M9 7a3 3 0 0 1 6 0"/>',
  reciclar: '<path d="M7 19H4.8a1.8 1.8 0 0 1-1.6-2.7L7.2 9.4M11 19h8.2a1.8 1.8 0 0 0 1.6-2.7l-1.2-2M14 16l-3 3 3 3M8.3 13.6L7.2 9.4 3 10.5M9.3 5.6l1.1-1.9a1.8 1.8 0 0 1 3.1 0l4 6.8M13.4 9.3l4.3 1.2 1.1-4.2"/>',
  reloj: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  filtro: '<path d="M22 3H2l8 9.5V19l4 2v-8.5z"/>',
};

export function icono(nombre, clase = "i") {
  return `<svg class="${clase}" viewBox="0 0 24 24" aria-hidden="true">${P[nombre] || ""}</svg>`;
}

// Logo de EcoRAEE: laptop con la órbita de reciclaje. Es una máscara (assets/img/logo-marca.png),
// así toma el color del texto que la rodea y se ve bien en fondo claro, oscuro o azul.
export const LOGO = `<span class="logo" aria-hidden="true"></span>`;
// Nombre con los colores del logo, ajustados para que se lean (contraste AA).
export const NOMBRE = `<b class="nombre-eco"><span class="eco">Eco</span>RAEE</b>`;

// Ilustración del panel: equipos que vuelven a la vida (estilo de la referencia 3)
export const HERO = `<svg class="ilustracion" viewBox="0 0 420 230" aria-hidden="true">
  <ellipse cx="215" cy="212" rx="180" ry="12" fill="#D97AA3" opacity=".25"/>
  <g transform="translate(40 70)">
    <rect x="0" y="0" width="150" height="96" rx="10" fill="#002D72"/>
    <rect x="9" y="9" width="132" height="76" rx="5" fill="#FCEEF4"/>
    <path d="M28 34h60M28 50h86M28 66h42" stroke="#D97AA3" stroke-width="7" stroke-linecap="round"/>
    <path d="M-12 96h174l-10 18H-2z" fill="#910048"/>
  </g>
  <g transform="translate(206 30)">
    <circle cx="70" cy="70" r="64" fill="#F6D5E3"/>
    <path d="M70 26a44 44 0 1 1-39 24" fill="none" stroke="#910048" stroke-width="9" stroke-linecap="round"/>
    <path d="M18 38l14 13 15-14" fill="none" stroke="#910048" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M70 100c0-18-2-30 0-44" stroke="#002D72" stroke-width="5" stroke-linecap="round"/>
    <path d="M70 70c-6-16-22-22-34-18 2 14 18 22 34 18z" fill="#C04A7E"/>
    <path d="M70 60c6-16 22-22 34-18-2 14-18 22-34 18z" fill="#910048"/>
  </g>
  <g transform="translate(300 130)">
    <rect x="0" y="0" width="44" height="80" rx="9" fill="#001A45"/>
    <rect x="5" y="8" width="34" height="58" rx="3" fill="#EBB0C9"/>
    <circle cx="22" cy="72" r="3" fill="#C04A7E"/>
  </g>
  <g transform="translate(200 150)">
    <rect x="0" y="16" width="86" height="46" rx="8" fill="#D97AA3"/>
    <rect x="14" y="0" width="58" height="22" rx="4" fill="#FBF8F1"/>
    <rect x="12" y="40" width="62" height="28" rx="3" fill="#FBF8F1"/>
    <circle cx="72" cy="28" r="3.5" fill="#FCEEF4"/>
  </g>
</svg>`;

// Equipos en 3D suave (volumen con caras de luz y sombra), uno por categoría.
// Los degradados viven en un solo <svg> oculto del documento para que todos los dibujos los compartan.
const DEFS = `<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><defs>
  <linearGradient id="eq-frente" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F5CBE0"/><stop offset="1" stop-color="#D883B1"/></linearGradient>
  <linearGradient id="eq-lado" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#C55E95"/><stop offset="1" stop-color="#9C2C67"/></linearGradient>
  <linearGradient id="eq-arriba" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#FBE6F1"/><stop offset="1" stop-color="#EDB0CF"/></linearGradient>
  <linearGradient id="eq-tecla" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#C46597"/><stop offset="1" stop-color="#A33A72"/></linearGradient>
  <linearGradient id="eq-pantalla" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F4F8FC"/><stop offset=".6" stop-color="#DCE7F2"/><stop offset="1" stop-color="#C9D8EA"/></linearGradient>
  <linearGradient id="eq-papel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#E7ECF3"/></linearGradient>
  <radialGradient id="eq-sombra"><stop offset="0" stop-color="#2A1030" stop-opacity=".32"/><stop offset="1" stop-color="#2A1030" stop-opacity="0"/></radialGradient>
</defs></svg>`;
let defsListos = false;
const asegurarDefs = () => {
  if (defsListos || typeof document === "undefined" || !document.body) return;
  document.body.insertAdjacentHTML("afterbegin", DEFS);
  defsListos = true;
};

const n = (v) => Math.round(v * 10) / 10;
const pol = (pts, fill, extra = "") => `<polygon points="${pts.map(([x, y]) => `${n(x)},${n(y)}`).join(" ")}" fill="${fill}"${extra}/>`;
// Caja vertical: cara frontal redondeada, lado derecho y techo hacia el fondo (dx, -dy).
function caja(x, y, w, h, d, r = 4) {
  const dx = d * 0.8, dy = d * 0.6;
  return pol([[x + r, y], [x + r + dx, y - dy], [x + w + dx, y - dy], [x + w, y]], "url(#eq-arriba)")
    + pol([[x + w, y], [x + w + dx, y - dy], [x + w + dx, y + h - dy - r], [x + w, y + h]], "url(#eq-lado)")
    + `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="url(#eq-frente)"/>`
    + `<path d="M${x + r} ${y + 0.8}h${w - 2 * r}" stroke="#fff" stroke-opacity=".7" stroke-width="1.2" stroke-linecap="round"/>`;
}
// Pantalla con brillo diagonal.
function pantalla(x, y, w, h, r = 2) {
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="url(#eq-pantalla)" stroke="#B9467F" stroke-opacity=".35" stroke-width=".8"/>`
    + pol([[x + w * 0.08, y + h], [x + w * 0.42, y], [x + w * 0.58, y], [x + w * 0.24, y + h]], "#fff", ' opacity=".45"');
}
// Losa apoyada en el piso (teclado, base de laptop): ancho w hacia la derecha, fondo (fx, -fy), grosor g.
function losa(x, y, w, fx, fy, g, teclas = null) {
  const P = (u, v) => [x + u * w + v * fx, y - v * fy];
  let svg = pol([P(0, 0), P(1, 0), [x + w, y + g], [x, y + g]], "url(#eq-lado)")
    + pol([P(1, 0), P(1, 1), [x + w + fx, y - fy + g], [x + w, y + g]], "#8E255C")
    + pol([P(0, 0), P(1, 0), P(1, 1), P(0, 1)], "url(#eq-arriba)");
  if (teclas) {
    const [cols, filas, m0, m1] = teclas; // márgenes en u y v
    const cu = (1 - 2 * m0) / cols, cv = (1 - 2 * m1) / filas, hu = cu * 0.16, hv = cv * 0.2;
    for (let f = 0; f < filas; f++) {
      const largo = f === 0 ? [[0, cols]] : null; // fila delantera: barra espaciadora al centro
      for (let c = 0; c < cols; c++) {
        let u0 = m0 + c * cu + hu, u1 = m0 + (c + 1) * cu - hu;
        if (f === 0 && largo) {
          const a = Math.floor(cols * 0.3), b = Math.ceil(cols * 0.7);
          if (c > a && c < b) continue;
          if (c === a) u1 = m0 + b * cu - hu;
        }
        const v0 = m1 + f * cv + hv, v1 = m1 + (f + 1) * cv - hv;
        svg += pol([P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], "url(#eq-tecla)");
      }
    }
  }
  return svg;
}
const sombra = (cx, cy, rx, ry) => `<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="url(#eq-sombra)"/>`;

const CAT = {
  "Monitor": sombra(62, 92, 40, 7)
    + `<ellipse cx="60" cy="86" rx="21" ry="6.5" fill="#8E255C"/><ellipse cx="60" cy="83.5" rx="21" ry="6.5" fill="url(#eq-lado)"/><ellipse cx="59" cy="82.5" rx="17" ry="4.6" fill="url(#eq-arriba)"/>`
    + caja(54, 60, 10, 22, 4, 1.5)
    + caja(18, 16, 78, 50, 9, 5) + pantalla(24, 22, 66, 38),
  "Computador de escritorio": sombra(60, 94, 52, 7)
    + caja(84, 26, 22, 58, 10, 4)
    + `<circle cx="95" cy="36" r="2.6" fill="#002D72"/><path d="M89 46h12M89 51h12" stroke="#B9467F" stroke-width="1.6" stroke-linecap="round"/>`
    + `<ellipse cx="44" cy="66" rx="13" ry="4" fill="url(#eq-lado)"/><ellipse cx="44" cy="65" rx="10" ry="2.8" fill="url(#eq-arriba)"/>`
    + caja(40, 52, 8, 12, 3, 1.2)
    + caja(12, 18, 62, 38, 7, 4) + pantalla(17, 23, 52, 28)
    + losa(12, 88, 58, 10, 13, 3.5, [10, 3, .05, .12]),
  "Laptop": sombra(60, 90, 48, 7)
    + pol([[30, 66], [84, 66], [92, 22], [38, 22]], "url(#eq-lado)")
    + pol([[28, 66], [82, 66], [90, 22], [36, 22]], "url(#eq-frente)")
    + pol([[33, 62], [79, 62], [86, 26], [40, 26]], "url(#eq-pantalla)", ' stroke="#B9467F" stroke-opacity=".35" stroke-width=".8"')
    + pol([[40, 62], [50, 62], [64, 26], [56, 26]], "#fff", ' opacity=".4"')
    + losa(14, 88, 70, 12, 22, 4, [11, 4, .06, .1]),
  "Celular": sombra(62, 92, 24, 5)
    + caja(42, 12, 34, 74, 6, 7)
    + `<rect x="46" y="19" width="26" height="58" rx="3" fill="url(#eq-pantalla)" stroke="#B9467F" stroke-opacity=".35" stroke-width=".8"/>`
    + pol([[48, 77], [60, 19], [66, 19], [54, 77]], "#fff", ' opacity=".4"')
    + `<rect x="54" y="15" width="10" height="2" rx="1" fill="#9C2C67"/><circle cx="59" cy="81.5" r="2" fill="#B9467F"/>`,
  "Impresora": sombra(60, 92, 48, 7)
    + pol([[36, 34], [74, 34], [82, 10], [44, 10]], "url(#eq-papel)", ' stroke="#C9D3E0" stroke-width=".8"')
    + `<path d="M50 18h22M48 24h20" stroke="#C9D3E0" stroke-width="1.6" stroke-linecap="round"/>`
    + caja(14, 36, 82, 40, 12, 7)
    + `<rect x="26" y="60" width="58" height="5" rx="2.5" fill="#8E255C"/>`
    + pol([[30, 62], [80, 62], [84, 84], [26, 84]], "url(#eq-papel)", ' stroke="#C9D3E0" stroke-width=".8"')
    + `<path d="M36 72h30M38 78h20" stroke="#B9C5D6" stroke-width="1.6" stroke-linecap="round"/>`
    + `<circle cx="84" cy="46" r="2.6" fill="#EAAA00"/><circle cx="76" cy="46" r="2.6" fill="#002D72"/>`,
  "Periférico": sombra(58, 92, 50, 7)
    + losa(6, 86, 70, 14, 24, 4, [10, 4, .05, .1])
    + sombra(97, 86, 13, 3.5)
    + `<path d="M90 60c0-8 4-12 9-12s9 4 9 12v12c0 7-4 11-9 11s-9-4-9-11z" fill="#9C2C67" transform="translate(2 1.5)"/>`
    + `<path d="M90 60c0-8 4-12 9-12s9 4 9 12v12c0 7-4 11-9 11s-9-4-9-11z" fill="url(#eq-frente)"/>`
    + `<path d="M99 48v14M90 62h18" stroke="#B9467F" stroke-width="1.2" stroke-opacity=".6"/><rect x="97.5" y="52" width="3" height="6" rx="1.5" fill="#9C2C67"/>`
    + `<path d="M93 54c1-3 3-4 5-4" stroke="#fff" stroke-width="1.4" stroke-opacity=".8" fill="none" stroke-linecap="round"/>`,
};
const GENERICO = sombra(60, 92, 36, 6) + caja(28, 26, 58, 58, 10, 8)
  + `<path d="M46 55h22M57 44v22" stroke="#9C2C67" stroke-width="5" stroke-linecap="round"/>`;

export function iconoCategoria(nombre) {
  asegurarDefs();
  return `<svg class="equipo-3d" viewBox="0 0 120 100" aria-hidden="true">${CAT[nombre] || GENERICO}</svg>`;
}

export const VACIO = `<svg viewBox="0 0 160 110" aria-hidden="true">
  <ellipse cx="80" cy="96" rx="60" ry="8" fill="#FCEEF4"/>
  <path d="M40 40h80l-8 52H48z" fill="#F6D5E3"/><path d="M34 34h92v10H34z" fill="#D97AA3"/>
  <path d="M80 34c0-12 0-20 2-28" stroke="#910048" stroke-width="4" stroke-linecap="round"/>
  <path d="M81 14c-8-8-18-8-24-4 4 8 14 10 24 4zM83 10c6-8 16-10 22-6-4 8-14 10-22 6z" fill="#C04A7E"/>
</svg>`;
