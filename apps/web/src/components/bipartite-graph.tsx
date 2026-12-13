"use client";

import type { GraphEdge, GraphNode } from "@/lib/types";

export function BipartiteGraph({
  nodes,
  edges,
  youLabel,
}: {
  nodes: GraphNode[];
  edges: GraphEdge[];
  youLabel: string;
}) {
  const people = nodes.filter((node) => node.kind === "person");
  const objects = nodes.filter((node) => node.kind === "object");
  const leftX = 120;
  const rightX = 640;
  const top = 28;
  const row = 42;
  const height = Math.max(people.length, objects.length, 1) * row + top + 24;
  const width = 760;

  const personY = new Map(
    people.map((node, index) => [node.id, top + index * row]),
  );
  const objectY = new Map(
    objects.map((node, index) => [node.id, top + index * row]),
  );

  return (
    <div className="overflow-x-auto rounded-xl border border-border bg-card" data-testid="value-graph">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="min-w-[640px] w-full"
        role="img"
        aria-label="Value graph"
      >
        {edges.map((edge) => {
          const y1 = personY.get(edge.source);
          const y2 = objectY.get(edge.target);
          if (y1 == null || y2 == null) return null;
          const target = objects.find((node) => node.id === edge.target);
          const early = Boolean(target?.early);
          return (
            <path
              key={`${edge.source}-${edge.target}`}
              d={`M ${leftX + 56} ${y1} C ${(leftX + rightX) / 2} ${y1}, ${(leftX + rightX) / 2} ${y2}, ${rightX - 56} ${y2}`}
              fill="none"
              className={early ? "stroke-emerald-600/70 dark:stroke-emerald-400/70" : "stroke-border"}
              strokeWidth={early ? 2 : 1.25}
            />
          );
        })}
        {people.map((node) => {
          const y = personY.get(node.id) ?? 0;
          const self = node.role === "self";
          return (
            <g key={node.id}>
              <circle
                cx={leftX}
                cy={y}
                r={16}
                className={self ? "fill-primary" : "fill-muted stroke-border"}
                strokeWidth={self ? 0 : 1}
              />
              <text
                x={leftX}
                y={y + 4}
                textAnchor="middle"
                className={self ? "fill-primary-foreground" : "fill-foreground"}
                fontSize={self ? 10 : 9}
                fontWeight={600}
              >
                {self ? youLabel.slice(0, 2) : (node.label || "?").slice(0, 2)}
              </text>
              <text x={leftX + 26} y={y + 4} className="fill-foreground" fontSize={12}>
                {self ? youLabel : node.label}
              </text>
            </g>
          );
        })}
        {objects.map((node) => {
          const y = objectY.get(node.id) ?? 0;
          return (
            <g key={node.id}>
              <rect
                x={rightX - 52}
                y={y - 14}
                width={104}
                height={28}
                rx={8}
                className={
                  node.early
                    ? "fill-emerald-600/15 stroke-emerald-700 dark:stroke-emerald-400"
                    : node.seen
                      ? "fill-muted stroke-border"
                      : "fill-background stroke-border"
                }
              />
              <text
                x={rightX}
                y={y + 4}
                textAnchor="middle"
                className="fill-foreground"
                fontSize={10}
              >
                {(node.label || node.object_id || "").slice(0, 18)}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
