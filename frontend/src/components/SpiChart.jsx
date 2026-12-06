import {
  ResponsiveContainer,
  ComposedChart,
  Bar,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ReferenceLine,
} from "recharts";

export default function SpiChart({ series, stationName }) {
  if (!series || series.length === 0) {
    return <p className="muted-text">No hay serie climatológica disponible para esta estación.</p>;
  }

  return (
    <div className="chart-wrapper">
      <div className="panel-header">
        <h3>Evolución Mensual de Precipitación e Índice SPI (OMM) – {stationName}</h3>
        <span className="badge-neutral">2015–2025</span>
      </div>
      <ResponsiveContainer width="100%" height={300}>
        <ComposedChart data={series} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="month_start" tick={{ fontSize: 11 }} minTickGap={28} />
          <YAxis
            yAxisId="left"
            label={{ value: "Lluvia (mm)", angle: -90, position: "insideLeft", fontSize: 11 }}
            tick={{ fontSize: 11 }}
          />
          <YAxis
            yAxisId="right"
            orientation="right"
            domain={[-3.2, 3.2]}
            label={{ value: "Índice SPI", angle: 90, position: "insideRight", fontSize: 11 }}
            tick={{ fontSize: 11 }}
          />
          <Tooltip />
          <Legend />
          <ReferenceLine yAxisId="right" y={1.5} stroke="#2563eb" strokeDasharray="4 4" />
          <ReferenceLine yAxisId="right" y={-1.5} stroke="#dc2626" strokeDasharray="4 4" />
          <ReferenceLine yAxisId="right" y={0} stroke="#64748b" />
          <Bar
            yAxisId="left"
            dataKey="precip_sum_mm"
            name="Precipitación Mensual (mm)"
            fill="#93c5fd"
            barSize={10}
          />
          <Line
            yAxisId="right"
            type="monotone"
            dataKey="spi_3"
            name="SPI-3 (Corto Plazo)"
            stroke="#1d4ed8"
            strokeWidth={2}
            dot={false}
          />
          <Line
            yAxisId="right"
            type="monotone"
            dataKey="spi_12"
            name="SPI-12 (Hidrológico)"
            stroke="#d97706"
            strokeWidth={1.8}
            dot={false}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}