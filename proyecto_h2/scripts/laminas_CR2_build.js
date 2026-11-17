const pptxgen = require('pptxgenjs');
const fs = require('fs');
const SK = '/root/.claude/skills/synced/f7729449-83c9-4cc1-b9d4-1c1b1cb10b28_9f75fe72-a641-4ccf-80d7-b8123e44bb68/pptx';
const { applyTheme } = require(SK + '/scripts/apply_theme.js');

const sweep = JSON.parse(fs.readFileSync('/home/claude/occs/proyecto_h2/resultados/barrido_altura_captura_sanantonio_75.json'));
const blocks = Object.fromEntries(JSON.parse(fs.readFileSync('/home/claude/guion/blocks.json')));
const rows = sweep.rows.filter(r => !r.error);

const THEME = {
  name: 'CR2 OCCS remolcador',
  headFontFace: 'Arial', bodyFontFace: 'Arial',
  colors: { dk1: '1F1F1F', lt1: 'FFFFFF', dk2: '155E84', lt2: 'F2F2F2',
            accent1: '2E7D32', accent2: '155E84', accent3: '8FB9D6', accent4: 'C8E6C9',
            accent5: '595959', accent6: 'E36C0A', hlink: '155E84', folHlink: '595959' } };
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = 'LAYOUT_16x9';               // 10 x 5.625 in
pres.theme = { headFontFace: 'Arial', bodyFontFace: 'Arial' };
pres.author = 'Vicente Carrillo';
pres.title = 'CR2 IIQ3843 - Captura de CO2 en un remolcador';
const C = pres.SchemeColor;

// title placeholder defined explicitly (same position on every slide)
pres.defineSlideMaster({
  title: 'CONTENIDO',
  background: { color: 'FFFFFF' },
  objects: [
    { text: { text: 'Vicente Carrillo · Charla relámpago 2 · IIQ3843', options: { x: 0.5, y: 5.28, w: 6, h: 0.25, fontSize: 9, color: C.text1, margin: 0, bold: true } } },
    { placeholder: { options: { name: 'title', type: 'title', x: 0.5, y: 0.3, w: 9, h: 0.6, fontSize: 24, bold: true, color: C.text1, margin: 0, valign: 'top', align: 'left' }, text: '' } },
  ],
  slideNumber: { x: 9.2, y: 5.28, w: 0.3, h: 0.25, fontSize: 9, color: '595959' },
});

const card = (s, name, x, y, w, h, fill) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { objectName: name, x, y, w, h, rectRadius: 0.08, fill: { color: fill || C.background2 }, line: { color: fill || C.background2, width: 0.5 } });
const txt = (s, name, text, o) => s.addText(text, Object.assign({ objectName: name, isTextBox: true, margin: 0, fontSize: 14, color: C.text1, valign: 'top' }, o));

