"use client";
import { reportTheme } from "./reportTheme";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import {
  RadarChart,
  Radar,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
  Cell,
} from "recharts";

type Report = any;

const BACKEND_BASE_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";

const PAGE_SECTIONS = [
  { id: "page-1-executive-snapshot", label: "1. Executive Snapshot" },
  { id: "page-2-domains", label: "2. Domains Overview" },
  { id: "page-3-style", label: "3. Style & Psychographics" },
  { id: "page-4-readiness", label: "4. Role Readiness & Roadmap" },
  { id: "page-5-library", label: "5. Development Library" },
];

/**
 * Central theme config: tweak FONT / COLOR here to globally change look & feel.
 */
const THEME = {
  font: {
    badge: "text-[13px]",
    xs: "text-[13px]",
    sm: "text-[15px]",
    base: "text-[17px]",
    lg: "text-[21px]",
    xl: "text-[26px]",
    xxl: "text-[32px]",
  },
  color: {
    pageBg: "bg-[#020617]",
    pageText: "text-slate-50",
    muted: "text-slate-300",
    softer: "text-slate-400",
    borderSoft: "border-white/10",
    cardBg: "bg-[#020617]",
    cardBgAlt: "bg-[#020617]",
  },
};

// Shared domain palette (used in legacy charts)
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

type ArchetypeVisual = {
  icon: string;
  bgClass: string;
  accentClass: string;
};

