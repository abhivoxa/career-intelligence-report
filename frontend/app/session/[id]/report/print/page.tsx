"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import {
  RadarChart,
  Radar,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Tooltip as RechartsTooltip,
} from "recharts";

type Report = any;

const BACKEND_BASE_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";

// ---- Shared helpers / palette (aligned with non-print) ----

const DOMAIN_HEX_COLORS = [
  "#38bdf8", // sky
  "#22c55e", // emerald
  "#a855f7", // violet
  "#f97316", // orange
  "#ec4899", // pink
  "#06b6d4", // cyan
  "#84cc16", // lime
  "#eab308", // amber
];

function getDomainHexColor(index: number): string {
  return DOMAIN_HEX_COLORS[index % DOMAIN_HEX_COLORS.length];
}

function toPercent(score: number | null | undefined): number {
  if (score == null) return 0;
  return Math.max(0, Math.min(100, ((score - 1) / 4) * 100));
}

// SVG sector helper – same core geometry as non-print radial chart
function createArcPath(
  cx: number,
  cy: number,
  innerRadius: number,
  outerRadius: number,
  startAngle: number,
  endAngle: number
): string {
  const startRad = (startAngle * Math.PI) / 180;
  const endRad = (endAngle * Math.PI) / 180;

  const x1 = cx + innerRadius * Math.cos(startRad);
  const y1 = cy + innerRadius * Math.sin(startRad);
  const x2 = cx + outerRadius * Math.cos(startRad);
  const y2 = cy + outerRadius * Math.sin(startRad);
  const x3 = cx + outerRadius * Math.cos(endRad);
  const y3 = cy + outerRadius * Math.sin(endRad);
  const x4 = cx + innerRadius * Math.cos(endRad);
  const y4 = cy + innerRadius * Math.sin(endRad);

  const largeArc = endAngle - startAngle > 180 ? 1 : 0;

  return `
    M ${x1} ${y1}
    L ${x2} ${y2}
    A ${outerRadius} ${outerRadius} 0 ${largeArc} 1 ${x3} ${y3}
    L ${x4} ${y4}
    A ${innerRadius} ${innerRadius} 0 ${largeArc} 0 ${x1} ${y1}
    Z
  `;
}

