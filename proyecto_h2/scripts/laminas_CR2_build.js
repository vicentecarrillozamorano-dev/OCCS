// CHANGELOG
// - 16 nov 2026: v1, 4 láminas + respaldo.
// - 17 nov 2026: v2, exactamente 3 láminas (orden de la rúbrica), hueco para el diagrama propio.
// - 17 nov 2026: v3, potencia 3 840 kW (5 148 HP) y eslora 28,8 m; cuña con estimación de servilleta
//   (no del simulador); lámina 2 con almacenamiento y licuefacción; lámina 3 con justificación de la altura.
//   Un solo archivo de salida: CR2_Carrillo.pptx / .pdf.
const pptxgen = require('pptxgenjs');
const fs = require('fs');
const SK = '/root/.claude/skills/synced/f7729449-83c9-4cc1-b9d4-1c1b1cb10b28_9f75fe72-a641-4ccf-80d7-b8123e44bb68/pptx';
const { applyTheme } = require(SK + '/scripts/apply_theme.js');
const R = '/home/claude/occs/proyecto_h2/resultados/';
const rows = [...JSON.parse(fs.readFileSync(R + 'barrido_altura_captura_sanantonio_75.json')).rows]
  .filter(r => !r.error).sort((a, b) => a.absorber_total_height_m - b.absorber_total_height_m);
const B = {}; JSON.parse(fs.readFileSync('/home/claude/guion3/blocks.json')).forEach(([sl, k, v]) => { B[k] = v; });

const THEME = { name: 'CR2 OCCS remolcador v2', headFontFace: 'Arial', bodyFontFace: 'Arial',
  colors: { dk1: '1F1F1F', lt1: 'FFFFFF', dk2: '155E84', lt2: 'F2F2F2', accent1: '2E7D32', accent2: '155E84',
            accent3: '8FB9D6', accent4: 'C8E6C9', accent5: '595959', accent6: 'E36C0A', hlink: '155E84', folHlink: '595959' } };
const HEX = THEME.colors;
const pres = new pptxgen();
pres.layout = 'LAYOUT_16x9';
pres.theme = { headFontFace: 'Arial', bodyFontFace: 'Arial' };
pres.author = 'Vicente Carrillo';
pres.title = 'CR2 IIQ3843 - Captura de CO2 a bordo de un remolcador';
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: 'CONTENIDO', background: { color: 'FFFFFF' },
  objects: [
    { text: { text: 'Vicente Carrillo · Charla relámpago 2 · IIQ3843', options: { x: 0.5, y: 5.3, w: 6, h: 0.22, fontSize: 9, color: C.text1, margin: 0, bold: true } } },
    { placeholder: { options: { name: 'title', type: 'title', x: 0.5, y: 0.28, w: 9, h: 0.55, fontSize: 24, bold: true, color: C.text1, margin: 0, valign: 'top', align: 'left' }, text: '' } },
    { placeholder: { options: { name: 'kicker', type: 'body', x: 0.5, y: 0.05, w: 9, h: 0.22, fontSize: 10, bold: true, color: C.text2, margin: 0, valign: 'top', align: 'left' }, text: '' } },
  ],
  slideNumber: { x: 9.2, y: 5.3, w: 0.3, h: 0.22, fontSize: 9, color: '595959' },
});
const card = (s, n, x, y, w, h, fill, line) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { objectName: n, x, y, w, h, rectRadius: 0.08, fill: { color: fill || C.background2 }, line: line || { color: fill || C.background2, width: 0.5 } });
const txt = (s, n, t, o) => s.addText(t, Object.assign({ objectName: n, isTextBox: true, margin: 0, fontSize: 13, color: C.text1, valign: 'top' }, o));
const arrow = (s, n, x, y, w, h, col) => s.addShape(pres.shapes.LINE, { objectName: n, x, y, w, h, line: { color: col || C.text1, width: 1.5, endArrowType: 'triangle' } });
const EM = 'e‑metanol';

