// cricket: only a first sketch, ground and sky
export default {
  sky(g, { W, H }) { const v = g.createLinearGradient(0, 0, 0, H * .45); v.addColorStop(0, "#58ace6"); v.addColorStop(1, "#e9f5ee"); g.fillStyle = v; g.fillRect(0, 0, W, H); },
  floor: () => ({ color: 0x79b04a }),
  build(land, { T, mesh, stuff }) { const a = new T.Group(); a.position.set(-2, 0, -3); land.add(a); mesh(a, new T.BoxGeometry(1, 1.7, 1), stuff({ color: 0xc9a06a }), [0, .85, 0], [0, 0, 0], { line: .02 }); const b = new T.Group(); b.position.set(3, 0, -12); land.add(b); mesh(b, new T.BoxGeometry(1, 1.7, 1), stuff({ color: 0xc96a5a }), [0, .85, 0], [0, 0, 0], { line: .02 }); },
};
