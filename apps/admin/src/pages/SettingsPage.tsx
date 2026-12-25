import { FormEvent, useCallback, useEffect, useState } from 'react';
import {
  createAdminAccount,
  deleteAdminAccount,
  fetchAdminSettingsStatus,
  listAdminAccounts,
  requestAddAdminOtp,
  requestDeleteAdminOtp,
  type AdminAccountRecord,
  type AdminSettingsStatus,
} from '../api/client';
import { ErrorState, LoadingState } from '../components/StateViews';
import { useAuth } from '../context/AuthContext';

function StatusBadge({ ok, trueLabel = 'Configured', falseLabel = 'Not set' }: { ok: boolean; trueLabel?: string; falseLabel?: string }) {
  return (
    <span
      className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
        ok ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-800'
      }`}
    >
      {ok ? trueLabel : falseLabel}
    </span>
  );
}

export function SettingsPage() {
  const apiUrl = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1';
  const { user: currentUser } = useAuth();

  const [status, setStatus] = useState<AdminSettingsStatus | null>(null);
  const [admins, setAdmins] = useState<AdminAccountRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Add-Admin 2-step form
  const [currentPassword, setCurrentPassword] = useState('');
  const [otpSentTo, setOtpSentTo] = useState<string | null>(null);
  const [otpCode, setOtpCode] = useState('');
  const [newName, setNewName] = useState('');
  const [newEmail, setNewEmail] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [requestingOtp, setRequestingOtp] = useState(false);
  const [creatingAdmin, setCreatingAdmin] = useState(false);

  // Delete-Admin 2-step modal
  const [deletingAdmin, setDeletingAdmin] = useState<AdminAccountRecord | null>(null);
  const [delPassword, setDelPassword] = useState('');
  const [delOtpSentTo, setDelOtpSentTo] = useState<string | null>(null);
  const [delOtpCode, setDelOtpCode] = useState('');
  const [delRequestingOtp, setDelRequestingOtp] = useState(false);
  const [delSubmitting, setDelSubmitting] = useState(false);
  const [delError, setDelError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [st, adminList] = await Promise.all([
        fetchAdminSettingsStatus(),
        listAdminAccounts(),
      ]);
      setStatus(st);
      setAdmins(adminList);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load settings.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleRequestOtp = async () => {
    if (!currentPassword.trim()) {
      setError('Enter your current admin password to receive the Gmail OTP.');
      return;
    }
    setRequestingOtp(true);
    setError(null);
    setNotice(null);
    try {
      const res = await requestAddAdminOtp(currentPassword);
      setOtpSentTo(res.sent_to_masked);
      setNotice(
        `A 6-digit verification OTP was sent to ${res.sent_to_masked}. It expires in ${Math.round(res.expires_in_seconds / 60)} minutes.`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to send Gmail OTP.');
    } finally {
      setRequestingOtp(false);
    }
  };

  const handleCreateAdmin = async (e: FormEvent) => {
    e.preventDefault();
    if (!currentPassword.trim()) {
      setError('Enter your current admin password.');
      return;
    }
    if (!/^\d{6}$/.test(otpCode.trim())) {
      setError('Enter the 6-digit OTP sent to your Gmail.');
      return;
    }
    if (newName.trim().length < 2 || !newEmail.includes('@') || newPassword.length < 8) {
      setError('Provide new admin full name, valid email, and password (min 8 chars).');
      return;
    }
    setCreatingAdmin(true);
    setError(null);
    setNotice(null);
    try {
      const created = await createAdminAccount({
        current_admin_password: currentPassword,
        otp_code: otpCode.trim(),
        full_name: newName.trim(),
        email: newEmail.trim(),
        password: newPassword,
      });
      setNotice(`New admin account created for ${created.full_name} (${created.email}).`);
      setOtpCode('');
      setOtpSentTo(null);
      setNewName('');
      setNewEmail('');
      setNewPassword('');
      setCurrentPassword('');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create new admin account.');
    } finally {
      setCreatingAdmin(false);
    }
  };

  const openDeleteAdminModal = (admin: AdminAccountRecord) => {
    setDeletingAdmin(admin);
    setDelPassword('');
    setDelOtpSentTo(null);
    setDelOtpCode('');
    setDelError(null);
  };

  const handleRequestDeleteOtp = async () => {
    if (!deletingAdmin) return;
    if (!delPassword.trim()) {
      setDelError('Enter your current admin password to receive the deletion OTP.');
      return;
    }
    setDelRequestingOtp(true);
    setDelError(null);
    try {
      const res = await requestDeleteAdminOtp(deletingAdmin.id, delPassword);
      setDelOtpSentTo(res.sent_to_masked);
    } catch (err) {
      setDelError(err instanceof Error ? err.message : 'Failed to send deletion OTP.');
    } finally {
      setDelRequestingOtp(false);
    }
  };

  const handleConfirmDeleteAdmin = async (e: FormEvent) => {
    e.preventDefault();
    if (!deletingAdmin) return;
    if (!delPassword.trim()) {
      setDelError('Enter your current admin password.');
      return;
    }
    if (!/^\d{6}$/.test(delOtpCode.trim())) {
      setDelError('Enter the 6-digit OTP sent to your Gmail.');
      return;
    }
    setDelSubmitting(true);
    setDelError(null);
    try {
      const res = await deleteAdminAccount(deletingAdmin.id, {
        current_admin_password: delPassword,
        otp_code: delOtpCode.trim(),
      });
      setDeletingAdmin(null);
      setDelPassword('');
      setDelOtpCode('');
      setDelOtpSentTo(null);
      setNotice(`Permanently removed admin account: ${res.email}.`);
      await load();
    } catch (err) {
      setDelError(err instanceof Error ? err.message : 'Failed to delete admin account.');
    } finally {
      setDelSubmitting(false);
    }
  };

  if (loading && !status) return <LoadingState message="Loading platform settings..." />;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">Platform Settings & Security</h2>
        <p className="mt-1 text-sm text-slate-500">
          Manage administrator accounts with password + Gmail OTP verification and inspect
          backend integration status. Raw API keys remain strictly backend-only.
        </p>
      </div>

      {error && <ErrorState message={error} onRetry={() => void load()} />}
      {notice && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-semibold text-emerald-800">
          {notice}
        </div>
      )}

      {/* Add Another Admin (Password + Gmail OTP) */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold text-slate-900">
              Add Another Admin (Password + Gmail OTP)
            </h3>
            <p className="text-xs text-slate-500">
              Requires verifying your current admin password and a one-time 6-digit code sent to
              your registered Gmail address.
            </p>
          </div>
          {status && (
            <StatusBadge
              ok={status.gmail_otp_configured}
              trueLabel={`Gmail OTP Ready${status.gmail_sender_masked ? ` (${status.gmail_sender_masked})` : ''}`}
              falseLabel="Gmail SMTP Not Configured"
            />
          )}
        </div>

        <form onSubmit={(e) => void handleCreateAdmin(e)} className="space-y-4">
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-3">
            <p className="text-xs font-bold uppercase tracking-wide text-slate-600">
              Step 1 — Verify Your Identity
            </p>
            <div className="flex flex-wrap gap-2">
              <input
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                placeholder="Your current admin password"
                className="min-w-[220px] flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                autoComplete="current-password"
                required
              />
              <button
                type="button"
                disabled={requestingOtp || !currentPassword}
                onClick={() => void handleRequestOtp()}
                className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
              >
                {requestingOtp
                  ? 'Sending OTP...'
                  : otpSentTo
                  ? 'Resend Gmail OTP'
                  : 'Send OTP to My Gmail'}
              </button>
            </div>
            {otpSentTo && (
              <p className="text-xs font-medium text-emerald-700">
                OTP sent to {otpSentTo}. Check your Gmail inbox (and Spam folder if needed).
              </p>
            )}
          </div>

          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-3">
            <p className="text-xs font-bold uppercase tracking-wide text-slate-600">
              Step 2 — Enter OTP & New Admin Details
            </p>
            <div className="grid gap-3 sm:grid-cols-2">
              <input
                type="text"
                inputMode="numeric"
                maxLength={6}
                value={otpCode}
                onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                placeholder="6-digit Gmail OTP"
                className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-mono tracking-widest"
                required
              />
              <input
                type="text"
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="New Admin Full Name"
                className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                required
              />
              <input
                type="email"
                value={newEmail}
                onChange={(e) => setNewEmail(e.target.value)}
                placeholder="New Admin Email"
                className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                required
              />
              <input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="New Admin Password (min 8 chars)"
                className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                autoComplete="new-password"
                required
              />
            </div>
            <button
              type="submit"
              disabled={creatingAdmin}
              className="rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {creatingAdmin ? 'Verifying & Creating...' : 'Verify OTP & Create Admin'}
            </button>
          </div>
        </form>

        <div className="border-t border-slate-100 pt-4">
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
            Existing Admin Accounts ({admins.length})
          </h4>
          <ul className="divide-y divide-slate-100 text-sm">
            {admins.map((a) => {
              const isSelf = currentUser?.id === a.id || currentUser?.email?.toLowerCase() === a.email.toLowerCase();
              return (
                <li key={a.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <div>
                    <p className="font-semibold text-slate-800">
                      {a.full_name}{' '}
                      {isSelf && (
                        <span className="ml-1 rounded-full bg-brand-100 px-2 py-0.5 text-[10px] font-bold text-brand-700">
                          You
                        </span>
                      )}
                    </p>
                    <p className="text-xs text-slate-500">{a.email}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        a.is_active ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'
                      }`}
                    >
                      {a.is_active ? 'Active' : 'Inactive'}
                    </span>
                    {!isSelf && (
                      <button
                        type="button"
                        onClick={() => openDeleteAdminModal(a)}
                        className="rounded-md border border-rose-200 px-2.5 py-1 text-xs font-semibold text-rose-700 hover:bg-rose-50"
                      >
                        Remove
                      </button>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
        </div>
      </section>

      {/* AI Key & Integration Readiness (non-secret status only) */}
      {status && (
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-bold text-slate-900">
            AI & Email Integration Status (Backend Env Only)
          </h3>
          <p className="mt-1 text-xs text-slate-500">
            Keys are never displayed here. Set primary or fallback keys inside{' '}
            <code className="rounded bg-slate-100 px-1 py-0.5 text-[11px]">apps/backend/.env</code>.
          </p>
          <div className="mt-3 grid gap-3 text-xs sm:grid-cols-2 lg:grid-cols-3">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 flex items-center justify-between gap-2">
              <div>
                <p className="font-semibold text-slate-800">Student AI Doubt Solver</p>
                <p className="text-[11px] text-slate-500">GEMINI_API_KEY</p>
              </div>
              <StatusBadge ok={status.student_ai_configured} />
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 flex items-center justify-between gap-2">
              <div>
                <p className="font-semibold text-slate-800">Student AI Backup Keys</p>
                <p className="text-[11px] text-slate-500">GEMINI_API_KEY_2 .. GEMINI_API_KEY_6</p>
              </div>
              <StatusBadge
                ok={status.student_ai_fallback_configured}
                trueLabel={`${status.student_ai_key_count}/6 keys`}
                falseLabel={`${status.student_ai_key_count}/6 keys`}
              />
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 flex items-center justify-between gap-2">
              <div>
                <p className="font-semibold text-slate-800">Admin Question Generator</p>
                <p className="text-[11px] text-slate-500">GEMINI_QUESTION_GEN_API_KEY</p>
              </div>
              <StatusBadge ok={status.admin_qgen_configured} />
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 flex items-center justify-between gap-2">
              <div>
                <p className="font-semibold text-slate-800">Admin QGen Backup Keys</p>
                <p className="text-[11px] text-slate-500">GEMINI_QUESTION_GEN_API_KEY_2 .. _4</p>
              </div>
              <StatusBadge
                ok={status.admin_qgen_fallback_configured}
                trueLabel={`${status.admin_qgen_key_count}/4 keys`}
                falseLabel={`${status.admin_qgen_key_count}/4 keys`}
              />
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 flex items-center justify-between gap-2">
              <div>
                <p className="font-semibold text-slate-800">Teacher AI Key (Reserved)</p>
                <p className="text-[11px] text-slate-500">GEMINI_TEACHER_API_KEY</p>
              </div>
              <StatusBadge ok={status.teacher_ai_configured} falseLabel="Not enabled" />
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 flex items-center justify-between gap-2">
              <div>
                <p className="font-semibold text-slate-800">Active Gemini Model</p>
                <p className="text-[11px] font-mono text-slate-600">{status.gemini_model}</p>
              </div>
              <StatusBadge ok={true} trueLabel="Active" />
            </div>
          </div>
        </section>
      )}

      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h3 className="text-sm font-bold text-slate-900">Active Academic & Mastery Rules</h3>
        <dl className="mt-3 grid gap-3 text-sm sm:grid-cols-2">
          <div className="rounded-lg bg-slate-50 p-3">
            <dt className="text-xs font-semibold uppercase text-slate-500">
              Chapter Mastery Threshold
            </dt>
            <dd className="mt-1 font-bold text-slate-900">80% (marks-based, current chapter only)</dd>
          </div>
          <div className="rounded-lg bg-slate-50 p-3">
            <dt className="text-xs font-semibold uppercase text-slate-500">
              Adaptive Revision Split
            </dt>
            <dd className="mt-1 font-bold text-slate-900">Ch 1: 100% current • Ch 2+: ~80% / 20%</dd>
          </div>
          <div className="rounded-lg bg-slate-50 p-3">
            <dt className="text-xs font-semibold uppercase text-slate-500">
              Doubt & Notification Soft Expiry
            </dt>
            <dd className="mt-1 font-bold text-slate-900">3 hours after reply / mark read</dd>
          </div>
          <div className="rounded-lg bg-slate-50 p-3">
            <dt className="text-xs font-semibold uppercase text-slate-500">
              Admin API Base URL
            </dt>
            <dd className="mt-1 break-all font-mono text-xs text-slate-800">{apiUrl}</dd>
          </div>
        </dl>
      </div>
      {deletingAdmin && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <form
            onSubmit={(e) => void handleConfirmDeleteAdmin(e)}
            className="w-full max-w-md space-y-4 rounded-xl bg-white p-6 shadow-xl"
          >
            <div>
              <h3 className="text-base font-bold text-rose-700">
                Remove Admin Account (Gmail OTP)
              </h3>
              <p className="mt-1 text-xs text-slate-600">
                You are permanently removing{' '}
                <span className="font-semibold text-slate-900">{deletingAdmin.full_name}</span> (
                {deletingAdmin.email}). Any learning materials they uploaded will be reassigned to
                your account.
              </p>
            </div>

            {delError && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">
                {delError}
              </div>
            )}

            <div className="space-y-3 rounded-lg border border-slate-200 bg-slate-50 p-3.5">
              <p className="text-[11px] font-bold uppercase tracking-wide text-slate-600">
                Step 1 — Verify Your Password & Request OTP
              </p>
              <input
                type="password"
                value={delPassword}
                onChange={(e) => setDelPassword(e.target.value)}
                placeholder="Your current admin password"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                autoComplete="current-password"
                required
              />
              <button
                type="button"
                disabled={delRequestingOtp || !delPassword}
                onClick={() => void handleRequestDeleteOtp()}
                className="w-full rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
              >
                {delRequestingOtp
                  ? 'Sending Delete OTP...'
                  : delOtpSentTo
                  ? 'Resend Delete OTP'
                  : 'Send Delete OTP to My Gmail'}
              </button>
              {delOtpSentTo && (
                <p className="text-xs font-medium text-emerald-700">
                  Deletion OTP sent to {delOtpSentTo}.
                </p>
              )}
            </div>

            <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3.5">
              <p className="text-[11px] font-bold uppercase tracking-wide text-slate-600">
                Step 2 — Enter 6-Digit Gmail OTP
              </p>
              <input
                type="text"
                inputMode="numeric"
                maxLength={6}
                value={delOtpCode}
                onChange={(e) => setDelOtpCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                placeholder="6-digit OTP"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-mono tracking-widest"
                required
              />
            </div>

            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                disabled={delSubmitting}
                onClick={() => setDeletingAdmin(null)}
                className="rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={delSubmitting}
                className="rounded-lg bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-60"
              >
                {delSubmitting ? 'Deleting...' : 'Verify OTP & Delete Admin'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
