// Timeline orientada a dados: tudo já vem calculado por frame em plan.js (gerado pelo motor).
import P from './plan.js';
export const TOTAL = P.total, SHOTS = P.shots, XF = P.xf;
export const shotAt = (f) => SHOTS.find((s) => f >= s.a && f <= s.b) || SHOTS[SHOTS.length - 1];
const at = (f, sid) => { const q = P.quadros[sid || shotAt(f).id]; return q[f] || q[Object.keys(q)[0]]; };
export const camAt = (f, sid) => at(f, sid).cam;
export const dofAt = (f, sid) => at(f, sid).dof;
export const actorsAt = (f, T, sid) => at(f, sid).actors.map((a) => ({
  key: JSON.stringify([a.who, a.o, a.op]), x: a.x, y: a.y, z: a.z, s: a.s,
  draw: ({ g }) => { g.save(); g.translate(300, 975); T.rick(g, a.o, a.op); g.restore(); },   // sola em y=975 (padrão do kit)
}));
