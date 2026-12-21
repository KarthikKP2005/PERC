import { FormEvent, useCallback, useEffect, useState } from 'react';
import {
  autoAssembleAdminTest,
  createAdminTest,
  getAdminTestDetail,
  listAdminTests,
  listTeachers,
  updateAdminTestStatus,
  type Chapter,
  type QuestionPaperSetDetail,
  type QuestionPaperSetRecord,
  type QuestionRecord,
  type QuestionSetStatus,
  type QuestionSetType,
  type Subject,
  type TeacherRecord,
} from '../api/client';
import { EmptyState } from './StateViews';

interface Props {
  selectedSubjectId: string;
  selectedChapterId: string;
  subjects: Subject[];
  chapters: Chapter[];
  chapterQuestions: QuestionRecord[];
  onNotice: (msg: string) => void;
  onError: (msg: string) => void;
}

export function QuestionPaperSetSection({
  selectedSubjectId,
  selectedChapterId,
  subjects,
  chapters,
  chapterQuestions,
  onNotice,
  onError,
}: Props) {
  const [mode, setMode] = useState<'blueprint' | 'manual'>('blueprint');
  const [tests, setTests] = useState<QuestionPaperSetRecord[]>([]);
  const [teachers, setTeachers] = useState<TeacherRecord[]>([]);
  const [loadingTests, setLoadingTests] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const [title, setTitle] = useState('');
  const [scopeChapterOnly, setScopeChapterOnly] = useState(true);
  const [testType, setTestType] = useState<QuestionSetType>('weekly');
  const [durationMins, setDurationMins] = useState('30');
  const [teacherId, setTeacherId] = useState('');
  const [status, setStatus] = useState<QuestionSetStatus>('published');
  const [easyCount, setEasyCount] = useState('2');
  const [mediumCount, setMediumCount] = useState('2');
  const [hardCount, setHardCount] = useState('1');
  const [selectedQuestionIds, setSelectedQuestionIds] = useState<string[]>([]);
  const [inspectedSet, setInspectedSet] = useState<QuestionPaperSetDetail | null>(null);

  const activeSubject = subjects.find((s) => s.id === selectedSubjectId);
  const activeChapter = chapters.find((c) => c.id === selectedChapterId);
  const activeChapterQuestions = chapterQuestions.filter((q) => q.is_active);

  const loadSets = useCallback(async () => {
    if (!selectedSubjectId) {
      setTests([]);
      return;
    }
    setLoadingTests(true);
    try {
      const [testRows, teacherRows] = await Promise.all([
        listAdminTests({ subjectId: selectedSubjectId }),
        listTeachers(),
      ]);
      setTests(testRows);
      setTeachers(teacherRows);
    } catch (err) {
      onError(err instanceof Error ? err.message : 'Unable to load question paper sets.');
    } finally {
      setLoadingTests(false);
    }
  }, [selectedSubjectId, onError]);

  useEffect(() => {
    setSelectedQuestionIds([]);
    setInspectedSet(null);
    void loadSets();
  }, [loadSets]);

  const toggleQuestion = (qid: string) => {
    setSelectedQuestionIds((prev) =>
      prev.includes(qid) ? prev.filter((id) => id !== qid) : [...prev, qid],
    );
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedSubjectId) {
      onError('Select a subject first.');
      return;
    }
    if (title.trim().length < 3) {
      onError('Question Paper Set title must be at least 3 characters.');
      return;
    }
    const targetChapterId =
      testType === 'chapter_mastery' || scopeChapterOnly ? selectedChapterId || null : null;
    if (testType === 'chapter_mastery' && !targetChapterId) {
      onError('Select a chapter for Chapter Mastery paper sets.');
      return;
    }

    setSubmitting(true);
    try {
      if (mode === 'blueprint') {
        const res = await autoAssembleAdminTest({
          subject_id: selectedSubjectId,
          chapter_id: targetChapterId,
          teacher_id: teacherId || null,
          title: title.trim(),
          test_type: testType,
          duration_minutes: Math.max(5, Number(durationMins) || 30),
          easy_count: Math.max(0, Number(easyCount) || 0),
          medium_count: Math.max(0, Number(mediumCount) || 0),
          hard_count: Math.max(0, Number(hardCount) || 0),
          status,
        });
        setInspectedSet(res);
        onNotice(
          `Created "${res.title}" via Blueprint (${res.question_count} questions, ${res.total_marks} marks).`,
        );
      } else {
        if (selectedQuestionIds.length === 0) {
          onError('Select at least 1 active question from the chapter question bank.');
          setSubmitting(false);
          return;
        }
        const created = await createAdminTest({
          subject_id: selectedSubjectId,
          chapter_id: targetChapterId,
          teacher_id: teacherId || null,
          title: title.trim(),
          test_type: testType,
          duration_minutes: Math.max(5, Number(durationMins) || 30),
          status,
          questions: selectedQuestionIds.map((qid, idx) => {
            const q = activeChapterQuestions.find((item) => item.id === qid);
            return { question_id: qid, order_index: idx + 1, marks: q?.marks ?? 1 };
          }),
        });
        onNotice(
          `Created manual Question Paper Set "${created.title}" (${created.question_count} questions, ${created.total_marks} marks).`,
        );
        setSelectedQuestionIds([]);
      }
      setTitle('');
      await loadSets();
    } catch (err) {
      onError(err instanceof Error ? err.message : 'Unable to create question paper set.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleStatus = async (item: QuestionPaperSetRecord, next: QuestionSetStatus) => {
    try {
      await updateAdminTestStatus(item.id, next);
      onNotice(`Updated "${item.title}" to ${next}.`);
      await loadSets();
    } catch (err) {
      onError(err instanceof Error ? err.message : 'Unable to update paper set status.');
    }
  };

  const handleInspect = async (testId: string) => {
    try {
      const detail = await getAdminTestDetail(testId);
      setInspectedSet(detail);
    } catch (err) {
      onError(err instanceof Error ? err.message : 'Unable to inspect paper set.');
    }
  };

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            7. Question Paper Sets ({tests.length} in {activeSubject?.name ?? 'Subject'})
          </h3>
          <p className="text-xs text-slate-500">
            Build progressive Chapter/Weekly Paper Sets automatically by Easy/Medium/Hard blueprint or manual question selection. Need more questions? Use the Admin AI Generator in Section 6 above first.
          </p>
        </div>
        <div className="flex rounded-lg border border-slate-200 bg-slate-100 p-0.5 text-xs">
          <button
            type="button"
            onClick={() => setMode('blueprint')}
            className={`rounded-md px-3 py-1 font-semibold ${
              mode === 'blueprint' ? 'bg-white text-brand-700 shadow-sm' : 'text-slate-600'
            }`}
          >
            Auto-Blueprint
          </button>
          <button
            type="button"
            onClick={() => setMode('manual')}
            className={`rounded-md px-3 py-1 font-semibold ${
              mode === 'manual' ? 'bg-white text-brand-700 shadow-sm' : 'text-slate-600'
            }`}
          >
            Manual Pick ({selectedQuestionIds.length})
          </button>
        </div>
      </div>

      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-3 rounded-xl border border-slate-200 bg-slate-50/70 p-4">
        <div className="grid gap-2 sm:grid-cols-4">
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Paper Set Title (e.g., Real Numbers Mastery Set A)"
            className="sm:col-span-2 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
          />
          <select
            value={testType}
            onChange={(e) => setTestType(e.target.value as QuestionSetType)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
          >
            <option value="weekly">Weekly Test</option>
            <option value="chapter_mastery">Chapter Mastery (80% Gate)</option>
            <option value="practice">Practice Set</option>
            <option value="diagnostic">Diagnostic Set</option>
          </select>
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value as QuestionSetStatus)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
          >
            <option value="published">Publish Immediately</option>
            <option value="draft">Save as Draft</option>
          </select>
        </div>

        <div className="grid gap-2 sm:grid-cols-3">
          <select
            value={teacherId}
            onChange={(e) => setTeacherId(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
          >
            <option value="">Auto-assign Subject Teacher</option>
            {teachers.map((t) => (
              <option key={t.teacher_id} value={t.teacher_id}>
                Owner: {t.full_name}
              </option>
            ))}
          </select>
          <div className="flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs">
            <span className="text-slate-500">Duration (mins):</span>
            <input
              type="number"
              min={5}
              max={300}
              value={durationMins}
              onChange={(e) => setDurationMins(e.target.value)}
              className="w-16 font-semibold text-slate-900 outline-none"
            />
          </div>
          <label className="flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-700">
            <input
              type="checkbox"
              checked={scopeChapterOnly || testType === 'chapter_mastery'}
              disabled={testType === 'chapter_mastery'}
              onChange={(e) => setScopeChapterOnly(e.target.checked)}
            />
            <span>
              Scope to Ch {activeChapter?.chapter_number ?? '—'}: {activeChapter?.title ?? 'Select chapter'}
            </span>
          </label>
        </div>

        {mode === 'blueprint' ? (
          <div className="grid gap-2 sm:grid-cols-4">
            <label className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs">
              <span className="block font-semibold text-emerald-800">Easy (Basic)</span>
              <input
                type="number"
                min={0}
                max={30}
                value={easyCount}
                onChange={(e) => setEasyCount(e.target.value)}
                className="mt-1 w-full rounded border border-emerald-300 bg-white px-2 py-1 text-xs"
              />
            </label>
            <label className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs">
              <span className="block font-semibold text-amber-800">Medium (Applied)</span>
              <input
                type="number"
                min={0}
                max={30}
                value={mediumCount}
                onChange={(e) => setMediumCount(e.target.value)}
                className="mt-1 w-full rounded border border-amber-300 bg-white px-2 py-1 text-xs"
              />
            </label>
            <label className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs">
              <span className="block font-semibold text-rose-800">Hard (Mastery)</span>
              <input
                type="number"
                min={0}
                max={30}
                value={hardCount}
                onChange={(e) => setHardCount(e.target.value)}
                className="mt-1 w-full rounded border border-rose-300 bg-white px-2 py-1 text-xs"
              />
            </label>
            <div className="flex items-end">
              <button
                type="submit"
                disabled={submitting || !selectedSubjectId}
                className="w-full rounded-lg bg-brand-600 px-3 py-2.5 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
              >
                {submitting ? 'Building...' : 'Auto-Build Paper Set'}
              </button>
            </div>
          </div>
        ) : (
          <div className="space-y-2">
            {activeChapterQuestions.length === 0 ? (
              <p className="text-xs text-slate-500">
                No active questions in the selected chapter yet. Seed or generate questions in Section 6 first.
              </p>
            ) : (
              <div className="max-h-56 space-y-1.5 overflow-y-auto rounded-lg border border-slate-200 bg-white p-2">
                {activeChapterQuestions.map((q) => {
                  const checked = selectedQuestionIds.includes(q.id);
                  return (
                    <label
                      key={q.id}
                      className={`flex cursor-pointer items-start gap-2 rounded border p-2 text-xs ${
                        checked ? 'border-brand-500 bg-brand-50' : 'border-slate-200'
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => toggleQuestion(q.id)}
                        className="mt-0.5"
                      />
                      <span className="flex-1 text-slate-800">
                        <strong className="uppercase text-slate-600">
                          [{q.question_type} • {q.difficulty} • {q.marks}m]
                        </strong>{' '}
                        {q.prompt}
                      </span>
                    </label>
                  );
                })}
              </div>
            )}
            <button
              type="submit"
              disabled={submitting || selectedQuestionIds.length === 0}
              className="rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {submitting ? 'Saving...' : `Create Manual Paper Set (${selectedQuestionIds.length} selected)`}
            </button>
          </div>
        )}
      </form>

      {loadingTests ? (
        <p className="text-xs text-slate-500">Loading question paper sets...</p>
      ) : tests.length === 0 ? (
        <EmptyState
          title="No Question Paper Sets yet"
          description="Use Auto-Blueprint or Manual Pick above to create a paper set for students."
        />
      ) : (
        <ul className="space-y-2">
          {tests.map((t) => (
            <li key={t.id} className="rounded-lg border border-slate-200 p-3 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-semibold text-slate-900">{t.title}</span>
                  <p className="mt-0.5 text-slate-500">
                    {t.test_type} • {t.chapter_title ?? 'Full Subject'} • {t.question_count} questions •{' '}
                    {t.total_marks} marks • {t.duration_minutes} mins
                    {t.teacher_name ? ` • Owner: ${t.teacher_name}` : ''}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-semibold uppercase ${
                      t.status === 'published'
                        ? 'bg-emerald-100 text-emerald-700'
                        : t.status === 'closed'
                          ? 'bg-slate-200 text-slate-700'
                          : 'bg-amber-100 text-amber-800'
                    }`}
                  >
                    {t.status}
                  </span>
                  <button
                    type="button"
                    onClick={() => void handleInspect(t.id)}
                    className="rounded border border-slate-300 px-2 py-1 font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Inspect
                  </button>
                  {t.status !== 'published' ? (
                    <button
                      type="button"
                      onClick={() => void handleToggleStatus(t, 'published')}
                      className="rounded bg-emerald-600 px-2 py-1 font-semibold text-white"
                    >
                      Publish
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={() => void handleToggleStatus(t, 'closed')}
                      className="rounded border border-slate-300 px-2 py-1 font-medium text-slate-600"
                    >
                      Close
                    </button>
                  )}
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}

      {inspectedSet && (
        <div className="rounded-xl border border-brand-200 bg-brand-50/40 p-4 space-y-2">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-bold uppercase text-brand-700">
              Paper Set Preview: {inspectedSet.title} ({inspectedSet.questions.length} Qs)
            </h4>
            <button
              type="button"
              onClick={() => setInspectedSet(null)}
              className="text-xs font-semibold text-slate-500 hover:text-slate-800"
            >
              Close
            </button>
          </div>
          <ol className="space-y-1.5 text-xs">
            {inspectedSet.questions.map((q, idx) => (
              <li key={q.id} className="rounded border border-slate-200 bg-white p-2">
                <span className="font-semibold text-slate-700">
                  Q{idx + 1} [{q.difficulty} • {q.question_type} • {q.marks}m]:
                </span>{' '}
                {q.prompt}
              </li>
            ))}
          </ol>
        </div>
      )}
    </section>
  );
}
