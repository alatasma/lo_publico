"use client";

import { useMemo, useState } from "react";
import Chart from "./Chart";
import { fmtInt } from "@/lib/format";

export interface YearSeries {
  name: string;
  data: Record<number, number>;
}

/** Barras por año (apiladas opcionalmente) con tabla de texto equivalente. */
export default function YearChart({
  series, stacked = false, label, height = 300, valueName = "procesos",
}: {
  series: YearSeries[];
  stacked?: boolean;
  label: string;
  height?: number;
  valueName?: string;
}) {
  const [open, setOpen] = useState(false);
  const years = useMemo(() => {
    const s = new Set<number>();
    series.forEach((x) => Object.keys(x.data).forEach((y) => s.add(Number(y))));
    return Array.from(s).sort((a, b) => a - b);
  }, [series]);

  const option = useMemo(
    () => ({
      grid: { left: 8, right: 12, top: series.length > 1 ? 36 : 12, bottom: 24, containLabel: true },
      legend: series.length > 1 ? { top: 0, left: 0, icon: "rect", itemWidth: 12, itemHeight: 12, textStyle: { fontSize: 12 } } : undefined,
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        valueFormatter: (v: number) => fmtInt(v),
      },
      xAxis: {
        type: "category",
        data: years.map(String),
        axisTick: { show: false },
        axisLine: { lineStyle: { color: "#16130f" } },
        axisLabel: { fontSize: 11 },
      },
      yAxis: {
        type: "value",
        axisLabel: { fontSize: 11, formatter: (v: number) => fmtInt(v) },
        splitLine: { lineStyle: { color: "#e6e0d1" } },
      },
      series: series.map((s) => ({
        name: s.name,
        type: "bar",
        stack: stacked ? "total" : undefined,
        barMaxWidth: 36,
        data: years.map((y) => s.data[y] ?? 0),
      })),
    }),
    [series, years, stacked],
  );

  return (
    <figure>
      <Chart option={option} height={height} label={label} />
      <figcaption className="mt-2 text-xs text-ink-soft">
        <button type="button" className="underline decoration-1 underline-offset-2 hover:text-accent" aria-expanded={open} onClick={() => setOpen(!open)}>
          {open ? "Ocultar tabla de datos" : "Ver los datos como tabla"}
        </button>
      </figcaption>
      {open && (
        <div className="mt-2 overflow-x-auto">
          <table className="tbl">
            <caption className="sr-only">{label}</caption>
            <thead>
              <tr>
                <th scope="col">Año</th>
                {series.map((s) => (
                  <th key={s.name} scope="col" className="text-right">{s.name} ({valueName})</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {years.map((y) => (
                <tr key={y}>
                  <th scope="row" className="!border-b !border-rule !bg-transparent !px-2 !py-2 text-sm font-normal normal-case tracking-normal text-ink">{y}</th>
                  {series.map((s) => (
                    <td key={s.name} className="num text-right">{fmtInt(s.data[y] ?? 0)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </figure>
  );
}
