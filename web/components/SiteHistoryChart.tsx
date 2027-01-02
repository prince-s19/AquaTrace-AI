"use client";

import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ResultRecord } from "@/lib/types";

interface SiteHistoryChartProps {
  siteName: string;
  records: ResultRecord[];
}

export function SiteHistoryChart({ siteName, records }: SiteHistoryChartProps) {
  const data = records.map((r) => ({
    date: r.date,
    score: r.score,
    band:
      r.interval_low !== null && r.interval_high !== null
        ? [r.interval_low, r.interval_high]
        : null,
  }));

  return (
    <div
      style={{ width: "100%", height: 280 }}
      role="img"
      aria-label={`Monthly relative proxy risk score and 90 percent conformal interval chart for ${siteName} in 2025. Complete values are listed in the table below.`}
    >
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={data} margin={{ top: 12, right: 20, bottom: 8, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#d5e1e7" />
          <XAxis dataKey="date" tick={{ fill: "#354c5c", fontSize: 12 }} />
          <YAxis
            domain={[0, "auto"]}
            tick={{ fill: "#354c5c", fontSize: 12 }}
            tickFormatter={(v: number) => v.toFixed(2)}
          />
          <Tooltip
            formatter={(value: unknown, name?: string | number) => {
              const label = String(name ?? "");
              if (Array.isArray(value)) {
                return [`${Number(value[0]).toFixed(3)} to ${Number(value[1]).toFixed(3)}`, "90% interval"];
              }
              return [value === null ? "Unscored" : Number(value).toFixed(3), label === "score" ? "Relative proxy score" : label];
            }}
          />
          <Area
            type="monotone"
            dataKey="band"
            name="90% interval"
            fill="#ff6b6b"
            fillOpacity={0.14}
            stroke="none"
            connectNulls={false}
          />
          <Line
            type="monotone"
            dataKey="score"
            name="score"
            stroke="#a62626"
            strokeWidth={2.5}
            dot={{ r: 3.5, fill: "#a62626" }}
            connectNulls={false}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
