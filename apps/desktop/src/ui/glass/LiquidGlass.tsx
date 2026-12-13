import { useEffect, useId, useRef } from "react";
import type { HTMLAttributes, ReactNode } from "react";

type Props = HTMLAttributes<HTMLElement> & {
  as?: "div" | "button" | "form" | "header" | "aside" | "nav";
  strength?: number; // сила преломления
  disabled?: boolean;
  type?: "button" | "submit";
  title?: string;
  children?: ReactNode;
};

const NS = "http://www.w3.org/2000/svg";

function gradient(id: string, horizontal: boolean, e: number, color: (v: number) => string) {
  const dir = horizontal ? 'x2="1"' : 'x2="0" y2="1"';
  const stop = (o: number, v: number) => `<stop offset="${o}" stop-color="rgb(${color(v)})"/>`;
  return `<linearGradient id="${id}" ${dir}>${stop(0, 255)}${stop(e, 128)}${stop(1 - e, 128)}${stop(1, 0)}</linearGradient>`;
}

/** SVG-фильтр с картой смещений: у краёв стекла фон «преломляется», в центре остаётся ровным. */
function buildFilter(id: string, w: number, h: number, strength: number): SVGFilterElement {
  const ex = Math.min(0.45, 22 / w);
  const ey = Math.min(0.45, 22 / h);
  const map =
    `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><defs>` +
    gradient("r", true, ex, (v) => `${v},0,0`) +
    gradient("b", false, ey, (v) => `0,0,${v}`) +
    `</defs><rect width="${w}" height="${h}" fill="url(#r)"/>` +
    `<rect width="${w}" height="${h}" fill="url(#b)" style="mix-blend-mode:screen"/></svg>`;
  const f = document.createElementNS(NS, "filter");
  f.setAttribute("id", id);
  f.setAttribute("x", "0");
  f.setAttribute("y", "0");
  f.setAttribute("width", String(w));
  f.setAttribute("height", String(h));
  f.setAttribute("filterUnits", "userSpaceOnUse");
  f.setAttribute("color-interpolation-filters", "sRGB");
  f.innerHTML =
    `<feImage href="data:image/svg+xml;utf8,${encodeURIComponent(map)}" x="0" y="0" width="${w}" height="${h}" preserveAspectRatio="none" result="m"/>` +
    `<feDisplacementMap in="SourceGraphic" in2="m" scale="${strength}" xChannelSelector="R" yChannelSelector="B"/>`;
  return f;
}

/** Базовый стеклянный элемент Nroax. Остальные компоненты Liquid Glass строятся на нём. */
export function LiquidGlass({ as = "div", strength = 28, className = "", children, ...rest }: Props) {
  const ref = useRef<HTMLElement>(null);
  const id = "gf" + useId().replace(/:/g, "");
  const Tag = as as any;

  useEffect(() => {
    const el = ref.current;
    const defs = document.getElementById("glass-defs");
    if (!el || !defs) return;
    let filter: SVGFilterElement | null = null;
    const apply = () => {
      filter?.remove();
      filter = null;
      el.style.backdropFilter = "";
      el.style.setProperty("-webkit-backdrop-filter", "");
      if (document.documentElement.dataset.fx !== "full") return;
      const w = Math.round(el.offsetWidth);
      const h = Math.round(el.offsetHeight);
      if (w < 20 || h < 20) return;
      filter = buildFilter(id, w, h, strength);
      defs.appendChild(filter);
      const value = `url(#${id}) blur(6px) saturate(1.7)`;
      el.style.backdropFilter = value;
      el.style.setProperty("-webkit-backdrop-filter", value);
    };
    apply();
    const ro = new ResizeObserver(apply);
    ro.observe(el);
    window.addEventListener("nroax-fx", apply);
    return () => {
      ro.disconnect();
      window.removeEventListener("nroax-fx", apply);
      filter?.remove();
    };
  }, [id, strength]);

  const onMove = (e: React.PointerEvent<HTMLElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    e.currentTarget.style.setProperty("--mx", e.clientX - r.left + "px");
    e.currentTarget.style.setProperty("--my", e.clientY - r.top + "px");
  };

  return (
    <Tag ref={ref} className={`glass ${className}`} onPointerMove={onMove} {...rest}>
      {children}
    </Tag>
  );
}