// =========================================================== 1. Relevancia
{
  const s = pres.addSlide({ masterName: 'CONTENIDO' });
  s.addText('1 · RELEVANCIA PARA LA TRANSICIÓN ENERGÉTICA', { placeholder: 'kicker' });
  s.addText('Capturar el CO₂ de los barcos que ya navegan', { placeholder: 'title' });
  card(s, 'hero', 0.5, 1.05, 3.6, 1.55, C.text2);
  txt(s, 'hero_t', [
    { text: '≈ 2 200 t CO₂/año', options: { fontSize: 28, bold: true, color: C.background1, breakLine: true } },
    { text: 'emite un remolcador de San Antonio', options: { fontSize: 14, color: C.background1, breakLine: true } },
    { text: '≈ 500 autos', options: { fontSize: 24, bold: true, color: 'C8E6C9' } }], { x: 0.7, y: 1.17, w: 3.25, h: 1.35 });
  txt(s, 'hero_src', '3 840 kW × 30 % de carga media × 3 190 h × 0,62 t CO₂/MWh (Mundo Marítimo; Menon y Chan 2022; Kose 2026; IMO 2021). Auto: 4,6 t/año (US EPA)', { x: 0.5, y: 2.66, w: 3.6, h: 0.45, fontSize: 8, color: C.accent5 });
  card(s, 'pivote', 0.5, 3.2, 3.6, 1.6, 'E8F5E9');
  txt(s, 'pivote_t', [
    { text: 'Pivote desde la CR1', options: { bold: true, color: C.accent1, fontSize: 15, breakLine: true } },
    { text: 'Antes: barcos a hidrógeno', options: { fontSize: 13, color: C.accent5, breakLine: true } },
    { text: 'Ahora: limpiar la flota actual con captura de CO₂ a bordo, y usar ese CO₂ con H₂ verde', options: { fontSize: 13 } }], { x: 0.7, y: 3.33, w: 3.25, h: 1.4 });
  txt(s, 'ciclo_h', 'Por qué remolcadores: vuelven al puerto cada día', { x: 4.5, y: 1.05, w: 5, h: 0.3, fontSize: 14, bold: true, color: C.text2 });
  const nodes = [['Remolcador', 'captura CO₂ a bordo', 4.5], ['Puerto', 'descarga diaria\n≈ 6,5 t CO₂', 6.25], ['+ H₂ verde', `→ ${EM}`, 8.0]];
  nodes.forEach(([a, b, x], i) => {
    s.addShape(pres.shapes.OVAL, { objectName: 'nodo_' + i, x: x + 0.15, y: 1.45, w: 1.2, h: 1.2, fill: { color: i === 2 ? C.accent1 : C.text2 }, line: { color: C.background1, width: 2 } });
    txt(s, 'nodo_t_' + i, a, { x: x - 0.1, y: 1.85, w: 1.7, h: 0.4, fontSize: 12, bold: true, color: C.background1, align: 'center', valign: 'middle' });
    txt(s, 'nodo_s_' + i, b, { x: x - 0.1, y: 2.72, w: 1.7, h: 0.45, fontSize: 11, color: C.accent5, align: 'center' });
    if (i < 2) arrow(s, 'flecha_' + i, x + 1.4, 2.05, 0.45, 0);
  });
  txt(s, 'brecha_h', 'Brecha', { x: 4.5, y: 3.35, w: 5, h: 0.3, fontSize: 14, bold: true, color: C.accent6 });
  card(s, 'brecha_a', 4.5, 3.7, 2.4, 1.15);
  txt(s, 'brecha_a_t', [{ text: 'Lo estudiado', options: { bold: true, fontSize: 13, breakLine: true } }, { text: 'Buques > 10 MW, carga 36–90 %, altura de torre fija en 10 m', options: { fontSize: 12, color: C.accent5 } }], { x: 4.65, y: 3.8, w: 2.15, h: 1.0 });
  arrow(s, 'flecha_brecha', 6.95, 4.27, 0.3, 0, C.accent6);
  card(s, 'brecha_b', 7.3, 3.7, 2.2, 1.15, 'FFF3E0');
  txt(s, 'brecha_b_t', [{ text: 'El remolcador', options: { bold: true, fontSize: 13, breakLine: true } }, { text: '3,8 MW · 60 % en ralentí · la altura es el límite', options: { fontSize: 12 } }], { x: 7.45, y: 3.8, w: 1.95, h: 1.0 });
  txt(s, 'fuentes1', 'Oh et al. (2024); Kim (2026); Elkafas y Lazakis (2026); Feenstra et al. (2019); Menon y Chan (2022); ICS, MEPC 85/7/10 (2026)', { x: 4.5, y: 4.92, w: 5, h: 0.3, fontSize: 8, color: C.accent5 });
  s.addNotes([B['1a_cuna'], B['1b_pivote'], B['1c_caso']].join('\n\n'));
}