// ---------------------------------------------------------------- L1
{
  pres.addSection({ title: 'Cuña y relevancia' });
  const s = pres.addSlide({ masterName: 'CONTENIDO', sectionTitle: 'Cuña y relevancia' });
  s.addText('¿Cabe la captura de CO₂ en un remolcador?', { placeholder: 'title' });

  // scale drawing: 0.19 in per metre
  const k = 0.19, x0 = 0.6, wl = 4.55;           // waterline y
  const L = 23 * k, deckY = wl - 0.45;
  s.addShape(pres.shapes.RECTANGLE, { objectName: 'agua', x: 0.5, y: wl, w: 5.1, h: 0.45, fill: { color: C.accent3, transparency: 55 }, line: { color: C.accent3, transparency: 55 } });
  s.addShape(pres.shapes.TRAPEZOID, { objectName: 'casco', x: x0, y: deckY, w: L, h: 0.7, flipV: true, fill: { color: C.text2 }, line: { color: C.text2 } });
  s.addShape(pres.shapes.RECTANGLE, { objectName: 'timonera', x: x0 + L * 0.58, y: deckY - 0.5, w: 1.0, h: 0.5, fill: { color: C.text2 }, line: { color: C.text2 } });
  s.addShape(pres.shapes.RECTANGLE, { objectName: 'ventanas', x: x0 + L * 0.58 + 0.08, y: deckY - 0.42, w: 0.84, h: 0.14, fill: { color: C.accent3 }, line: { color: C.accent3 } });
  s.addShape(pres.shapes.LINE, { objectName: 'mastil', x: x0 + L * 0.58 + 0.5, y: deckY - 0.85, w: 0, h: 0.35, line: { color: C.text2, width: 2 } });
  // absorber at scale (D 1.54 m, H 14.9 m)
  const colH = 14.89 * k, colW = 1.54 * k, colX = x0 + L * 0.22;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { objectName: 'torre', x: colX, y: deckY - colH, w: colW, h: colH, rectRadius: 0.06, fill: { color: C.accent1 }, line: { color: C.accent1 } });
  // dimension: 15 m
  s.addShape(pres.shapes.LINE, { objectName: 'cota_altura', x: colX - 0.22, y: deckY - colH, w: 0, h: colH, line: { color: C.text1, width: 1, beginArrowType: 'triangle', endArrowType: 'triangle' } });
  txt(s, 'txt_15m', '15 m', { x: colX - 1.1, y: deckY - colH / 2 - 0.2, w: 0.82, h: 0.4, fontSize: 22, bold: true, align: 'right', color: C.accent1 });
  // dimension: 23 m
  s.addShape(pres.shapes.LINE, { objectName: 'cota_eslora', x: x0, y: wl + 0.28, w: L, h: 0, line: { color: C.text1, width: 1, beginArrowType: 'triangle', endArrowType: 'triangle' } });
  txt(s, 'txt_23m', '23 m de eslora', { x: x0 + L / 2 - 0.9, y: wl + 0.02, w: 1.8, h: 0.24, fontSize: 12, bold: true, align: 'center' });
  txt(s, 'txt_torre', 'Torre de absorción para\n90 % de captura (occs)', { x: colX + colW + 0.15, y: deckY - colH + 0.05, w: 2.2, h: 0.5, fontSize: 12, color: C.accent1, bold: true });
  txt(s, 'nota_escala', 'Misma escala en largo y alto; casco ilustrativo. Remolcador de 3,7 MW.', { x: 0.5, y: 4.98, w: 5.1, h: 0.25, fontSize: 10, color: C.accent5 });

  // right column: two cards
  card(s, 'card_puerto', 6.1, 1.35, 3.4, 1.4);
  txt(s, 'card_puerto_t', [
    { text: 'Vuelve al puerto cada día', options: { bold: true, color: C.text2, fontSize: 16, breakLine: true } },
    { text: 'CO₂ a tierra + H₂ verde → e‑metanol', options: { fontSize: 15 } } ], { x: 6.3, y: 1.52, w: 3.0, h: 1.1 });
  card(s, 'card_cr1', 6.1, 3.0, 3.4, 1.4, 'E8F5E9');
  txt(s, 'card_cr1_t', [
    { text: 'Proyecto redefinido', options: { bold: true, color: C.accent1, fontSize: 16, breakLine: true } },
    { text: 'CR1: H₂ como combustible. Ahora: H₂ como destino del CO₂ capturado', options: { fontSize: 15 } } ], { x: 6.3, y: 3.17, w: 3.0, h: 1.1 });
  s.addNotes(blocks['1_cuna'] + '\n\n' + blocks['2_relevancia']);
}

