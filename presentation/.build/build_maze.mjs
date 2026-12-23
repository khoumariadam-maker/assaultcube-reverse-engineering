import fs from 'node:fs/promises';
import path from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import { notes } from './maze-notes.mjs';

const build = import.meta.dirname;
const base = path.dirname(build);
const root = path.dirname(base);
const output = path.join(root, 'output');
const skill = 'C:\Users\<user>/.codex/plugins/cache/openai-primary-runtime/presentations/26.1105.12137/skills/presentations';
const runtime = 'C:\Users\<user>/.cache/codex-runtimes/codex-primary-runtime/dependencies';
const modules = path.join(runtime, 'node/node_modules');
process.env.RUNTIME_NODE_MODULES = modules;
const tool = path.join(modules, '@oai/artifact-tool/dist/artifact_tool.mjs');
const requireAtRuntime = createRequire(path.join(modules, '__presentation__.cjs'));
const {GlobalFonts} = requireAtRuntime('@napi-rs/canvas');
const {FontLibrary} = createRequire(tool)('skia-canvas');
const fontFile = name => path.join(base, 'assets', name);
for (const face of ['Inter-Regular.ttf','Inter-Bold.ttf','Inter-Black.ttf']) {
  GlobalFonts.registerFromPath(fontFile(face));
}
FontLibrary.use('Inter', [fontFile('Inter-Regular.ttf'), fontFile('Inter-Bold.ttf')]);
FontLibrary.use('Inter Black', fontFile('Inter-Black.ttf'));
const { Presentation, PresentationFile } = await import(pathToFileURL(tool).href);
const deck = Presentation.create({slideSize:{width:1280,height:720}});
deck.theme.defaultFont = 'Inter';

const c = {ink:'#0A0A0A', gray:'#5E5E5E', line:'#D9D9D9', soft:'#F2F2F2', white:'#FFFFFF', red:'#E10600', pink:'#FFF1F0'};
const pages = [];
let s, page;
const none = {fill:'none',width:0};
const bounds = (x,y,w,h) => ({left:x,top:y,width:w,height:h});
function text(value,x,y,w,h,size=24,style='regular',color=c.ink){
  value = value.replace(/ (?=[?!])/gu, '\u00a0');
  const shape=s.shapes.add({geometry:'textbox',position:bounds(x,y,w,h),fill:'none',line:none});
  shape.text=value;
  shape.text.style={typeface:style==='black'?'Inter Black':'Inter',fontSize:size,bold:style==='bold',color,
    insets:0,verticalAlignment:'top',alignment:'left',wrap:'square',autoFit:'none'};
  page.push({kind:'text',value,x,y,w,h,size,style,color});
}
function rect(x,y,w,h,color=c.ink){
  s.shapes.add({geometry:'rect',position:bounds(x,y,w,h),fill:color,line:none});
  page.push({kind:'rect',x,y,w,h,color});
}
const rule=(x,y,w)=>rect(x,y,w,1,c.line);
const caption=(v,x,y,w=550,color=c.gray)=>text(v,x,y,w,25,16,'bold',color);
const line=(v,x,y,w=550)=>text(v,x,y,w,66,24);
async function picture(relative, alt, x,y,w,h){
  try {
    const bytes=await fs.readFile(path.join(root,relative));
    const mime=relative.endsWith('.png')?'image/png':'image/jpeg';
    s.images.add({blob:bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),contentType:mime,alt,
      fit:'contain',position:bounds(x,y,w,h)});
    page.push({kind:'image',alt,src:'data:'+mime+';base64,'+bytes.toString('base64'),x,y,w,h});
    return true;
  } catch(error){
    if(error.code!=='ENOENT') throw error;
    console.log('Optional slide evidence unavailable:',relative);
    return false;
  }
}
const evidence=JSON.parse(await fs.readFile(path.join(root,'evidence/showcase/slide-facts.json'),'utf8').catch(error=>{
  if(error.code!=='ENOENT') throw error;
  return '{}';
}));
const mapOpen=evidence.images?.open??'evidence/showcase/open.jpg';
const mapClosed=evidence.images?.closed??'evidence/showcase/closed.jpg';
const ui=evidence.images?.ui??'evidence/showcase/figures/editeur-f7.png';
const evidenceSources=evidence.sources??[];
const loadSource='https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/worldio.cpp#L158';
const playbackSource='https://github.com/assaultcube/AC/blob/1ece5af7533983bb8f827616381d282470793d90/source/src/server.cpp#L1217';
const mapSource='evidence/showcase/map-evidence.md';
const technical='evidence/technical/REPORT.md';
const validation='evidence/showcase/validation.json';
const uiProject='https://github.com/abi/screenshot-to-code';
const gameProject='https://github.com/OpenRCT2/OpenRCT2';
const slides = [
  ['Une case peut-elle changer cette salle ?', [mapSource,validation]],
  ['La rétro-ingénierie part du jeu installé', [mapSource]],
  ['Un programme, une carte et un replay', [loadSource,playbackSource,technical]],
  ['Comment un modèle de langage répond', ['https://developers.google.com/machine-learning/crash-course/llm/transformers']],
  ['Les rôles de Codex, REA et Ghidra', ['https://github.com/morluto/rea','https://modelcontextprotocol.io/docs/getting-started/intro','evidence/technical/PHASE1_SETUP.md',mapSource]],
  ['Ce que le programme fait quand il lit FF', [...evidenceSources,mapSource,uiProject,gameProject]],
  ['Notre prédiction pour le passage F7', [mapSource,'showcase/README.md']],
  ['Votre dessin devient un niveau', ['showcase/README.md']],
  ['Les deux versions dans le jeu', ['showcase/README.md',validation]],
  ['Les octets qui décident de la case F7', ['showcase/README.md',mapSource,loadSource]],
  ['Le replay d’une partie fictive', ['examples/CHOREOGRAPHIE.md',playbackSource]],
  ['Ce que montre l’expérience', [mapSource,validation]],
  ['A. L’exécutable et l’environnement', [technical,'evidence/technical/PHASE1_SETUP.md']],
  ['B. Le format de carte ACMP 10', [mapSource,loadSource]],
  ['C. Les structures du joueur et de l’arme', [technical,'evidence/phase2/reconstructed_layouts.h']],
  ['D. La cadence, le recul et les dégâts', [technical,'evidence/phase2/dossier-index.json']],
  ['E. La structure d’un replay au format DMO', [technical,'evidence/phase2/demo-playback-setup.c']],
  ['F. Le lecteur Python et sa validation', [technical,'evidence/technical/PARSER_USAGE.md','examples/SAMPLE_OUTPUT.txt']],
];

