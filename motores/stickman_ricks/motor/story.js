// Timeline orientada a dados: tudo já vem calculado por frame em plan.js (gerado pelo motor).
import P from './plan.js';
export const TOTAL = P.total, SHOTS = P.shots, XF = P.xf;
export const shotAt = (f) => SHOTS.find((s) => f >= s.a && f <= s.b) || SHOTS[SHOTS.length - 1];
const at = (f, sid) => { const q = P.quadros[sid || shotAt(f).id]; return q[f] || q[Object.keys(q)[0]]; };
export const camAt = (f, sid) => at(f, sid).cam;
export const dofAt = (f, sid) => at(f, sid).dof;
export const actorsAt = (f, T, sid) => at(f, sid).actors.map((a) => ({
  key: JSON.stringify([a.who, a.o, a.op, a.rot || 0]), x: a.x, y: a.y, z: a.z, s: a.s,
  draw: ({ g }) => {
    g.save(); g.translate(300, 975);
    const r = a.rot || 0;
    if (r) {                                                   // gira em torno do centro do corpo e encosta no chão
      const s = 1 - 0.28 * Math.min(1, Math.abs(r) / 80);
      g.translate(0, 235 * Math.sin(Math.min(Math.abs(r), 90) * Math.PI / 180));
      g.translate(0, -330); g.rotate(r * Math.PI / 180); g.scale(s, s); g.translate(0, 330);
    }
    T.rick(g, a.o, a.op); g.restore(); },   // sola em y=975 (padrão do kit)
}));
