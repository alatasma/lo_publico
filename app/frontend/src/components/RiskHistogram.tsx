"use client";

import Chart from "@/components/Chart";
import type { RiskBin } from "@/lib/types";

/** Histograma de la intensidad de señales (IRC). Barras apiladas: fiabilidad baja / media. Sin colores de alarma. */
export default function RiskHistogram({ bins }: { bins: RiskBin[] }) {
  const cats = bins.map((b) => (b.to === 100 ? `${b.from}–100` : `${b.from}–${b.to}`));
  const option = {
    grid: { left: 56, right: 16, top: 36, bottom: 40 },
    legend: { top: 0, left: 0, itemWidth: 12, itemHeight: 12 },
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, valueFormatter: (v: number) => v.toLocaleString("es-ES") },
    xAxis: { type: "category", data: cats, name: "IRC", nameLocation: "middle", nameGap: 28, axisTick: { show: false } },
    yAxis: { type: "value", axisLabel: { formatter: (v: number) => v.toLocaleString("es-ES") }, splitLine: { lineStyle: { color: "#e6e0d4" } } },
    series: [
      { name: "Fiabilidad media", type: "bar", stack: "f", data: bins.map((b) => b.n - b.n_low_reliability), color: "#0b5d4b" },
      { name: "Fiabilidad baja (pocos datos)", type: "bar", stack: "f", data: bins.map((b) => b.n_low_reliability), color: "#9bb8ad" },
    ],
  };
  return <Chart option={option} height={300} label="Histograma del Índice de Riesgo en la Contratación por tramos de 10 puntos; la tabla siguiente contiene los mismos datos" />;
}
