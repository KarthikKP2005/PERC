import { FormEvent, useCallback, useEffect, useState } from 'react';
import {
  archiveQuestion,
  archiveSubject,
  createChapter,
  createClass,
  createConcept,
  createMaterial,
  createQuestion,
  createSubject,
  expandCbseClass10,
  generateAIQuestions,
  initializeCbseClass10,
  listChapters,
  listClasses,
  listConcepts,
  listMaterials,
  listQuestions,
  listSubjects,
  restoreQuestion,
  restoreSubject,
  seedCbseQuestions,
  updateChapter,
  updateConcept,
  updateMaterial,
  type Chapter,
  type Concept,
  type LearningMaterial,
  type QuestionRecord,
  type SchoolClass,
  type Subject,
} from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews';
import { QuestionPaperSetSection } from '../components/QuestionPaperSetSection';

export function AcademicManagementPage() {
  type AcademicSubTab = 'structure' | 'content' | 'questions' | 'papers';
  const [subTab, setSubTab] = useState<AcademicSubTab>('structure');
  const [classes, setClasses] = useState<SchoolClass[]>([]);
  const [selectedClassId, setSelectedClassId] = useState<string>('');
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [selectedSubjectId, setSelectedSubjectId] = useState<string>('');
  const [chapters, setChapters] = useState<Chapter[]>([]);
  const [selectedChapterId, setSelectedChapterId] = useState<string>('');
  const [concepts, setConcepts] = useState<Concept[]>([]);
  const [materials, setMaterials] = useState<LearningMaterial[]>([]);
  const [questions, setQuestions] = useState<QuestionRecord[]>([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Forms
  const [className, setClassName] = useState('Class 10');
  const [academicYear, setAcademicYear] = useState('2026-2027');
  const [subjectName, setSubjectName] = useState('');
  const [subjectCode, setSubjectCode] = useState('');
  const [chapterNum, setChapterNum] = useState('1');
  const [chapterTitle, setChapterTitle] = useState('');
  const [chapterGlimpse, setChapterGlimpse] = useState('');
  const [conceptOrder, setConceptOrder] = useState('1');
  const [conceptTitle, setConceptTitle] = useState('');
  const [conceptSimple, setConceptSimple] = useState('');
  const [conceptDetailed, setConceptDetailed] = useState('');
  const [conceptNotes, setConceptNotes] = useState('');
  const [conceptStatus, setConceptStatus] = useState<'active' | 'enrichment' | 'archived'>('active');
  const [editingConceptId, setEditingConceptId] = useState<string | null>(null);
  const [editSimple, setEditSimple] = useState('');
  const [editDetailed, setEditDetailed] = useState('');
  const [editNotes, setEditNotes] = useState('');
  const [editExamplesJson, setEditExamplesJson] = useState('[]');
  const [editFormulasJson, setEditFormulasJson] = useState('[]');
  const [materialTitle, setMaterialTitle] = useState('');
  const [materialType, setMaterialType] = useState<'note' | 'pdf' | 'video_link' | 'worksheet'>('note');
  const [materialBody, setMaterialBody] = useState('');
  const [qConceptId, setQConceptId] = useState('');
  const [qType, setQType] = useState<'mcq' | 'numerical' | 'subjective'>('mcq');
  const [qDifficulty, setQDifficulty] = useState<'easy' | 'medium' | 'hard'>('easy');
  const [qPrompt, setQPrompt] = useState('');
  const [qExplanation, setQExplanation] = useState('');
  const [qNumericVal, setQNumericVal] = useState('');
  const [qMarks, setQMarks] = useState('2');
  const [qReferenceAnswer, setQReferenceAnswer] = useState('');
  const [qRubric, setQRubric] = useState('');
  const [qOptA, setQOptA] = useState('');
  const [qOptB, setQOptB] = useState('');
  const [qOptC, setQOptC] = useState('');
  const [qOptD, setQOptD] = useState('');
  const [qCorrectOpt, setQCorrectOpt] = useState<'A' | 'B' | 'C' | 'D'>('A');
  const [aiQType, setAiQType] = useState<'mcq' | 'numerical' | 'subjective'>('mcq');
  const [aiQDiff, setAiQDiff] = useState<'easy' | 'medium' | 'hard'>('medium');
  const [aiQCount, setAiQCount] = useState('3');
  const [aiGenerating, setAiGenerating] = useState(false);
  const [includeArchivedSubjects, setIncludeArchivedSubjects] = useState(false);
  const [confirmArchiveSubjectId, setConfirmArchiveSubjectId] = useState<string | null>(null);
  const [questionStatusFilter, setQuestionStatusFilter] = useState<'active' | 'archived' | 'all'>('active');
  const [confirmArchiveQuestionId, setConfirmArchiveQuestionId] = useState<string | null>(null);

  const loadHierarchy = useCallback(
    async (override?: { classId?: string; subjectId?: string; chapterId?: string }) => {
      setLoading(true);
      setError(null);
      try {
        const clsList = await listClasses();
        setClasses(clsList);
        const requestedClassId = override?.classId ?? selectedClassId;
        const activeClassId = clsList.some((c) => c.id === requestedClassId)
          ? requestedClassId
          : clsList[0]?.id || '';
        setSelectedClassId(activeClassId);

        if (activeClassId) {
          const subjList = await listSubjects(activeClassId, includeArchivedSubjects);
          setSubjects(subjList);
          const requestedSubjId =
            override?.subjectId !== undefined ? override.subjectId : selectedSubjectId;
          const activeSubjId = subjList.some((s) => s.id === requestedSubjId)
            ? requestedSubjId
            : subjList[0]?.id || '';
          setSelectedSubjectId(activeSubjId);

          if (activeSubjId) {
            const chList = await listChapters(activeSubjId);
            setChapters(chList);
            const requestedChId =
              override?.chapterId !== undefined ? override.chapterId : selectedChapterId;
            const activeChId = chList.some((c) => c.id === requestedChId)
              ? requestedChId
              : chList[0]?.id || '';
            setSelectedChapterId(activeChId);

            if (activeChId) {
              const [cList, mList, qList] = await Promise.all([
                listConcepts(activeChId),
                listMaterials(activeChId),
                listQuestions(activeChId, {
                  includeArchived: questionStatusFilter === 'all',
                  archivedOnly: questionStatusFilter === 'archived',
                }),
              ]);
              setConcepts(cList);
              setMaterials(mList);
              setQuestions(qList);
              setQConceptId((prev) =>
                cList.some((c) => c.id === prev) ? prev : cList[0]?.id || '',
              );
            } else {
              setConcepts([]);
              setMaterials([]);
              setQuestions([]);
              setQConceptId('');
            }
          } else {
            setChapters([]);
            setSelectedChapterId('');
            setConcepts([]);
            setMaterials([]);
            setQuestions([]);
            setQConceptId('');
          }
        } else {
          setSubjects([]);
          setSelectedSubjectId('');
          setChapters([]);
          setSelectedChapterId('');
          setConcepts([]);
          setMaterials([]);
          setQuestions([]);
          setQConceptId('');
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load academic structure.');
      } finally {
        setLoading(false);
      }
    },
    [selectedClassId, selectedSubjectId, selectedChapterId, includeArchivedSubjects, questionStatusFilter],
  );

  useEffect(() => {
    void loadHierarchy();
  }, [loadHierarchy]);

  const handleCreateClass = async (e: FormEvent) => {
    e.preventDefault();
    if (!className.trim() || !academicYear.trim()) {
      setError('Class name and academic year are required.');
      return;
    }
    try {
      setError(null);
      const created = await createClass({
        name: className.trim(),
        board: 'CBSE',
        academic_year: academicYear.trim(),
      });
      setSelectedClassId(created.id);
      setSelectedSubjectId('');
      setSelectedChapterId('');
      setQConceptId('');
      setNotice(`Created ${created.name} (${created.academic_year}).`);
      await loadHierarchy({ classId: created.id, subjectId: '', chapterId: '' });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create class.');
    }
  };

  const handleInitCbse = async () => {
    if (!selectedClassId) return;
    try {
      setError(null);
      const res = await initializeCbseClass10(selectedClassId);
      setNotice(
        `CBSE Class 10 initialized: ${res.subjects_created} subjects, ${res.chapters_created} chapters, ${res.concepts_created} concepts added.`,
      );
      await loadHierarchy();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to initialize CBSE syllabus.');
    }
  };

  const handleExpandCbse = async () => {
    if (!selectedClassId) return;
    try {
      setError(null);
      const res = await expandCbseClass10(selectedClassId);
      setNotice(
        `Full 14-chapter CBSE Class 10 curriculum synced: ${res.subjects_created} subjects, ${res.chapters_created} chapters, ${res.concepts_created} subtopics added.`,
      );
      await loadHierarchy();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to expand CBSE Class 10 curriculum.');
    }
  };

  const handleSeedQuestions = async () => {
    if (!selectedClassId) return;
    try {
      setError(null);
      const res = await seedCbseQuestions(selectedClassId);
      setNotice(`Question bank updated: ${res.questions_created} CBSE Class 10 questions added.`);
      await loadHierarchy();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to seed question bank.');
    }
  };

  const handleGenerateAIQuestions = async () => {
    const targetConcept = qConceptId || concepts[0]?.id;
    if (!targetConcept) {
      setError('Select a chapter with at least one concept before generating AI questions.');
      return;
    }
    const parsedCount = Math.min(10, Math.max(1, Number(aiQCount) || 3));
    setAiGenerating(true);
    setError(null);
    setNotice(null);
    try {
      const res = await generateAIQuestions({
        concept_id: targetConcept,
        question_type: aiQType,
        difficulty: aiQDiff,
        count: parsedCount,
        save_to_bank: true,
      });
      setNotice(
        `AI generated & saved ${res.questions_saved} ${aiQType.toUpperCase()} question(s) using ${res.model} with options & short solutions.`,
      );
      await loadHierarchy();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to generate questions with AI.');
    } finally {
      setAiGenerating(false);
    }
  };

  const handleCreateQuestion = async (e: FormEvent) => {
    e.preventDefault();
    const targetConcept = qConceptId || concepts[0]?.id;
    if (!targetConcept || qPrompt.trim().length < 5) {
      setError('Select a concept and enter a question prompt (at least 5 characters).');
      return;
    }
    try {
      setError(null);
      if (qType === 'subjective') {
        const marksVal = Number(qMarks);
        if (Number.isNaN(marksVal) || marksVal <= 0) {
          setError('Enter valid positive marks for the subjective question.');
          return;
        }
        if (qRubric.trim().length < 5) {
          setError('Enter a grading rubric (at least 5 characters) for the subjective question.');
          return;
        }
        await createQuestion({
          concept_id: targetConcept,
          question_type: 'subjective',
          difficulty: qDifficulty,
          prompt: qPrompt.trim(),
          correct_answer: {
            rubric: qRubric.trim(),
            ...(qReferenceAnswer.trim() ? { reference_answer: qReferenceAnswer.trim() } : {}),
          },
          explanation: qExplanation.trim() || qRubric.trim(),
          marks: marksVal,
          options: [],
        });
      } else if (qType === 'numerical') {
        const val = Number(qNumericVal);
        if (Number.isNaN(val) || !qNumericVal.trim()) {
          setError('Enter a valid numeric answer.');
          return;
        }
        await createQuestion({
          concept_id: targetConcept,
          question_type: 'numerical',
          difficulty: qDifficulty,
          prompt: qPrompt.trim(),
          correct_answer: { value: val },
          numeric_tolerance: 0.01,
          explanation: qExplanation.trim(),
          marks: 1,
          options: [],
        });
      } else {
        const opts = [
          { option_label: 'A', option_text: qOptA.trim(), is_correct: qCorrectOpt === 'A', order_index: 1 },
          { option_label: 'B', option_text: qOptB.trim(), is_correct: qCorrectOpt === 'B', order_index: 2 },
          { option_label: 'C', option_text: qOptC.trim(), is_correct: qCorrectOpt === 'C', order_index: 3 },
          { option_label: 'D', option_text: qOptD.trim(), is_correct: qCorrectOpt === 'D', order_index: 4 },
        ].filter((o) => o.option_text.length > 0);
        if (opts.length < 2 || !opts.some((o) => o.is_correct)) {
          setError('Provide at least 2 MCQ options and mark the correct option.');
          return;
        }
        await createQuestion({
          concept_id: targetConcept,
          question_type: 'mcq',
          difficulty: qDifficulty,
          prompt: qPrompt.trim(),
          correct_answer: {},
          explanation: qExplanation.trim(),
          marks: 1,
          options: opts,
        });
      }
      setQPrompt('');
      setQExplanation('');
      setQNumericVal('');
      setQMarks('2');
      setQReferenceAnswer('');
      setQRubric('');
      setQOptA('');
      setQOptB('');
      setQOptC('');
      setQOptD('');
      await loadHierarchy();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create question.');
    }
  };

  const handleCreateSubject = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedClassId || !subjectName.trim() || !subjectCode.trim()) {
      setError('Select a class and provide subject name and code.');
      return;
    }
    try {
      setError(null);
      const created = await createSubject({
        class_id: selectedClassId,
        name: subjectName.trim(),
        code: subjectCode.trim().toUpperCase(),
      });
      setSubjectName('');
      setSubjectCode('');
      setSelectedSubjectId(created.id);
      setSelectedChapterId('');
      setQConceptId('');
      setNotice(`Created subject ${created.name} (${created.code}).`);
      await loadHierarchy({ classId: selectedClassId, subjectId: created.id, chapterId: '' });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create subject.');
    }
  };

  const handleCreateChapter = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedSubjectId || !chapterTitle.trim()) {
      setError('Select a subject and enter a chapter title.');
      return;
    }
    try {
      setError(null);
      const created = await createChapter({
        subject_id: selectedSubjectId,
        chapter_number: Number(chapterNum) || 1,
        title: chapterTitle.trim(),
        glimpse: chapterGlimpse.trim(),
        is_published: true,
      });
      setChapterTitle('');
      setChapterGlimpse('');
      setSelectedChapterId(created.id);
      setQConceptId('');
      await loadHierarchy({
        classId: selectedClassId,
        subjectId: selectedSubjectId,
        chapterId: created.id,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create chapter.');
    }
  };

  const handleCreateConcept = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedChapterId || !conceptTitle.trim()) {
      setError('Select a chapter and enter a concept title.');
      return;
    }
    try {
      setError(null);
      await createConcept({
        chapter_id: selectedChapterId,
        order_index: Number(conceptOrder) || 1,
        title: conceptTitle.trim(),
        simple_explanation: conceptSimple.trim(),
        detailed_explanation: conceptDetailed.trim() || conceptSimple.trim(),
        quick_revision_notes: conceptNotes.trim(),
        syllabus_status: conceptStatus,
      });
      setConceptTitle('');
      setConceptSimple('');
      setConceptDetailed('');
      setConceptNotes('');
      await loadHierarchy();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create concept.');
    }
  };

  const handleCreateMaterial = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedChapterId || !materialTitle.trim()) {
      setError('Select a chapter and provide a material title.');
      return;
    }
    try {
      setError(null);
      await createMaterial({
        chapter_id: selectedChapterId,
        title: materialTitle.trim(),
        material_type: materialType,
        content_body: materialBody.trim() || undefined,
      });
      setMaterialTitle('');
      setMaterialBody('');
      await loadHierarchy();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to add learning material.');
    }
  };

  if (loading && classes.length === 0) {
    return <LoadingState message="Loading academic structure..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Academic Management</h2>
          <p className="text-sm text-slate-500">
            Manage classes, subjects, chapters, concepts, and learning materials.
          </p>
        </div>
        {selectedClassId && (
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => void handleInitCbse()}
              className="rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700"
            >
              Initialize CBSE Class 10 (Maths & Science)
            </button>
            <button
              type="button"
              onClick={() => void handleExpandCbse()}
              className="rounded-lg bg-emerald-700 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-800"
            >
              Expand Full 14-Chapter Curriculum
            </button>
            <button
              type="button"
              onClick={() => void handleSeedQuestions()}
              className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Seed Question Bank
            </button>
          </div>
        )}
      </div>

      {notice && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-800">
          {notice}
        </div>
      )}
      {error && <ErrorState message={error} onRetry={() => void loadHierarchy()} />}

      {/* Organized Sub-Dashboard Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-2 shadow-sm">
        <div className="flex flex-wrap gap-1">
          {(
            [
              { key: 'structure', label: `Classes & Chapters (${chapters.length})` },
              { key: 'content', label: `Concepts & Materials (${concepts.length})` },
              { key: 'questions', label: `Question Bank (${questions.length})` },
              { key: 'papers', label: 'Paper Sets' },
            ] as { key: AcademicSubTab; label: string }[]
          ).map((t) => (
            <button
              key={t.key}
              type="button"
              onClick={() => setSubTab(t.key)}
              className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                subTab === t.key
                  ? 'bg-slate-900 text-white shadow-sm'
                  : 'text-slate-600 hover:bg-slate-50'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {subTab !== 'structure' && (
          <div className="flex flex-wrap items-center gap-2 px-1">
            <select
              value={selectedSubjectId}
              onChange={(e) => {
                setSelectedSubjectId(e.target.value);
                setSelectedChapterId('');
                setQConceptId('');
              }}
              className="rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700"
              aria-label="Active subject"
            >
              {subjects.length === 0 && <option value="">No subjects</option>}
              {subjects.map((s) => (
                <option key={s.id} value={s.id}>
                  Subject: {s.name}
                </option>
              ))}
            </select>
            <select
              value={selectedChapterId}
              onChange={(e) => {
                setSelectedChapterId(e.target.value);
                setQConceptId('');
              }}
              className="rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700"
              aria-label="Active chapter"
            >
              {chapters.length === 0 && <option value="">No chapters</option>}
              {chapters.map((ch) => (
                <option key={ch.id} value={ch.id}>
                  Ch {ch.chapter_number}: {ch.title}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {subTab === 'structure' && (
        <div className="space-y-6">
      {/* Class & Academic Year */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-semibold text-slate-900">1. Classes & Academic Years</h3>
        <div className="grid gap-4 lg:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Active Class</label>
            <select
              value={selectedClassId}
              onChange={(e) => {
                setSelectedClassId(e.target.value);
                setSelectedSubjectId('');
                setSelectedChapterId('');
                setQConceptId('');
              }}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {classes.length === 0 && <option value="">No classes yet</option>}
              {classes.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.board} {c.name} ({c.academic_year})
                </option>
              ))}
            </select>
          </div>
          <form onSubmit={(e) => void handleCreateClass(e)} className="flex flex-wrap gap-2 items-end">
            <input
              value={className}
              onChange={(e) => setClassName(e.target.value)}
              placeholder="Class 10"
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              required
            />
            <input
              value={academicYear}
              onChange={(e) => setAcademicYear(e.target.value)}
              placeholder="2026-2027"
              className="w-32 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              required
            />
            <button
              type="submit"
              className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Add Class
            </button>
          </form>
        </div>
      </section>

      {/* Subjects & Chapters */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-slate-900">2. Subjects</h3>
            <label className="flex items-center gap-1.5 text-xs text-slate-600">
              <input
                type="checkbox"
                checked={includeArchivedSubjects}
                onChange={(e) => {
                  setIncludeArchivedSubjects(e.target.checked);
                  setConfirmArchiveSubjectId(null);
                }}
              />
              <span>Show Archived</span>
            </label>
          </div>
          <form onSubmit={(e) => void handleCreateSubject(e)} className="flex gap-2">
            <input
              value={subjectName}
              onChange={(e) => setSubjectName(e.target.value)}
              placeholder="Subject name"
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              value={subjectCode}
              onChange={(e) => setSubjectCode(e.target.value)}
              placeholder="MATH-10"
              className="w-28 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button type="submit" className="rounded-lg bg-brand-600 px-3 py-2 text-xs font-semibold text-white">
              Add
            </button>
          </form>
          {subjects.length === 0 ? (
            <EmptyState title="No subjects" description="Add a subject or initialize CBSE Class 10." />
          ) : (
            <ul className="space-y-2">
              {subjects.map((s) => (
                <li
                  key={s.id}
                  className={`flex items-center justify-between gap-2 rounded-lg border px-3 py-2 text-sm ${
                    selectedSubjectId === s.id
                      ? 'border-brand-600 bg-brand-50'
                      : 'border-slate-200 hover:bg-slate-50'
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedSubjectId(s.id);
                      setSelectedChapterId('');
                      setQConceptId('');
                    }}
                    className={`flex flex-1 items-center justify-between text-left ${
                      selectedSubjectId === s.id
                        ? 'font-semibold text-brand-700'
                        : 'text-slate-700'
                    }`}
                  >
                    <span>
                      {s.name}{' '}
                      <span className="ml-1 text-xs font-normal text-slate-500">({s.code})</span>
                    </span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                        s.is_active
                          ? 'bg-emerald-100 text-emerald-700'
                          : 'bg-amber-100 text-amber-800'
                      }`}
                    >
                      {s.is_active ? 'Active' : 'Archived'}
                    </span>
                  </button>
                  {s.is_active ? (
                    confirmArchiveSubjectId === s.id ? (
                      <div className="flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => {
                            setConfirmArchiveSubjectId(null);
                            void archiveSubject(s.id)
                              .then(() => {
                                setNotice(`Archived subject ${s.name} (${s.code}). Historical records preserved.`);
                                return loadHierarchy();
                              })
                              .catch((err) =>
                                setError(err instanceof Error ? err.message : 'Unable to archive subject.'),
                              );
                          }}
                          className="rounded bg-rose-600 px-2 py-1 text-[11px] font-semibold text-white"
                        >
                          Confirm
                        </button>
                        <button
                          type="button"
                          onClick={() => setConfirmArchiveSubjectId(null)}
                          className="rounded border border-slate-300 px-2 py-1 text-[11px] text-slate-600"
                        >
                          Cancel
                        </button>
                      </div>
                    ) : (
                      <button
                        type="button"
                        onClick={() => setConfirmArchiveSubjectId(s.id)}
                        className="rounded border border-rose-200 px-2 py-1 text-[11px] font-medium text-rose-700 hover:bg-rose-50"
                      >
                        Archive
                      </button>
                    )
                  ) : (
                    <button
                      type="button"
                      onClick={() =>
                        void restoreSubject(s.id)
                          .then(() => {
                            setNotice(`Restored subject ${s.name} (${s.code}).`);
                            return loadHierarchy();
                          })
                          .catch((err) =>
                            setError(err instanceof Error ? err.message : 'Unable to restore subject.'),
                          )
                      }
                      className="rounded border border-emerald-300 bg-emerald-50 px-2 py-1 text-[11px] font-semibold text-emerald-700 hover:bg-emerald-100"
                    >
                      Restore
                    </button>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
          <h3 className="text-sm font-semibold text-slate-900">
            3. Chapters ({chapters.length})
          </h3>
          <form onSubmit={(e) => void handleCreateChapter(e)} className="space-y-2">
            <div className="flex gap-2">
              <input
                type="number"
                min={1}
                value={chapterNum}
                onChange={(e) => setChapterNum(e.target.value)}
                className="w-16 rounded-lg border border-slate-300 px-2 py-2 text-sm"
              />
              <input
                value={chapterTitle}
                onChange={(e) => setChapterTitle(e.target.value)}
                placeholder="Chapter title"
                className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <button type="submit" className="rounded-lg bg-brand-600 px-3 py-2 text-xs font-semibold text-white">
                Add
              </button>
            </div>
            <input
              value={chapterGlimpse}
              onChange={(e) => setChapterGlimpse(e.target.value)}
              placeholder="Chapter glimpse / overview"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </form>
          {chapters.length === 0 ? (
            <EmptyState title="No chapters" description="Select a subject and add chapters." />
          ) : (
            <ul className="space-y-2 max-h-96 overflow-y-auto pr-1">
              {chapters.map((ch, idx) => {
                const prevUnit = idx > 0 ? chapters[idx - 1].unit_name : null;
                const showUnitHeader = Boolean(ch.unit_name) && ch.unit_name !== prevUnit;
                return (
                  <li key={ch.id} className="space-y-1.5">
                    {showUnitHeader ? (
                      <div className="mt-1 rounded-md bg-slate-100 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide text-slate-700">
                        Unit {ch.unit_number ?? ''}: {ch.unit_name}
                        {ch.unit_marks ? ` (${ch.unit_marks} marks)` : ''}
                      </div>
                    ) : null}
                    <div
                      className={`flex items-center justify-between rounded-lg border px-3 py-2 text-sm ${
                        selectedChapterId === ch.id
                          ? 'border-brand-600 bg-brand-50'
                          : 'border-slate-200'
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedChapterId(ch.id);
                          setQConceptId('');
                        }}
                        className="flex-1 text-left font-medium text-slate-800"
                      >
                        Ch {ch.chapter_number}: {ch.title}
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          void updateChapter(ch.id, { is_published: !ch.is_published }).then(() =>
                            loadHierarchy(),
                          )
                        }
                        className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          ch.is_published
                            ? 'bg-emerald-100 text-emerald-700'
                            : 'bg-slate-200 text-slate-600'
                        }`}
                      >
                        {ch.is_published ? 'Published' : 'Draft'}
                      </button>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </section>
      </div>
        </div>
      )}

      {subTab === 'content' && (
      /* Concepts & Materials */
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
          <h3 className="text-sm font-semibold text-slate-900">4. Concepts</h3>
          <form onSubmit={(e) => void handleCreateConcept(e)} className="space-y-2">
            <div className="flex gap-2">
              <input
                type="number"
                min={1}
                value={conceptOrder}
                onChange={(e) => setConceptOrder(e.target.value)}
                className="w-16 rounded-lg border border-slate-300 px-2 py-2 text-sm"
              />
              <input
                value={conceptTitle}
                onChange={(e) => setConceptTitle(e.target.value)}
                placeholder="Concept title"
                className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <select
                value={conceptStatus}
                onChange={(e) =>
                  setConceptStatus(e.target.value as 'active' | 'enrichment' | 'archived')
                }
                className="rounded-lg border border-slate-300 px-2 py-2 text-xs"
              >
                <option value="active">Core Active</option>
                <option value="enrichment">Optional Enrichment</option>
                <option value="archived">Archived</option>
              </select>
            </div>
            <div className="flex gap-2">
              <input
                value={conceptSimple}
                onChange={(e) => setConceptSimple(e.target.value)}
                placeholder="Simple explanation"
                className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <button type="submit" className="rounded-lg bg-brand-600 px-3 py-2 text-xs font-semibold text-white">
                Add Concept
              </button>
            </div>
            <textarea
              value={conceptDetailed}
              onChange={(e) => setConceptDetailed(e.target.value)}
              placeholder="Detailed explanation"
              rows={2}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <textarea
              value={conceptNotes}
              onChange={(e) => setConceptNotes(e.target.value)}
              placeholder="Quick revision notes"
              rows={2}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </form>

          {concepts.length === 0 ? (
            <EmptyState title="No concepts yet" description="Select a chapter to manage its concepts." />
          ) : (
            <ul className="space-y-2">
              {concepts.map((c) => (
                <li key={c.id} className="rounded-lg border border-slate-200 p-3 text-sm">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-slate-800">
                      {c.order_index}. {c.title}
                    </span>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          if (editingConceptId === c.id) {
                            setEditingConceptId(null);
                          } else {
                            setEditingConceptId(c.id);
                            setEditSimple(c.simple_explanation);
                            setEditDetailed(c.detailed_explanation);
                            setEditNotes(c.quick_revision_notes);
                            setEditExamplesJson(JSON.stringify(c.examples ?? [], null, 2));
                            setEditFormulasJson(
                              JSON.stringify(c.formulas_definitions ?? [], null, 2),
                            );
                          }
                        }}
                        className="rounded border border-slate-300 px-2 py-1 text-xs text-slate-700 hover:bg-slate-50"
                      >
                        {editingConceptId === c.id ? 'Close' : 'Edit Content'}
                      </button>
                      <select
                        value={c.syllabus_status}
                        onChange={(e) =>
                          void updateConcept(c.id, {
                            syllabus_status: e.target.value as 'active' | 'enrichment' | 'archived',
                          }).then(() => loadHierarchy())
                        }
                        className="rounded-md border border-slate-300 px-2 py-1 text-xs"
                      >
                        <option value="active">Core Active</option>
                        <option value="enrichment">Enrichment</option>
                        <option value="archived">Archived</option>
                      </select>
                    </div>
                  </div>
                  <p className="mt-1 text-xs text-slate-500">{c.simple_explanation}</p>
                  <p className="mt-1 text-[11px] text-slate-400">
                    {c.examples?.length ?? 0} examples • {c.formulas_definitions?.length ?? 0} formulas/rules
                  </p>
                  {editingConceptId === c.id && (
                    <div className="mt-3 space-y-2 border-t border-slate-100 pt-3">
                      <textarea
                        value={editSimple}
                        onChange={(e) => setEditSimple(e.target.value)}
                        rows={2}
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                        placeholder="Simple explanation"
                      />
                      <textarea
                        value={editDetailed}
                        onChange={(e) => setEditDetailed(e.target.value)}
                        rows={3}
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                        placeholder="Detailed explanation"
                      />
                      <textarea
                        value={editNotes}
                        onChange={(e) => setEditNotes(e.target.value)}
                        rows={2}
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                        placeholder="Quick revision notes"
                      />
                      <label className="block text-[11px] font-semibold text-slate-600">
                        Structured Examples (JSON)
                      </label>
                      <textarea
                        value={editExamplesJson}
                        onChange={(e) => setEditExamplesJson(e.target.value)}
                        rows={4}
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-[11px]"
                      />
                      <label className="block text-[11px] font-semibold text-slate-600">
                        Formulas & Definitions (JSON)
                      </label>
                      <textarea
                        value={editFormulasJson}
                        onChange={(e) => setEditFormulasJson(e.target.value)}
                        rows={3}
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-[11px]"
                      />
                      <button
                        type="button"
                        onClick={() => {
                          try {
                            const parsedExamples = JSON.parse(editExamplesJson);
                            const parsedFormulas = JSON.parse(editFormulasJson);
                            if (!Array.isArray(parsedExamples) || !Array.isArray(parsedFormulas)) {
                              setError('Examples and Formulas JSON must be arrays.');
                              return;
                            }
                            setError(null);
                            void updateConcept(c.id, {
                              simple_explanation: editSimple,
                              detailed_explanation: editDetailed,
                              quick_revision_notes: editNotes,
                              examples: parsedExamples,
                              formulas_definitions: parsedFormulas,
                            }).then(() => {
                              setEditingConceptId(null);
                              return loadHierarchy();
                            });
                          } catch {
                            setError('Invalid JSON in Examples or Formulas field.');
                          }
                        }}
                        className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white"
                      >
                        Save Concept Content
                      </button>
                    </div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
          <h3 className="text-sm font-semibold text-slate-900">5. Learning Materials</h3>
          <form onSubmit={(e) => void handleCreateMaterial(e)} className="space-y-2">
            <div className="flex gap-2">
              <input
                value={materialTitle}
                onChange={(e) => setMaterialTitle(e.target.value)}
                placeholder="Material title"
                className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <select
                value={materialType}
                onChange={(e) =>
                  setMaterialType(e.target.value as 'note' | 'pdf' | 'video_link' | 'worksheet')
                }
                className="rounded-lg border border-slate-300 px-2 py-2 text-xs"
              >
                <option value="note">Note</option>
                <option value="worksheet">Worksheet</option>
                <option value="pdf">PDF</option>
                <option value="video_link">Video Link</option>
              </select>
            </div>
            <div className="flex gap-2">
              <input
                value={materialBody}
                onChange={(e) => setMaterialBody(e.target.value)}
                placeholder="Material notes or link"
                className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <button type="submit" className="rounded-lg bg-brand-600 px-3 py-2 text-xs font-semibold text-white">
                Add Material
              </button>
            </div>
          </form>

          {materials.length === 0 ? (
            <EmptyState title="No learning materials" description="Attach notes, worksheets, or references." />
          ) : (
            <ul className="space-y-2">
              {materials.map((m) => (
                <li key={m.id} className="rounded-lg border border-slate-200 p-3 text-sm">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium text-slate-800">{m.title}</span>
                    <div className="flex items-center gap-2">
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-xs uppercase text-slate-600">
                        {m.material_type}
                      </span>
                      <button
                        type="button"
                        onClick={() =>
                          void updateMaterial(m.id, { is_published: !m.is_published }).then(() =>
                            loadHierarchy(),
                          )
                        }
                        className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
                          m.is_published
                            ? 'bg-emerald-100 text-emerald-700'
                            : 'bg-slate-200 text-slate-600'
                        }`}
                      >
                        {m.is_published ? 'Published' : 'Hidden'}
                      </button>
                    </div>
                  </div>
                  {m.content_body && <p className="mt-1 text-xs text-slate-500">{m.content_body}</p>}
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
      )}

      {subTab === 'questions' && (
      /* Question Bank */
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-semibold text-slate-900">
            6. Question Bank ({questions.length} in Selected Chapter)
          </h3>
          <select
            value={questionStatusFilter}
            onChange={(e) => {
              setQuestionStatusFilter(e.target.value as 'active' | 'archived' | 'all');
              setConfirmArchiveQuestionId(null);
            }}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
          >
            <option value="active">Active Questions</option>
            <option value="archived">Archived Questions</option>
            <option value="all">All Questions</option>
          </select>
        </div>

        <div className="rounded-xl border border-brand-200 bg-brand-50/70 p-4 space-y-3">
          <div>
            <p className="text-xs font-bold uppercase text-brand-700">
              AI Question Generator (Admin Only • Gemini)
            </p>
            <p className="text-xs text-slate-600">
              Generates topic-grounded questions with options (for MCQ) and concise short solutions directly into the question bank.
            </p>
          </div>
          <div className="grid gap-2 sm:grid-cols-4">
            <select
              value={qConceptId || concepts[0]?.id || ''}
              onChange={(e) => setQConceptId(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
            >
              {concepts.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.order_index}. {c.title}
                </option>
              ))}
            </select>
            <select
              value={aiQType}
              onChange={(e) => setAiQType(e.target.value as 'mcq' | 'numerical' | 'subjective')}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
            >
              <option value="mcq">MCQ (with Options + Short Solution)</option>
              <option value="numerical">Numerical (with Short Solution)</option>
              <option value="subjective">Subjective (with Short Solution)</option>
            </select>
            <select
              value={aiQDiff}
              onChange={(e) => setAiQDiff(e.target.value as 'easy' | 'medium' | 'hard')}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
            >
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select>
            <div className="flex gap-2">
              <input
                type="number"
                min={1}
                max={10}
                value={aiQCount}
                onChange={(e) => setAiQCount(e.target.value)}
                className="w-16 rounded-lg border border-slate-300 bg-white px-2 py-2 text-xs"
                title="Question count"
              />
              <button
                type="button"
                disabled={aiGenerating || concepts.length === 0}
                onClick={() => void handleGenerateAIQuestions()}
                className="flex-1 rounded-lg bg-brand-600 px-3 py-2 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
              >
                {aiGenerating ? 'Generating...' : 'Generate with AI'}
              </button>
            </div>
          </div>
        </div>

        <form onSubmit={(e) => void handleCreateQuestion(e)} className="space-y-3">
          <div className="grid gap-2 sm:grid-cols-3">
            <select
              value={qConceptId || concepts[0]?.id || ''}
              onChange={(e) => setQConceptId(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            >
              {concepts.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.order_index}. {c.title}
                </option>
              ))}
            </select>
            <select
              value={qType}
              onChange={(e) => setQType(e.target.value as 'mcq' | 'numerical' | 'subjective')}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            >
              <option value="mcq">Multiple Choice (MCQ)</option>
              <option value="numerical">Numerical</option>
              <option value="subjective">Subjective</option>
            </select>
            <select
              value={qDifficulty}
              onChange={(e) => setQDifficulty(e.target.value as 'easy' | 'medium' | 'hard')}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            >
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select>
          </div>
          <input
            value={qPrompt}
            onChange={(e) => setQPrompt(e.target.value)}
            placeholder="Question prompt"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          {qType === 'subjective' ? (
            <div className="space-y-2">
              <input
                type="number"
                step="0.5"
                min="0.5"
                value={qMarks}
                onChange={(e) => setQMarks(e.target.value)}
                placeholder="Total Marks (e.g. 2, 3, 5)"
                className="w-40 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <textarea
                value={qReferenceAnswer}
                onChange={(e) => setQReferenceAnswer(e.target.value)}
                placeholder="Expected / reference answer (optional)"
                rows={2}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <textarea
                value={qRubric}
                onChange={(e) => setQRubric(e.target.value)}
                placeholder="Detailed grading rubric (required — e.g. step marks breakdown)"
                rows={2}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          ) : qType === 'numerical' ? (
            <input
              value={qNumericVal}
              onChange={(e) => setQNumericVal(e.target.value)}
              placeholder="Exact numeric answer (e.g., 13)"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          ) : (
            <div className="grid gap-2 sm:grid-cols-2">
              <input
                value={qOptA}
                onChange={(e) => setQOptA(e.target.value)}
                placeholder="Option A"
                className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
              <input
                value={qOptB}
                onChange={(e) => setQOptB(e.target.value)}
                placeholder="Option B"
                className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
              <input
                value={qOptC}
                onChange={(e) => setQOptC(e.target.value)}
                placeholder="Option C (optional)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
              <input
                value={qOptD}
                onChange={(e) => setQOptD(e.target.value)}
                placeholder="Option D (optional)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
              <select
                value={qCorrectOpt}
                onChange={(e) => setQCorrectOpt(e.target.value as 'A' | 'B' | 'C' | 'D')}
                className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
              >
                <option value="A">Correct: A</option>
                <option value="B">Correct: B</option>
                <option value="C">Correct: C</option>
                <option value="D">Correct: D</option>
              </select>
            </div>
          )}
          <div className="flex gap-2">
            <input
              value={qExplanation}
              onChange={(e) => setQExplanation(e.target.value)}
              placeholder="Explanation shown after answer submission"
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white"
            >
              Add Question
            </button>
          </div>
        </form>

        {questions.length === 0 ? (
          <EmptyState
            title="No questions in this chapter yet"
            description="Click 'Seed Question Bank' above or add custom questions here."
          />
        ) : (
          <ul className="space-y-2">
            {questions.map((q) => (
              <li key={q.id} className="rounded-lg border border-slate-200 p-3 text-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-medium text-slate-900">{q.prompt}</span>
                  <div className="flex items-center gap-2">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                        q.is_active
                          ? 'bg-emerald-100 text-emerald-700'
                          : 'bg-amber-100 text-amber-800'
                      }`}
                    >
                      {q.is_active ? 'Active' : 'Archived'}
                    </span>
                    <span className="shrink-0 rounded bg-slate-100 px-2 py-0.5 text-xs uppercase text-slate-600">
                      {q.question_type} • {q.difficulty}
                    </span>
                    {q.is_active ? (
                      confirmArchiveQuestionId === q.id ? (
                        <div className="flex items-center gap-1">
                          <button
                            type="button"
                            onClick={() => {
                              setConfirmArchiveQuestionId(null);
                              void archiveQuestion(q.id)
                                .then(() => {
                                  setNotice('Archived question. Existing attempts and marks remain intact.');
                                  return loadHierarchy();
                                })
                                .catch((err) =>
                                  setError(err instanceof Error ? err.message : 'Unable to archive question.'),
                                );
                            }}
                            className="rounded bg-rose-600 px-2 py-1 text-[11px] font-semibold text-white"
                          >
                            Confirm
                          </button>
                          <button
                            type="button"
                            onClick={() => setConfirmArchiveQuestionId(null)}
                            className="rounded border border-slate-300 px-2 py-1 text-[11px] text-slate-600"
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <button
                          type="button"
                          onClick={() => setConfirmArchiveQuestionId(q.id)}
                          className="rounded border border-rose-200 px-2 py-1 text-[11px] font-medium text-rose-700 hover:bg-rose-50"
                        >
                          Archive
                        </button>
                      )
                    ) : (
                      <button
                        type="button"
                        onClick={() =>
                          void restoreQuestion(q.id)
                            .then(() => {
                              setNotice('Restored question to active question bank.');
                              return loadHierarchy();
                            })
                            .catch((err) =>
                              setError(err instanceof Error ? err.message : 'Unable to restore question.'),
                            )
                        }
                        className="rounded border border-emerald-300 bg-emerald-50 px-2 py-1 text-[11px] font-semibold text-emerald-700 hover:bg-emerald-100"
                      >
                        Restore
                      </button>
                    )}
                  </div>
                </div>
                {q.options.length > 0 && (
                  <div className="mt-2 grid gap-1.5 sm:grid-cols-2">
                    {q.options.map((opt) => (
                      <div
                        key={opt.id}
                        className={`rounded border px-2.5 py-1 text-xs ${
                          opt.is_correct
                            ? 'border-emerald-300 bg-emerald-50 font-semibold text-emerald-900'
                            : 'border-slate-200 bg-slate-50 text-slate-700'
                        }`}
                      >
                        {opt.option_label}. {opt.option_text}
                        {opt.is_correct ? ' ✓' : ''}
                      </div>
                    ))}
                  </div>
                )}
                {q.explanation && (
                  <p className="mt-2 rounded bg-slate-50 px-2.5 py-1.5 text-xs text-slate-700">
                    <span className="font-semibold text-slate-900">Short Solution: </span>
                    {q.explanation}
                  </p>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
      )}

      {subTab === 'papers' && (
      <QuestionPaperSetSection
        selectedSubjectId={selectedSubjectId}
        selectedChapterId={selectedChapterId}
        subjects={subjects}
        chapters={chapters}
        chapterQuestions={questions}
        onNotice={setNotice}
        onError={setError}
      />
      )}
    </div>
  );
}