// The schematic is an editable grid for the specific classroom test, not a game screenshot.
function plan(x,y,side,closed,{labels=false,coordinates=false}={}){
  const unit=side/12;
  rect(x-1,y-1,side+2,side+2,c.ink);
  rect(x,y,side,side,c.white);
  for(let i=1;i<12;i++){
    rect(x+i*unit,y,1,side,c.line);
    rect(x,y+i*unit,side,1,c.line);
  }
  for(let row=1;row<=12;row++){
    if(row===4||row===7) continue;
    rect(x+5*unit,y+(row-1)*unit,unit,unit,c.ink);
  }
  rect(x+5*unit,y+6*unit,unit,unit,c.red);
  if(!closed) rect(x+5*unit+3,y+6*unit+3,unit-6,unit-6,c.white);
  if(labels){
    text('S',x+unit+unit*.22,y+6*unit+unit*.14,unit,unit,unit*.62,'bold');
    text('D',x+10*unit+unit*.2,y+6*unit+unit*.14,unit,unit,unit*.62,'bold');
  }
  if(coordinates){
    for(let i=0;i<12;i++){
      text(String.fromCharCode(65+i),x+(i+.31)*unit,y-23,unit,19,13,'bold',c.gray);
      text(String(i+1),x-28,y+(i+.24)*unit,24,20,13,'bold',c.gray);
    }
  }
}
function explanation(y,top,bottom){
  rule(72,y,1136);
  text(top,72,y+15,330,58,27,'bold');
  text(bottom,415,y+15,793,72,24);
}
function topBanner(index){
  caption(index<12?String(index+1).padStart(2,'0')+' / 12':'ANNEXE '+String.fromCharCode(65+index-12),1099,34,112);
  rule(72,674,1136);
  caption('KHOUMARI ADAM, M2 ESE',72,685,455);
}
function step(n,name,description,x,y,w=340){
  text(n,x,y,w,65,52,'black');
  text(name,x,y+78,w,65,29,'bold');
  text(description,x,y+147,w,155,23);
}
function cardTag(t,x,y){caption(t,x,y,350,c.gray);}
function comparison(y,title,body){explanation(y,title,body);}
function codeExcerpt(value, x,y,w){
  rect(x,y,w,122,c.soft);
  text(value,x+22,y+18,w-40,91,24,'bold');
}