// ---------------------------------------------------------------- L2
{
  pres.addSection({ title: 'Herramienta y brecha' });
  const s = pres.addSlide({ masterName: 'CONTENIDO', sectionTitle: 'Herramienta y brecha' });
  s.addText('occs: del motor al tanque, en un año de operación', { placeholder: 'title' });
  txt(s, 'autor', 'Simulador abierto en Python creado por el Prof. Felipe Huerta. Mis aportes, en verde.', { x: 0.5, y: 0.85, w: 9, h: 0.3, fontSize: 13, color: C.accent5 });

  const yB = 2.05, hB = 1.0;
  const boxes = [
    ['Motor', 'gases según\nla carga', 0.5, 0.95],
    ['Enfriamiento', 'quench a 40 °C', 1.7, 1.2],
    ['Torre de\nabsorción', 'amina (MEA)\ncálculo por tramos', 3.15, 1.2],
    ['Regenerador', 'calor: escape\no caldera', 4.6, 1.2],
    ['Compresión', 'CO₂ líquido', 6.05, 1.15],
    ['Tanque', 'descarga\ndiaria', 7.45, 0.85],
  ];
  boxes.forEach(([t, sub, x, w], i) => {
    const tall = i === 2 || i === 3;
    const y = tall ? yB - 0.3 : yB, h = tall ? hB + 0.3 : hB;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { objectName: 'caja_' + i, x, y, w, h, rectRadius: 0.08, fill: { color: i === 2 ? C.text2 : C.background2 }, line: { color: i === 2 ? C.text2 : 'BFBFBF', width: 0.75 } });
    txt(s, 'caja_t_' + i, [{ text: t, options: { bold: true, fontSize: 12, breakLine: true, color: i === 2 ? C.background1 : C.text1 } }, { text: sub, options: { fontSize: 10, color: i === 2 ? C.background1 : C.accent5 } }], { x: x + 0.05, y: y + 0.1, w: w - 0.1, h: h - 0.15, align: 'center', valign: 'middle' });
  });
  // e-metanol box
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { objectName: 'caja_puerto', x: 8.55, y: yB, w: 0.95, h: hB, rectRadius: 0.08, fill: { color: 'E8F5E9' }, line: { color: C.accent1, width: 0.75, dashType: 'dash' } });
  txt(s, 'caja_puerto_t', [{ text: 'Puerto', options: { bold: true, fontSize: 12, breakLine: true } }, { text: '+ H₂ verde\n→ e\u2011metanol', options: { fontSize: 10, color: C.accent5 } }], { x: 8.57, y: yB + 0.1, w: 0.91, h: hB - 0.15, align: 'center', valign: 'middle' });
  // arrows
  const arrows = [[1.45, 1.7], [2.9, 3.15], [7.2, 7.45], [8.3, 8.55], [5.8, 6.05]];
  arrows.forEach(([a, b], i) => s.addShape(pres.shapes.LINE, { objectName: 'flecha_' + i, x: a, y: yB + hB / 2, w: b - a, h: 0, line: { color: C.text1, width: 1.25, endArrowType: 'triangle' } }));
  // solvent loop torre <-> regenerador
  s.addShape(pres.shapes.LINE, { objectName: 'amina_rica', x: 4.35, y: yB + 0.85, w: 0.25, h: 0, line: { color: C.text2, width: 1.25, endArrowType: 'triangle' } });
  s.addShape(pres.shapes.LINE, { objectName: 'amina_pobre', x: 4.35, y: yB - 0.05, w: 0.25, h: 0, line: { color: C.text2, width: 1.25, beginArrowType: 'triangle' } });
  // heat from exhaust (dashed)
  s.addShape(pres.shapes.LINE, { objectName: 'calor_escape', x: 0.97, y: yB - 0.55, w: 4.23, h: 0, line: { color: C.accent6, width: 1.25, dashType: 'dash' } });
  s.addShape(pres.shapes.LINE, { objectName: 'calor_escape_baja', x: 5.2, y: yB - 0.55, w: 0, h: 0.25, line: { color: C.accent6, width: 1.25, dashType: 'dash', endArrowType: 'triangle' } });
  s.addShape(pres.shapes.LINE, { objectName: 'calor_escape_v', x: 0.97, y: yB - 0.55, w: 0, h: 0.55, line: { color: C.accent6, width: 1.25, dashType: 'dash' } });
  txt(s, 'calor_t', 'calor del escape', { x: 1.15, y: yB - 0.8, w: 1.6, h: 0.22, fontSize: 10, color: C.accent6 });
  txt(s, 'neto_t', 'Resultado: CO₂ evitado NETO = capturado − CO₂ del combustible extra', { x: 0.5, y: yB + hB + 0.12, w: 9, h: 0.25, fontSize: 11, color: C.accent5, align: 'center' });

  // my contributions (green tags)
  const tag = (name, t, x, y, w, dashed) => { s.addShape(pres.shapes.ROUNDED_RECTANGLE, { objectName: name, x, y, w, h: 0.42, rectRadius: 0.06, fill: { color: dashed ? 'FFFFFF' : C.accent1 }, line: { color: C.accent1, width: 1, dashType: dashed ? 'dash' : 'solid' } });
    txt(s, name + '_t', t, { x: x + 0.05, y, w: w - 0.1, h: 0.42, fontSize: 10, bold: true, align: 'center', valign: 'middle', color: dashed ? C.accent1 : C.background1 }); };
  tag('aporte_caso', 'Caso San Antonio 3,7 MW\n(perfil y horas con fuente)', 0.5, 3.55, 2.2);
  tag('aporte_barrido', 'Barrido altura–captura\n(script nuevo)', 3.0, 3.55, 1.9);
  tag('aporte_verif', 'Verificación: 395\npruebas pasan', 5.2, 3.55, 1.6);
  tag('plan_licuef', 'Plan: licuefacción\ny balance H₂', 7.1, 3.55, 2.4, true);

  // gap
  card(s, 'brecha', 0.5, 4.2, 9, 0.85, 'FFF3E0');
  txt(s, 'brecha_t', [{ text: 'Brecha: ', options: { bold: true, color: C.accent6 } }, { text: 'los diseños que consideran la operación real son de buques grandes (> 10 MW) y fijan la altura en 10 m. En un remolcador la altura es justo lo que no cabe.' }], { x: 0.7, y: 4.28, w: 8.6, h: 0.7, fontSize: 13, valign: 'middle' });
  s.addNotes(blocks['3_occs'] + '\n\n' + blocks['4_brecha'] + '\n\nFuentes de la brecha: Oh et al. (2024); Kim (2026); Feenstra et al. (2019); Tian et al. (2025).');
}

