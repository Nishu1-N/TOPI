import React, { useEffect, useRef } from 'react';
import type { Atom3D, MoleculeStructure } from '../types';

interface Molecule3DProps {
  structure: MoleculeStructure;
  className?: string;
  showMesh?: boolean;
  interactive?: boolean;
  autoRotateSpeed?: number;
  scaleMultiplier?: number;
}

const ATOM_STYLE: Record<
  Atom3D['element'],
  { radius: number; highlight: string; mid: string; shadow: string; glow: string }
> = {
  C: {
    radius: 14,
    highlight: '#bfe6ff',
    mid: '#3b82f6',
    shadow: '#0f2857',
    glow: 'rgba(56, 189, 248, 0.35)',
  },
  O: {
    radius: 13.5,
    highlight: '#fecaca',
    mid: '#ef4444',
    shadow: '#690d16',
    glow: 'rgba(239, 68, 68, 0.35)',
  },
  N: {
    radius: 13.5,
    highlight: '#c7d2fe',
    mid: '#4f46e5',
    shadow: '#1e1b4b',
    glow: 'rgba(99, 102, 241, 0.35)',
  },
  H: {
    radius: 8.5,
    highlight: '#ffffff',
    mid: '#cbd5e1',
    shadow: '#475569',
    glow: 'rgba(226, 232, 240, 0.25)',
  },
  S: {
    radius: 15,
    highlight: '#fef08a',
    mid: '#eab308',
    shadow: '#713f12',
    glow: 'rgba(234, 179, 8, 0.35)',
  },
  Cl: {
    radius: 15,
    highlight: '#bbf7d0',
    mid: '#22c55e',
    shadow: '#14532d',
    glow: 'rgba(34, 197, 94, 0.35)',
  },
  F: {
    radius: 12,
    highlight: '#a5f3fc',
    mid: '#06b6d4',
    shadow: '#164e63',
    glow: 'rgba(6, 182, 212, 0.35)',
  },
};