export default function PrintReportPage() {
  const params = useParams<{ id: string }>();
  const sessionId = params?.id;

  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!sessionId) return;

    const fetchReport = async () => {
      try {
        setLoading(true);
        setError(null);
        const res = await fetch(
          `${BACKEND_BASE_URL}/api/sessions/${sessionId}/report/full`
        );
        if (!res.ok) {
          throw new Error(`Backend returned ${res.status}`);
        }
        const data = await res.json();
        setReport(data);
      } catch (e: any) {
        console.error("Failed to fetch report:", e);
        setError(e?.message ?? "Failed to load report");
      } finally {
        setLoading(false);
      }
    };

    fetchReport();
  }, [sessionId]);

  if (!sessionId) {
    return (
      <main className="min-h-screen bg-white text-black flex items-center justify-center">
        <p className="text-sm text-neutral-700">
          No session id found in URL. Check the link.
        </p>
      </main>
    );
  }

  if (loading) {
    return (
      <main className="min-h-screen bg-white text-black flex items-center justify-center">
        <p className="text-sm text-neutral-700">Preparing printable report…</p>
      </main>
    );
  }

  if (error || !report) {
    return (
      <main className="min-h-screen bg-white text-black flex items-center justify-center">
        <div className="max-w-lg text-center space-y-3">
          <h1 className="text-lg font-semibold">Report unavailable</h1>
          <p className="text-sm text-neutral-600">{error ?? "Unknown error."}</p>
        </div>
      </main>
    );
  }

  const fullName =
    report.profile?.profile_data?.full_name ?? "Leadership Insights";
  const role =
    report.profile?.profile_data?.current_role ?? "Leadership Assessment";
  const assessedDate = report.metadata?.generated_at
    ? new Date(report.metadata.generated_at).toLocaleDateString()
    : "—";

  const domains = report.domains?.domains ?? [];
  const strengthsBackend = report.domains?.top_strength_domains ?? [];
  const gapsBackend = report.domains?.top_gap_domains ?? [];
  const traits = report.psychographics?.traits ?? [];
  const roadmap = report.roadmap ?? {};

  const strengthDomains = strengthsBackend
    .map((s: any) => domains.find((d: any) => d.id === s.id))
    .filter(Boolean);
  const gapDomains = gapsBackend
    .map((g: any) => domains.find((d: any) => d.id === g.id))
    .filter(Boolean);

  return (
    <main className="bg-white text-[#1a1a1a]">
      <div className="mx-auto max-w-5xl p-8 print:p-4 text-[13px] leading-relaxed">
        {/* PAGE 1 – EXECUTIVE SUMMARY */}
        <section className="break-after-page">
          <header className="mb-8 border-b border-neutral-200 pb-4 flex items-baseline justify-between gap-4">
            <div>
              <h1 className="text-2xl font-semibold mb-1">{fullName}</h1>
              <p className="text-sm text-neutral-700">{role}</p>
              <p className="text-xs text-neutral-500">
                Assessed {assessedDate} • Strategic Leadership Intelligence
              </p>
            </div>
            <div className="text-right text-xs text-neutral-500">
              Printable Report
              <br />
              Generated from interactive dashboard
            </div>
          </header>

          <h2 className="text-xl font-semibold mb-3">Leadership Snapshot</h2>
          <p className="mb-8 whitespace-pre-line text-[13px]">
            {report.summary ??
              "This section summarises your overall leadership pattern across domains, traits, and situational judgement."}
          </p>
          {/* Challenges */}
          {report.challenges && (
            <div className="mb-8">
              <h3 className="text-base font-semibold mb-1">
                Your Current Challenges
              </h3>

              {(report.challenges.items ?? []).length === 0 ? (
                <p className="text-[12px] text-neutral-600">No challenges provided.</p>
              ) : (
                <ul className="list-disc ml-6 space-y-1 text-[12px]">
                  {report.challenges.items.map((ch: any, idx: number) => (
                    <li key={idx}>
                      {ch.text}
                      {Array.isArray(ch.tags) && ch.tags.length > 0 && (
                        <div className="ml-4 mt-1 text-[11px] text-neutral-500">
                          Tags: {ch.tags.map((t: string) => t.replace(/_/g, " ")).join(", ")}
                        </div>
                      )}
                    </li>
                  ))}
                </ul>
              )}

              {/* Primary buckets */}
              {(report.challenges.primary_buckets ?? []).length > 0 && (
                <div className="mt-3">
                  <h4 className="font-semibold text-[12px]">Primary Themes</h4>
                  <p className="text-[12px] text-neutral-700">
                    {report.challenges.primary_buckets
                      .map((b: string) => b.replace(/_/g, " "))
                      .join(", ")}
                  </p>
                </div>
              )}

              {/* Macro group focus */}
              {report.domains?.group_focus_order && (
                <div className="mt-4">
                  <h4 className="font-semibold text-[12px]">Priority Leadership Themes</h4>
                  <ul className="ml-6 list-disc text-[12px] text-neutral-700 space-y-1">
                    {report.domains.group_focus_order.map((gid: string, idx: number) => {
                      const g = report.domains.groups?.[gid];
                      if (!g) return null;
                      return (
                        <li key={gid}>
                          {g.name ?? gid} (priority score {g.priority_score?.toFixed(2)})
                        </li>
                      );
                    })}
                  </ul>
                </div>
              )}
            </div>
          )}


          {/* Top Strengths */}
          <div className="mb-6">
            <h3 className="text-base font-semibold mb-2">Key Strengths</h3>
            <div className="grid md:grid-cols-3 gap-4">
              {strengthDomains.slice(0, 3).map((d: any, idx: number) => {
                const narrative: string =
                  (d.narrative as string | undefined) ??
                  "You tend to show reliable strength in this domain.";
                const [firstSentence, ...rest] = narrative.split(/(?<=\.)\s+/);
                const short = [firstSentence, rest[0]].filter(Boolean).join(" ");

                return (
                  <StrengthPrintCard
                    key={d.id ?? idx}
                    index={idx}
                    title={d.name ?? d.id}
                    body={short}
                  />
                );
              })}
            </div>
          </div>

          {/* Development Areas */}
          <div className="mb-8">
            <h3 className="text-base font-semibold mb-2">
              Key Development Areas
            </h3>
            <div className="grid md:grid-cols-3 gap-4">
              {gapDomains.slice(0, 3).map((d: any, idx: number) => {
                const narrative: string =
                  (d.narrative as string | undefined) ??
                  "Closing this gap will likely unlock your next level of impact.";
                const [firstSentence, ...rest] = narrative.split(/(?<=\.)\s+/);
                const short = [firstSentence, rest[0]].filter(Boolean).join(" ");

                return (
                  <DevelopmentPrintCard
                    key={d.id ?? idx}
                    index={idx}
                    title={d.name ?? d.id}
                    body={short}
                  />
                );
              })}
            </div>
          </div>

          {/* 6–12 Month Overview */}
          <div>
            <h3 className="text-base font-semibold mb-2">
              6–12 Month Focus Overview
            </h3>
            <p className="whitespace-pre-line">
              {roadmap.long_term ??
                "Over the next 6–12 months, focus on deepening your signature strengths while deliberately closing one or two critical gaps that unlock the next level of scope."}
            </p>
          </div>
        </section>

        {/* PAGE 2 – DOMAIN PROFILE + RADAR + RADIAL WHEEL */}
        <section className="break-after-page">
          <h2 className="text-xl font-semibold mb-4">
            Leadership Domain Profile
          </h2>
          <p className="text-[12px] text-neutral-600 mb-4">
            The charts below mirror the online report: a domain radar and a
            domain &amp; subdomain radial wheel.
          </p>

          <div className="grid grid-cols-2 gap-6">
            <div className="border border-neutral-200 rounded-lg p-4">
              <h3 className="text-sm font-semibold mb-2">Domain Radar</h3>
              <DomainRadarPrint domains={domains} />
            </div>
            <div className="border border-neutral-200 rounded-lg p-4">
              <h3 className="text-sm font-semibold mb-2">
                Domain &amp; Subdomain Radial Wheel
              </h3>
              <RadialWheelPrint domains={domains} />
            </div>
          </div>
        </section>

        {/* PAGE 3+ – DOMAIN BREAKDOWN + PSYCH + ROADMAP */}
        <section>
          {/* Domain Breakdown */}
          <h2 className="text-xl font-semibold mb-4">Domain Breakdown</h2>
          <p className="text-[12px] text-neutral-600 mb-3">
            Each card reflects the same layout as the interactive report:
            overall domain level, subdomain sliders (no numbers), and tactical
            vs expert behaviours.
          </p>

          <div className="space-y-4 mb-8">
            {domains.map((d: any, idx: number) => (
              <DomainPrintCard key={d.id ?? idx} domain={d} index={idx} />
            ))}
          </div>

          {/* Psychographic Profile */}
          <h2 className="text-xl font-semibold mb-3">Psychographic Profile</h2>
          <div className="grid md:grid-cols-2 gap-4 mb-8 text-[13px]">
            {traits.map((t: any, idx: number) => (
              <TraitPrintCard key={t.id ?? idx} trait={t} />
            ))}
          </div>

          {/* Development Roadmap */}
          <h2 className="text-xl font-semibold mb-3">Development Roadmap</h2>
          <div className="grid md:grid-cols-3 gap-4 text-[13px]">
            <RoadmapPrintCard
              title="0–3 Months"
              subtitle="Quick Wins"
              body={roadmap.short_term}
            />
            <RoadmapPrintCard
              title="3–6 Months"
              subtitle="Build Momentum"
              body={roadmap.mid_term}
            />
            <RoadmapPrintCard
              title="6–12 Months"
              subtitle="Transformation"
              body={roadmap.long_term}
            />
          </div>
        </section>
      </div>
    </main>
  );
}

