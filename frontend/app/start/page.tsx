"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiPost } from "@/lib/api";

const EMAIL_KEY = "cir_user_email";

export default function StartPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  // new addition of lines for enhance data capture
  const [fullName, setFullName] = useState("");
  const [currentRole, setCurrentRole] = useState("");
  const [targetRole, setTargetRole] = useState("");
  const [currentCompany, setCurrentCompany] = useState("");
  const [educationInstitution, setEducationInstitution] = useState("");
  const [locale, setLocale] = useState<"india" | "us" | "global">("india");
  const [achievementsBand, setAchievementsBand] = useState<"low" | "medium" | "high">("medium");
  const [networkStrengthBand, setNetworkStrengthBand] = useState<"low" | "medium" | "high">("medium");
  const [aspirationTrack, setAspirationTrack] = useState<
    "business_corporate" | "advisory_expert" | "founder_entrepreneur"
  >("business_corporate");

  const [challenge1, setChallenge1] = useState("");
  const [challenge2, setChallenge2] = useState("");
  const [challenge3, setChallenge3] = useState("");

  //end of new addition of lines

  useEffect(() => {
    const stored = window.localStorage.getItem(EMAIL_KEY);
    if (stored) setEmail(stored);
  }, []);

    async function handleStart() {
    const challenges = [challenge1, challenge2, challenge3]
      .map((c) => c.trim())
      .filter((c) => c.length > 0)
      .map((text, idx) => ({
        id: `ch_${idx + 1}`,
        text,
      }));

    const profilePayload = {
      source: "frontend",
      full_name: fullName || undefined,
      current_role_title: currentRole || undefined,
      target_role_title: targetRole || undefined,
      current_company_name: currentCompany || undefined,
      education_institution: educationInstitution || undefined,
      locale,
      achievements_band: achievementsBand,
      network_strength_band: networkStrengthBand,
      aspiration_track: aspirationTrack,
      challenges, // 0–3 items, optional
    };

    const res = await apiPost<{ session_id: string }>("/sessions/start", {
      email: email || undefined,
      profile: profilePayload,   // 🔴 key changed here
    });

    if (email) {
      window.localStorage.setItem(EMAIL_KEY, email);
    }

    router.push(`/session/${res.session_id}`);
  }



  return (
    <main className="p-8 max-w-xl mx-auto">
      <h1 className="text-2xl font-bold mb-4">Start Your Assessment</h1>

      <label className="block text-sm font-medium mb-1">Email (optional)</label>
      <input
        type="email"
        placeholder="you@example.com"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        className="border p-2 w-full mb-4 rounded"
      />
      <label className="block text-sm font-medium mb-1 mt-4">Full Name</label>
      <input
        type="text"
        value={fullName}
        onChange={(e) => setFullName(e.target.value)}
        className="border p-2 w-full mb-4 rounded"
      />

      <label className="block text-sm font-medium mb-1">Current Role</label>
      <input
        type="text"
        value={currentRole}
        onChange={(e) => setCurrentRole(e.target.value)}
        className="border p-2 w-full mb-4 rounded"
      />

      <label className="block text-sm font-medium mb-1">Target Role</label>
      <input
        type="text"
        value={targetRole}
        onChange={(e) => setTargetRole(e.target.value)}
        className="border p-2 w-full mb-4 rounded"
      />

      <label className="block text-sm font-medium mb-1">Current Company</label>
      <input
        type="text"
        value={currentCompany}
        onChange={(e) => setCurrentCompany(e.target.value)}
        className="border p-2 w-full mb-4 rounded"
      />

      <label className="block text-sm font-medium mb-1">Education Institution</label>
      <input
        type="text"
        value={educationInstitution}
        onChange={(e) => setEducationInstitution(e.target.value)}
        className="border p-2 w-full mb-4 rounded"
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-4">
        <div>
          <label className="block text-sm font-medium mb-1">Region</label>
          <select
            value={locale}
            onChange={(e) => setLocale(e.target.value as any)}
            className="border p-2 w-full rounded"
          >
            <option value="india">India</option>
            <option value="us">US</option>
            <option value="global">Global / Other</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">Visible Achievements</label>
          <select
            value={achievementsBand}
            onChange={(e) => setAchievementsBand(e.target.value as any)}
            className="border p-2 w-full rounded"
          >
            <option value="low">Few / not visible yet</option>
            <option value="medium">Some visible achievements</option>
            <option value="high">Many visible achievements</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">Network Strength</label>
          <select
            value={networkStrengthBand}
            onChange={(e) => setNetworkStrengthBand(e.target.value as any)}
            className="border p-2 w-full rounded"
          >
            <option value="low">Limited</option>
            <option value="medium">Moderate</option>
            <option value="high">Strong / influential</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">Aspirational Path</label>
          <select
            value={aspirationTrack}
            onChange={(e) => setAspirationTrack(e.target.value as any)}
            className="border p-2 w-full rounded"
          >
            <option value="business_corporate">Business / Corporate leadership</option>
            <option value="advisory_expert">Advisory / expert leadership</option>
            <option value="founder_entrepreneur">Founder / entrepreneurial leadership</option>
          </select>
        </div>
      </div>

      <label className="block text-sm font-medium mb-1 mt-4">
        Biggest current challenges (optional – up to 3)
      </label>
      <textarea
        placeholder="Challenge 1..."
        value={challenge1}
        onChange={(e) => setChallenge1(e.target.value)}
        className="border p-2 w-full mb-2 rounded"
      />
      <textarea
        placeholder="Challenge 2..."
        value={challenge2}
        onChange={(e) => setChallenge2(e.target.value)}
        className="border p-2 w-full mb-2 rounded"
      />
      <textarea
        placeholder="Challenge 3..."
        value={challenge3}
        onChange={(e) => setChallenge3(e.target.value)}
        className="border p-2 w-full mb-4 rounded"
      />


      <button
        onClick={handleStart}
        className="px-4 py-2 bg-blue-600 text-white rounded"
      >
        Begin
      </button>
    </main>
  );
}