// =========================================================== 2. Resultados parciales
{
  const s = pres.addSlide({ masterName: 'CONTENIDO' });
  s.addText('2 · RESULTADOS PARCIALES: AVANCE DEL MODELO', { placeholder: 'kicker' });
  s.addText('occs aterrizado a un remolcador real de San Antonio', { placeholder: 'title' });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { objectName: 'hueco_diagrama', x: 0.5, y: 0.95, w: 4.55, h: 2.05, rectRadius: 0.06, fill: { color: 'FAFAFA' }, line: { color: 'BFBFBF', width: 1, dashType: 'dash' } });
  txt(s, 'hueco_t', 'DIAGRAMA DEL SISTEMA FÍSICO (elaboración propia, draw.io)\nmotor → enfriamiento → torre con amina → regenerador → compresión → tanque', { x: 0.7, y: 1.55, w: 4.15, h: 0.8, fontSize: 11, color: 'A6A6A6', align: 'center', valign: 'middle' });
  txt(s, 'occs_credito', 'occs: simulador abierto del Prof. Felipe Huerta. Aporte propio: caso San Antonio, contraste del motor, barridos de altura y almacenamiento.', { x: 0.5, y: 3.03, w: 4.55, h: 0.3, fontSize: 8, color: C.accent5 });

  // storage comparison
  txt(s, 'alm_h', 'Guardar 6,5 t CO₂/día con descarga diaria', { x: 0.5, y: 3.35, w: 4.55, h: 0.28, fontSize: 13, bold: true, color: C.text2 });
  const alm = [
    ['Refrigerado', '7 bar · −49 °C', '5,9 m³ · 2,4 t acero', '226 kWh/t (supuesto)', '60 % neto', 'F2F2F2', C.text1],
    ['Presurizado', '≈ 60 bar · 20 °C', '9,7 m³ · 15 t acero', '81 kWh/t (calculado)', '70 % neto', 'E8F5E9', C.accent1],
    ['Gas', '50 bar', '45 m³ · 35 t acero', '76 kWh/t', 'descartado', 'F2F2F2', C.accent6],
  ];
  alm.forEach(([n, c1, c2, c3, c4, fill, col], i) => {
    const x = 0.5 + i * 1.53;
    card(s, 'alm_' + i, x, 3.66, 1.45, 1.17, fill);
    txt(s, 'alm_t_' + i, [
      { text: n, options: { bold: true, fontSize: 12, breakLine: true } },
      { text: c1, options: { fontSize: 9, color: C.accent5, breakLine: true } },
      { text: c2, options: { fontSize: 9, breakLine: true } },
      { text: c3, options: { fontSize: 9, breakLine: true } },
      { text: c4, options: { fontSize: 12, bold: true, color: col } }], { x: x + 0.08, y: 3.72, w: 1.3, h: 1.08 });
  });
  txt(s, 'alm_src', 'Neto con 90 % de captura. Licuar exige comprimir, secar y enfriar: en un VLCC la planta pesa 247 t y usa 821 kW (Güler y Ergin 2021)', { x: 0.5, y: 4.88, w: 4.6, h: 0.3, fontSize: 8, color: C.accent5 });

  // inputs with sources
  txt(s, 'datos_h', 'Datos del caso, cruzando fuentes', { x: 5.35, y: 0.95, w: 4.15, h: 0.3, fontSize: 13, bold: true, color: C.text2 });
  const datos = [
    ['Potencia', '3,84 MW · 28,8 m', 'Mundo Marítimo (Ultratug)'],
    ['Perfil', '60 % en ralentí', 'Menon y Chan (2022)'],
    ['Horas', '≈ 3 200 h/año', 'Kose (2026), medidas'],
    ['Escape', 'exceso de aire ≈ 2', 'ficha CAT 3516C'],
    ['Emisión', '2 200–2 600 t/año', 'servilleta / occs'],
  ];
  datos.forEach(([a, b, c], i) => {
    const y = 1.3 + i * 0.45;
    card(s, 'dato_' + i, 5.35, y, 4.15, 0.38);
    txt(s, 'dato_a_' + i, a, { x: 5.45, y, w: 0.85, h: 0.38, fontSize: 11, bold: true, valign: 'middle' });
    txt(s, 'dato_b_' + i, b, { x: 6.3, y, w: 1.65, h: 0.38, fontSize: 11, valign: 'middle' });
    txt(s, 'dato_c_' + i, c, { x: 7.98, y, w: 1.47, h: 0.38, fontSize: 8, color: C.accent5, valign: 'middle' });
  });
  txt(s, 'salida_h', 'Primer dimensionamiento (occs)', { x: 5.35, y: 3.62, w: 4.15, h: 0.28, fontSize: 13, bold: true, color: C.accent1 });
  const out = [['1,56 m', 'diámetro de torre'], ['6,5 t', 'CO₂/día a guardar'], ['−10 pts', 'neto si se refrigera']];
  out.forEach(([n, l], i) => {
    const x = 5.35 + i * 1.4;
    card(s, 'salida_' + i, x, 3.93, 1.3, 1.15, 'E8F5E9');
    txt(s, 'salida_n_' + i, n, { x: x + 0.05, y: 4.0, w: 1.2, h: 0.48, fontSize: 20, bold: true, color: i === 2 ? C.accent6 : C.accent1, align: 'center' });
    txt(s, 'salida_l_' + i, l, { x: x + 0.07, y: 4.5, w: 1.16, h: 0.5, fontSize: 10, align: 'center' });
  });
  s.addNotes([B['2a_occs'], B['2b_avance'], B['2c_salida'], B['2d_almacen']].join('\n\n') + '\n\n[Rango por variante del motor (λ variable / constante). "Un tercio de la energía" = 81 frente a 226 kWh/t, este último supuesto.]');
}

