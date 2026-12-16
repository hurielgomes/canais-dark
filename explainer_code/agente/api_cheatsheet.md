# API DO RUNTIME (core/runtime) — cola rapida

```js
import { ExplainerStage } from "/core/runtime/stage.js";
import { TAU, clamp, lerp, invLerp, remap, smoothstep, smootherstep, Easing, spring, stagger,
         createRng, noise2D, withAlpha, lerpColor, formatNumber } from "/core/runtime/motion.js";
import { resolveScene, drawCutTransition } from "/core/runtime/cinema.js";   // opcionais
```

**ExplainerStage**
```js
const stage = new ExplainerStage({ id, title, fps: 30, duration, bg: "#000",
  chapters: [{title,start,end}], captions: [{start,end,text}], events: [{t, sfx, gain}] });
stage.meta.bgm = "minimal_pad"; stage.meta.lang = "pt";
stage.ctx          // CanvasRenderingContext2D do quadro (origem 0,0 no canto superior esquerdo; coordenadas logicas = st.W x st.H)
stage.W, stage.H, stage.isPortrait, stage.safe = {left,right,top,bottom,w,h}
stage.start((t, st) => { /* desenha o quadro em t segundos */ });
```
**Texto** (registra a caixa para o QA — use sempre):
`st.drawText(str, x, y, { size, weight, family, style, color, align:"left|center|right", baseline, alpha, letterSpacing, maxWidth, strokeColor, strokeWidth, shadowBlur, shadowColor, role })`
`st.drawParagraph(str, x, y, maxWidth, lineHeight, opts)`  → quebra em linhas; devolve a altura usada.
`maxWidth` encolhe a fonte proporcionalmente (nunca deforma). `decorative:true` ignora o QA (marca d'agua).

**Camera**: `st.useCamera({ x, y, zoom, rotate, shake, t }, ctx => { ...desenho... })` aplica zoom/pan/rotacao ao desenho.

**motion.js**: `clamp(v,a=0,b=1)`, `lerp(a,b,u)`, `smoothstep(a,b,t)` (0..1), `smootherstep`, `spring(...)` (mola amortecida),
`Easing.*`, `createRng(seed)` -> funcao que devolve 0..1 (deterministica), `noise2D(x,y,seed)` -> -1..1, `formatNumber(n)`.
`resolveScene(t, scenes)` -> `{ scene, localT, progress }` para a cena ativa (cada cena tem `start` e `end`).

**Principios**: movimento = funcao de t (use smoothstep/pulse/spring); aparecer/desenhar = progresso 0..1 calculado de t;
repetir/oscilar = seno de t; aleatorio = createRng com semente fixa criado FORA do quadro ou re-criado igual a cada quadro.


## Regra critica de enquadramento (evita cortes)
O canvas usa origem no canto superior esquerdo. Em um quadro local 1000x840 com origem tambem no canto superior esquerdo, a composicao correta e:

```js
ctx.save();
ctx.translate(offsetX, offsetY);
ctx.scale(scale, scale);
drawScene(t); // usa x=0..1000 e y=0..840
ctx.restore();
```

Nao acrescente `ctx.translate(-500, -420)` depois disso. Esse deslocamento so seria valido se `drawScene` tivesse sido escrita com coordenadas centradas em (0,0), o que deve estar explicito no demo. Preserve o helper original de enquadramento do estilo e nao aplique transforms duplicadas.

Para o vertical, calcule `offsetX`, `offsetY` e `scale` com base em `st.safe`; nao reutilize cegamente offsets do 16:9. O desenho principal tambem precisa caber na area segura, nao apenas os textos.
