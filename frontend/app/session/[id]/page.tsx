"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { apiGet, apiPost } from "@/lib/api";

interface Question {
  id: string;
  text: string;
  type: "likert" | "psychometric";
  domain_id: string;
  subdomain_id: string;
}

interface SJTOption {
  id: string;
  text: string;
}

interface SJTScenario {
  id: string;
  prompt: string;
  dimension_id?: string;
  options: SJTOption[];
}

type Mode = "scale" | "sjt" | "done";

// Likert labels for 1–5
const LIKERT_LABELS: Record<number, string> = {
  1: "Strongly disagree",
  2: "Disagree",
  3: "Neutral",
  4: "Agree",
  5: "Strongly agree",
};

export default function SessionPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();

  const sessionId = Array.isArray(params?.id) ? params.id[0] : params?.id;

  const [loading, setLoading] = useState(true);
  const [scaleQuestions, setScaleQuestions] = useState<Question[]>([]);
  const [sjtScenarios, setSjtScenarios] = useState<SJTScenario[]>([]);
  const [mode, setMode] = useState<Mode>("scale");
  const [sjtIndex, setSjtIndex] = useState(0);

  // All Likert responses: question_id -> 1..5
  const [responses, setResponses] = useState<Record<string, number>>({});

  // rankings state for SJT (optionId -> rank 1..N)
  const [rankings, setRankings] = useState<Record<string, number>>({});

  useEffect(() => {
    async function load() {
      const q = await apiGet<any>("/questionnaire");

      const questions: Question[] = (q.questions ?? []).map((item: any) => {
        // Strip "(R)" marker from the start of the text for UI only
        const cleanText = (item.text ?? "").replace(/^\(R\)\s*/i, "");
        return {
          id: item.id,
          text: cleanText,
          type: item.type,
          domain_id: item.domain_id,
          subdomain_id: item.subdomain_id,
        };
      });

      const sjt: SJTScenario[] = (q.sjt ?? []).map((s: any) => ({
        id: s.id,
        prompt: s.prompt,
        dimension_id: s.dimension_id,
        options: (s.options ?? []).map((o: any) => ({
          id: o.id,
          text: o.text,
        })),
      }));

      setScaleQuestions(questions);
      setSjtScenarios(sjt);
      setLoading(false);
    }

    load();
  }, []);

  if (!sessionId) {
    return <div className="p-8 text-red-500">Invalid session.</div>;
  }

  if (loading) {
    return (
      <main className="min-h-screen bg-[#020617] text-slate-50 flex items-center justify-center">
        <p className="text-base text-slate-300">Loading questionnaire…</p>
      </main>
    );
  }

  async function submitAllScaleQuestions() {
    // Push all Likert/psychometric responses
    for (const q of scaleQuestions) {
      const value = responses[q.id] ?? 3;
      await apiPost(`/sessions/${sessionId}/response`, {
        question_id: q.id,
        response_type: q.type,
        value,
      });
    }

    if (sjtScenarios.length > 0) {
      setMode("sjt");
      setSjtIndex(0);
      setRankings({});
    } else {
      await completeSession();
    }
  }

  function isRankingCompleteAndValid(
    options: SJTOption[],
    ranks: Record<string, number>
  ): boolean {
    const optionIds = options.map((o) => o.id);
    if (Object.keys(ranks).length !== optionIds.length) return false;

    const values = optionIds.map((id) => ranks[id]);
    if (values.some((v) => v === undefined || v === null)) return false;

    const maxRank = optionIds.length;
    const setValues = new Set(values);
    if (setValues.size !== optionIds.length) return false;
    if (values.some((v) => v < 1 || v > maxRank)) return false;

    return true;
  }

  async function submitSjtScenario() {
    const s = sjtScenarios[sjtIndex];
    if (!s) return;

    if (!isRankingCompleteAndValid(s.options, rankings)) {
      return;
    }

    await apiPost(`/sessions/${sessionId}/response`, {
      question_id: s.id,
      response_type: "sjt",
      ranks: rankings,
    });

    const nextIndex = sjtIndex + 1;
    if (nextIndex < sjtScenarios.length) {
      setSjtIndex(nextIndex);
      setRankings({});
    } else {
      await completeSession();
    }
  }

  async function completeSession() {
    await apiPost(`/sessions/${sessionId}/complete`, {});
    setMode("done");
    router.push(`/session/${sessionId}/report`);
  }

  // ---- RENDERING ----

  if (mode === "scale") {
    return (
      <main className="min-h-screen bg-[#020617] text-slate-50">
        <div className="max-w-3xl mx-auto px-4 py-10 space-y-6">
          <header>
            <h2 className="text-2xl font-semibold mb-2">
              Leadership Evaluation
            </h2>
            <p className="text-sm text-slate-300">
              Rate each statement from 1 to 5. The scale goes from{" "}
              <span className="font-medium">Strongly disagree</span> to{" "}
              <span className="font-medium">Strongly agree</span>.
            </p>
          </header>

          <div className="space-y-6">
            {scaleQuestions.map((q) => {
              const value = responses[q.id] ?? 3;
              const label = LIKERT_LABELS[value] ?? "";

              return (
                <div
                  key={q.id}
                  className="border border-slate-700/70 rounded-2xl bg-slate-900/80 px-5 py-4 shadow-sm"
                >
                  <p className="font-medium text-slate-100 mb-3">
                    {q.text}
                  </p>

                  <input
                    type="range"
                    min={1}
                    max={5}
                    value={value}
                    onChange={(e) =>
                      setResponses((prev) => ({
                        ...prev,
                        [q.id]: Number(e.target.value),
                      }))
                    }
                    className="w-full accent-sky-500"
                  />

                  {/* Numeric ticks */}
                  <div className="flex justify-between text-[11px] text-slate-500 mt-1">
                    <span>1</span>
                    <span>2</span>
                    <span>3</span>
                    <span>4</span>
                    <span>5</span>
                  </div>

                  {/* Meaning of the scale */}
                  <div className="mt-2 flex flex-wrap justify-between gap-2 text-[11px] text-slate-400">
                    <span>1 – Strongly disagree</span>
                    <span>2 – Disagree</span>
                    <span>3 – Neutral</span>
                    <span>4 – Agree</span>
                    <span>5 – Strongly agree</span>
                  </div>

                  <p className="mt-2 text-xs text-slate-300">
                    Selected:{" "}
                    <span className="font-semibold text-slate-100">
                      {value}
                    </span>{" "}
                    <span className="text-slate-400">– {label}</span>
                  </p>
                </div>
              );
            })}
          </div>

          <button
            onClick={submitAllScaleQuestions}
            className="mt-4 px-6 py-2.5 bg-sky-600 hover:bg-sky-500 text-white rounded-full text-sm font-medium"
          >
            Continue
          </button>
        </div>
      </main>
    );
  }

  if (mode === "sjt") {
    const s = sjtScenarios[sjtIndex];
    if (!s) {
      void completeSession();
      return (
        <main className="min-h-screen bg-[#020617] text-slate-50 flex items-center justify-center">
          <p className="text-sm text-slate-300">Completing session…</p>
        </main>
      );
    }

    const maxRank = s.options.length;
    const isValid = isRankingCompleteAndValid(s.options, rankings);

    return (
      <main className="min-h-screen bg-[#020617] text-slate-50">
        <div className="max-w-3xl mx-auto px-4 py-10">
          <h2 className="text-2xl font-semibold mb-2">
            Scenario {sjtIndex + 1} of {sjtScenarios.length}
          </h2>
          <p className="text-sm text-slate-300 mb-4">
            Rank each option from 1 (most likely / best response) to {maxRank}{" "}
            (least likely). Each rank must be used exactly once.
          </p>
          <p className="text-lg mb-6 text-slate-100">{s.prompt}</p>

          <div className="space-y-3 mb-6">
            {s.options.map((opt) => (
              <div
                key={opt.id}
                className="border border-slate-700 rounded-2xl bg-slate-900/80 p-3 flex items-center justify-between gap-4"
              >
                <div className="text-sm text-slate-100 flex-1">
                  {opt.text}
                </div>
                <div className="flex items-center gap-2">
                  <label className="text-xs text-slate-400">Rank</label>
                  <select
                    value={rankings[opt.id] ?? ""}
                    onChange={(e) => {
                      const v = e.target.value
                        ? Number(e.target.value)
                        : undefined;
                      setRankings((prev) => {
                        const next = { ...prev };
                        if (v === undefined) {
                          delete next[opt.id];
                        } else {
                          next[opt.id] = v;
                        }
                        return next;
                      });
                    }}
                    className="border border-slate-600 bg-slate-950 text-slate-50 rounded px-2 py-1 text-sm"
                  >
                    <option value="">–</option>
                    {Array.from({ length: maxRank }, (_, i) => i + 1).map(
                      (n) => (
                        <option key={n} value={n}>
                          {n}
                        </option>
                      )
                    )}
                  </select>
                </div>
              </div>
            ))}
          </div>

          {!isValid && (
            <p className="text-xs text-amber-400 mb-2">
              Please assign a unique rank from 1 to {maxRank} to each option.
            </p>
          )}

          <button
            onClick={submitSjtScenario}
            disabled={!isValid}
            className="mt-4 px-6 py-2.5 rounded-full text-sm font-medium text-white bg-sky-600 disabled:bg-slate-600 hover:bg-sky-500"
          >
            Next
          </button>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[#020617] text-slate-50 flex items-center justify-center">
      <p className="text-sm text-slate-300">Redirecting to your report…</p>
    </main>
  );
}
