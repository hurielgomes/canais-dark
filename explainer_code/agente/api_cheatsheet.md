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
stage.ctx          // CanvasRenderingContext2D do quadro (coordenadas logicas = st.W x st.H)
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