export default function SessionReportPage() {
  const params = useParams<{ id: string }>();
  const sessionId = params?.id;

  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const [selectedDomainIndex, setSelectedDomainIndex] = useState<number | null>(
    null
  );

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
      <main
        className={`min-h-screen ${THEME.color.pageBg} ${THEME.color.pageText} flex items-center justify-center`}
      >
        <p className={`${THEME.font.base} ${THEME.color.muted}`}>
          No session id found in URL. Check the link.
        </p>
      </main>
    );
  }

  if (loading) {
    return (
      <main
        className={`min-h-screen ${THEME.color.pageBg} ${THEME.color.pageText} flex items-center justify-center`}
      >
        <p className={`${THEME.font.base} ${THEME.color.muted}`}>
          Loading report…
        </p>
      </main>
    );
  }

  if (error || !report) {
    return (
      <main
        className={`min-h-screen ${THEME.color.pageBg} ${THEME.color.pageText} flex items-center justify-center`}
      >
        <div className="max-w-lg text-center space-y-3">
          <h1 className={`${THEME.font.xl} font-semibold`}>
            Report unavailable
          </h1>
          <p className={`${THEME.font.base} ${THEME.color.softer}`}>
            {error ?? "Unknown error."}
          </p>
        </div>
      </main>
    );
  }

  const domains = report.domains?.domains ?? [];

  // Backend is the single source of truth for top strengths / gaps
  const strengths = report.domains?.top_strength_domains ?? [];
  const gaps = report.domains?.top_gap_domains ?? [];

  const strengthDomains = strengths
    .map((s: any) => domains.find((d: any) => d.id === s.id))
    .filter(Boolean);

  const gapDomains = gaps
    .map((g: any) => domains.find((d: any) => d.id === g.id))
    .filter(Boolean);

  const traits = report.psychographics?.traits ?? [];
  const psychMap = report.psychographics?.map ?? null;
  const behavioralSignature: string | null =
    report.psychographics?.patterns ?? null;

  const roadmap = report.roadmap ?? {};
  const archetype = report.archetype ?? {};
  const leaderTwin = archetype.leader_twin ?? null;
  const coachingHighlights = report.coaching_highlights ?? null;

  const roadmapStructure = roadmap.structure ?? null;
  const trajectorySummary: string | null = roadmap.trajectory_summary ?? null;
  const priorities: any[] = roadmap.priorities_ranked ?? [];
  const horizons = roadmap.horizons ?? {};
  const microActionBank: any[] = roadmap.micro_action_bank ?? [];
  const futureIdentity: string | null = roadmap.future_identity ?? null;

  const patternInsights = roadmap.pattern_insights ?? {};
  const strengthLevers = patternInsights.strength_levers ?? [];
  const antiPatterns = patternInsights.anti_patterns ?? [];

  const archetypeVisual = archetype?.visual ?? {};
  const archetypeIcon = archetypeVisual.icon ?? "✨";
  const archetypeBgClass = archetypeVisual.bg_class ?? "bg-slate-600/30";
  const archetypeAccentClass = archetypeVisual.accent_class ?? "text-slate-200";

  const fullName =
    report.profile?.profile_data?.full_name ?? "Leadership Insights";
  const role =
    report.profile?.profile_data?.current_role ?? "Leadership Assessment";
  const assessedDate = report.metadata?.generated_at
    ? new Date(report.metadata.generated_at).toLocaleDateString()
    : "—";

  const readiness = report.role_readiness ?? null;

  return (
    <main
      className={`min-h-screen ${THEME.color.pageBg} ${THEME.color.pageText}`}
    >
      {/* Sticky translucent header */}
      <div className="sticky top-0 z-30 border-b border-slate-800 bg-[#050816]/85 backdrop-blur">
        <div className="mx-auto max-w-6xl px-4 py-4 flex items-center justify-between gap-4">
          <div className="min-w-0">
            <h1
              className={`truncate font-semibold ${THEME.font.lg} md:${THEME.font.xl}`}
            >
              {fullName}
            </h1>
            <p
              className={`truncate ${THEME.font.sm} ${THEME.color.softer} md:${THEME.font.base}`}
            >
              {role} • Assessed {assessedDate}
            </p>
          </div>
          <div className="flex items-center gap-3">
            <span
              className={`hidden md:inline ${THEME.font.sm} ${THEME.color.softer}`}
            >
              Strategic Leadership Intelligence
            </span>
            <a
              href={`/session/${sessionId}/report/print`}
              className="inline-flex items-center gap-2 rounded-full border border-slate-600/70 bg-slate-900/60 px-4 py-2 text-sm font-medium text-slate-50 hover:bg-slate-800/90 transition"
            >
              <span className="text-lg">🖨️</span>
              <span>Print / PDF</span>
            </a>
          </div>
        </div>
      </div>

      {/* Floating vertical navigation */}
      <PageSectionNav />

      {/* Main content (5-page layout) */}
      <div className="mx-auto max-w-6xl px-4 pb-16 pt-8 space-y-12">
        {/* PAGE 1 — Executive Snapshot */}
        <section
          id="page-1-executive-snapshot"
          className="scroll-mt-24 space-y-8"
        >
          {/* Title + hook */}
          <div>
            <h2 className={`font-semibold tracking-tight ${THEME.font.xxl}`}>
              Executive Snapshot
            </h2>
            <p className={`${THEME.font.base} ${THEME.color.muted}`}>
              A fast, high-level view of how you currently show up as a leader —
              across identity, priorities, and core domains.
            </p>
          </div>

          {/* Executive summary card */}
          <div className="rounded-2xl bg-gradient-to-br from-[#162035] via-[#141b2c] to-[#121826] p-8 md:p-10 shadow-xl border border-white/5">
            <p
              className={`${THEME.font.base} md:${THEME.font.lg} leading-relaxed text-slate-100 whitespace-pre-line`}
            >
              {report.summary ??
                `This section summarises how you tend to lead day to day, based on your responses across the different domains, trait patterns, and situational judgement scenarios.`}
            </p>
          </div>

          {/* Identity: Archetype & Leader Twin */}
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Archetype */}
            <div className="rounded-2xl bg-gradient-to-br from-[#132033] via-[#101827] to-[#0f172a] p-6 md:p-8 border border-white/8 shadow-lg flex flex-col gap-4">
              <div className="flex items-center gap-4">
                <div
                  className={`h-11 w-11 rounded-2xl flex items-center justify-center text-2xl ${archetypeBgClass}`}
                >
                  <span className={archetypeAccentClass}>{archetypeIcon}</span>
                </div>
                <div>
                  <h3
                    className={`uppercase tracking-wide text-sky-300 ${THEME.font.sm} font-semibold`}
                  >
                    Your Archetype
                  </h3>
                  <p
                    className={`${THEME.font.lg} md:${THEME.font.xl} font-semibold text-slate-50`}
                  >
                    {archetype.name ?? "Archetype in progress"}
                  </p>
                </div>
              </div>

              {archetype.description && (
                <p className={`${THEME.font.base} ${THEME.color.muted}`}>
                  {archetype.description}
                </p>
              )}
              {Array.isArray(archetype.bullets) &&
                archetype.bullets.length > 0 && (
                  <ul
                    className={`mt-1 space-y-2 ${THEME.font.base} text-slate-200`}
                  >
                    {archetype.bullets.map((b: string, idx: number) => (
                      <li key={idx} className="flex gap-2">
                        <span className="mt-2 inline-block h-1.5 w-1.5 rounded-full bg-sky-400" />
                        <span>{b}</span>
                      </li>
                    ))}
                  </ul>
                )}
            </div>

            {/* Leader Twin */}
            <div className="rounded-2xl bg-gradient-to-br from-[#142032] via-[#101827] to-[#0f172a] p-6 md:p-8 border border-white/8 shadow-lg flex flex-col gap-4">
              <div className="flex items-center gap-4">
                <div className="h-11 w-11 rounded-2xl bg-indigo-500/20 flex items-center justify-center text-2xl">
                  👤
                </div>
                <div>
                  <h3
                    className={`uppercase tracking-wide text-indigo-300 ${THEME.font.sm} font-semibold`}
                  >
                    Your Leader Twin
                  </h3>
                  <p
                    className={`${THEME.font.lg} md:${THEME.font.xl} font-semibold text-slate-50`}
                  >
                    {leaderTwin?.name ?? "Twin still being mapped"}
                  </p>
                  {leaderTwin?.role && (
                    <p className={`${THEME.font.sm} ${THEME.color.softer}`}>
                      {leaderTwin.role}
                    </p>
                  )}
                </div>
              </div>

              {Array.isArray(leaderTwin?.bullets) &&
                leaderTwin.bullets.length > 0 && (
                  <ul
                    className={`mt-2 space-y-2 ${THEME.font.base} text-slate-200`}
                  >
                    {leaderTwin.bullets.map((b: string, idx: number) => (
                      <li key={idx} className="flex gap-2">
                        <span className="mt-2 inline-block h-1.5 w-1.5 rounded-full bg-indigo-400" />
                        <span>{b}</span>
                      </li>
                    ))}
                  </ul>
                )}
            </div>
          </div>

          {/* Top 3 leadership priorities */}
          {priorities.length > 0 && (
            <div className="space-y-3">
              <h3 className={`font-semibold ${THEME.font.lg}`}>
                Top Leadership Priorities
              </h3>
              <div className="grid gap-4 md:grid-cols-3">
                {priorities.slice(0, 3).map((p: any, idx: number) => (
                  <PriorityCard
                    key={p.cluster_id ?? idx}
                    rank={p.rank ?? idx + 1}
                    title={p.label ?? p.cluster_id}
                    rationale={
                      p.rationale ??
                      "This area offers strong leverage on your impact if you improve it in the next 6–12 months."
                    }
                  />
                ))}
              </div>
            </div>
          )}

          {/* Domain snapshot: 8 horizontal bars */}
          <DomainsBarSnapshot domains={domains} />
        </section>

        {/* PAGE 2 — Domain Overview */}
        <section id="page-2-domains" className="scroll-mt-24 space-y-6">
          <div>
            <h2 className={`font-semibold ${THEME.font.xl}`}>
              Domain Overview
            </h2>
            <p className={`${THEME.font.sm} ${THEME.color.softer}`}>
              Eight core leadership domains, with strengths and focus areas
              clearly tagged — plus what that means for how you lead.
            </p>
          </div>

          {/* Domain cards: header + subdomain micro-bars + SJT insight + implication */}
          <div className="grid md:grid-cols-2 gap-5">
            {domains.map((d: any, idx: number) => (
              <DomainOverviewCard key={d.id ?? idx} domain={d} index={idx} />
            ))}
          </div>

          {/* Top Strengths & Development Areas */}
          <div className="space-y-5">
            <h3 className={`font-semibold ${THEME.font.xl}`}>
              Top Strengths & Development Areas
            </h3>

            <div className="grid gap-5 lg:grid-cols-3">
              {strengthDomains.slice(0, 3).map((full: any, idx: number) => {
                const narrative: string =
                  (full.narrative as string | undefined) ??
                  "You tend to show reliable strength in this domain.";
                const [firstSentence, ...rest] = narrative.split(
                  /(?<=\.)\s+/
                );
                const short = [firstSentence, rest[0]].filter(Boolean).join(" ");

                return (
                  <StrengthCard
                    key={full.id ?? idx}
                    index={idx}
                    title={full.name ?? full.id}
                    body={short}
                  />
                );
              })}
            </div>

            <div className="grid gap-5 lg:grid-cols-3">
              {gapDomains.slice(0, 3).map((full: any, idx: number) => {
                const narrative: string =
                  (full.narrative as string | undefined) ??
                  "Closing this gap will likely unlock your next level of impact.";
                const [firstSentence, ...rest] = narrative.split(
                  /(?<=\.)\s+/
                );
                const short = [firstSentence, rest[0]].filter(Boolean).join(" ");

                return (
                  <DevelopmentCard
                    key={full.id ?? idx}
                    index={idx}
                    title={full.name ?? full.id}
                    body={short}
                  />
                );
              })}
            </div>

            {coachingHighlights?.full_text && (
              <div className="rounded-2xl bg-[#0F172A] border border-white/5 p-6">
                <h3 className={`mb-3 font-semibold ${THEME.font.base}`}>
                  Coaching Highlights
                </h3>
                <p
                  className={`whitespace-pre-line ${THEME.font.base} text-slate-200`}
                >
                  {coachingHighlights.full_text}
                </p>
              </div>
            )}
          </div>
        </section>

        {/* PAGE 3 — Leadership Style & Psychographics */}
        <section id="page-3-style" className="scroll-mt-24 space-y-6">
          <div>
            <h2 className={`font-semibold ${THEME.font.xl}`}>
              Leadership Style & Psychographics
            </h2>
            <p className={`${THEME.font.sm} ${THEME.color.softer}`}>
              How you tend to move, decide, and collaborate — beyond raw scores.
            </p>
          </div>

          {/* Psychographic bars */}
          <div className="grid gap-5 md:grid-cols-2">
            {traits.map((t: any, idx: number) => (
              <TraitCard key={t.id ?? idx} trait={t} />
            ))}
          </div>

          {/* Decision vs Change map */}
          {psychMap && psychMap.axes && psychMap.quadrant && (
            <DecisionChangeMap psychMap={psychMap} />
          )}

          {/* Behavioural signature paragraph */}
          <div className="rounded-2xl bg-slate-900/80 border border-slate-800/80 p-5 md:p-6">
            <h3 className={`${THEME.font.base} font-semibold text-slate-50 mb-2`}>
              Behavioral Signature
            </h3>
            <p className={`${THEME.font.sm} text-slate-200 leading-relaxed`}>
              {behavioralSignature ??
                "You tend to make measured decisions and stay composed under pressure, which builds trust. Your next level of impact will come from using that steadiness to move faster on high-leverage decisions and earlier alignment conversations when stakes are high."}
            </p>
          </div>
        </section>

        {/* PAGE 4 — Role Readiness & Roadmap */}
        <section id="page-4-readiness" className="scroll-mt-24 space-y-6">
          <div>
            <h2 className={`font-semibold ${THEME.font.xl}`}>
              Aspired Role Readiness & Roadmap
            </h2>
            <p className={`${THEME.font.sm} ${THEME.color.softer}`}>
              How close you are to your next role, what’s missing, and how to
              move over the next 12–18 months.
            </p>
          </div>

          {/* Role readiness table (if backend provides it) */}
          {readiness && readiness.rows && (
            <div className="rounded-2xl bg-slate-900/80 border border-slate-800/80 p-5 md:p-6 space-y-3">
              <h3 className={`${THEME.font.base} font-semibold text-slate-50`}>
                Fit vs Target for Your Next Role
              </h3>
              <div className="overflow-x-auto">
                <table className="min-w-full text-xs md:text-sm text-left border-collapse">
                  <thead>
                    <tr className="text-slate-300">
                      <th className="py-2 pr-4 font-medium">Domain</th>
                      <th className="py-2 pr-4 font-medium">Your Score</th>
                      <th className="py-2 pr-4 font-medium">Target</th>
                      <th className="py-2 pr-4 font-medium">Fit</th>
                    </tr>
                  </thead>
                  <tbody>
                    {readiness.rows.map((row: any, idx: number) => (
                      <tr
                        key={idx}
                        className="border-t border-slate-800/80 text-slate-100"
                      >
                        <td className="py-2 pr-4">{row.label}</td>
                        <td className="py-2 pr-4 tabular-nums">
                          {row.score?.toFixed
                            ? row.score.toFixed(1)
                            : row.score ?? "—"}
                        </td>
                        <td className="py-2 pr-4 tabular-nums">
                          {row.target?.toFixed
                            ? row.target.toFixed(1)
                            : row.target ?? "—"}
                        </td>
                        <td className="py-2 pr-4">
                          <span
                            className={`
                    inline-flex text-[11px] px-2 py-0.5 rounded-full
                    ${
                      row.fit === "fit"
                        ? "bg-emerald-500/10 text-emerald-300 border border-emerald-500/40"
                        : row.fit === "close"
                        ? "bg-sky-500/10 text-sky-300 border border-sky-500/40"
                        : "bg-amber-500/10 text-amber-300 border border-amber-500/40"
                    }
                  `}
                          >
                            {row.fit === "fit"
                              ? "Fit"
                              : row.fit === "close"
                              ? "Close"
                              : "Gap"}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {readiness.summary && (
                <p className={`${THEME.font.sm} text-slate-200`}>
                  {readiness.summary}
                </p>
              )}
            </div>
          )}

          {/* Challenges + Group focus (moved from top) */}
          {report.challenges && (
            <section className="space-y-4">
              <h3 className={`font-semibold ${THEME.font.lg}`}>
                Your Current Challenges & Themes
              </h3>

              {/* Raw challenges */}
              <div className="space-y-3">
                {(report.challenges.items ?? []).length === 0 ? (
                  <p className={`${THEME.font.sm} ${THEME.color.softer}`}>
                    No challenges were provided.
                  </p>
                ) : (
                  (report.challenges.items ?? []).map(
                    (ch: any, idx: number) => (
                      <div
                        key={ch.id ?? idx}
                        className="rounded-xl bg-[#0F172A] border border-white/5 p-4"
                      >
                        <p className={`${THEME.font.base} text-slate-100`}>
                          {ch.text}
                        </p>

                        {/* Tags */}
                        {Array.isArray(ch.tags) && ch.tags.length > 0 && (
                          <div className="flex gap-2 mt-2 flex-wrap">
                            {ch.tags.map((t: string) => (
                              <span
                                key={t}
                                className="text-xs px-2 py-1 rounded-full bg-sky-500/20 text-sky-300 border border-sky-500/30"
                              >
                                {t.replace(/_/g, " ")}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    )
                  )
                )}
              </div>

              {/* Group priority overview */}
              <div className="mt-2 space-y-2">
                <p className={`${THEME.font.sm} ${THEME.color.muted}`}>
                  These themes influence how your roadmap is prioritised.
                </p>

                {(report.challenges.primary_buckets ?? []).length > 0 && (
                  <div className="flex gap-2 flex-wrap mt-2">
                    {report.challenges.primary_buckets.map(
                      (bucket: string) => (
                        <span
                          key={bucket}
                          className="text-xs px-3 py-1.5 rounded-full bg-indigo-500/20 text-indigo-300 border border-indigo-500/30"
                        >
                          {bucket.replace(/_/g, " ")}
                        </span>
                      )
                    )}
                  </div>
                )}
              </div>

              {/* Macro group focus */}
              {report.domains?.group_focus_order && (
                <div className="mt-4 space-y-2">
                  <h4 className={`font-semibold ${THEME.font.base}`}>
                    Priority Leadership Themes (auto-computed)
                  </h4>

                  <div className="flex flex-wrap gap-3">
                    {report.domains.group_focus_order.map(
                      (gid: string, idx: number) => {
                        const g = report.domains.groups?.[gid];
                        if (!g) return null;
                        return (
                          <div
                            key={gid}
                            className="rounded-xl bg-[#0B1220] border border-white/10 p-3"
                          >
                            <div className="text-slate-200 font-semibold">
                              {g.name ?? gid}
                            </div>
                            <div className="text-xs text-slate-400 mt-1">
                              Priority Score:{" "}
                              {(g.priority_score ?? 0).toFixed(2)}
                            </div>
                            <div className="text-xs text-slate-400">
                              Challenge Weight: {g.challenge_weight ?? 0}
                            </div>
                          </div>
                        );
                      }
                    )}
                  </div>
                </div>
              )}
            </section>
          )}

          {/* Development Roadmap */}
          <section className="space-y-6">
            <h3 className={`font-semibold ${THEME.font.lg}`}>
              Your 12–18 Month Development Roadmap
            </h3>
            <p className={`${THEME.font.sm} ${THEME.color.softer}`}>
              This plan combines your strengths, gaps, and current challenges
              into a focused, time-phased roadmap. Use it as a living document,
              not a rigid checklist.
            </p>

            {/* 1) Trajectory summary */}
            {trajectorySummary && (
              <div className="rounded-2xl bg-[#020617] border border-white/8 p-6 md:p-7 shadow-lg">
                <h4 className={`mb-2 font-semibold ${THEME.font.base}`}>
                  Big Picture Trajectory
                </h4>
                <p
                  className={`${THEME.font.base} text-slate-200 whitespace-pre-line`}
                >
                  {trajectorySummary}
                </p>
              </div>
            )}

            {/* 2) Top priorities row (already shown page 1, but here as context is ok) */}
            {priorities.length > 0 && (
              <div className="space-y-3">
                <h4 className={`font-semibold ${THEME.font.base}`}>
                  Priority Focus Areas
                </h4>
                <div className="grid gap-4 md:grid-cols-3">
                  {priorities.slice(0, 3).map((p: any, idx: number) => (
                    <PriorityCard
                      key={p.cluster_id ?? idx}
                      rank={p.rank ?? idx + 1}
                      title={p.label ?? p.cluster_id}
                      rationale={
                        p.rationale ??
                        "This area offers strong leverage on your impact if you improve it in the next 6–12 months."
                      }
                    />
                  ))}
                </div>
              </div>
            )}

            {/* 3) Three-horizon roadmap */}
            <div className="space-y-4">
              <HorizonCard
                horizonKey="short_term"
                title="0–3 Months"
                subtitle="Stabilise & Create Quick Wins"
                plan={horizons.short_term}
              />
              <HorizonCard
                horizonKey="mid_term"
                title="3–6 Months"
                subtitle="Build Momentum & Repeatable Wins"
                plan={horizons.mid_term}
              />
              <HorizonCard
                horizonKey="long_term"
                title="6–12 Months"
                subtitle="Compound into a New Default"
                plan={horizons.long_term}
              />
            </div>

            {/* 4) Micro-action library */}
            {microActionBank.length > 0 && (
              <div className="space-y-3">
                <h4 className={`font-semibold ${THEME.font.base}`}>
                  Micro-Action Library
                </h4>
                <p className={`${THEME.font.sm} ${THEME.color.softer}`}>
                  Pick 1–2 of these per week. Tiny, repeatable actions will move
                  you further than occasional heroics.
                </p>
                <div className="flex flex-wrap gap-3">
                  {microActionBank.slice(0, 12).map((m: any, idx: number) => (
                    <MicroActionPill key={m.id ?? idx} action={m} />
                  ))}
                </div>
              </div>
            )}

            {/* Strength levers & anti-patterns */}
            {(strengthLevers.length > 0 || antiPatterns.length > 0) && (
              <div className="space-y-5">
                {strengthLevers.length > 0 && (
                  <div className="space-y-3">
                    <h4 className={`font-semibold ${THEME.font.base}`}>
                      Strengths to Lean On
                    </h4>
                    <div className="grid gap-4 md:grid-cols-2">
                      {strengthLevers.map((item: any, idx: number) => {
                        const domain = domains.find(
                          (d: any) => d.id === item.domain_id
                        );
                        const domainLabel = domain?.name ?? item.domain_id;

                        return (
                          <div
                            key={idx}
                            className="rounded-2xl bg-gradient-to-r from-emerald-500/20 via-emerald-500/8 to-[#020617] border border-emerald-500/40 p-5 space-y-2"
                          >
                            <div className="text-xs uppercase tracking-wide text-emerald-300">
                              Strength lever
                            </div>
                            <div className="flex flex-wrap gap-2 items-baseline">
                              <div
                                className={`${THEME.font.lg} font-semibold text-slate-50`}
                              >
                                {item.title}
                              </div>
                              <div
                                className={`${THEME.font.badge} text-emerald-200/80`}
                              >
                                ({domainLabel})
                              </div>
                            </div>
                            <p
                              className={`${THEME.font.base} text-slate-100 leading-relaxed`}
                            >
                              {item.body}
                            </p>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}

                {antiPatterns.length > 0 && (
                  <div className="space-y-3">
                    <h4 className={`font-semibold ${THEME.font.base}`}>
                      Anti-Patterns to Watch For
                    </h4>
                    <div className="grid gap-4 md:grid-cols-2">
                      {antiPatterns.map((item: any, idx: number) => {
                        const domain = domains.find(
                          (d: any) => d.id === item.domain_id
                        );
                        const domainLabel = domain?.name ?? item.domain_id;

                        return (
                          <div
                            key={idx}
                            className="rounded-2xl bg-gradient-to-r from-amber-500/25 via-amber-500/10 to-[#020617] border border-amber-500/50 p-5 space-y-2"
                          >
                            <div className="text-xs uppercase tracking-wide text-amber-300">
                              Watch out for
                            </div>
                            <div className="flex flex-wrap gap-2 items-baseline">
                              <div
                                className={`${THEME.font.lg} font-semibold text-slate-50`}
                              >
                                {item.title}
                              </div>
                              <div
                                className={`${THEME.font.badge} text-amber-200/80`}
                              >
                                ({domainLabel})
                              </div>
                            </div>
                            <p
                              className={`${THEME.font.base} text-slate-100 leading-relaxed`}
                            >
                              {item.body}
                            </p>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Future identity snapshot */}
            {futureIdentity && (
              <div className="rounded-2xl bg-gradient-to-br from-indigo-500/15 via-sky-500/10 to-emerald-500/15 border border-sky-500/35 p-6 md:p-8 text-center shadow-xl">
                <h4 className={`mb-2 font-semibold ${THEME.font.lg}`}>
                  The Leader You&apos;re Becoming
                </h4>
                <p
                  className={`${THEME.font.base} text-slate-50 max-w-2xl mx-auto whitespace-pre-line`}
                >
                  {futureIdentity}
                </p>
              </div>
            )}
          </section>
        </section>

        {/* PAGE 5 — Leadership Development Library */}
        <section id="page-5-library" className="scroll-mt-24 space-y-6">
          <div>
            <h2 className={`font-semibold ${THEME.font.xl}`}>
              Leadership Development Library
            </h2>
            <p className={`${THEME.font.sm} ${THEME.color.softer}`}>
              Curated books, courses, and practical resources mapped to your top
              leadership themes.
            </p>
          </div>

          {/* Recommended Resources – pulled from roadmap structure */}
          {roadmapStructure && roadmapStructure.clusters && (
            <section className="space-y-4">
              <div className="grid gap-4 md:grid-cols-2">
                {Object.values<any>(roadmapStructure.clusters).map(
                  (cluster: any) => {
                    const label = cluster.label ?? cluster.id;
                    const horizons = cluster.horizons ?? {};
                    const items: {
                      id?: string;
                      title?: string;
                      type?: string;
                      creator?: string;
                      horizonKey: string;
                    }[] = [];

                    ["short_term", "mid_term", "long_term"].forEach((hKey) => {
                      const h = horizons[hKey];
                      if (!h || !Array.isArray(h.resources)) return;
                      h.resources.forEach((r: any) => {
                        items.push({
                          id: r.id,
                          title: r.title,
                          type: r.type,
                          creator: r.creator,
                          horizonKey: hKey,
                        });
                      });
                    });

                    if (items.length === 0) return null;

                    return (
                      <div
                        key={cluster.id}
                        className="rounded-2xl bg-[#050816] border border-white/8 p-5 space-y-3"
                      >
                        <div className="flex items-baseline justify-between gap-2">
                          <div>
                            <div className="uppercase tracking-wide text-xs text-slate-400">
                              Theme
                            </div>
                            <div className="text-[17px] font-semibold text-slate-50">
                              {label}
                            </div>
                          </div>
                          <div className="text-[11px] text-slate-400">
                            Start with resources mapped to your earliest
                            horizon.
                          </div>
                        </div>

                        <ul className="space-y-2 text-[14px] text-slate-200">
                          {items.map((r, idx) => (
                            <li
                              key={`${cluster.id}-${r.horizonKey}-${r.id ?? idx}`}
                              className="flex flex-col gap-0.5"
                            >
                              <div className="flex items-center gap-2">
                                <span className="inline-flex items-center rounded-full bg-slate-900/80 border border-slate-700 px-2 py-0.5 text-[11px] text-slate-300">
                                  {r.type === "book"
                                    ? "📚 Book"
                                    : r.type === "course"
                                    ? "🎓 Course"
                                    : "🔍 Resource"}
                                </span>
                                <span className="text-[11px] text-slate-400">
                                  {r.horizonKey === "short_term"
                                    ? "0–6 months"
                                    : r.horizonKey === "mid_term"
                                    ? "6–12 months"
                                    : "12–18 months"}
                                </span>
                              </div>
                              <div className="font-medium">
                                {r.title ?? "Untitled resource"}
                              </div>
                              {r.creator && (
                                <div className="text-[12px] text-slate-400">
                                  by {r.creator}
                                </div>
                              )}
                            </li>
                          ))}
                        </ul>
                      </div>
                    );
                  }
                )}
              </div>
            </section>
          )}

          {/* Coaching CTA */}
          <div className="mt-4 rounded-2xl bg-gradient-to-r from-slate-900 via-slate-900/90 to-sky-900/40 border border-sky-500/40 p-5 md:p-6 flex flex-col md:flex-row md:items-center md:justify-between gap-3">
            <div>
              <h3 className={`${THEME.font.base} font-semibold text-slate-50`}>
                Need help choosing the right next step?
              </h3>
              <p className={`${THEME.font.sm} text-slate-200 mt-1`}>
                Speak to our leadership career advisor for a personalised
                learning plan aligned with your aspired role.
              </p>
            </div>
            <button
              type="button"
              className="inline-flex items-center justify-center px-4 py-2 rounded-full bg-sky-500 text-slate-950 text-sm font-semibold shadow-md hover:bg-sky-400"
            >
              Talk to a Career Coach
            </button>
          </div>
        </section>
      </div>
    </main>
  );
}

/* ---------- Helpers / components ---------- */

function PageSectionNav() {
  const handleClick = (id: string) => {
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };

  return (
    <nav className="hidden lg:flex flex-col gap-2 fixed left-6 top-32 z-30">
      {PAGE_SECTIONS.map((s) => (
        <button
          key={s.id}
          type="button"
          onClick={() => handleClick(s.id)}
          className="text-xs text-slate-300/80 hover:text-white px-3 py-1.5 rounded-full bg-slate-900/60 border border-slate-700/60 hover:border-sky-500/80 shadow-sm transition-colors text-left"
        >
          {s.label}
        </button>
      ))}
    </nav>
  );
}

function toPercent(score: number | null | undefined): number {
  if (score == null) return 0;
  return Math.max(0, Math.min(100, ((score - 1) / 4) * 100));
}

/* --- Page 1: Domain bar snapshot --- */

function DomainsBarSnapshot({ domains }: { domains: any[] }) {
  if (!domains?.length) return null;

  return (
    <div className="rounded-2xl bg-slate-900/80 border border-slate-800/80 p-5 md:p-6">
      <h3 className={`${THEME.font.base} font-semibold text-slate-50 mb-4`}>
        Leadership Domains at a Glance
      </h3>
      <div className="space-y-2.5">
        {domains.map((d: any) => {
          const score = d.score ?? 0;
          const fraction = Math.max(0, Math.min(1, (score - 1) / 4));
          const classification = d.classification as string | undefined;
          const colorClass =
            classification === "strength"
              ? "bg-emerald-400"
              : classification === "develop"
              ? "bg-sky-400"
              : classification === "priority_gap"
              ? "bg-amber-400"
              : "bg-slate-500";

          return (
            <div key={d.id} className="space-y-1">
              <div className="flex items-center justify-between text-xs text-slate-300">
                <span>{d.name}</span>
                <span className="tabular-nums">
                  {score?.toFixed ? score.toFixed(1) : score ?? "—"} / 5
                </span>
              </div>
              <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                <div
                  className={`h-full ${colorClass}`}
                  style={{ width: `${fraction * 100}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

/* --- Domain overview card (Page 2) --- */

function DomainOverviewCard({
  domain,
  index,
}: {
  domain: any;
  index: number;
}) {
  const score = domain.score ?? 0;
  const classification = domain.classification as string;
  const tag =
    classification === "strength"
      ? "Strength"
      : classification === "develop"
      ? "Solid"
      : "Focus Area";
  const tagClass =
    classification === "strength"
      ? "bg-emerald-500/10 text-emerald-300 border-emerald-500/40"
      : classification === "develop"
      ? "bg-sky-500/10 text-sky-300 border-sky-500/40"
      : "bg-amber-500/10 text-amber-300 border-amber-500/40";

  const subdomains = (domain.subdomains as any[]) ?? [];
  const sjtInsight = domain.sjt_insight as string | undefined;
  const implication = domain.implication as string | undefined;

  const colorClass = DOMAIN_TW_COLORS[index % DOMAIN_TW_COLORS.length];

  return (
    <div className="rounded-2xl bg-slate-900/80 border border-slate-800/80 p-4 flex flex-col gap-2.5">
      {/* Header row */}
      <div className="flex items-center justify-between gap-2">
        <div>
          <h3 className={`${THEME.font.base} font-semibold text-slate-50`}>
            {domain.name}
          </h3>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-300 tabular-nums">
            {score?.toFixed ? score.toFixed(1) : score ?? "—"} / 5
          </span>
          <span
            className={`text-[10px] px-2 py-0.5 rounded-full border ${tagClass}`}
          >
            {tag}
          </span>
        </div>
      </div>

      {/* Row 2: subdomain micro-bars */}
      {subdomains.length > 0 && (
        <div className="mt-1 space-y-1.5">
          {subdomains.slice(0, 3).map((sd) => {
            const s = sd.score ?? 0;
            const frac = Math.max(0, Math.min(1, (s - 1) / 4));
            return (
              <div key={sd.id} className="space-y-0.5">
                <div className="flex items-center justify-between text-[11px] text-slate-400">
                  <span>{sd.name}</span>
                </div>
                <div className="h-1.5 rounded-full bg-slate-800 overflow-hidden">
                  <div
                    className={`h-full ${colorClass}`}
                    style={{ width: `${frac * 100}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Row 3 & 4: SJT insight + implication */}
      {(sjtInsight || implication) && (
        <div className="mt-1.5 space-y-1">
          {sjtInsight && (
            <p className={`${THEME.font.xs} text-slate-300`}>{sjtInsight}</p>
          )}
          {implication && (
            <p className={`${THEME.font.xs} text-slate-200`}>{implication}</p>
          )}
        </div>
      )}

      {!sjtInsight && !implication && (
        <p className={`${THEME.font.xs} ${THEME.color.softer} mt-1`}>
          This domain combines both your rating patterns and your responses in
          scenario-based questions.
        </p>
      )}
    </div>
  );
}

/* --- Radar / spoke charts + legend (kept for future use, no longer rendered) --- */

function DomainRadarChart({
  domains,
  selectedIndex,
  onDomainHover,
}: {
  domains: any[];
  selectedIndex: number | null;
  onDomainHover: (index: number | null) => void;
}) {
  if (!domains.length) {
    return (
      <div className="h-64 flex items-center justify-center text-sm text-slate-500">
        Radar will appear once domain scores are available.
      </div>
    );
  }

  const data = domains.map((d: any, index: number) => ({
    name: d.name ?? d.id,
    value: toPercent(d.score),
    score: d.score,
    index,
  }));

  const chartWidth = 400;
  const chartHeight = 400;

  return (
    <div className="flex items-center justify-center h-[400px] relative">
      <RadarChart
        outerRadius="70%"
        width={chartWidth}
        height={chartHeight}
        data={data}
      >
        <PolarGrid stroke="#1f2937" />
        <PolarAngleAxis
          dataKey="name"
          tick={(props: any) => <DomainTick {...props} />}
          tickLine={false}
        />
        <PolarRadiusAxis angle={90} domain={[0, 5]} tick={false} axisLine={false} />
        <Radar
          name="Score"
          dataKey="value"
          stroke="#38bdf8"
          fill="#38bdf8"
          fillOpacity={0.25}
          strokeWidth={2}
          dot={(props: any) => {
            const { cx, cy, index } = props;
            return (
              <circle
                cx={cx}
                cy={cy}
                r={6}
                fill={getDomainHexColor(index)}
                stroke="#fff"
                strokeWidth={2}
                style={{ cursor: "pointer" }}
                onMouseEnter={() => onDomainHover(index)}
                onMouseLeave={() => onDomainHover(null)}
              />
            );
          }}
        />
        <RechartsTooltip
          content={({ active, payload }) => {
            if (active && payload && payload.length > 0) {
              const p = payload[0].payload;
              return (
                <div className="bg-[#020617] border border-slate-600 rounded-lg px-3 py-2 text-xs">
                  <div className="font-semibold text-slate-200">{p.name}</div>
                  <div className="text-sky-400">
                    Score: {p.score?.toFixed?.(2) ?? "N/A"}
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

// SVG arc helper – generic, used by spoke chart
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

function splitLabel(text: string, maxCharsPerLine = 12): string[] {
  const words = text.split(" ");
  const lines: string[] = [];
  let current = "";

  for (const w of words) {
    const candidate = current ? `${current} ${w}` : w;
    if (candidate.length <= maxCharsPerLine) {
      current = candidate;
    } else {
      if (current) lines.push(current);
      current = w;
    }
  }
  if (current) lines.push(current);
  return lines;
}

const DomainTick = (props: any) => {
  const { x, y, payload } = props;
  const lines = splitLabel(payload.value, 14);

  return (
    <g transform={`translate(${x}, ${y})`}>
      {lines.map((line: string, i: number) => (
        <text
          key={i}
          x={0}
          y={i * 12}
          dy={-((lines.length - 1) * 6)}
          textAnchor="middle"
          fill="#CBD5F5"
          fontSize={11}
        >
          {line}
        </text>
      ))}
    </g>
  );
};

function LayeredRadialChart({
  domains,
  selectedIndex,
  onDomainHover,
}: {
  domains: any[];
  selectedIndex: number | null;
  onDomainHover: (index: number | null) => void;
}) {
  const [hoveredSubdomain, setHoveredSubdomain] = useState<{
    domain: string;
    subdomain: string;
    score: number;
    x: number;
    y: number;
  } | null>(null);

  if (!domains.length) {
    return (
      <div className="h-64 flex items-center justify-center text-xs text-slate-500">
        Spoke map will appear once domain & subdomain scores are available.
      </div>
    );
  }

  const width = 500;
  const height = 500;
  const centerX = width / 2;
  const centerY = height / 2;
  const innerRadius = 50;
  const maxSubdomainRadius = 155;
  const domainLabelRadius = 160;
  const anglePerDomain = 360 / domains.length;

  return (
    <div className="flex items-center justify-center h-[500px] relative">
      {hoveredSubdomain && (
        <div
          className="absolute z-50 bg-[#020617] border border-slate-600 rounded-lg px-3 py-2 text-xs pointer-events-none"
          style={{
            left: hoveredSubdomain.x + "px",
            top: hoveredSubdomain.y + "px",
            transform: "translate(-50%, -110%)",
            boxShadow: "0 4px 6px rgba(0,0,0,0.3)",
          }}
        >
          <div className="font-semibold text-slate-200">
            {hoveredSubdomain.domain}
          </div>
          <div className="text-slate-400">
            {hoveredSubdomain.subdomain}
          </div>
          <div className="text-sky-400">
            Score: {hoveredSubdomain.score}
          </div>
        </div>
      )}

      <svg width={width} height={height} className="transform -rotate-90">
        {[10, 20, 30, 40, 50, 60, 70, 80, 90, 100].map((percentage) => (
          <circle
            key={percentage}
            cx={centerX}
            cy={centerY}
            r={
              innerRadius +
              ((maxSubdomainRadius - innerRadius) * percentage) / 100
            }
            fill="none"
            stroke="#1e293b"
            strokeWidth="0.3"
            opacity={0.15}
          />
        ))}

        {domains.map((domain: any, domainIdx: number) => {
          const startAngle = domainIdx * anglePerDomain;
          const endAngle = (domainIdx + 1) * anglePerDomain;
          const domainColor = getDomainHexColor(domainIdx);
          const isHighlighted = selectedIndex === domainIdx;
          const dimmed = selectedIndex !== null && !isHighlighted;

          const subdomains: any[] = domain.subdomains ?? [];
          const anglePerSubdomain =
            subdomains.length > 0
              ? anglePerDomain / subdomains.length
              : anglePerDomain;

          return (
            <g
              key={domain.id ?? domainIdx}
              style={{ opacity: dimmed ? 0.3 : 1, transition: "opacity 0.2s" }}
            >
              <path
                d={createArcPath(
                  centerX,
                  centerY,
                  domainLabelRadius,
                  domainLabelRadius + 30,
                  startAngle,
                  endAngle
                )}
                fill={domainColor}
                stroke="#0F172A"
                strokeWidth={isHighlighted ? 3 : 2}
                opacity={0.9}
                style={{ cursor: "pointer" }}
                onMouseEnter={() => onDomainHover(domainIdx)}
                onMouseLeave={() => onDomainHover(null)}
              />

              {subdomains.map((subdomain: any, subIdx: number) => {
                const subStartAngle = startAngle + subIdx * anglePerSubdomain;
                const subEndAngle =
                  startAngle + (subIdx + 1) * anglePerSubdomain;
                const scorePercent = toPercent(
                  typeof subdomain.score === "number" ? subdomain.score : null
                );
                const outerRadius =
                  innerRadius +
                  ((maxSubdomainRadius - innerRadius) * scorePercent) / 100;

                const midAngle = (subStartAngle + subEndAngle) / 2;
                const midRadius = (innerRadius + outerRadius) / 2;
                const tooltipX =
                  centerX +
                  Math.cos(((midAngle - 90) * Math.PI) / 180) * midRadius;
                const tooltipY =
                  centerY +
                  Math.sin(((midAngle - 90) * Math.PI) / 180) * midRadius;

                return (
                  <g key={subdomain.id ?? subIdx}>
                    <path
                      d={createArcPath(
                        centerX,
                        centerY,
                        innerRadius,
                        maxSubdomainRadius,
                        subStartAngle,
                        subEndAngle - 0.5
                      )}
                      fill={domainColor}
                      stroke="none"
                      opacity={0.1}
                    />

                    <path
                      d={createArcPath(
                        centerX,
                        centerY,
                        innerRadius,
                        outerRadius,
                        subStartAngle,
                        subEndAngle - 0.5
                      )}
                      fill={domainColor}
                      stroke="none"
                      opacity={isHighlighted ? 0.7 : 0.5}
                      style={{ cursor: "pointer" }}
                      onMouseEnter={() => {
                        setHoveredSubdomain({
                          domain: domain.name ?? domain.id,
                          subdomain: subdomain.name ?? subdomain.id,
                          score:
                            subdomain.score?.toFixed?.(2) ??
                            (subdomain.score ?? "N/A"),
                          x: tooltipX,
                          y: tooltipY,
                        });
                      }}
                      onMouseLeave={() => setHoveredSubdomain(null)}
                    />

                    {subIdx < subdomains.length - 1 && (
                      <line
                        x1={
                          centerX +
                          Math.cos((subEndAngle * Math.PI) / 180) *
                            innerRadius
                        }
                        y1={
                          centerY +
                          Math.sin((subEndAngle * Math.PI) / 180) *
                            innerRadius
                        }
                        x2={
                          centerX +
                          Math.cos((subEndAngle * Math.PI) / 180) *
                            maxSubdomainRadius
                        }
                        y2={
                          centerY +
                          Math.sin((subEndAngle * Math.PI) / 180) *
                            maxSubdomainRadius
                        }
                        stroke="#1e293b"
                        strokeWidth={0.5}
                        opacity={0.2}
                      />
                    )}
                  </g>
                );
              })}

              <line
                x1={centerX + Math.cos((startAngle * Math.PI) / 180) * innerRadius}
                y1={centerY + Math.sin((startAngle * Math.PI) / 180) * innerRadius}
                x2={
                  centerX + Math.cos((startAngle * Math.PI) / 180) * domainLabelRadius
                }
                y2={
                  centerY + Math.sin((startAngle * Math.PI) / 180) * domainLabelRadius
                }
                stroke="#0F172A"
                strokeWidth={2}
                opacity={0.8}
              />
            </g>
          );
        })}

        {[10, 20, 30, 40, 50, 60, 70, 80, 90, 100].map((percentage) => (
          <circle
            key={percentage}
            cx={centerX}
            cy={centerY}
            r={
              innerRadius +
              ((maxSubdomainRadius - innerRadius) * percentage) / 100
            }
            fill="none"
            stroke="#1e293b"
            strokeWidth="1"
            opacity={0.15}
          />
        ))}
        <circle
          cx={centerX}
          cy={centerY}
          r={innerRadius - 5}
          fill="#0F172A"
          stroke="#1e293b"
          strokeWidth={2}
        />
      </svg>

      <div className="absolute inset-0 pointer-events-none">
        {domains.map((domain: any, idx: number) => {
          const angleDeg =
            idx * anglePerDomain + anglePerDomain / 2 - 90;
          const angleRad = (angleDeg * Math.PI) / 180;
          const labelRadius = 195;
          const x =
            centerX + Math.cos(angleRad) * labelRadius;
          const y =
            centerY + Math.sin(angleRad) * labelRadius;

          const text = domain.name ?? domain.id;
          const words = text.split(" ");
          const midPoint = Math.ceil(words.length / 2);
          const line1 = words.slice(0, midPoint).join(" ");
          const line2 = words.slice(midPoint).join(" ");

          return (
            <div
              key={domain.id ?? idx}
              className="absolute text-center"
              style={{
                left: `${x}px`,
                top: `${y}px`,
                transform: "translate(-50%, -50%)",
                width: "90px",
                opacity:
                  selectedIndex === null || selectedIndex === idx ? 1 : 0.3,
                transition: "opacity 0.2s",
              }}
            >
              <div className="text-[12px] font-semibold text-slate-200 leading-tight">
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

function DomainLegend({
  domains,
  selectedIndex,
  onDomainHover,
}: {
  domains: any[];
  selectedIndex: number | null;
  onDomainHover: (index: number | null) => void;
}) {
  if (!domains.length) return null;

  return (
    <div className="flex flex-wrap gap-3">
      {domains.map((d: any, index: number) => {
        const isHighlighted = selectedIndex === index;
        const dimmed = selectedIndex !== null && !isHighlighted;

        return (
          <span
            key={d.id ?? index}
            className="inline-flex items-center rounded-full bg-slate-900/70 border border-slate-700 px-3 py-1.5 cursor-pointer transition-all"
            style={{
              opacity: dimmed ? 0.4 : 1,
              borderColor: isHighlighted ? getDomainHexColor(index) : undefined,
              borderWidth: isHighlighted ? 2 : 1,
            }}
            onMouseEnter={() => onDomainHover(index)}
            onMouseLeave={() => onDomainHover(null)}
          >
            <span
              className="inline-block h-2.5 w-2.5 rounded-full mr-2"
              style={{ backgroundColor: getDomainHexColor(index) }}
            />
            <span className={THEME.font.sm}>{d.name ?? d.id}</span>
          </span>
        );
      })}
    </div>
  );
}

/* --- Decision vs Change map (Page 3) --- */
function getOperatingStyleMeta(x: number, y: number) {
  const isDecisive = x >= 0.6;
  const isDeliberate = x <= 0.4;
  const isChangeOriented = y >= 0.6;
  const isStabilityOriented = y <= 0.4;

  if (isDecisive && isChangeOriented) {
    return {
      styleName: "Adaptive Driver",
      headline: "You move quickly and comfortably in shifting situations.",
      superpower:
        "You turn ideas into action fast and don’t freeze when the context changes.",
      risk:
        "You can sometimes move faster than stakeholders can absorb, creating friction or fatigue.",
      summary:
        "You sit in the \"decisive + change\" quadrant. You’re at your best when the path is not fully defined and teams need someone to push forward, make calls, and iterate in motion. The risk is skipping alignment or reflection, especially on high-stakes bets. You’ll benefit from building simple check-ins that slow you down just enough to bring people with you.",
    };
  }

  if (isDeliberate && isChangeOriented) {
    return {
      styleName: "Thoughtful Transformer",
      headline: "You plan carefully before committing to meaningful change.",
      superpower:
        "You can see around corners and design change that feels intentional, not reactive.",
      risk:
        "You may over-analyse or hesitate when a quicker call would unlock momentum.",
      summary:
        "You fall into the \"deliberate + change\" quadrant. You like to sense-make and design before you move. This is powerful for complex, multi-stakeholder changes, because you tend to consider consequences and dependencies. The risk is missing windows of opportunity or appearing slow. You’ll benefit from defining decision time-boxes and using small experiments instead of waiting for perfect clarity.",
    };
  }

  if (isDecisive && isStabilityOriented) {
    return {
      styleName: "Firm Stabiliser",
      headline:
        "You protect stability and make clear calls to keep execution on track.",
      superpower:
        "You provide clarity and predictability, especially in operational or delivery-heavy environments.",
      risk:
        "You can under-rotate on change and push back on ideas that feel disruptive, even when they’re necessary.",
      summary:
        "You show up in the \"decisive + stability\" quadrant. You’re strong at protecting commitments, pushing through blockers, and making firm calls when others dither. This is invaluable in execution-critical roles. The risk is becoming the person who always says no to change, or who only entertains new ideas when there’s a crisis. You’ll benefit from scheduling deliberate \"change windows\" where you temporarily relax the bias for stability.",
    };
  }

  return {
    styleName: "Grounded Anchor",
    headline: "You favour consistency and careful judgment over rapid swings.",
    superpower:
      "You create a sense of reliability and calm, especially when others are reactive.",
    risk:
      "You may avoid bold changes or tough calls longer than is helpful, which can stall growth.",
    summary:
      "You’re in the \"deliberate + stability\" quadrant. You prefer to move in measured steps, maintaining continuity for your team and customers. This can be a deep asset in volatile environments. The risk is under-responding to signals that the strategy, structure, or pace must shift. You’ll benefit from practising \"small bets\" that let you experiment without abandoning stability.",
  };
}

function DecisionChangeMap({ psychMap }: { psychMap: any }) {
  const xRaw = psychMap?.axes?.x?.normalised;
  const yRaw = psychMap?.axes?.y?.normalised;

  const x = typeof xRaw === "number" ? Math.min(Math.max(xRaw, 0), 1) : 0.5;
  const y = typeof yRaw === "number" ? Math.min(Math.max(yRaw, 0), 1) : 0.5;

  const left = `${5 + x * 90}%`;
  const top = `${5 + (1 - y) * 90}%`;

  const meta = getOperatingStyleMeta(x, y);

  return (
    <section className="mt-2 rounded-2xl bg-[#0D1423] border border-white/5 p-6 grid gap-6 md:grid-cols-[2fr,3fr]">
      <div>
        <h3 className="mb-2 font-semibold text-[17px]">
          Leadership Operating Style
        </h3>
        <p className="text-[15px] text-slate-300 mb-4">
          This compass shows how you tend to make decisions (left–right) and
          how much change vs stability you naturally lean into (bottom–top).
        </p>

        <div className="relative h-44 w-full border border-slate-700 rounded-xl bg-[#020617]">
          <div className="absolute inset-1/2 -translate-x-1/2 -translate-y-1/2 h-px w-[88%] bg-slate-700" />
          <div className="absolute inset-1/2 -translate-x-1/2 -translate-y-1/2 w-px h-[88%] bg-slate-700" />

          <div
            className="absolute h-3.5 w-3.5 rounded-full bg-sky-400 shadow-[0_0_16px_rgba(56,189,248,0.9)]"
            style={{ left, top }}
          />

          <span className="absolute left-[6%] top-1/2 -translate-y-1/2 text-[11px] text-slate-400">
            Deliberate
          </span>
          <span className="absolute right-[6%] top-1/2 -translate-y-1/2 text-[11px] text-slate-400">
            Decisive
          </span>

          <span className="absolute top-[6%] left-1/2 -translate-x-1/2 text-[11px] text-slate-400">
            Change-seeking
          </span>
          <span className="absolute bottom-[6%] left-1/2 -translate-x-1/2 text-[11px] text-slate-400">
            Stability-seeking
          </span>
        </div>
      </div>

      <div className="space-y-3">
        <div>
          <div className="uppercase tracking-wide text-sky-300 text-xs font-semibold">
            Your Leadership Operating Style
          </div>
          <h3 className="mt-1 text-[20px] font-semibold text-slate-50">
            {meta.styleName}
          </h3>
          <p className="mt-1 text-[15px] text-slate-300">{meta.headline}</p>
        </div>

        <div className="mt-2 rounded-xl bg-[#020617] border border-sky-500/20 p-3">
          <div className="text-xs font-semibold text-emerald-300 mb-1">
            Superpower
          </div>
          <p className="text-[14px] text-slate-100">{meta.superpower}</p>
        </div>

        <div className="rounded-xl bg-[#12040a] border border-amber-500/30 p-3">
          <div className="text-xs font-semibold text-amber-300 mb-1">
            Watch-out
          </div>
          <p className="text-[14px] text-slate-100">{meta.risk}</p>
        </div>

        <p className="text-[14px] text-slate-200 leading-relaxed">
          {meta.summary}
        </p>
      </div>
    </section>
  );
}

/* --- Top strengths / dev cards --- */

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

function StrengthCard({
  index,
  title,
  body,
}: {
  index: number;
  title: string;
  body: string;
}) {
  return (
    <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-emerald-500/22 via-emerald-500/8 to-[#020617] border border-emerald-500/40 p-6 flex flex-col gap-4 shadow-lg">
      <div className="absolute -right-10 -top-10 h-28 w-28 rounded-full bg-emerald-500/10" />
      <div className="flex items-center gap-4 relative">
        <div className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-emerald-500 text-[14px] font-semibold text-slate-900 shadow">
          {index + 1}
        </div>
        <h3 className={`font-semibold ${THEME.font.lg}`}>{title}</h3>
      </div>
      <p className={`relative leading-relaxed text-slate-100 ${THEME.font.base}`}>
        {body}
      </p>
    </div>
  );
}

function DevelopmentCard({
  index,
  title,
  body,
}: {
  index: number;
  title: string;
  body: string;
}) {
  return (
    <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-amber-500/22 via-amber-500/8 to-[#020617] border border-amber-500/40 p-6 flex flex-col gap-4 shadow-lg">
      <div className="absolute -right-10 -top-10 h-28 w-28 rounded-full bg-amber-500/10" />
      <div className="flex items-center gap-4 relative">
        <div className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-amber-500 text-[14px] font-semibold text-slate-900 shadow">
          {index + 1}
        </div>
        <h3 className={`font-semibold ${THEME.font.lg}`}>{title}</h3>
      </div>
      <p className={`relative leading-relaxed text-slate-100 ${THEME.font.base}`}>
        {body}
      </p>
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

function TraitCard({ trait }: { trait: any }) {
  const level = trait.level ?? "balanced";
  const label =
    level === "high"
      ? "High"
      : level === "caution"
      ? "Low / Caution"
      : "Balanced";

  const colorClasses =
    level === "high"
      ? ["bg-emerald-500/20", "text-emerald-300", "bg-emerald-500"]
      : level === "caution"
      ? ["bg-amber-500/20", "text-amber-300", "bg-amber-500"]
      : ["bg-sky-500/20", "text-sky-300", "bg-sky-500"];

  const description: string = trait.description || describeTrait(trait);

  return (
    <div className="rounded-2xl bg-[#0B1220] border border-white/5 p-5 space-y-3 shadow-md">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h3 className={`font-semibold ${THEME.font.base}`}>
            {trait.name ?? trait.id}
          </h3>
        </div>
        <span
          className={`inline-flex items-center rounded-full px-3.5 py-1.5 ${THEME.font.badge} font-medium ${colorClasses[0]} ${colorClasses[1]}`}
        >
          <span
            className={`inline-block h-2.5 w-2.5 rounded-full mr-2 ${colorClasses[2]}`}
          />
          {label}
        </span>
      </div>
      <p className={`${THEME.font.base} text-slate-200`}>{description}</p>
    </div>
  );
}

/* --- Roadmap helpers --- */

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

function RoadmapCard({
  title,
  subtitle,
  body,
}: {
  title: string;
  subtitle: string;
  body?: string | null;
}) {
  const bullets = splitIntoBullets(body);

  const classifyBullet = (text: string): { icon: string; label: string } => {
    const lower = text.toLowerCase();
    if (
      lower.includes("stakeholder") ||
      lower.includes("relationship") ||
      lower.includes("1:1") ||
      lower.includes("one-on-one")
    ) {
      return { icon: "🤝", label: "Relationship / Influence" };
    }
    if (
      lower.includes("system") ||
      lower.includes("process") ||
      lower.includes("ritual") ||
      lower.includes("routine")
    ) {
      return { icon: "🔧", label: "System / Habit" };
    }
    if (lower.includes("project") || lower.includes("initiative")) {
      return { icon: "🧪", label: "Stretch Project" };
    }
    if (
      lower.includes("book") ||
      lower.includes("course") ||
      lower.includes("podcast") ||
      lower.includes("read")
    ) {
      return { icon: "📚", label: "Learning" };
    }
    return { icon: "⚡", label: "Action" };
  };

  return (
    <div className="relative rounded-2xl bg-[#050816] border border-white/8 p-6 md:p-7 shadow-lg">
      <div className="absolute left-0 top-4 bottom-4 w-[3px] bg-sky-500/70 rounded-r-full" />

      <div className="flex flex-col gap-3 pl-1">
        <div className="flex items-baseline justify-between gap-4">
          <div>
            <div className="uppercase tracking-wide text-xs text-slate-400">
              {title}
            </div>
            <div className="font-semibold text-slate-50 text-[18px] md:text-[20px]">
              {subtitle}
            </div>
          </div>
          <div className="hidden md:flex flex-col items-end gap-1 text-xs text-slate-400">
            <span>Suggested effort: ~2–3 hrs / week</span>
            <span>Use this as your main focus for this window.</span>
          </div>
        </div>

        <div className="mt-2">
          <ul className="text-[15px] text-slate-200 space-y-2">
            {bullets.length === 0 ? (
              <li className="text-slate-400">
                Actions for this horizon will be generated once the full
                assessment and challenge themes are in place.
              </li>
            ) : (
              bullets.map((b, i) => {
                const meta = classifyBullet(b);
                return (
                  <li key={i} className="flex gap-2">
                    <span className="mt-[3px] text-[15px]">{meta.icon}</span>
                    <span>{b}</span>
                  </li>
                );
              })
            )}
          </ul>
        </div>
      </div>
    </div>
  );
}

function PriorityCard({
  rank,
  title,
  rationale,
}: {
  rank: number;
  title: string;
  rationale: string;
}) {
  return (
    <div className="relative rounded-2xl bg-[#050816] border border-sky-500/40 p-5 flex flex-col gap-3 shadow-lg">
      <div className="inline-flex items-center gap-2 text-xs font-medium text-sky-300 uppercase tracking-wide">
        <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-sky-500 text-slate-900 text-[11px]">
          {rank}
        </span>
        Priority
      </div>
      <h4 className={`font-semibold text-slate-50 ${THEME.font.base}`}>
        {title}
      </h4>
      <p className={`${THEME.font.sm} text-slate-300`}>{rationale}</p>
    </div>
  );
}

function HorizonCard({
  horizonKey,
  title,
  subtitle,
  plan,
}: {
  horizonKey: "short_term" | "mid_term" | "long_term" | string;
  title: string;
  subtitle: string;
  plan?: any;
}) {
  if (!plan) {
    return (
      <div className="rounded-2xl bg-[#050816] border border-white/10 p-6">
        <div className="uppercase tracking-wide text-xs text-slate-500">
          {title}
        </div>
        <div className="mt-1 font-semibold text-slate-200">{subtitle}</div>
        <p className="mt-3 text-sm text-slate-400">
          This horizon will be populated once more data is available.
        </p>
      </div>
    );
  }

  const objective = plan.objective;
  const microActions: any[] = plan.micro_actions ?? [];
  const project = plan.project;
  const rituals: any[] = plan.rituals ?? [];
  const resources: any[] = plan.resources ?? [];
  const narrative: string | null = plan.narrative ?? null;

  return (
    <div className="relative rounded-2xl bg-[#050816] border border-white/10 p-6 md:p-7 shadow-lg">
      <div className="absolute left-0 top-4 bottom-4 w-[3px] rounded-r-full bg-sky-500/70" />

      <div className="pl-3 space-y-3">
        <div className="flex items-baseline justify-between gap-4">
          <div>
            <div className="uppercase tracking-wide text-xs text-slate-400">
              {title}
            </div>
            <div className={`font-semibold text-slate-50 ${THEME.font.lg}`}>
              {subtitle}
            </div>
          </div>
          {plan.label && (
            <span className="inline-flex items-center rounded-full bg-slate-900/80 border border-slate-600 px-3 py-1.5 text-[11px] text-slate-200">
              Focus: {plan.label}
            </span>
          )}
        </div>

        {narrative && (
          <p
            className={`${THEME.font.base} text-slate-200 whitespace-pre-line`}
          >
            {narrative}
          </p>
        )}

        {objective && (
          <div className="mt-2">
            <div className="text-xs uppercase tracking-wide text-slate-400 mb-1">
              Primary Objective
            </div>
            <div className={`${THEME.font.sm} text-slate-100`}>
              {objective.label ?? objective.title ?? objective.id}
            </div>
          </div>
        )}

        {microActions.length > 0 && (
          <div className="mt-3">
            <div className="text-xs uppercase tracking-wide text-slate-400 mb-1">
              Weekly Micro-Actions
            </div>
            <ul className={`${THEME.font.sm} text-slate-200 space-y-1.5`}>
              {microActions.slice(0, 3).map((m: any, idx: number) => (
                <li key={m.id ?? idx} className="flex gap-2">
                  <span className="mt-2 inline-block h-1.5 w-1.5 rounded-full bg-sky-400" />
                  <span>{m.label ?? m.title ?? m.id}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {project && (
          <div className="mt-3">
            <div className="text-xs uppercase tracking-wide text-slate-400 mb-1">
              Stretch Project
            </div>
            <div className={`${THEME.font.sm} text-slate-200`}>
              {project.label ?? project.title ?? project.id}
            </div>
          </div>
        )}

        {rituals.length > 0 && (
          <div className="mt-3">
            <div className="text-xs uppercase tracking-wide text-slate-400 mb-1">
              Rituals & Habits
            </div>
            <ul className={`${THEME.font.sm} text-slate-200 space-y-1.5`}>
              {rituals.slice(0, 2).map((r: any, idx: number) => (
                <li key={r.id ?? idx} className="flex gap-2">
                  <span className="mt-2 inline-block h-1.5 w-1.5 rounded-full bg-emerald-400" />
                  <span>{r.label ?? r.title ?? r.id}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {resources.length > 0 && (
          <div className="mt-3">
            <div className="text-xs uppercase tracking-wide text-slate-400 mb-1">
              Recommended Resources
            </div>
            <ul className={`${THEME.font.sm} text-slate-200 space-y-1.5`}>
              {resources.slice(0, 2).map((res: any, idx: number) => (
                <li key={res.id ?? idx} className="flex gap-2">
                  <span className="mt-2 inline-block h-1.5 w-1.5 rounded-full bg-indigo-400" />
                  <span>
                    {res.title ?? res.label ?? res.id}
                    {res.creator && (
                      <span className="text-slate-400"> — {res.creator}</span>
                    )}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}

function MicroActionPill({ action }: { action: any }) {
  const label = action.label ?? action.title ?? action.id;
  return (
    <span className="inline-flex items-center rounded-full border border-slate-600 bg-slate-900/80 px-3 py-1.5 text-xs text-slate-200">
      <span className="inline-block h-2 w-2 rounded-full bg-sky-400 mr-2" />
      {label}
    </span>
  );
}
