// frontend/app/session/[id]/report/reportTheme.ts

export const reportTheme = {
  // Global scale knobs
  fontScale: 1.1, // bump this later if you want everything larger
  radius: "rounded-2xl",

  colors: {
    pageBg: "bg-[#020617]",
    pageText: "text-slate-50",

    headerBg: "bg-[#020617]/85",
    headerBorder: "border-slate-800",

    cardBgPrimary: "bg-gradient-to-br from-[#162035] via-[#141b2c] to-[#121826]",
    cardBgSection: "bg-[#0F172A]",
    cardBorderSoft: "border-white/5",
    cardBorderStrong: "border-white/8",

    accentSky: "text-sky-300",
    accentIndigo: "text-indigo-300",
    accentAmber: "text-amber-300",
    accentEmerald: "text-emerald-300",

    // For future light mode if you want it
    light: {
      pageBg: "bg-slate-50",
      pageText: "text-slate-900",
    },
  },

  // Typography tokens – use these instead of raw text-sm/text-xs etc
  text: {
    pageTitle: "text-3xl md:text-4xl font-semibold",
    sectionTitle: "text-xl md:text-2xl font-semibold",
    bodyMain: "text-base md:text-lg",
    bodySecondary: "text-sm md:text-base",
    small: "text-xs md:text-sm",
    tiny: "text-[11px] md:text-xs",
  },

  cards: {
    strength: {
      wrapper:
        "relative overflow-hidden rounded-2xl bg-gradient-to-br from-emerald-500/20 via-emerald-500/5 to-[#020617] border border-emerald-500/40 p-6 flex flex-col gap-4 shadow-lg",
      badge:
        "inline-flex h-8 w-8 items-center justify-center rounded-full bg-emerald-500 text-[12px] font-semibold text-slate-900 shadow",
      title: "text-sm md:text-base font-semibold",
      body: "text-sm md:text-base leading-relaxed text-slate-100",
    },
    development: {
      wrapper:
        "relative overflow-hidden rounded-2xl bg-gradient-to-br from-amber-500/20 via-amber-500/5 to-[#020617] border border-amber-500/40 p-6 flex flex-col gap-4 shadow-lg",
      badge:
        "inline-flex h-8 w-8 items-center justify-center rounded-full bg-amber-500 text-[12px] font-semibold text-slate-900 shadow",
      title: "text-sm md:text-base font-semibold",
      body: "text-sm md:text-base leading-relaxed text-slate-100",
    },
  },
};
