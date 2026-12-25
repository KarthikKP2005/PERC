import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  fetchAdminAIAnalytics,
  fetchAdminAnalyticsOverview,
  fetchAdminDoubtDetail,
  fetchAdminDoubts,
  fetchAdminStudentAnalytics,
  listClasses,
  listStudents,
  type AdminAIAnalytics,
  type AdminAnalyticsOverview,
  type AdminStudentAnalytics,
  type DoubtOriginType,
  type DoubtStatus,
  type SchoolClass,
  type StudentRecord,
  type TopicDoubtRecord,
} from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews';

export function PerformancePage() {
  type OverviewSubTab = 'coverage' | 'concepts' | 'doubts' | 'ai';
  const [perfTab, setPerfTab] = useState<'individual' | 'overview'>('individual');
  const [overviewSubTab, setOverviewSubTab] = useState<OverviewSubTab>('coverage');
  const [expandedSubjects, setExpandedSubjects] = useState<Record<string, boolean>>({});
  const [expandedChapters, setExpandedChapters] = useState<Record<string, boolean>>({});
  const [classes, setClasses] = useState<SchoolClass[]>([]);
  const [allStudents, setAllStudents] = useState<StudentRecord[]>([]);
  const [filterClassId, setFilterClassId] = useState('');
  const [filterBoard, setFilterBoard] = useState('');
  const [selectedStudentId, setSelectedStudentId] = useState<string | null>(null);
  const [studentDetail, setStudentDetail] = useState<AdminStudentAnalytics | null>(null);
  const [studentLoading, setStudentLoading] = useState(false);

  const [data, setData] = useState<AdminAnalyticsOverview | null>(null);
  const [doubts, setDoubts] = useState<TopicDoubtRecord[]>([]);
  const [selectedDoubt, setSelectedDoubt] = useState<TopicDoubtRecord | null>(null);
  const [studentFilter, setStudentFilter] = useState('');
  const [teacherFilter, setTeacherFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState<'' | DoubtStatus>('');
  const [originFilter, setOriginFilter] = useState<'' | DoubtOriginType>('');
  const [visibilityFilter, setVisibilityFilter] = useState<'all' | 'active' | 'expired'>('all');
  const [threadLoading, setThreadLoading] = useState(false);
  const [aiStats, setAiStats] = useState<AdminAIAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [overview, doubtRows, aiAnalytics, classList, stuList] = await Promise.all([
        fetchAdminAnalyticsOverview(),
        fetchAdminDoubts(),
        fetchAdminAIAnalytics(),
        listClasses(),
        listStudents(),
      ]);
      setData(overview);
      setDoubts(doubtRows);
      setAiStats(aiAnalytics);
      setClasses(classList);
      setAllStudents(stuList);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load analytics.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const filteredDoubts = useMemo(() => {
    const sq = studentFilter.trim().toLowerCase();
    const tq = teacherFilter.trim().toLowerCase();
    return doubts.filter((d) => {
      if (statusFilter && d.status !== statusFilter) return false;
      if (originFilter && d.origin_type !== originFilter) return false;
      if (visibilityFilter === 'active' && d.is_expired) return false;
      if (visibilityFilter === 'expired' && !d.is_expired) return false;
      if (
        sq &&
        !d.student_name.toLowerCase().includes(sq) &&
        !(d.student_email && d.student_email.toLowerCase().includes(sq))
      ) {
        return false;
      }
      if (tq) {
        const assignedMatch = d.assigned_teacher_name?.toLowerCase().includes(tq) ?? false;
        const answeredMatch = d.answered_by_teacher_name?.toLowerCase().includes(tq) ?? false;
        if (!assignedMatch && !answeredMatch) return false;
      }
      return true;
    });
  }, [doubts, originFilter, statusFilter, studentFilter, teacherFilter, visibilityFilter]);

  const groupedConceptAnalytics = useMemo(() => {
    const rows = data?.concept_analytics ?? [];
    const bySubject = new Map<
      string,
      {
        subjectName: string;
        chapters: Map<
          string,
          {
            chapterTitle: string;
            concepts: typeof rows;
          }
        >;
        totalConcepts: number;
        totalStruggling: number;
        accSum: number;
        accCount: number;
      }
    >();

    for (const row of rows) {
      const sKey = row.subject_name || 'General';
      if (!bySubject.has(sKey)) {
        bySubject.set(sKey, {
          subjectName: sKey,
          chapters: new Map(),
          totalConcepts: 0,
          totalStruggling: 0,
          accSum: 0,
          accCount: 0,
        });
      }
      const sBucket = bySubject.get(sKey)!;
      sBucket.totalConcepts += 1;
      sBucket.totalStruggling += row.students_struggling;
      if (row.avg_accuracy_pct !== null) {
        sBucket.accSum += row.avg_accuracy_pct;
        sBucket.accCount += 1;
      }

      const cKey = row.chapter_title || 'General Chapter';
      if (!sBucket.chapters.has(cKey)) {
        sBucket.chapters.set(cKey, { chapterTitle: cKey, concepts: [] });
      }
      sBucket.chapters.get(cKey)!.concepts.push(row);
    }

    return Array.from(bySubject.values())
      .map((s) => ({
        subjectName: s.subjectName,
        totalConcepts: s.totalConcepts,
        totalStruggling: s.totalStruggling,
        avgAccuracyPct:
          s.accCount > 0 ? Math.round((s.accSum / s.accCount) * 10) / 10 : null,
        chapters: Array.from(s.chapters.values()).map((ch) => {
          const accRows = ch.concepts.filter((c) => c.avg_accuracy_pct !== null);
          const chAvg =
            accRows.length > 0
              ? Math.round(
                  (accRows.reduce((sum, c) => sum + (c.avg_accuracy_pct ?? 0), 0) /
                    accRows.length) *
                    10,
                ) / 10
              : null;
          const chStruggling = ch.concepts.reduce((sum, c) => sum + c.students_struggling, 0);
          return {
            chapterTitle: ch.chapterTitle,
            avgAccuracyPct: chAvg,
            totalStruggling: chStruggling,
            concepts: ch.concepts,
          };
        }),
      }))
      .sort((a, b) => a.subjectName.localeCompare(b.subjectName));
  }, [data?.concept_analytics]);

  const filteredStudentsForAnalysis = useMemo(() => {
    return allStudents.filter((s) => {
      if (filterClassId && s.class_id !== filterClassId) return false;
      if (filterBoard && s.education_board !== filterBoard) return false;
      return true;
    });
  }, [allStudents, filterBoard, filterClassId]);

  const handleSelectStudent = async (stuId: string) => {
    setSelectedStudentId(stuId);
    setStudentLoading(true);
    try {
      setStudentDetail(await fetchAdminStudentAnalytics(stuId));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load student analytics.');
    } finally {
      setStudentLoading(false);
    }
  };

  const handleInspectDoubt = async (doubt: TopicDoubtRecord) => {
    setSelectedDoubt(doubt);
    setThreadLoading(true);
    try {
      const detail = await fetchAdminDoubtDetail(doubt.id);
      setSelectedDoubt(detail);
    } catch {
      // Keep list payload visible if detail refresh fails transiently
    } finally {
      setThreadLoading(false);
    }
  };

  if (loading) return <LoadingState message="Loading concept and student analytics..." />;
  if (error) return <ErrorState message={error} onRetry={() => void load()} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Performance Analytics</h2>
          <p className="text-sm text-slate-500">
            Filter by class & board to inspect individual students or review institution overview.
          </p>
        </div>
        <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-sm">
          <button
            type="button"
            onClick={() => setPerfTab('individual')}
            className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
              perfTab === 'individual' ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-50'
            }`}
          >
            Individual Student
          </button>
          <button
            type="button"
            onClick={() => setPerfTab('overview')}
            className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
              perfTab === 'overview' ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-50'
            }`}
          >
            Overview & Monitoring
          </button>
        </div>
      </div>

      {perfTab === 'individual' ? (
        <div className="space-y-5">
          {/* Step 1: Class & Board filters */}
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="mb-3 text-sm font-semibold text-slate-900">
              Filter Students by Class & Board
            </h3>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">Class</label>
                <select
                  value={filterClassId}
                  onChange={(e) => {
                    setFilterClassId(e.target.value);
                    setSelectedStudentId(null);
                    setStudentDetail(null);
                  }}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="">All Classes</option>
                  {classes.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} ({c.academic_year})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">Board</label>
                <select
                  value={filterBoard}
                  onChange={(e) => {
                    setFilterBoard(e.target.value);
                    setSelectedStudentId(null);
                    setStudentDetail(null);
                  }}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="">All Boards</option>
                  <option value="CBSE">CBSE</option>
                  <option value="ICSE">ICSE</option>
                  <option value="STATE_BOARD">State Board</option>
                  <option value="OTHER">Other</option>
                </select>
              </div>
            </div>

            <div className="mt-4">
              <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
                Matching Students ({filteredStudentsForAnalysis.length})
              </p>
              {filteredStudentsForAnalysis.length === 0 ? (
                <EmptyState
                  title="No students match selected filters"
                  description="Try choosing a different class or board above."
                />
              ) : (
                <div className="flex flex-wrap gap-2">
                  {filteredStudentsForAnalysis.map((st) => {
                    const active = selectedStudentId === st.student_id;
                    return (
                      <button
                        key={st.student_id}
                        type="button"
                        onClick={() => void handleSelectStudent(st.student_id)}
                        className={`rounded-lg border px-3.5 py-2 text-left text-xs font-semibold transition ${
                          active
                            ? 'border-brand-600 bg-brand-600 text-white shadow-sm'
                            : 'border-slate-200 bg-slate-50 text-slate-800 hover:border-brand-300 hover:bg-brand-50'
                        }`}
                      >
                        <div>{st.full_name}</div>
                        <div
                          className={`text-[10px] font-normal ${
                            active ? 'text-white/80' : 'text-slate-500'
                          }`}
                        >
                          {st.class_name ?? 'Class'} • {st.board_display ?? st.education_board}
                        </div>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          </section>

          {studentLoading ? (
            <LoadingState message="Loading individual student performance..." />
          ) : studentDetail ? (
            <div className="space-y-4">
              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <h3 className="text-base font-bold text-slate-900">
                  {studentDetail.progress.student_name}
                </h3>
                <div className="mt-3 grid gap-3 sm:grid-cols-4">
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <p className="text-[11px] font-semibold uppercase text-slate-500">Overall Accuracy</p>
                    <p className="mt-1 text-xl font-bold text-slate-900">
                      {studentDetail.progress.overall_accuracy_pct !== null
                        ? `${studentDetail.progress.overall_accuracy_pct}%`
                        : '—'}
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <p className="text-[11px] font-semibold uppercase text-slate-500">Practice Accuracy</p>
                    <p className="mt-1 text-xl font-bold text-slate-900">
                      {studentDetail.progress.practice_accuracy_pct !== null
                        ? `${studentDetail.progress.practice_accuracy_pct}%`
                        : '—'}
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <p className="text-[11px] font-semibold uppercase text-slate-500">Attempted Qs</p>
                    <p className="mt-1 text-xl font-bold text-slate-900">
                      {studentDetail.progress.total_questions_attempted}
                    </p>
                  </div>
                  <div className="rounded-lg border border-rose-200 bg-rose-50 p-3">
                    <p className="text-[11px] font-semibold uppercase text-rose-700">Weak Concepts</p>
                    <p className="mt-1 text-xl font-bold text-rose-800">
                      {studentDetail.weak_concepts.weak_concepts.length}
                    </p>
                  </div>
                </div>
              </section>

              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <h4 className="mb-3 text-sm font-semibold text-slate-900">Subject Performance</h4>
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {studentDetail.progress.subject_performance.map((sp) => (
                    <div key={sp.subject_id} className="rounded-lg border border-slate-200 p-3.5">
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-semibold text-slate-900">{sp.subject_name}</span>
                        <span className="text-xs font-bold text-brand-700">
                          {sp.accuracy_pct !== null ? `${sp.accuracy_pct}%` : 'No data'}
                        </span>
                      </div>
                      <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                        <div
                          className="h-full rounded-full bg-brand-600"
                          style={{ width: `${Math.min(100, sp.accuracy_pct ?? 0)}%` }}
                        />
                      </div>
                      <p className="mt-1.5 text-xs text-slate-500">
                        Mastered {sp.mastered_concepts}/{sp.total_core_concepts} • {sp.attempted_questions} attempted
                      </p>
                    </div>
                  ))}
                </div>
              </section>

              {studentDetail.weak_concepts.weak_concepts.length > 0 && (
                <section className="rounded-xl border border-rose-200 bg-white p-5 shadow-sm">
                  <h4 className="mb-2 text-sm font-semibold text-rose-800">Weak Concepts</h4>
                  <ul className="divide-y divide-slate-100 text-xs">
                    {studentDetail.weak_concepts.weak_concepts.map((wc) => (
                      <li key={wc.concept_id} className="flex items-center justify-between py-2">
                        <div>
                          <p className="font-semibold text-slate-900">{wc.concept_title}</p>
                          <p className="text-slate-500">
                            {wc.subject_name} • {wc.chapter_title}
                          </p>
                        </div>
                        <span className="rounded-full bg-rose-100 px-2.5 py-0.5 font-semibold text-rose-700">
                          {wc.recent_accuracy_pct}% ({wc.attempted_count} Qs)
                        </span>
                      </li>
                    ))}
                  </ul>
                </section>
              )}

              {studentDetail.progress.test_history.length > 0 && (
                <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h4 className="mb-2 text-sm font-semibold text-slate-900">Recent Test History</h4>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="border-b border-slate-200 bg-slate-50 uppercase text-slate-500">
                        <tr>
                          <th className="px-3 py-2">Assessment</th>
                          <th className="px-3 py-2">Score</th>
                          <th className="px-3 py-2">Accuracy</th>
                          <th className="px-3 py-2">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {studentDetail.progress.test_history.slice(0, 10).map((th) => (
                          <tr key={th.attempt_id}>
                            <td className="px-3 py-2 font-semibold text-slate-800">{th.title}</td>
                            <td className="px-3 py-2">
                              {th.total_score}/{th.max_score}
                            </td>
                            <td className="px-3 py-2">{th.accuracy_pct}%</td>
                            <td className="px-3 py-2 capitalize">{th.status}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>
              )}
            </div>
          ) : null}
        </div>
      ) : (
        <div className="space-y-5">
          {/* Organized Overview Sub-Tabs */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-2 shadow-sm">
            <div className="flex flex-wrap gap-1">
              {(
                [
                  {
                    key: 'coverage',
                    label: `Subject & Attention (${data.students_requiring_attention.length})`,
                  },
                  {
                    key: 'concepts',
                    label: `Concept-Wise Analysis (${data.concept_analytics.length})`,
                  },
                  { key: 'doubts', label: `Doubt Monitoring (${doubts.length})` },
                  { key: 'ai', label: 'AI Usage' },
                ] as { key: OverviewSubTab; label: string }[]
              ).map((t) => (
                <button
                  key={t.key}
                  type="button"
                  onClick={() => setOverviewSubTab(t.key)}
                  className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                    overviewSubTab === t.key
                      ? 'bg-brand-600 text-white shadow-sm'
                      : 'text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
            <div className="flex flex-wrap gap-2 px-2 text-[11px] font-semibold text-slate-600">
              <span className="rounded-md bg-slate-100 px-2 py-1">
                {data.subject_analytics?.length ?? 0} Subjects
              </span>
              <span className="rounded-md bg-rose-50 px-2 py-1 text-rose-700">
                {data.students_requiring_attention.length} Flagged
              </span>
              <span className="rounded-md bg-indigo-50 px-2 py-1 text-indigo-700">
                {doubts.filter((d) => d.status === 'open').length} Open Doubts
              </span>
            </div>
          </div>

          {overviewSubTab === 'coverage' && (
            <div className="space-y-5">
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-semibold text-slate-900">
          Subject Coverage & Performance ({data.subject_analytics?.length ?? 0})
        </h3>
        {!data.subject_analytics || data.subject_analytics.length === 0 ? (
          <EmptyState
            title="No subjects configured yet"
            description="Create subjects in Academic Management to monitor coverage and accuracy."
          />
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {data.subject_analytics.map((sa) => (
              <div key={sa.subject_id} className="rounded-lg border border-slate-200 p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-sm font-semibold text-slate-900">{sa.subject_name}</p>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
                    {sa.subject_code}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  {sa.chapters_count} chapter(s) • {sa.concepts_count} concept(s) •{' '}
                  {sa.enrolled_students_count} enrolled
                </p>
                <p className="mt-2 text-xs font-bold text-brand-700">
                  Avg Accuracy:{' '}
                  {sa.avg_accuracy_pct !== null ? `${sa.avg_accuracy_pct}%` : 'No evaluated attempts yet'}
                </p>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-semibold text-slate-900">
          Students Requiring Attention ({data.students_requiring_attention.length})
        </h3>
        {data.students_requiring_attention.length === 0 ? (
          <EmptyState
            title="No students currently flagged"
            description="Students below mastery thresholds (after minimum attempts) appear here."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2.5">Student</th>
                  <th className="px-4 py-2.5">Class</th>
                  <th className="px-4 py-2.5">Weak Concepts</th>
                  <th className="px-4 py-2.5">Overall Accuracy</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.students_requiring_attention.map((st) => (
                  <tr key={st.student_id}>
                    <td className="px-4 py-2.5 font-semibold text-slate-800">{st.student_name}</td>
                    <td className="px-4 py-2.5 text-xs text-slate-600">{st.class_name ?? '—'}</td>
                    <td className="px-4 py-2.5">
                      <span className="rounded-full bg-rose-100 px-2.5 py-0.5 text-xs font-semibold text-rose-700">
                        {st.weak_concepts_count}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-xs text-slate-700">
                      {st.overall_accuracy_pct !== null ? `${st.overall_accuracy_pct}%` : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
            </div>
          )}

          {overviewSubTab === 'concepts' && (
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">
              Concept-Wise Analysis (Subject → Chapter → Concepts)
            </h3>
            <p className="text-xs text-slate-500">
              Expand a subject, then a chapter, to inspect concept accuracy and struggling counts.
            </p>
          </div>
          {groupedConceptAnalytics.length > 0 && (
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => {
                  const sMap: Record<string, boolean> = {};
                  const cMap: Record<string, boolean> = {};
                  for (const s of groupedConceptAnalytics) {
                    sMap[s.subjectName] = true;
                    for (const ch of s.chapters) {
                      cMap[`${s.subjectName}::${ch.chapterTitle}`] = true;
                    }
                  }
                  setExpandedSubjects(sMap);
                  setExpandedChapters(cMap);
                }}
                className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                Expand All
              </button>
              <button
                type="button"
                onClick={() => {
                  setExpandedSubjects({});
                  setExpandedChapters({});
                }}
                className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                Collapse All
              </button>
            </div>
          )}
        </div>
        {groupedConceptAnalytics.length === 0 ? (
          <EmptyState
            title="No concept analytics yet"
            description="Initialize CBSE Class 10 chapters and record student attempts to populate concept metrics."
          />
        ) : (
          <div className="space-y-3">
            {groupedConceptAnalytics.map((subj) => {
              const sOpen = expandedSubjects[subj.subjectName] ?? true;
              return (
                <div
                  key={subj.subjectName}
                  className="overflow-hidden rounded-xl border border-slate-200 bg-white"
                >
                  <button
                    type="button"
                    onClick={() =>
                      setExpandedSubjects((prev) => ({
                        ...prev,
                        [subj.subjectName]: !sOpen,
                      }))
                    }
                    className="flex w-full flex-wrap items-center justify-between gap-2 bg-slate-900 px-4 py-3 text-left text-white transition hover:bg-slate-800"
                  >
                    <div className="flex items-center gap-2.5">
                      <span className="text-xs font-mono text-slate-300">{sOpen ? '▼' : '▶'}</span>
                      <span className="text-sm font-bold">{subj.subjectName}</span>
                      <span className="rounded-full bg-white/15 px-2 py-0.5 text-[11px] font-medium">
                        {subj.chapters.length} chapter(s) • {subj.totalConcepts} concept(s)
                      </span>
                    </div>
                    <div className="flex items-center gap-2 text-xs">
                      <span className="rounded bg-amber-400/20 px-2 py-0.5 font-semibold text-amber-200">
                        Struggling: {subj.totalStruggling}
                      </span>
                      <span className="rounded bg-white/15 px-2 py-0.5 font-bold">
                        {subj.avgAccuracyPct !== null ? `${subj.avgAccuracyPct}% avg` : 'No data'}
                      </span>
                    </div>
                  </button>

                  {sOpen && (
                    <div className="divide-y divide-slate-200 bg-slate-50/60 p-3 space-y-2.5">
                      {subj.chapters.map((ch) => {
                        const chKey = `${subj.subjectName}::${ch.chapterTitle}`;
                        const chOpen = expandedChapters[chKey] ?? true;
                        return (
                          <div
                            key={chKey}
                            className="overflow-hidden rounded-lg border border-slate-200 bg-white"
                          >
                            <button
                              type="button"
                              onClick={() =>
                                setExpandedChapters((prev) => ({
                                  ...prev,
                                  [chKey]: !chOpen,
                                }))
                              }
                              className="flex w-full flex-wrap items-center justify-between gap-2 bg-slate-100 px-3.5 py-2.5 text-left transition hover:bg-slate-200/70"
                            >
                              <div className="flex items-center gap-2">
                                <span className="text-[11px] font-mono text-slate-500">
                                  {chOpen ? '▼' : '▶'}
                                </span>
                                <span className="text-xs font-bold text-slate-900">
                                  {ch.chapterTitle}
                                </span>
                                <span className="text-[11px] text-slate-500">
                                  ({ch.concepts.length} concept{ch.concepts.length === 1 ? '' : 's'})
                                </span>
                              </div>
                              <div className="flex items-center gap-2 text-[11px]">
                                <span className="rounded bg-amber-100 px-2 py-0.5 font-semibold text-amber-800">
                                  Struggling: {ch.totalStruggling}
                                </span>
                                <span className="font-bold text-slate-800">
                                  {ch.avgAccuracyPct !== null
                                    ? `${ch.avgAccuracyPct}%`
                                    : 'No data'}
                                </span>
                              </div>
                            </button>

                            {chOpen && (
                              <div className="divide-y divide-slate-100 px-3.5 py-1">
                                {ch.concepts.map((c) => (
                                  <div key={c.concept_id} className="py-2.5">
                                    <div className="flex flex-wrap items-center justify-between gap-2">
                                      <p className="text-xs font-semibold text-slate-900">
                                        {c.concept_title}
                                      </p>
                                      <div className="flex items-center gap-2.5 text-[11px]">
                                        <span className="text-slate-600">
                                          Assessed: {c.students_assessed}
                                        </span>
                                        <span className="rounded bg-amber-100 px-2 py-0.5 font-semibold text-amber-800">
                                          Struggling: {c.students_struggling}
                                        </span>
                                        <span className="w-20 text-right font-bold text-slate-900">
                                          {c.avg_accuracy_pct !== null
                                            ? `${c.avg_accuracy_pct}%`
                                            : 'Insufficient'}
                                        </span>
                                      </div>
                                    </div>
                                    {c.avg_accuracy_pct !== null && (
                                      <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                                        <div
                                          className={`h-full rounded-full ${
                                            c.avg_accuracy_pct < 50
                                              ? 'bg-rose-500'
                                              : c.avg_accuracy_pct < 75
                                              ? 'bg-amber-500'
                                              : 'bg-emerald-500'
                                          }`}
                                          style={{
                                            width: `${Math.min(100, Math.max(0, c.avg_accuracy_pct))}%`,
                                          }}
                                        />
                                      </div>
                                    )}
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </section>
          )}

          {overviewSubTab === 'doubts' && (
      <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">
              Topic Doubt Clearance Monitoring ({filteredDoubts.length} of {doubts.length})
            </h3>
            <p className="text-xs text-slate-500">
              Read-only audit log of active & expired student–teacher doubt threads and AI escalations.
            </p>
          </div>
          <span className="rounded-full border border-slate-300 bg-slate-50 px-2.5 py-0.5 text-[11px] font-semibold text-slate-600">
            Read-Only Admin Oversight
          </span>
        </div>

        <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
          <input
            type="text"
            value={studentFilter}
            onChange={(e) => setStudentFilter(e.target.value)}
            placeholder="Filter by student..."
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs text-slate-800 focus:border-brand-500 focus:outline-none"
          />
          <input
            type="text"
            value={teacherFilter}
            onChange={(e) => setTeacherFilter(e.target.value)}
            placeholder="Filter by teacher..."
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs text-slate-800 focus:border-brand-500 focus:outline-none"
          />
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as '' | DoubtStatus)}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs text-slate-800 focus:border-brand-500 focus:outline-none"
          >
            <option value="">All Statuses</option>
            <option value="open">Open</option>
            <option value="answered">Answered</option>
            <option value="resolved">Resolved</option>
          </select>
          <select
            value={originFilter}
            onChange={(e) => setOriginFilter(e.target.value as '' | DoubtOriginType)}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs text-slate-800 focus:border-brand-500 focus:outline-none"
          >
            <option value="">All Sources</option>
            <option value="direct">Direct Student Doubt</option>
            <option value="ai_escalation">AI Escalation</option>
          </select>
          <select
            value={visibilityFilter}
            onChange={(e) => setVisibilityFilter(e.target.value as 'all' | 'active' | 'expired')}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs text-slate-800 focus:border-brand-500 focus:outline-none"
          >
            <option value="all">Active & Expired</option>
            <option value="active">Active Queue Only</option>
            <option value="expired">Expired (&gt;3h) Only</option>
          </select>
        </div>

        {selectedDoubt ? (
          <div className="rounded-xl border border-brand-200 bg-slate-50 p-4 space-y-3">
            <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-200 pb-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <p className="text-sm font-bold text-slate-900">{selectedDoubt.concept_title}</p>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                      selectedDoubt.status === 'resolved'
                        ? 'bg-indigo-100 text-indigo-800'
                        : selectedDoubt.status === 'answered'
                        ? 'bg-emerald-100 text-emerald-700'
                        : 'bg-amber-100 text-amber-800'
                    }`}
                  >
                    {selectedDoubt.status}
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                      selectedDoubt.is_expired
                        ? 'bg-slate-200 text-slate-700'
                        : 'bg-sky-100 text-sky-800'
                    }`}
                  >
                    {selectedDoubt.is_expired ? 'Expired (>3h archive)' : 'Active Thread'}
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                      selectedDoubt.origin_type === 'ai_escalation'
                        ? 'bg-purple-100 text-purple-800'
                        : 'bg-slate-100 text-slate-700'
                    }`}
                  >
                    {selectedDoubt.origin_type === 'ai_escalation' ? 'AI Escalation' : 'Direct Doubt'}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-600">
                  {selectedDoubt.subject_name} • {selectedDoubt.chapter_title}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedDoubt(null)}
                className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
              >
                Close History
              </button>
            </div>

            <div className="grid gap-2 text-xs text-slate-700 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <span className="font-semibold text-slate-500">Student:</span>{' '}
                {selectedDoubt.student_name}
                {selectedDoubt.student_email ? ` (${selectedDoubt.student_email})` : ''}
              </div>
              <div>
                <span className="font-semibold text-slate-500">Assigned Teacher:</span>{' '}
                {selectedDoubt.assigned_teacher_name ??
                  selectedDoubt.answered_by_teacher_name ??
                  'Unassigned'}
              </div>
              <div>
                <span className="font-semibold text-slate-500">Created:</span>{' '}
                {new Date(selectedDoubt.created_at).toLocaleString()}
              </div>
              <div>
                <span className="font-semibold text-slate-500">Resolution:</span>{' '}
                {selectedDoubt.resolved_at
                  ? `Resolved ${new Date(selectedDoubt.resolved_at).toLocaleString()}${
                      selectedDoubt.resolved_by_name ? ` by ${selectedDoubt.resolved_by_name}` : ''
                    }`
                  : 'Not marked resolved'}
              </div>
              {selectedDoubt.origin_type === 'ai_escalation' ? (
                <div className="sm:col-span-2 lg:col-span-4 rounded-lg border border-purple-200 bg-purple-50 px-3 py-2 text-purple-900">
                  <span className="font-semibold">AI Escalation Source:</span>{' '}
                  {selectedDoubt.ai_session_title ?? 'AI Doubt Session'}{' '}
                  {selectedDoubt.ai_session_id ? `(Session ${selectedDoubt.ai_session_id})` : ''}
                  {selectedDoubt.escalated_at
                    ? ` • Escalated ${new Date(selectedDoubt.escalated_at).toLocaleString()}`
                    : ''}
                </div>
              ) : null}
              {selectedDoubt.is_expired ? (
                <div className="sm:col-span-2 lg:col-span-4 text-[11px] text-slate-500">
                  Hidden from Student &amp; Teacher active queues after 3-hour expiry
                  {selectedDoubt.expired_at
                    ? ` (${new Date(selectedDoubt.expired_at).toLocaleString()})`
                    : ''}. Full communication history preserved for Admin audit.
                </div>
              ) : null}
            </div>

            <div className="space-y-2 pt-1">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Complete Communication History ({selectedDoubt.messages.length} message
                {selectedDoubt.messages.length === 1 ? '' : 's'})
                {threadLoading ? ' • Refreshing...' : ''}
              </p>
              {selectedDoubt.messages.map((m) => (
                <div
                  key={`${m.id}-${m.is_initial_doubt ? 'init' : 'msg'}`}
                  className={`rounded-lg border p-3 text-xs ${
                    m.sender_role === 'teacher'
                      ? 'border-emerald-200 bg-emerald-50/70'
                      : 'border-slate-200 bg-white'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-slate-900">{m.sender_name}</span>
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                          m.sender_role === 'teacher'
                            ? 'bg-emerald-200 text-emerald-900'
                            : 'bg-brand-100 text-brand-800'
                        }`}
                      >
                        {m.sender_role}
                      </span>
                      {m.is_initial_doubt ? (
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-600">
                          Original Doubt
                        </span>
                      ) : null}
                    </div>
                    <span className="text-[11px] text-slate-500">
                      {new Date(m.created_at).toLocaleString()}
                    </span>
                  </div>
                  <p className="mt-1.5 whitespace-pre-wrap text-slate-800">{m.message_text}</p>
                </div>
              ))}
            </div>
          </div>
        ) : null}

        {filteredDoubts.length === 0 ? (
          <EmptyState
            title="No matching doubts"
            description="Adjust filters or wait for student doubts and AI escalations to appear here."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2.5">Topic &amp; Source</th>
                  <th className="px-4 py-2.5">Student &amp; Teacher</th>
                  <th className="px-4 py-2.5">Doubt Preview</th>
                  <th className="px-4 py-2.5">Status &amp; Queue</th>
                  <th className="px-4 py-2.5 text-right">History</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredDoubts.map((d) => (
                  <tr
                    key={d.id}
                    className={selectedDoubt?.id === d.id ? 'bg-brand-50/40' : undefined}
                  >
                    <td className="px-4 py-2.5">
                      <p className="font-semibold text-slate-800">{d.concept_title}</p>
                      <p className="text-xs text-slate-500">
                        {d.subject_name} • {d.chapter_title}
                      </p>
                      <span
                        className={`mt-1 inline-block rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                          d.origin_type === 'ai_escalation'
                            ? 'bg-purple-100 text-purple-800'
                            : 'bg-slate-100 text-slate-600'
                        }`}
                      >
                        {d.origin_type === 'ai_escalation' ? 'AI Escalation' : 'Direct'}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-xs">
                      <p className="font-semibold text-slate-800">{d.student_name}</p>
                      <p className="text-slate-500">
                        Teacher:{' '}
                        {d.assigned_teacher_name ?? d.answered_by_teacher_name ?? 'Unassigned'}
                      </p>
                    </td>
                    <td className="px-4 py-2.5 text-xs text-slate-700">
                      <p className="line-clamp-2 max-w-xs">{d.doubt_text}</p>
                      <p className="mt-1 text-[11px] text-slate-400">
                        {d.message_count} message{d.message_count === 1 ? '' : 's'} •{' '}
                        {new Date(d.created_at).toLocaleDateString()}
                      </p>
                    </td>
                    <td className="px-4 py-2.5">
                      <div className="flex flex-col items-start gap-1">
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                            d.status === 'resolved'
                              ? 'bg-indigo-100 text-indigo-800'
                              : d.status === 'answered'
                              ? 'bg-emerald-100 text-emerald-700'
                              : 'bg-amber-100 text-amber-800'
                          }`}
                        >
                          {d.status}
                        </span>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                            d.is_expired
                              ? 'bg-slate-200 text-slate-700'
                              : 'bg-sky-100 text-sky-800'
                          }`}
                        >
                          {d.is_expired ? 'Expired (>3h)' : 'Active'}
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => void handleInspectDoubt(d)}
                        className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        Inspect Thread
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
          )}

          {overviewSubTab === 'ai' && (
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            AI Doubt Session Analytics (Gemini Usage Oversight)
          </h3>
          <p className="text-xs text-slate-500">
            Aggregate usage, token estimates, and API quota/error telemetry (private student chats omitted).
          </p>
        </div>

        {!aiStats ? (
          <EmptyState title="No AI telemetry loaded" description="Telemetry appears once sessions run." />
        ) : (
          <>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-medium text-slate-500">AI Sessions</p>
                <p className="mt-1 text-xl font-bold text-slate-900">{aiStats.total_sessions}</p>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-medium text-slate-500">Total Messages</p>
                <p className="mt-1 text-xl font-bold text-slate-900">{aiStats.total_messages}</p>
                <p className="text-[11px] text-slate-500">
                  {aiStats.student_messages} student • {aiStats.assistant_messages} AI
                </p>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-medium text-slate-500">API Errors / Quota</p>
                <p className="mt-1 text-xl font-bold text-rose-700">
                  {aiStats.api_errors_count} / {aiStats.quota_failures_count}
                </p>
                <p className="text-[11px] text-slate-500">Errors / Quota failures</p>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-medium text-slate-500">Tokens Used</p>
                <p className="mt-1 text-xl font-bold text-slate-900">
                  {aiStats.total_tokens.toLocaleString()}
                </p>
                <p className="text-[11px] text-slate-500">
                  In {aiStats.total_prompt_tokens} • Out {aiStats.total_candidates_tokens}
                </p>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-medium text-slate-500">Approx. Cost (USD)</p>
                <p className="mt-1 text-xl font-bold text-slate-900">
                  ${aiStats.estimated_cost_usd.toFixed(4)}
                </p>
                <p className="text-[11px] text-slate-500">Reference flash estimate</p>
              </div>
            </div>

            <div className="grid gap-4 lg:grid-cols-2">
              <div className="rounded-lg border border-slate-200 p-3">
                <h4 className="mb-2 text-xs font-semibold uppercase text-slate-600">
                  Usage by Subject
                </h4>
                {aiStats.usage_by_subject.length === 0 ? (
                  <p className="text-xs text-slate-500">No AI Doubt sessions started yet.</p>
                ) : (
                  <ul className="divide-y divide-slate-100 text-xs">
                    {aiStats.usage_by_subject.map((s) => (
                      <li key={s.subject_id} className="flex items-center justify-between py-2">
                        <span className="font-semibold text-slate-800">{s.subject_name}</span>
                        <span className="text-slate-600">
                          {s.sessions_count} sessions • {s.messages_count} msgs
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="rounded-lg border border-slate-200 p-3">
                <h4 className="mb-2 text-xs font-semibold uppercase text-slate-600">
                  Usage by Chapter
                </h4>
                {aiStats.usage_by_chapter.length === 0 ? (
                  <p className="text-xs text-slate-500">No chapter usage recorded yet.</p>
                ) : (
                  <ul className="divide-y divide-slate-100 text-xs">
                    {aiStats.usage_by_chapter.map((ch, idx) => (
                      <li
                        key={`${ch.chapter_id ?? 'gen'}-${idx}`}
                        className="flex items-center justify-between py-2"
                      >
                        <div>
                          <p className="font-semibold text-slate-800">{ch.chapter_title}</p>
                          <p className="text-[11px] text-slate-500">{ch.subject_name}</p>
                        </div>
                        <span className="text-slate-600">
                          {ch.sessions_count} sessions • {ch.messages_count} msgs
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </>
        )}
      </section>
          )}
        </div>
      )}
    </div>
  );
}