/* ---------- CHARTS ---------- */

function shortLabel(name: string): string {
  if (!name) return "";
  if (name.length <= 16) return name;
  const words = name.split(" ");
  if (words.length === 1) return name.slice(0, 14) + "…";
  return words.map((w) => w[0]).join("") || name.slice(0, 14) + "…";
}

function DomainRadarPrint({ domains }: { domains: any[] }) {
  if (!domains.length) {
    return (
      <div className="h-64 flex items-center justify-center text-[11px] text-neutral-500">
        Radar will appear once domain scores are available.
      </div>
    );
  }

  const data = domains.map((d: any, index: number) => ({
    name: shortLabel(d.name ?? d.id),
    value: toPercent(d.score),
    score: d.score,
    index,
  }));

  return (
    <div className="flex items-center justify-center h-64">
      <RadarChart outerRadius="70%" width={260} height={260} data={data}>
        <PolarGrid stroke="#e5e7eb" />
        <PolarAngleAxis
          dataKey="name"
          tick={{ fill: "#4b5563", fontSize: 9 }}
        />
        <PolarRadiusAxis tick={false} axisLine={false} domain={[0, 100]} />
        <Radar
          name="Score"
          dataKey="value"
          stroke="#2563eb"
          fill="#2563eb"
          fillOpacity={0.35}
        />
        <RechartsTooltip
          content={({ active, payload }) => {
            if (active && payload && payload.length > 0) {
              const p = payload[0].payload;
              return (
                <div className="bg-white border border-neutral-300 rounded px-2 py-1 text-[11px]">
                  <div className="font-semibold text-neutral-800">
                    {p.name}
                  </div>
                  <div className="text-neutral-600">
                    Score: {p.score?.toFixed(2) ?? "N/A"}
                  </div>
                </div>
              );
            }
            return null;
          }}
        />
      </RadarChart>
    </div>
  );
}