for(let i=0;i<slides.length;i++){
  s=deck.slides.add();
  s.background.fill=c.white;
  page=[];
  const [title,sources]=slides[i];
  if(i>0){
    topBanner(i);
    text(title,72,86,1136,72,title.length>48?46:51,'black');
  }
  switch(i){
    case 0:
      caption('RÉTRO-INGÉNIERIE D’ASSAULTCUBE',72,62,555);
      text('Une case peut-elle\nchanger cette salle ?',67,166,586,205,56,'black');
      text('Le passage F7 dans le jeu AssaultCube',73,409,495,89,26);
      caption('KHOUMARI ADAM, M2 ESE',74,623,555);
      if(await picture(mapOpen,'Salle générée dans AssaultCube avec le passage ouvert',655,103,555,270)){
        await picture(mapClosed,'La même salle avec le passage fermé',655,403,555,270);
        caption('F7 OUVERT',655,373,400);
        caption('F7 FERMÉ',655,674,450,c.red);
      } else {
        plan(702,145,445,false,{labels:true});
        caption('PLAN DE LA SALLE',703,602,500);
      }
      break;
    case 1:
      text('Comment une case\ndevient-elle un passage ?',72,240,720,189,55,'black');
      plan(837,211,326,false,{labels:true});
      text('On observe le jeu et on remonte jusqu’aux instructions qui expliquent ce qu’il affiche.',73,515,700,115,26);
      caption('S  DÉPART      D  ARRIVÉE',838,554,350);
      break;
    case 2:
      explanation(207,'ac_client.exe','Le programme applique les règles et lit les autres fichiers.');
      explanation(328,'Carte  .cgz','Le plan, les points de départ et les lumières d’un niveau.');
      explanation(449,'Replay  .dmo','Un journal daté que le jeu peut rejouer.');
      break;
    case 3:
      caption('INTELLIGENCE ARTIFICIELLE',72,201,495);
      text('Certains systèmes d’IA reconnaissent la parole.',72,237,490,115,32,'bold');
      rect(625,198,1,163,c.line);
      caption('GRAND MODÈLE DE LANGAGE (LLM)',671,201,535);
      text('Un LLM génère du texte morceau par morceau.',671,237,524,115,32,'bold');
      rule(72,383,1136);
      caption('LE CONTEXTE GUIDE LA SUITE',72,409,680);
      text('« On ferme la … »',72,456,573,77,49,'black');
      text('porte',669,456,378,77,49,'bold');
      text('Ces morceaux sont des tokens. Face à un fichier, le modèle propose des pistes à vérifier.',73,565,1120,66,25);
      break;
    case 4:
      step('01','Codex interroge','Le LLM propose une piste. La compétence REA donne la méthode.',72,215);
      step('02','REA transmet','Le serveur REA fait circuler les demandes et les résultats par MCP.',458,215);
      step('03','Ghidra examine','Ghidra reformule les instructions compilées en pseudo-code.',844,215);
      rule(72,532,1136);
      text('Notre question : où le jeu lit-il les cases de la carte ?',72,563,1124,70,31,'bold');
      break;
    case 5: {
      const addr=evidence.address??'0x004B6540';
      const exact='else if (bVar10 == 0xff) {\n    …\n    for (uVar9 = (uint)*pbVar12; uVar9 != 0; …)';
      caption(`EXTRAIT DE GHIDRA  /  ${addr}`,72,174,1000);
      codeExcerpt(exact,72,209,719);
      text('FF 03',823,200,361,70,51,'black');
      text('Copier la case précédente trois fois.',824,271,371,68,25);
      rule(72,361,1136);
      caption('DEUX PROJETS INDÉPENDANTS',72,378,862);
      await picture('evidence/showcase/figures/screenshot-to-code.jpg','Démonstration du projet screenshot-to-code',72,408,232,137);
      await picture('evidence/showcase/figures/openrct2.jpg','Parc visible dans OpenRCT2',651,408,242,137);
      text('Screenshot-to-code',72,556,533,35,25,'bold');
      text('Une capture devient une interface web.',72,593,519,56,21);
      text('OpenRCT2',651,556,519,35,25,'bold');
      text('Un moteur libre pour RollerCoaster Tycoon 2.',651,593,533,56,21);
      break;
    }
    case 6: {
      const left=107,right=720;
      cardTag('PASSAGE OUVERT',left,194);
      cardTag('PASSAGE FERMÉ',right,194);
      plan(left,249,321,false,{labels:true,coordinates:true});
      plan(right,249,321,true,{labels:true,coordinates:true});
      text('9 pas par F7',left,574,447,59,30,'bold');
      text('15 pas par F4',right,574,447,59,30,'bold');
      break;
    }
    case 7:
      if(!await picture(ui,'Outil de dessin et plan du labyrinthe',72,210,681,417)){
        plan(149,218,400,false,{labels:true});
      }
      text('Dessinez les murs.',806,245,362,55,30,'bold');
      rule(806,318,395);
      text('Générez le niveau.',806,361,380,53,30,'bold');
      rule(806,426,395);
      text('Explorez-le dans le jeu.',806,472,388,54,30,'bold');
      line('Gardez F7 ouvert au premier essai.',806,557,390);
      break;
    case 8:
      await picture(mapOpen,'Passage ouvert dans le jeu d’origine',72,210,552,315);
      await picture(mapClosed,'Passage fermé dans le jeu d’origine',656,210,552,315);
      caption('F7 OUVERT',72,555,400);
      caption('F7 FERMÉ',656,555,450,c.red);
      text('Même point de départ dans les deux captures.',72,606,1122,43,25);
      break;
    case 9:
      explanation(208,'Case F7 du plan','Une case du dessin couvre 4 × 4 cases du jeu.');
      explanation(321,'Case du jeu (30, 34)','Son type vient d’une donnée qui commence par 04 (ouverte) ou 00 (pleine).');
      explanation(434,'Code de répétition','FF 27 copie la case ouverte 39 fois. FF 03 copie la case pleine trois fois.');
      break;
    case 10:
      await picture('examples/choreography_scoreboard.jpg','Les 24 joueurs fictifs dans le tableau des scores du jeu',67,202,595,335);
      await picture('examples/choreography_formation.png','Les mêmes joueurs forment M2 dans une vue tirée du replay',690,228,511,267);
      caption('TABLEAU DES SCORES DU JEU',71,556,530);
      caption('VUE DE DESSUS TIRÉE DU REPLAY',690,556,507);
      text('Python a écrit toutes les positions de ces 24 joueurs fictifs.',71,609,1121,42,24);
      break;
    case 11:
      explanation(202,'Le modèle propose','Il aide à formuler une question que l’on peut vérifier.');
      explanation(306,'REA permet d’inspecter','Ghidra montre comment le jeu lit les données.');
      explanation(410,'Le test tranche','Les deux cartes chargent et le jeu affiche la différence prévue.');
      text('Même méthode pour ouvrir un ancien format, comparer deux versions ou écrire un outil compatible.',72,553,1125,74,26);
      break;
    case 12:
      comparison(205,'AssaultCube 1.3.0.2','PE32 en x86, image à 0x00400000. Le SHA-256 identifie le fichier analysé.');
      comparison(302,'REA et Ghidra','REA 6.9.0 communique par MCP. Ghidra 12.2 décompile les instructions x86.');
      comparison(399,'Contrôles indépendants','En-tête PE, chaînes et références, octets du fichier et source publique de la version.');
      comparison(496,'Poste de démonstration','Windows et Intel HD Graphics 520. Deux dessins supplémentaires chargés dans le jeu.');
      break;
    case 13:
      comparison(205,'0x004B7CF6','Une référence au message de chargement mène au lecteur de fichier. Le lecteur vérifie la marque ACMP.');
      comparison(302,'0x004B6540','Le décodeur interprète 00 comme plein, 04 comme ouvert et FF comme une répétition.');
      comparison(399,'0x004B6899','L’instruction lit la quantité. À 0x004B68A0, une série d’instructions recopie la case précédente.');
      comparison(496,'4 096 cases','Une grille interne de 64 × 64. Le lecteur indépendant relie chaque case à un octet du fichier décompressé.');
      break;
    case 14:
      comparison(205,'Coordonnées','Position x, y, z aux décalages 0x004, 0x008 et 0x00C du joueur.');
      comparison(302,'Santé et armure','Deux entiers de 32 bits aux décalages 0x0EC et 0x0F0.');
      comparison(399,'Arme sélectionnée','Pointeur à 0x364 dans le joueur. L’objet arme référence ses paramètres à +0x0C.');
      comparison(496,'Table des armes','Fiches de 104 octets. Le rapport distingue les champs confirmés et la structure partielle.');
      break;
    case 15:
      comparison(205,'Délai entre deux tirs','Le jeu attend le délai associé à l’arme avant d’autoriser le tir suivant.');
      comparison(302,'Dispersion et recul','Le compteur de tirs et les paramètres de l’arme interviennent dans le calcul.');
      comparison(399,'22 points entrants','Dans le cas calculé, avec 100 de santé et 100 d’armure, l’armure perd 9 points et la santé 13.');
      comparison(496,'Résultat 87 / 91','Le joueur arrive à 87 points de santé et 91 d’armure. Le replay distingue le dégât entrant de la perte de santé.');
      break;
    case 16:
      comparison(205,'Gzip','Le fichier se décompresse avant de lire la signature ASCII ASSAULTCUBE_DEMO.');
      comparison(302,'En-tête de 428 octets','426 octets de champs et deux octets d’alignement. Le code du jeu lit et écrit 428.');
      comparison(399,'Blocs datés','Chaque bloc indique le temps, le canal et la longueur. Les canaux séparent positions et messages.');
      comparison(496,'Bloc de fin','Peut contenir un condensat et une signature. Le lecteur vérifie la structure, sans authentifier ces champs.');
      break;
    case 17:
      comparison(205,'Lecteur autonome','python dmo_parser.py examples/synthetic_match.dmo --strict');
      comparison(302,'Fichier pédagogique','ac_desert, Deathmatch, deux minutes. Six blocs et vingt messages décodés.');
      comparison(399,'Lecture des événements','L’exemple contient trois morts, dont une par suicide, et deux morts attribuées à un autre joueur.');
      comparison(496,'Validation','33 tests du lecteur passent. La chorégraphie M2 relève d’une autre expérience de lecture dans le jeu.');
      break;
  }
  s.speakerNotes.text=notes[i][1]+'\n\n'+(notes[i][0]?`Durée indicative : ${notes[i][0]} secondes`:'Annexe de référence')+'\n\nSources\n'+sources.join('\n');
  pages.push({title,items:page});
}

