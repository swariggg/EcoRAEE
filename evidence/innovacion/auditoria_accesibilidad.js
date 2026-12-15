const { chromium } = require('playwright');
const fs = require('fs');
const axe = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');   // npm i axe-core playwright
const BASE = process.env.ECORAEE_URL || 'http://localhost:8000';   // también sirve contra la URL de CloudFront
const roles = { coo1: ['panel','dispositivos','solicitudes','transferencias','evidencias','indicadores','red','alertas'],
                admin: ['panel','usuarios','destinos','catalogos','centros','auditoria'], tec1: ['evaluaciones'] };
(async () => {
  const b = await chromium.launch(); const res = {};
  const run = async (page, name) => {
    await page.addScriptTag({ content: axe });
    const r = await page.evaluate(async () => (await axe.run(document, { runOnly: ['wcag2a','wcag2aa','wcag21a','wcag21aa'] })).violations
      .map(v => ({ id: v.id, impact: v.impact, help: v.help, n: v.nodes.length, ej: v.nodes.slice(0,3).map(n => n.target.join(' ')) })));
    res[name] = r;
  };
  for (const tema of ['light']) {
    const ctx = await b.newContext(); const page = await ctx.newPage();
    await page.goto(BASE + '/login.html'); await page.waitForTimeout(800); await run(page, 'login');
    await page.goto(BASE + '/privacidad.html'); await run(page, 'privacidad');
    await ctx.close();
  }
  for (const [u, rutas] of Object.entries(roles)) {
    const ctx = await b.newContext(); const page = await ctx.newPage();
    await page.goto(BASE + '/login.html');
    await page.fill('input[type=email], input[name=correo], #correo', u + '@ecoraee.test');
    await page.fill('input[type=password]', 'EcoRaee2026!');
    await Promise.all([page.waitForURL(/index\.html/, { timeout: 15000 }), page.keyboard.press('Enter')]);
    for (const r of rutas) { await page.goto(BASE + '/index.html#/' + r); await page.waitForTimeout(1500); await run(page, u + ':' + r); }
    await ctx.close();
  }
  await b.close(); fs.writeFileSync('auditoria_accesibilidad.json', JSON.stringify(res, null, 1));
  const tot = {};
  for (const [k, v] of Object.entries(res)) for (const x of v) { tot[x.id] = tot[x.id] || { impact: x.impact, help: x.help, pages: [], ej: x.ej }; tot[x.id].pages.push(k + '(' + x.n + ')'); }
  console.log(JSON.stringify(tot, null, 1));
})();