export const Molecule3D: React.FC<Molecule3DProps> = ({
  structure,
  className = '',
  showMesh = false,
  interactive = true,
  autoRotateSpeed = 0.0045,
  scaleMultiplier = 1,
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const rotationRef = useRef({ rx: 0.22, ry: -0.35 });
  const dragRef = useRef<{ active: boolean; x: number; y: number }>({
    active: false,
    x: 0,
    y: 0,
  });

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animId = 0;

    // Precompute deterministic mesh nodes if showMesh is true
    const meshNodes = showMesh
      ? Array.from({ length: 24 }, (_, i) => ({
          x: ((Math.sin(i * 12.9898) * 43758.5453) % 1 + 1) % 1,
          y: ((Math.sin(i * 78.233) * 19341.123) % 1 + 1) % 1,
          r: 1.4 + (i % 3) * 0.7,
        }))
      : [];

    const render = () => {
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      const width = rect.width || 320;
      const height = rect.height || 240;

      if (canvas.width !== Math.round(width * dpr) || canvas.height !== Math.round(height * dpr)) {
        canvas.width = Math.round(width * dpr);
        canvas.height = Math.round(height * dpr);
      }

      ctx.save();
      ctx.scale(dpr, dpr);
      ctx.clearRect(0, 0, width, height);

      if (!dragRef.current.active) {
        rotationRef.current.ry += autoRotateSpeed;
      }

      // Optional subtle molecular network background mesh
      if (showMesh && meshNodes.length > 0) {
        ctx.save();
        for (let i = 0; i < meshNodes.length; i++) {
          const a = meshNodes[i];
          const ax = a.x * width;
          const ay = a.y * height;
          for (let j = i + 1; j < meshNodes.length; j++) {
            const b = meshNodes[j];
            const bx = b.x * width;
            const by = b.y * height;
            const dist = Math.hypot(ax - bx, ay - by);
            if (dist < 115) {
              ctx.strokeStyle = `rgba(56, 189, 248, ${0.14 * (1 - dist / 115)})`;
              ctx.lineWidth = 0.8;
              ctx.beginPath();
              ctx.moveTo(ax, ay);
              ctx.lineTo(bx, by);
              ctx.stroke();
            }
          }
          ctx.fillStyle = 'rgba(96, 165, 250, 0.35)';
          ctx.beginPath();
          ctx.arc(ax, ay, a.r, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
      }

      // Center molecule coordinates
      const atoms = structure.atoms;
      let cx = 0;
      let cy = 0;
      let cz = 0;
      for (const a of atoms) {
        cx += a.x;
        cy += a.y;
        cz += a.z;
      }
      cx /= atoms.length || 1;
      cy /= atoms.length || 1;
      cz /= atoms.length || 1;

      const { rx, ry } = rotationRef.current;
      const cosX = Math.cos(rx);
      const sinX = Math.sin(rx);
      const cosY = Math.cos(ry);
      const sinY = Math.sin(ry);

      const baseScale = (Math.min(width, height) / 8.2) * scaleMultiplier;
      const fov = 14;

      const projected = atoms.map((atom) => {
        const x0 = atom.x - cx;
        const y0 = atom.y - cy;
        const z0 = atom.z - cz;

        // Rotate Y then X
        const x1 = x0 * cosY - z0 * sinY;
        const z1 = x0 * sinY + z0 * cosY;
        const y2 = y0 * cosX - z1 * sinX;
        const z2 = y0 * sinX + z1 * cosX;

        const perspective = fov / (fov - z2 * 0.45);
        return {
          ...atom,
          px: width / 2 + x1 * baseScale * perspective,
          py: height / 2 - y2 * baseScale * perspective,
          pz: z2,
          scale: perspective,
        };
      });

      const projMap = new Map(projected.map((p) => [p.id, p]));

      // Build renderables (bonds + atoms) sorted back-to-front
      type RenderItem =
        | { kind: 'atom'; z: number; atom: (typeof projected)[number] }
        | {
            kind: 'bond';
            z: number;
            a: (typeof projected)[number];
            b: (typeof projected)[number];
            order: 1 | 2;
          };

      const items: RenderItem[] = [];

      for (const bond of structure.bonds) {
        const a = projMap.get(bond.from);
        const b = projMap.get(bond.to);
        if (!a || !b) continue;
        items.push({
          kind: 'bond',
          z: (a.pz + b.pz) / 2 - 0.05,
          a,
          b,
          order: bond.order || 1,
        });
      }

      for (const atom of projected) {
        items.push({
          kind: 'atom',
          z: atom.pz,
          atom,
        });
      }

      items.sort((u, v) => u.z - v.z);

      for (const item of items) {
        if (item.kind === 'bond') {
          const { a, b, order } = item;
          const dx = b.px - a.px;
          const dy = b.py - a.py;
          const len = Math.hypot(dx, dy) || 1;
          const nx = -dy / len;
          const ny = dx / len;
          const avgScale = (a.scale + b.scale) / 2;
          const drawCylinder = (ox: number, oy: number, widthPx: number) => {
            const grad = ctx.createLinearGradient(
              a.px + ox,
              a.py + oy,
              b.px + ox,
              b.py + oy
            );
            grad.addColorStop(0, 'rgba(148, 163, 184, 0.88)');
            grad.addColorStop(0.5, 'rgba(226, 232, 240, 0.95)');
            grad.addColorStop(1, 'rgba(100, 116, 139, 0.85)');
            ctx.strokeStyle = grad;
            ctx.lineWidth = widthPx;
            ctx.lineCap = 'round';
            ctx.beginPath();
            ctx.moveTo(a.px + ox, a.py + oy);
            ctx.lineTo(b.px + ox, b.py + oy);
            ctx.stroke();
          };

          if (order === 2) {
            const offset = 3.2 * avgScale;
            drawCylinder(nx * offset, ny * offset, 3.2 * avgScale);
            drawCylinder(-nx * offset, -ny * offset, 3.2 * avgScale);
          } else {
            drawCylinder(0, 0, 4.4 * avgScale);
          }
        } else {
          const { atom } = item;
          const style = ATOM_STYLE[atom.element] || ATOM_STYLE.C;
          const r = style.radius * atom.scale * (scaleMultiplier * 0.92);

          // Soft ambient outer glow
          ctx.save();
          ctx.shadowColor = style.glow;
          ctx.shadowBlur = 12;

          const grad = ctx.createRadialGradient(
            atom.px - r * 0.34,
            atom.py - r * 0.34,
            r * 0.08,
            atom.px,
            atom.py,
            r
          );
          grad.addColorStop(0, style.highlight);
          grad.addColorStop(0.45, style.mid);
          grad.addColorStop(1, style.shadow);

          ctx.fillStyle = grad;
          ctx.beginPath();
          ctx.arc(atom.px, atom.py, r, 0, Math.PI * 2);
          ctx.fill();
          ctx.restore();

          // Tiny crisp specular dot
          ctx.fillStyle = 'rgba(255, 255, 255, 0.65)';
          ctx.beginPath();
          ctx.arc(atom.px - r * 0.32, atom.py - r * 0.32, Math.max(1.2, r * 0.16), 0, Math.PI * 2);
          ctx.fill();
        }
      }

      ctx.restore();
      animId = requestAnimationFrame(render);
    };

    animId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(animId);
  }, [structure, showMesh, autoRotateSpeed, scaleMultiplier]);

  const handlePointerDown = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!interactive) return;
    dragRef.current = { active: true, x: e.clientX, y: e.clientY };
    e.currentTarget.setPointerCapture(e.pointerId);
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!interactive || !dragRef.current.active) return;
    const dx = e.clientX - dragRef.current.x;
    const dy = e.clientY - dragRef.current.y;
    rotationRef.current.ry += dx * 0.01;
    rotationRef.current.rx += dy * 0.01;
    dragRef.current.x = e.clientX;
    dragRef.current.y = e.clientY;
  };

  const handlePointerUp = () => {
    dragRef.current.active = false;
  };

  return (
    <canvas
      ref={canvasRef}
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
      onPointerCancel={handlePointerUp}
      className={`${interactive ? 'cursor-grab active:cursor-grabbing' : ''} ${className}`}
      title={interactive ? 'Drag to rotate 3D structure' : undefined}
    />
  );
};
