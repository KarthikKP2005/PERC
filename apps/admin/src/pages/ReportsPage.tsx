import { FormEvent, useCallback, useEffect, useState } from 'react';
import {
  createCalendarEvent,
  generateWeeklyReports,
  listCalendarEvents,
  listClasses,
  listSubjects,
  listWeeklyReports,
  triggerExamReminders,
  type CalendarEvent,
  type SchoolClass,
  type Subject,
  type WeeklyReportRecord,
} from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews';

export function ReportsPage() {
  const [classes, setClasses] = useState<SchoolClass[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [reports, setReports] = useState<WeeklyReportRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [classId, setClassId] = useState('');
  const [subjectId, setSubjectId] = useState('');
  const [title, setTitle] = useState('');
  const [eventDate, setEventDate] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [clsList, subjList, evList, repList] = await Promise.all([
        listClasses(),
        listSubjects(),
        listCalendarEvents(),
        listWeeklyReports(),
      ]);
      setClasses(clsList);
      setSubjects(subjList);
      setEvents(evList);
      setReports(repList);
      if (!classId && clsList[0]) setClassId(clsList[0].id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load reports and calendar.');
    } finally {
      setLoading(false);
    }
  }, [classId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleAddExam = async (e: FormEvent) => {
    e.preventDefault();
    if (!classId || !title.trim() || !eventDate) {
      setError('Select a class, enter event title, and choose a date.');
      return;
    }
    try {
      setError(null);
      await createCalendarEvent({
        class_id: classId,
        subject_id: subjectId || null,
        event_type: 'exam',
        title: title.trim(),
        event_date: eventDate,
      });
      setTitle('');
      setEventDate('');
      setNotice('Scheduled examination added to Academic Calendar.');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to schedule exam.');
    }
  };

  const handleGenerateReports = async () => {
    try {
      setError(null);
      const generated = await generateWeeklyReports();
      setNotice(`Generated ${generated.length} weekly report(s) with simulated WhatsApp delivery.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to generate weekly reports.');
    }
  };

  const handleExamReminders = async () => {
    try {
      setError(null);
      const res = await triggerExamReminders();
      setNotice(`Dispatched ${res.reminders_dispatched} exam reminder(s) for the next 7 days.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to dispatch reminders.');
    }
  };

  if (loading && classes.length === 0) return <LoadingState message="Loading reports & calendar..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Reports & Academic Calendar</h2>
          <p className="text-sm text-slate-500">
            Generate weekly parent progress reports and manage examination reminders.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => void handleExamReminders()}
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50"
          >
            Send Exam Reminders
          </button>
          <button
            type="button"
            onClick={() => void handleGenerateReports()}
            className="rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700"
          >
            Generate Weekly Reports
          </button>
        </div>
      </div>

      {notice && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-800">
          {notice}
        </div>
      )}
      {error && <ErrorState message={error} onRetry={() => void load()} />}

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <h3 className="text-sm font-semibold text-slate-900">Academic Calendar & Upcoming Exams</h3>
        <form onSubmit={(e) => void handleAddExam(e)} className="grid gap-2 sm:grid-cols-4">
          <select
            value={classId}
            onChange={(e) => {
              setClassId(e.target.value);
              setSubjectId('');
            }}
            className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
          >
            {classes.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.academic_year})
              </option>
            ))}
          </select>
          <select
            value={subjectId}
            onChange={(e) => setSubjectId(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
          >
            <option value="">All Subjects</option>
            {subjects
              .filter((s) => !classId || s.class_id === classId)
              .map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
          </select>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Exam title (e.g., Real Numbers Unit Test)"
            className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            required
          />
          <div className="flex gap-2">
            <input
              type="date"
              value={eventDate}
              onChange={(e) => setEventDate(e.target.value)}
              className="flex-1 rounded-lg border border-slate-300 px-2 py-2 text-xs"
              required
            />
            <button
              type="submit"
              className="rounded-lg bg-slate-900 px-3 py-2 text-xs font-semibold text-white"
            >
              Add
            </button>
          </div>
        </form>

        {events.length === 0 ? (
          <EmptyState title="No calendar events" description="Add upcoming CBSE Class 10 exam dates above." />
        ) : (
          <ul className="divide-y divide-slate-100">
            {events.map((ev) => (
              <li key={ev.id} className="flex items-center justify-between py-2.5 text-sm">
                <span className="font-medium text-slate-800">{ev.title}</span>
                <span className="rounded bg-slate-100 px-2.5 py-0.5 text-xs text-slate-700">
                  {ev.event_date}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <h3 className="text-sm font-semibold text-slate-900">
          Weekly Academic Reports ({reports.length})
        </h3>
        {reports.length === 0 ? (
          <EmptyState
            title="No weekly reports generated yet"
            description="Click 'Generate Weekly Reports' above to prepare parent summaries."
          />
        ) : (
          <div className="space-y-3">
            {reports.map((rep) => (
              <div key={rep.id} className="rounded-lg border border-slate-200 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-bold text-slate-900">
                      {rep.student_name ?? rep.student_id}
                    </p>
                    <p className="text-xs text-slate-500">
                      Window: {rep.week_start} → {rep.week_end}
                    </p>
                  </div>
                  <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
                    WhatsApp: {rep.whatsapp_sim_status}
                  </span>
                </div>
                <p className="mt-2 text-xs text-slate-700">
                  Attendance: {rep.attendance_pct}% • Avg Test: {rep.avg_test_score}% • Practice
                  Accuracy: {rep.practice_accuracy_pct}%
                </p>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