await fs.mkdir(output,{recursive:true});
const candidate=path.join(build,'maze-candidate.pptx');
await (await PresentationFile.exportPptx(deck)).save(candidate);
if(process.argv.includes('--render')){
  const directory=path.join(build,'maze-renders');
  await fs.mkdir(directory,{recursive:true});
  for(const [index,slide] of deck.slides.items.entries()){
    const png=await deck.export({slide,format:'png',scale:1});
    await fs.writeFile(path.join(directory,`slide-${String(index+1).padStart(2,'0')}.png`),
      new Uint8Array(await png.arrayBuffer()));
  }
}
const font=(await fs.readFile(fontFile('Inter-Variable.ttf'))).toString('base64');
const esc=value=>String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
function htmlItem(item){
  const place=`left:${item.x}px;top:${item.y}px;width:${item.w}px;height:${item.h}px`;
  if(item.kind==='rect') return `<div class="rect" style="${place};background:${item.color}"></div>`;
  if(item.kind==='image') return `<img style="${place}" src="${item.src}" alt="${esc(item.alt)}">`;
  return `<div class="txt" style="${place};font-size:${item.size}px;font-weight:${{regular:400,bold:700,black:900}[item.style]};color:${item.color}">${esc(item.value)}</div>`;
}
const html=`<!doctype html><html lang="fr"><meta charset="utf-8"><title>Dessinez un labyrinthe · Khoumari Adam</title><style>
@font-face{font-family:Inter;src:url(data:font/ttf;base64,${font});font-weight:100 900}
@page{size:1280px 720px;margin:0}
*{box-sizing:border-box}body{margin:0;font-family:Inter,sans-serif}
section{position:relative;width:1280px;height:720px;break-after:page;overflow:hidden}
section:last-child{break-after:auto}
.txt,.rect,img{position:absolute}.txt{white-space:pre-wrap;line-height:1.08;letter-spacing:-.012em}img{object-fit:contain}
</style><body>${pages.map(({title,items})=>`<section aria-label="${esc(title)}">${items.map(htmlItem).join('')}</section>`).join('')}</body></html>`;
await fs.writeFile(path.join(build,'maze-print.html'),html);

if(!process.argv.includes('--draft')){
  const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
  const reviewOutput=path.join(build,'review-output');
  await fs.mkdir(reviewOutput,{recursive:true});
  const result=await finalizePresentation({
    workspaceDir:root,candidatePath:candidate,finalPath:path.join(reviewOutput,'maze-reviewed-fr.pptx'),
    pythonExecutable:path.join(runtime,'python/python.exe'),
    integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),
    layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),
    layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-heading-fit'],
    explicitTotalSlideCount:slides.length,
    fontPolicy:{basis:'user_request',families:['Inter','Inter Black']},
    verifyArtifactToolImport:true,
    receiptPath:path.join(build,'maze-fr-receipt.json'),
  });
  console.log(result.finalPath);
}