// ---------------------------------------------------------------- L3
{
  pres.addSection({ title: 'Resultados' });
  const s = pres.addSlide({ masterName: 'CONTENIDO', sectionTitle: 'Resultados' });
  s.addText('5 m más de torre, solo 8 puntos más de CO₂ evitado', { placeholder: 'title' });
  const xs = rows.map(r => +r.absorber_total_height_m.toFixed(2));
  const cap = rows.map(r => +(100 * r.capture_profile).toFixed(1));
  const net = rows.map(r => +(100 * r.net_reduction_profile).toFixed(1));
  s.addChart(pres.charts.SCATTER, [
    { name: 'Altura', values: xs },
    { name: 'CO₂ capturado', values: cap },
    { name: 'CO₂ evitado (neto)', values: net },
  ], { objectName: 'curva', x: 0.4, y: 0.95, w: 5.9, h: 4.15,
    lineSize: 2, lineDataSymbol: 'circle', lineDataSymbolSize: 8,
    chartColors: [HEX.dk2, HEX.accent1],
    valAxisMinVal: 40, valAxisMaxVal: 100, valAxisMajorUnit: 10,
    catAxisMinVal: 7, catAxisMaxVal: 20, catAxisMajorUnit: 2,
    showValAxisTitle: true, valAxisTitle: '% del CO₂ del motor en un año', valAxisTitleFontSize: 11, valAxisTitleColor: HEX.accent5,
    showCatAxisTitle: true, catAxisTitle: 'Altura total de la torre (m)', catAxisTitleFontSize: 11, catAxisTitleColor: HEX.accent5,
    catAxisLabelColor: HEX.accent5, valAxisLabelColor: HEX.accent5, catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
    catAxisLabelFontFace: '+mn-lt', valAxisLabelFontFace: '+mn-lt', catAxisTitleFontFace: '+mn-lt', valAxisTitleFontFace: '+mn-lt',
    valGridLine: { color: 'E4E3DF', size: 0.75 }, catGridLine: { style: 'none' },
    showLegend: true, legendPos: 't', legendFontSize: 11, legendFontFace: '+mn-lt', legendColor: HEX.dk1,
  });
  // highlight markers text (two operating points)
  txt(s, 'p70', '70 % de diseño:\n9,6 m · 62 % evitado', { x: 2.45, y: 3.3, w: 1.9, h: 0.45, fontSize: 10, color: C.accent1, bold: true });
  txt(s, 'p90', '90 %: 14,9 m · 70 %', { x: 3.95, y: 2.55, w: 1.9, h: 0.25, fontSize: 10, color: C.accent1, bold: true });

  // right stat cards
  card(s, 'stat1', 6.55, 1.0, 2.95, 1.2);
  txt(s, 'stat1_t', [{ text: 'Igual altura', options: { fontSize: 24, bold: true, color: C.text2, breakLine: true } }, { text: 'de 0,5 a 3,7 MW: solo crece el diámetro (0,55 → 1,54 m)', options: { fontSize: 12 } }], { x: 6.7, y: 1.08, w: 2.7, h: 1.05 });
  card(s, 'stat2', 6.55, 2.35, 2.95, 1.2);
  txt(s, 'stat2_t', [{ text: 'Capturar ≠ evitar', options: { fontSize: 22, bold: true, color: C.accent6, breakLine: true } }, { text: '91 % capturado, 70 % evitado: en ralentí falta calor del escape', options: { fontSize: 12 } }], { x: 6.7, y: 2.43, w: 2.7, h: 1.05 });
  card(s, 'stat3', 6.55, 3.7, 2.95, 1.0);
  txt(s, 'stat3_t', [{ text: 'Diámetro a carga máxima', options: { fontSize: 14, bold: true, color: C.accent1, breakLine: true } }, { text: '+2,5 puntos sin subir la torre (meta 70 %)', options: { fontSize: 12 } }], { x: 6.7, y: 3.78, w: 2.7, h: 0.85 });
  txt(s, 'fuente3', 'occs (F. Huerta) · caso San Antonio: 3 730 kW (Ultratug), perfil de Menon y Chan (2022), 3 190 h/año (Kose, 2026); diseño al 75 % de carga', { x: 0.5, y: 4.98, w: 9, h: 0.25, fontSize: 9, color: C.accent5 });
  s.addNotes(blocks['5_resultados']);
}