function RadialWheelPrint({ domains }: { domains: any[] }) {
  if (!domains.length) {
    return (
      <div className="h-64 flex items-center justify-center text-[11px] text-neutral-500">
        Radial wheel will appear once subdomain scores are available.
      </div>
    );
  }

  const width = 260;
  const height = 260;
  const centerX = width / 2;
  const centerY = height / 2;
  const innerRadius = 35;
  const maxSubdomainRadius = 90;
  const domainLabelRadius = 100;
  const anglePerDomain = 360 / domains.length;

  return (
    <div className="relative flex items-center justify-center h-64">
      <svg width={width} height={height} className="overflow-visible">
        {/* background rings */}
        {[25, 50, 75, 100].map((p) => (
          <circle
            key={p}
            cx={centerX}
            cy={centerY}
            r={innerRadius + ((maxSubdomainRadius - innerRadius) * p) / 100}
            fill="none"
            stroke="#e5e7eb"
            strokeWidth={0.5}
          />
        ))}

        {domains.map((domain: any, domainIdx: number) => {
          const startAngle = domainIdx * anglePerDomain;
          const endAngle = (domainIdx + 1) * anglePerDomain;
          const domainColor = getDomainHexColor(domainIdx);
          const subdomains: any[] = domain.subdomains ?? [];
          const anglePerSub =
            subdomains.length > 0
              ? anglePerDomain / subdomains.length
              : anglePerDomain;

          return (
            <g key={domain.id ?? domainIdx}>
              {/* domain band */}
              <path
                d={createArcPath(
                  centerX,
                  centerY,
                  domainLabelRadius,
                  domainLabelRadius + 10,
                  startAngle,
                  endAngle
                )}
                fill={domainColor}
                opacity={0.45}
              />

              {/* subdomain spokes */}
              {subdomains.map((sd: any, subIdx: number) => {
                const subStart = startAngle + subIdx * anglePerSub;
                const subEnd = startAngle + (subIdx + 1) * anglePerSub;
                const scorePercent = toPercent(
                  typeof sd.score === "number" ? sd.score : null
                );
                const outerRadius =
                  innerRadius +
                  ((maxSubdomainRadius - innerRadius) * scorePercent) / 100;

                return (
                  <g key={sd.id ?? subIdx}>
                    {/* base wedge */}
                    <path
                      d={createArcPath(
                        centerX,
                        centerY,
                        innerRadius,
                        maxSubdomainRadius,
                        subStart,
                        subEnd - 0.5
                      )}
                      fill={domainColor}
                      opacity={0.08}
                    />
                    {/* filled wedge */}
                    <path
                      d={createArcPath(
                        centerX,
                        centerY,
                        innerRadius,
                        outerRadius,
                        subStart,
                        subEnd - 0.5
                      )}
                      fill={domainColor}
                      opacity={0.55}
                    />
                  </g>
                );
              })}

              {/* radial separator at domain start */}
              <line
                x1={centerX + Math.cos((startAngle * Math.PI) / 180) * innerRadius}
                y1={centerY + Math.sin((startAngle * Math.PI) / 180) * innerRadius}
                x2={centerX + Math.cos((startAngle * Math.PI) / 180) * domainLabelRadius}
                y2={centerY + Math.sin((startAngle * Math.PI) / 180) * domainLabelRadius}
                stroke="#e5e7eb"
                strokeWidth={1}
              />
            </g>
          );
        })}

        {/* center circle */}
        <circle
          cx={centerX}
          cy={centerY}
          r={innerRadius - 4}
          fill="#ffffff"
          stroke="#e5e7eb"
          strokeWidth={1}
        />
      </svg>

      {/* domain labels */}
      <div className="absolute inset-0 pointer-events-none">
        {domains.map((domain: any, idx: number) => {
          const angleDeg = idx * anglePerDomain + anglePerDomain / 2 - 90;
          const angleRad = (angleDeg * Math.PI) / 180;
          const labelRadius = 120;
          const x = centerX + Math.cos(angleRad) * labelRadius;
          const y = centerY + Math.sin(angleRad) * labelRadius;

          // simple 2-line wrap
          const text = domain.name ?? domain.id;
          const words = text.split(" ");
          const mid = Math.ceil(words.length / 2);
          const line1 = words.slice(0, mid).join(" ");
          const line2 = words.slice(mid).join(" ");

          return (
            <div
              key={domain.id ?? idx}
              className="absolute text-center"
              style={{
                left: `${x}px`,
                top: `${y}px`,
                transform: "translate(-50%, -50%)",
                width: "80px",
              }}
            >
              <div className="text-[10px] font-semibold text-neutral-800 leading-tight">
                <div>{line1}</div>
                {line2 && <div>{line2}</div>}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

/* ---------- PRINT CARDS (mirror non-print structures) ---------- */

function StrengthPrintCard({
  index,
  title,
  body,
}: {
  index: number;
  title: string;
  body: string;
}) {
  return (
    <div className="border border-emerald-300 rounded-xl p-3 bg-emerald-50">
      <div className="flex items-center gap-2 mb-2">
        <div className="h-7 w-7 rounded-full bg-emerald-500 text-white text-[12px] flex items-center justify-center font-semibold">
          {index + 1}
        </div>
        <h4 className="text-[13px] font-semibold">{title}</h4>
      </div>
      <p className="text-[12px] text-neutral-800">{body}</p>
    </div>
  );
}

function DevelopmentPrintCard({
  index,
  title,
  body,
}: {
  index: number;
  title: string;
  body: string;
}) {
  return (
    <div className="border border-amber-300 rounded-xl p-3 bg-amber-50">
      <div className="flex items-center gap-2 mb-2">
        <div className="h-7 w-7 rounded-full bg-amber-500 text-white text-[12px] flex items-center justify-center font-semibold">
          {index + 1}
        </div>
        <h4 className="text-[13px] font-semibold">{title}</h4>
      </div>
      <p className="text-[12px] text-neutral-800">{body}</p>
    </div>
  );
}

/* --- Domain Breakdown --- */

const DOMAIN_TW_COLORS = [
  "bg-sky-500",
  "bg-emerald-500",
  "bg-violet-500",
  "bg-amber-500",
  "bg-pink-500",
  "bg-cyan-500",
  "bg-lime-500",
  "bg-fuchsia-500",
];

function classFromIdx(idx: number) {
  return DOMAIN_TW_COLORS[idx % DOMAIN_TW_COLORS.length];
}

function DomainPrintCard({ domain, index }: { domain: any; index: number }) {
  const colorClass = classFromIdx(index);

  const classification =
    domain.classification === "strength"
      ? "Expert"
      : domain.classification === "priority_gap"
      ? "Developing"
      : "Tactical";

  const behaviours = domain.behaviours ?? {};
  const tactical = behaviours.tactical ?? behaviours.tactical_examples ?? [];
  const expert = behaviours.expert ?? behaviours.expert_examples ?? [];

  const subs = domain.subdomains ?? [];
  const domainPercent = Math.round(toPercent(domain.score ?? null));

  const normaliseArray = (val: any): string[] =>
    Array.isArray(val) ? val : val ? [String(val)] : [];

  return (
    <div className="border border-neutral-200 rounded-lg p-4">
      <div className="grid md:grid-cols-[2.2fr,1.4fr,1.4fr] gap-4 md:gap-0 md:divide-x md:divide-neutral-200">
        {/* Left: domain + subs */}
        <div className="pr-0 md:pr-4 space-y-3">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h3 className="text-[14px] font-semibold">
                {domain.name ?? domain.id}
              </h3>
              <p className="text-[11px] text-neutral-600 mt-1">
                Bars indicate relative strength of behaviour. Numeric scores are
                hidden in line with the online report.
              </p>
            </div>
            <div className="text-right">
              <div className="text-[10px] uppercase tracking-wide text-neutral-500">
                Score
              </div>
              <div className="text-xl font-semibold text-sky-700">
                {Number.isFinite(domainPercent) ? domainPercent : "—"}
              </div>
              <span className="inline-flex items-center mt-1 rounded-full border border-neutral-300 px-2.5 py-1 text-[10px] font-medium text-neutral-800">
                <span
                  className={`inline-block h-2 w-2 rounded-full mr-1.5 ${colorClass}`}
                />
                {classification}
              </span>
            </div>
          </div>

          <div className="space-y-1.5">
            {subs.map((sd: any, idx: number) => {
              const fillPct = toPercent(
                typeof sd.score === "number" ? sd.score : null
              );
              return (
                <div key={sd.id ?? idx}>
                  <div className="text-[11px] text-neutral-800 mb-0.5">
                    {sd.name ?? sd.id}
                  </div>
                  <div className="h-2 rounded-full bg-neutral-200 overflow-hidden">
                    <div
                      className={`h-full rounded-full ${colorClass}`}
                      style={{ width: `${fillPct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Middle: tactical */}
        <div className="pt-3 md:pt-0 md:px-4">
          <div className="text-[11px] uppercase tracking-wide text-neutral-600 font-semibold mb-2">
            Tactical
          </div>
          <ul className="space-y-1.5 text-[12px] text-neutral-800">
            {normaliseArray(tactical).length === 0 ? (
              <li className="text-neutral-500">
                Tactical behaviours for this domain will be added soon.
              </li>
            ) : (
              normaliseArray(tactical).map((t, i) => (
                <li key={i} className="flex gap-1.5">
                  <span className="mt-[6px] h-1.5 w-1.5 rounded-full bg-neutral-500" />
                  <span>{t}</span>
                </li>
              ))
            )}
          </ul>
        </div>

        {/* Right: expert */}
        <div className="pt-3 md:pt-0 md:pl-4">
          <div className="text-[11px] uppercase tracking-wide text-neutral-600 font-semibold mb-2">
            Expert
          </div>
          <ul className="space-y-1.5 text-[12px] text-neutral-800">
            {normaliseArray(expert).length === 0 ? (
              <li className="text-neutral-500">
                Expert behaviours for this domain will be added soon.
              </li>
            ) : (
              normaliseArray(expert).map((t, i) => (
                <li key={i} className="flex gap-1.5">
                  <span className="mt-[6px] h-1.5 w-1.5 rounded-full bg-neutral-500" />
                  <span>{t}</span>
                </li>
              ))
            )}
          </ul>
        </div>
      </div>
    </div>
  );
}

/* --- Traits --- */

function describeTrait(trait: any): string {
  const id = (trait.id ?? "").toString();
  const level = trait.level ?? "balanced";

  if (id === "learning_agility") {
    if (level === "high") {
      return "You actively seek new ideas and adapt quickly when the context shifts.";
    }
    if (level === "caution") {
      return "You may prefer familiar approaches, which can slow you down in fast-changing environments.";
    }
    return "You balance learning new things with refining what already works.";
  }

  if (id === "risk_tolerance") {
    if (level === "high") {
      return "You are comfortable taking calculated risks when the upside is meaningful.";
    }
    if (level === "caution") {
      return "You tend to favour safety and predictability, which reduces downside but can slow bold bets.";
    }
    return "You weigh risk and reward carefully before committing.";
  }

  if (id === "action_orientation") {
    if (level === "high") {
      return "You like to move quickly from idea to execution and learn by doing.";
    }
    if (level === "caution") {
      return "You may over-analyse or wait for perfect information before acting.";
    }
    return "You can switch between reflection and decisive action as needed.";
  }

  if (id === "collaborative_style") {
    if (level === "high") {
      return "You invest in relationships and tend to create high-trust, collaborative environments.";
    }
    if (level === "caution") {
      return "You may lean more on individual execution, which can limit buy-in or shared ownership.";
    }
    return "You collaborate when it matters, without becoming dependent on consensus.";
  }

  if (level === "high") {
    return "This tendency shows up strongly in how you lead day to day.";
  }
  if (level === "caution") {
    return "This is an area where your default style can sometimes create friction.";
  }
  return "This tendency looks broadly balanced in your profile.";
}

function TraitPrintCard({ trait }: { trait: any }) {
  const level = trait.level ?? "balanced";
  const label =
    level === "high"
      ? "High"
      : level === "caution"
      ? "Low / Caution"
      : "Balanced";

  const bandColor =
    level === "high"
      ? "bg-emerald-500"
      : level === "caution"
      ? "bg-amber-500"
      : "bg-sky-500";

  const bandBg =
    level === "high"
      ? "bg-emerald-50"
      : level === "caution"
      ? "bg-amber-50"
      : "bg-sky-50";

  const description: string = trait.description || describeTrait(trait);

  return (
    <div className="border border-neutral-200 rounded-lg p-3">
      <div className="flex items-center justify-between mb-1.5">
        <div className="font-semibold text-[13px]">
          {trait.name ?? trait.id}
        </div>
        <span
          className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-[10px] font-medium ${bandBg} text-neutral-800`}
        >
          <span className={`h-2 w-2 rounded-full mr-1 ${bandColor}`} />
          {label}
        </span>
      </div>
      <p className="text-[12px] text-neutral-800">{description}</p>
    </div>
  );
}

/* --- Roadmap --- */

function splitIntoBullets(body?: string | null): string[] {
  if (!body) return [];
  const lines = body
    .split(/\n+/)
    .map((l) => l.trim())
    .filter(Boolean);

  if (lines.every((l) => l.startsWith("- ") || l.startsWith("• "))) {
    return lines.map((l) => l.replace(/^[-•]\s*/, ""));
  }

  return body
    .split(/(?<=\.)\s+/)
    .map((s) => s.trim())
    .filter((s) => s.length > 0);
}

function RoadmapPrintCard({
  title,
  subtitle,
  body,
}: {
  title: string;
  subtitle: string;
  body?: string | null;
}) {
  const bullets = splitIntoBullets(body);

  return (
    <div className="border border-neutral-200 rounded-lg p-3">
      <div className="mb-1">
        <div className="text-[11px] uppercase tracking-wide text-neutral-500">
          {title}
        </div>
        <div className="text-[13px] font-semibold text-neutral-900">
          {subtitle}
        </div>
      </div>
      <ul className="list-disc list-inside space-y-1 text-[12px]">
        {bullets.length === 0 ? (
          <li>
            Actions for this time horizon will be generated once the full
            assessment is complete.
          </li>
        ) : (
          bullets.map((b, i) => <li key={i}>{b}</li>)
        )}
      </ul>
    </div>
  );
}
