"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { useAuth } from "@/components/auth/AuthProvider";
import { authApi } from "@/lib/api";

export default function ProfilePage() {
  const { user, loading, refreshUser } = useAuth();
  const [fullName, setFullName] = useState("");
  const [defaultTrials, setDefaultTrials] = useState(3);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (user) {
      setFullName(user.full_name);
      const t = Number(user.preferences?.default_trials ?? 3);
      setDefaultTrials(Number.isFinite(t) ? t : 3);
    }
  }, [user]);

  const onSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setStatusMsg(null);
    setErrorMsg(null);
    try {
      await authApi.updateMe({
        full_name: fullName,
        preferences: { default_trials: defaultTrials },
      });
      await refreshUser();
      setStatusMsg("Profile and experiment preferences saved.");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Update failed.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell title="Operator Profile" subtitle="Identity & RBAC Telemetry">
      {loading ? (
        <p className="font-mono text-xs text-neutral-400">LOADING PROFILE...</p>
      ) : !user ? (
        <div className="cbham-panel p-8">
          <p className="text-sm text-neutral-300">
            Authentication required to manage your profile.
          </p>
          <Link
            href="/auth/login"
            className="mt-4 inline-block border border-white bg-white px-5 py-2.5 font-mono text-xs font-semibold uppercase tracking-[0.14em] text-black"
          >
            Sign In
          </Link>
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="cbham-panel p-6 lg:col-span-5 space-y-4">
            <p className="cbham-label">Account Identity</p>
            <div>
              <p className="text-xs text-neutral-500">Email</p>
              <p className="font-mono text-sm text-white">{user.email}</p>
            </div>
            <div>
              <p className="text-xs text-neutral-500">Assigned Role</p>
              <p className="font-mono text-sm uppercase text-signal-blue">
                {user.role}
              </p>
            </div>
            <div>
              <p className="text-xs text-neutral-500">Account UUID</p>
              <p className="font-mono text-xs text-neutral-400 break-all">
                {user.id}
              </p>
            </div>
          </div>

          <form onSubmit={onSave} className="cbham-panel p-6 lg:col-span-7 space-y-5">
            <p className="cbham-label">Update Profile Preferences</p>
            <div>
              <label className="cbham-label block">Full Name</label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="mt-2 w-full border border-hairline bg-obsidian px-3.5 py-2.5 text-sm text-white outline-none focus:border-signal-blue"
              />
            </div>
            <div>
              <label className="cbham-label block">Default Repeated Trials</label>
              <input
                type="number"
                min={1}
                max={20}
                value={defaultTrials}
                onChange={(e) => setDefaultTrials(Number(e.target.value))}
                className="mt-2 w-40 border border-hairline bg-obsidian px-3.5 py-2.5 font-mono text-sm text-white outline-none focus:border-signal-blue"
              />
            </div>

            {statusMsg ? (
              <p className="border border-signal-green/40 bg-signal-green/10 px-3.5 py-2 font-mono text-xs text-signal-green">
                {statusMsg}
              </p>
            ) : null}
            {errorMsg ? (
              <p className="border border-signal-red/40 bg-signal-red/10 px-3.5 py-2 font-mono text-xs text-signal-red">
                {errorMsg}
              </p>
            ) : null}

            <button
              type="submit"
              disabled={saving}
              className="border border-white bg-white px-6 py-2.5 font-mono text-xs font-semibold uppercase tracking-[0.14em] text-black hover:bg-neutral-200 disabled:opacity-50"
            >
              {saving ? "Saving..." : "Save Preferences"}
            </button>
          </form>
        </div>
      )}
    </AppShell>
  );
}