// =========================================================== 3. Barreras y plan
{
  const s = pres.addSlide({ masterName: 'CONTENIDO' });
  s.addText('3 · BARRERAS Y PLAN AL 9 DE DICIEMBRE', { placeholder: 'kicker' });
  s.addText('Altura: ¿cuánto CO₂ cabe en un remolcador?', { placeholder: 'title' });
  const xs = rows.map(r => +r.absorber_total_height_m.toFixed(2));
  s.addChart(pres.charts.SCATTER, [
    { name: 'Altura', values: xs },
    { name: 'Capturado', values: rows.map(r => +(100 * r.capture_profile).toFixed(1)) },
    { name: 'Evitado (neto)', values: rows.map(r => +(100 * r.net_reduction_profile).toFixed(1)) },
  ], { objectName: 'curva', x: 0.35, y: 0.95, w: 4.3, h: 3.15, lineSize: 2, lineDataSymbol: 'circle', lineDataSymbolSize: 6,
    chartColors: [HEX.dk2, HEX.accent1], valAxisMinVal: 20, valAxisMaxVal: 100, valAxisMajorUnit: 20, catAxisMinVal: 6, catAxisMaxVal: 20, catAxisMajorUnit: 2,
    showValAxisTitle: true, valAxisTitle: '% del CO₂ anual', valAxisTitleFontSize: 10, valAxisTitleColor: HEX.accent5,
    showCatAxisTitle: true, catAxisTitle: 'Altura de la torre (m)', catAxisTitleFontSize: 10, catAxisTitleColor: HEX.accent5,
    catAxisLabelColor: HEX.accent5, valAxisLabelColor: HEX.accent5, catAxisLabelFontSize: 10, valAxisLabelFontSize: 10,
    catAxisLabelFontFace: '+mn-lt', valAxisLabelFontFace: '+mn-lt', catAxisTitleFontFace: '+mn-lt', valAxisTitleFontFace: '+mn-lt',
    valGridLine: { color: 'E4E3DF', size: 0.75 }, catGridLine: { style: 'none' },
    showLegend: true, legendPos: 't', legendFontSize: 10, legendFontFace: '+mn-lt', legendColor: HEX.dk1 });
  txt(s, 'anot90', '90 % → 15 m', { x: 3.05, y: 1.78, w: 1.3, h: 0.22, fontSize: 11, bold: true, color: C.accent6 });
  txt(s, 'src3', 'occs, caso San Antonio, presurizado, diseño al 75 % de carga', { x: 0.5, y: 4.1, w: 4.1, h: 0.2, fontSize: 8, color: C.accent5 });

  txt(s, 'bar_h', 'Barreras', { x: 4.9, y: 0.95, w: 4.6, h: 0.28, fontSize: 14, bold: true, color: C.accent6 });
  const bar = [
    ['Altura', '15 m = media eslora; estudios en buques de 18 MW la limitan a 10 m; trabaja bajo la proa', 'Oh 2024; Kim 2026; Robert Allan/Baird 2025; West P&I'],
    ['Altura sin validar', 'no contrastada con planta piloto', 'datos: Tait 2016, TCM'],
    ['Licuefacción', 'energía refrigerada supuesta (226 kWh/t)', 'literatura: 88–135 kWh/t'],
    ['Destino del CO₂', '< 10 puertos en el mundo reciben CO₂', 'ICS/LR 2026'],
  ];
  bar.forEach(([h, d, src], i) => {
    const y = 1.28 + i * 0.62;
    s.addShape(pres.shapes.OVAL, { objectName: 'bnum_' + i, x: 4.9, y: y + 0.1, w: 0.36, h: 0.36, fill: { color: C.accent6 }, line: { color: C.accent6 } });
    txt(s, 'bnum_t_' + i, String(i + 1), { x: 4.9, y: y + 0.1, w: 0.36, h: 0.36, fontSize: 12, bold: true, color: C.background1, align: 'center', valign: 'middle' });
    txt(s, 'bar_t_' + i, [{ text: h + ': ', options: { bold: true } }, { text: d, options: { breakLine: true } }, { text: src, options: { fontSize: 8, color: C.accent5 } }], { x: 5.38, y: y, w: 4.12, h: 0.58, fontSize: 11, valign: 'middle' });
  });
  txt(s, 'plan_h', 'Plan', { x: 0.5, y: 4.35, w: 1, h: 0.28, fontSize: 14, bold: true, color: C.accent1 });
  txt(s, 'plan_t', [
    { text: 'Invertir la pregunta: captura con la altura disponible', options: { bullet: true, breakLine: true } },
    { text: 'Validar la torre contra planta piloto', options: { bullet: true, breakLine: true } },
    { text: 'Calcular la licuefacción (Seo 2016)', options: { bullet: true, breakLine: true } },
    { text: `Destino del CO₂ y H₂ para ${EM}`, options: { bullet: true } }], { x: 0.5, y: 4.62, w: 4.3, h: 0.66, fontSize: 10, paraSpaceAfter: 0 });
  card(s, 'cierre', 4.9, 3.85, 4.6, 1.2, 'E8F5E9');
  txt(s, 'cierre_t', [
    { text: 'Con 9,6 m de torre', options: { bold: true, color: C.accent1, fontSize: 14, breakLine: true } },
    { text: '58–62 % evitado ≈ 1 500–1 600 t/año', options: { bold: true, fontSize: 16, breakLine: true } },
    { text: 'de CO₂ por remolcador, sin cambiar de combustible', options: { fontSize: 12, color: C.accent5 } }], { x: 5.1, y: 3.97, w: 4.3, h: 1.0 });
  s.addNotes([B['3a_altura'], B['3b_barreras'], B['3c_plan'], B['3d_cierre']].join('\n\n'));
}

(async () => {
  const f = '/home/claude/deck/CR2_Carrillo.pptx';
  await pres.writeFile({ fileName: f });
  await applyTheme(f, THEME);
  console.log('ok');
})();