// ---------------------------------------------------------------- L4
{
  pres.addSection({ title: 'Barreras y plan' });
  const s = pres.addSlide({ masterName: 'CONTENIDO', sectionTitle: 'Barreras y plan' });
  s.addText('Barreras y plan al 9 de diciembre', { placeholder: 'title' });
  txt(s, 'barreras_h', 'Barreras', { x: 0.5, y: 0.95, w: 4.2, h: 0.3, fontSize: 16, bold: true, color: C.text2 });
  const bar = [
    ['Altura y balanceo', 'Inclinación < 3° para torres así (Zhang et al., 2017)'],
    ['Altura sin validar', 'Aún no contrastada con planta piloto'],
    ['Licuefacción supuesta', 'Hoy es un valor de entrada (kWh/t)'],
  ];
  bar.forEach(([h, d], i) => {
    const y = 1.35 + i * 1.0;
    card(s, 'barrera_' + i, 0.5, y, 4.2, 0.85);
    s.addShape(pres.shapes.OVAL, { objectName: 'num_' + i, x: 0.65, y: y + 0.2, w: 0.45, h: 0.45, fill: { color: C.accent6 }, line: { color: C.accent6 } });
    txt(s, 'num_t_' + i, String(i + 1), { x: 0.65, y: y + 0.2, w: 0.45, h: 0.45, fontSize: 16, bold: true, color: C.background1, align: 'center', valign: 'middle' });
    txt(s, 'barrera_t_' + i, [{ text: h, options: { bold: true, fontSize: 14, breakLine: true } }, { text: d, options: { fontSize: 12, color: C.accent5 } }], { x: 1.25, y: y + 0.1, w: 3.35, h: 0.68, valign: 'middle' });
  });
  txt(s, 'plan_h', 'Plan', { x: 5.2, y: 0.95, w: 4.3, h: 0.3, fontSize: 16, bold: true, color: C.text2 });
  const plan = [
    ['17–23 nov', 'Validar la torre con plantas piloto (Tait 2016, TCM)'],
    ['24–30 nov', 'Bajar la altura: meta, relleno, dos torres en serie'],
    ['1–9 dic', 'Licuefacción + H₂ para e‑metanol; informe'],
  ];
  s.addShape(pres.shapes.LINE, { objectName: 'linea_tiempo', x: 5.42, y: 1.55, w: 0, h: 2.0, line: { color: C.accent1, width: 2 } });
  plan.forEach(([d, t], i) => {
    const y = 1.35 + i * 1.0;
    s.addShape(pres.shapes.OVAL, { objectName: 'hito_' + i, x: 5.27, y: y + 0.12, w: 0.3, h: 0.3, fill: { color: C.accent1 }, line: { color: C.background1, width: 2 } });
    txt(s, 'hito_t_' + i, [{ text: d, options: { bold: true, fontSize: 13, color: C.accent1, breakLine: true } }, { text: t, options: { fontSize: 13 } }], { x: 5.75, y: y + 0.05, w: 3.75, h: 0.8 });
  });
  card(s, 'cierre', 0.5, 4.38, 9, 0.62, 'E8F5E9');
  txt(s, 'cierre_t', [{ text: 'Por remolcador: ', options: { bold: true, color: C.accent1 } }, { text: '2 300 t de CO₂ al año → 1 700 t de e‑metanol con 315 t de H₂ verde' }], { x: 0.7, y: 4.38, w: 8.6, h: 0.62, fontSize: 15, valign: 'middle' });
  s.addNotes(blocks['6_barreras'] + '\n\n' + blocks['7_plan'] + '\n\n' + blocks['8_cuna_final']);
}

