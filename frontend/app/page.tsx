"use client";

import { useRouter } from "next/navigation";

export default function HomePage() {
  const router = useRouter();

  return (
    <main className="p-8 max-w-xl mx-auto">
      <h1 className="text-3xl font-bold mb-4">Career Intelligence Report</h1>
      <p className="text-gray-700 mb-6">
        Understand your leadership strengths, development areas, and market position.
      </p>

      <button
        onClick={() => router.push("/start")}
        className="px-4 py-2 bg-blue-600 text-white rounded"
      >
        Start Assessment
      </button>
    </main>
  );
}