// ---------------------------------------------------------------- L5 respaldo (oculta)
{
  pres.addSection({ title: 'Respaldo' });
  const s = pres.addSlide({ masterName: 'CONTENIDO', sectionTitle: 'Respaldo' });
  s.hidden = true;
  s.addText('Respaldo (oculta): supuestos y fuentes', { placeholder: 'title' });
  const H = { bold: true, fill: { color: HEX.lt2 }, fontSize: 11 };
  const rowsT = [
    [{ text: 'Elemento', options: H }, { text: 'Valor', options: H }, { text: 'Fuente / estado', options: H }],
    ['Potencia', '3 730 kW (> 5 000 HP; 73,5 t BP)', 'Ultratug, Riñihue/Neltume (Mundo Marítimo)'],
    ['Mapa del motor', 'MAN D2676 de 478 kW escalado', 'SUPUESTO (reales: clase CAT 3516 / MTU 4000)'],
    ['Perfil', '60 % ralentí, 15 % tránsito, 10 % standby, 15 % remolque', 'Menon y Chan (2022), Tablas 2-3 (predicho)'],
    ['Horas', '3 190 h/año', 'Kose (2026): 1 871-3 991 h medidas'],
    ['Torre', 'MEA 30 %, relleno aleatorio 25 mm, modelo por tramos', 'occs 0.8 (F. Huerta); validación V7 pendiente'],
    ['Holguras de altura', '≈ 4,8 m de 14,9 m', 'PLACEHOLDER (layout E150)'],
    ['Almacenamiento', '6,3 t CO₂/día; presurizado 9,4 m³ / 14,8 t acero', 'occs E55-E58; refrigerado 226 kWh/t supuesto'],
    ['e‑metanol', '0,728 t MeOH y 0,137 t H₂ por t CO₂', 'Estequiometría CO₂ + 3 H₂'],
  ];
  s.addTable(rowsT, { objectName: 'tabla_supuestos', x: 0.5, y: 1.0, w: 9, colW: [1.6, 3.6, 3.8], fontSize: 10, color: HEX.dk1, border: { type: 'solid', pt: 0.5, color: 'BFBFBF' }, rowH: 0.36 });
  s.addNotes('Lámina oculta para responder preguntas.');
}

(async () => {
  await pres.writeFile({ fileName: '/home/claude/deck/CR2_Carrillo_v1.pptx' });
  await applyTheme('/home/claude/deck/CR2_Carrillo_v1.pptx', THEME);
  console.log('ok');
})();
