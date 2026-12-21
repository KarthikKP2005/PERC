import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useRef, useState } from 'react';
import { Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import {
  autoAssembleTeacherTest,
  createTeacherQuestion,
  createTeacherTest,
  evaluateSubjectiveAttempt,
  fetchTeacherAcademic,
  fetchTeacherAttemptDetail,
  fetchTeacherQuestions,
  fetchTeacherTestAttempts,
  fetchTeacherTestDetail,
  fetchTeacherTests,
  updateTeacherTestStatus,
  type TeacherAcademicBundle,
  type TeacherAttemptDetail,
  type TeacherAttemptSummary,
  type TeacherQuestionItem,
  type TeacherTestDetailItem,
  type TeacherTestItem,
} from '../../api/client';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import { TeacherAcademicScreen } from './TeacherAcademicScreen';

export function TeacherAssessmentsHubScreen() {
  const [section, setSection] = useState<'tests' | 'syllabus'>('tests');
  const [academic, setAcademic] = useState<TeacherAcademicBundle | null>(null);
  const [questions, setQuestions] = useState<TeacherQuestionItem[]>([]);
  const [tests, setTests] = useState<TeacherTestItem[]>([]);
  const [selectedSubjectId, setSelectedSubjectId] = useState<string>('');
  const [selectedChapterId, setSelectedChapterId] = useState<string>('');
  const [builderMode, setBuilderMode] = useState<'blueprint' | 'manual'>('blueprint');
  const [testType, setTestType] = useState<'weekly' | 'chapter_mastery' | 'practice'>('weekly');
  const [diffFilter, setDiffFilter] = useState<'all' | 'easy' | 'medium' | 'hard'>('all');
  const [selectedQuestionIds, setSelectedQuestionIds] = useState<string[]>([]);
  const [testTitle, setTestTitle] = useState('');
  const [durationMins, setDurationMins] = useState('25');
  const [easyCount, setEasyCount] = useState('2');
  const [mediumCount, setMediumCount] = useState('2');
  const [hardCount, setHardCount] = useState('1');

  // Teacher manual question creator (no AI — strictly manual authoring)
  const [showAddQuestion, setShowAddQuestion] = useState(false);
  const [newQConceptId, setNewQConceptId] = useState('');
  const [newQType, setNewQType] = useState<'mcq' | 'numerical' | 'subjective'>('mcq');
  const [newQDiff, setNewQDiff] = useState<'easy' | 'medium' | 'hard'>('medium');
  const [newQPrompt, setNewQPrompt] = useState('');
  const [newQNumAns, setNewQNumAns] = useState('');
  const [newQOptA, setNewQOptA] = useState('');
  const [newQOptB, setNewQOptB] = useState('');
  const [newQOptC, setNewQOptC] = useState('');
  const [newQOptD, setNewQOptD] = useState('');
  const [newQCorrect, setNewQCorrect] = useState<'A' | 'B' | 'C' | 'D'>('A');
  const [newQExplanation, setNewQExplanation] = useState('');

  const [inspectedTest, setInspectedTest] = useState<TeacherTestDetailItem | null>(null);
  const [attemptsByTest, setAttemptsByTest] = useState<Record<string, TeacherAttemptSummary[]>>({});
  const [gradingAttempt, setGradingAttempt] = useState<TeacherAttemptDetail | null>(null);
  const [gradeMarks, setGradeMarks] = useState<Record<string, string>>({});
  const [gradeNotes, setGradeNotes] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async () => {
    if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      const [acad, qList, tList] = await Promise.all([
        fetchTeacherAcademic(),
        fetchTeacherQuestions(),
        fetchTeacherTests(),
      ]);
      setAcademic(acad);
      setQuestions(qList);
      setTests(tList);
      setSelectedSubjectId((prev) =>
        acad.subjects.some((s) => s.id === prev) ? prev : acad.subjects[0]?.id ?? '',
      );
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load assessments.');
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  if (section === 'syllabus') {
    return (
      <View className="flex-1 bg-slate-50">
        <View className="px-4 pt-12 pb-2">
          <Pressable
            onPress={() => setSection('tests')}
            className="self-start rounded-full bg-slate-200 px-3 py-1.5"
          >
            <Text className="text-xs font-semibold text-slate-800">← Back to Question Paper Sets</Text>
          </Pressable>
        </View>
        <TeacherAcademicScreen />
      </View>
    );
  }

  const activeSubjectId = selectedSubjectId || academic?.subjects[0]?.id || '';
  const subjectChapters = (academic?.chapters ?? []).filter((c) => c.subject_id === activeSubjectId);
  const activeChapterId = selectedChapterId && subjectChapters.some((c) => c.id === selectedChapterId)
    ? selectedChapterId
    : '';
  const subjectChapterIds = new Set(subjectChapters.map((c) => c.id));
  const eligibleConcepts = (academic?.concepts ?? []).filter((con) =>
    activeChapterId ? con.chapter_id === activeChapterId : subjectChapterIds.has(con.chapter_id),
  );

  const toggleQuestion = (id: string) => {
    setSelectedQuestionIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    );
  };

  const handleCreateQuestionSet = async () => {
    if (!activeSubjectId) {
      setError('No assigned subject found.');
      return;
    }
    if (testTitle.trim().length < 3) {
      setError('Enter a Question Paper Set title (at least 3 chars).');
      return;
    }
    if (testType === 'chapter_mastery' && !activeChapterId) {
      setError('Select a specific chapter when creating a Chapter Mastery assessment.');
      return;
    }

    setSubmitting(true);
    setError(null);
    setNotice(null);
    try {
      if (builderMode === 'blueprint') {
        const res = await autoAssembleTeacherTest({
          subject_id: activeSubjectId,
          chapter_id: activeChapterId || null,
          title: testTitle.trim(),
          test_type: testType,
          duration_minutes: Math.max(5, Number(durationMins) || 25),
          easy_count: Math.max(0, Number(easyCount) || 0),
          medium_count: Math.max(0, Number(mediumCount) || 0),
          hard_count: Math.max(0, Number(hardCount) || 0),
          status: 'published',
        });
        setInspectedTest(res);
        setNotice(`Published "${res.title}" (${res.question_count} questions, ${res.total_marks} marks).`);
      } else {
        if (selectedQuestionIds.length === 0) {
          setError('Select at least 1 question for the Question Paper Set.');
          setSubmitting(false);
          return;
        }
        const selectedPayload = selectedQuestionIds.map((qid, idx) => {
          const q = questions.find((item) => item.id === qid);
          return { question_id: qid, order_index: idx + 1, marks: q?.marks ?? 1 };
        });
        const created = await createTeacherTest({
          subject_id: activeSubjectId,
          chapter_id: activeChapterId || null,
          title: testTitle.trim(),
          test_type: testType,
          duration_minutes: Math.max(5, Number(durationMins) || 25),
          status: 'published',
          questions: selectedPayload,
        });
        setNotice(
          `Published "${created.title}" (${created.question_count} questions, ${created.total_marks} marks).`,
        );
        setSelectedQuestionIds([]);
      }
      setTestTitle('');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create question paper set.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleAddTeacherQuestion = async () => {
    const targetConceptId = newQConceptId || eligibleConcepts[0]?.id;
    if (!targetConceptId) {
      setError('No concept available for the selected subject/chapter.');
      return;
    }
    if (newQPrompt.trim().length < 5) {
      setError('Question prompt must be at least 5 characters.');
      return;
    }
    setSubmitting(true);
    setError(null);
    setNotice(null);
    try {
      const payload: Parameters<typeof createTeacherQuestion>[0] = {
        concept_id: targetConceptId,
        question_type: newQType,
        difficulty: newQDiff,
        prompt: newQPrompt.trim(),
        explanation: newQExplanation.trim(),
        marks: newQType === 'subjective' ? 3 : newQType === 'numerical' ? 2 : 1,
      };
      if (newQType === 'numerical') {
        const parsedVal = Number(newQNumAns);
        if (Number.isNaN(parsedVal)) {
          setError('Enter a valid numeric answer.');
          setSubmitting(false);
          return;
        }
        payload.correct_answer = { value: parsedVal };
      } else if (newQType === 'subjective') {
        payload.correct_answer = { rubric: newQExplanation.trim() || 'Evaluated by teacher.' };
      } else {
        const opts = [
          { label: 'A' as const, text: newQOptA.trim() },
          { label: 'B' as const, text: newQOptB.trim() },
          { label: 'C' as const, text: newQOptC.trim() },
          { label: 'D' as const, text: newQOptD.trim() },
        ].filter((o) => o.text.length > 0);
        if (opts.length < 2) {
          setError('Enter at least Option A and Option B for MCQ.');
          setSubmitting(false);
          return;
        }
        payload.options = opts.map((o, idx) => ({
          option_label: o.label,
          option_text: o.text,
          is_correct: o.label === newQCorrect,
          order_index: idx + 1,
        }));
        if (!payload.options.some((o) => o.is_correct)) {
          payload.options[0].is_correct = true;
        }
      }
      const created = await createTeacherQuestion(payload);
      setNewQPrompt('');
      setNewQNumAns('');
      setNewQOptA('');
      setNewQOptB('');
      setNewQOptC('');
      setNewQOptD('');
      setNewQExplanation('');
      setShowAddQuestion(false);
      setNotice('Added custom question to your subject bank.');
      await load();
      setSelectedQuestionIds((prev) => [...prev, created.id]);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save question.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleLoadAttempts = async (testId: string) => {
    try {
      const list = await fetchTeacherTestAttempts(testId);
      setAttemptsByTest((prev) => ({ ...prev, [testId]: list }));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load attempts.');
    }
  };

  const handleInspectTest = async (testId: string) => {
    try {
      const detail = await fetchTeacherTestDetail(testId);
      setInspectedTest(detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load question paper set details.');
    }
  };

  const handleUpdateStatus = async (testId: string, nextStatus: 'published' | 'closed') => {
    try {
      await updateTeacherTestStatus(testId, nextStatus);
      setNotice(`Updated test status to ${nextStatus}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to update status.');
    }
  };

  const handleOpenGrading = async (attemptId: string) => {
    try {
      const detail = await fetchTeacherAttemptDetail(attemptId);
      setGradingAttempt(detail);
      const initMarks: Record<string, string> = {};
      const initNotes: Record<string, string> = {};
      detail.answers.forEach((a) => {
        initMarks[a.question_id] = String(a.marks_awarded);
        initNotes[a.question_id] = a.feedback_note ?? '';
      });
      setGradeMarks(initMarks);
      setGradeNotes(initNotes);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load attempt details.');
    }
  };

  const handleSaveSubjectiveGrades = async () => {
    if (!gradingAttempt) return;
    const subjectiveAnswers = gradingAttempt.answers.filter(
      (a) => a.question_type === 'subjective',
    );
    if (subjectiveAnswers.length === 0) {
      setGradingAttempt(null);
      return;
    }
    try {
      await evaluateSubjectiveAttempt(
        gradingAttempt.attempt_id,
        subjectiveAnswers.map((a) => {
          const val = Math.min(a.max_marks, Math.max(0, Number(gradeMarks[a.question_id]) || 0));
          return {
            question_id: a.question_id,
            marks_awarded: val,
            is_correct: val >= a.max_marks * 0.5,
            feedback_note: gradeNotes[a.question_id]?.trim() || undefined,
          };
        }),
      );
      const testId = gradingAttempt.test_id;
      setGradingAttempt(null);
      if (testId) await handleLoadAttempts(testId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to submit grades.');
    }
  };

  if (loading) return <LoadingState message="Loading question paper sets..." />;

  const filteredQuestions = questions.filter((q) => {
    if (activeSubjectId && q.subject_id && q.subject_id !== activeSubjectId) return false;
    if (activeChapterId && q.chapter_id !== activeChapterId) return false;
    if (diffFilter !== 'all' && q.difficulty !== diffFilter) return false;
    return true;
  });

  return (
    <ScreenContainer>
      <View className="mb-4 flex-row items-center justify-between">
        <Text className="text-xl font-bold text-slate-900">Question Paper Sets</Text>
        <Pressable
          onPress={() => setSection('syllabus')}
          className="rounded-full bg-brand-50 px-3 py-1.5"
        >
          <Text className="text-xs font-semibold text-brand-700">Syllabus & Notes →</Text>
        </Pressable>
      </View>

      {error ? <ErrorState message={error} onRetry={() => void load()} /> : null}
      {notice ? (
        <View className="mb-3 rounded-xl border border-emerald-200 bg-emerald-50 p-3">
          <Text className="text-xs font-semibold text-emerald-800">{notice}</Text>
        </View>
      ) : null}

      <View className="mb-5 rounded-2xl border border-slate-200 bg-white p-4">
        <View className="flex-row items-center justify-between">
          <Text className="text-sm font-bold text-slate-900">Build Question Paper Set</Text>
          <Pressable
            onPress={() => setShowAddQuestion((v) => !v)}
            className="rounded-lg bg-slate-100 px-2.5 py-1"
          >
            <Text className="text-[11px] font-semibold text-brand-700">
              {showAddQuestion ? 'Close + Question' : '+ Add Custom Question'}
            </Text>
          </Pressable>
        </View>

        {showAddQuestion ? (
          <View className="mt-3 rounded-xl border border-brand-200 bg-brand-50/40 p-3">
            <Text className="text-xs font-bold uppercase text-brand-700">
              Author Question Manually
            </Text>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} className="mt-2">
              {eligibleConcepts.map((con) => {
                const chosen = (newQConceptId || eligibleConcepts[0]?.id) === con.id;
                return (
                  <Pressable
                    key={con.id}
                    onPress={() => setNewQConceptId(con.id)}
                    className={`mr-1.5 rounded-full border px-2.5 py-1 ${
                      chosen ? 'border-brand-600 bg-brand-600' : 'border-slate-300 bg-white'
                    }`}
                  >
                    <Text className={`text-[11px] font-semibold ${chosen ? 'text-white' : 'text-slate-700'}`}>
                      {con.order_index}. {con.title}
                    </Text>
                  </Pressable>
                );
              })}
            </ScrollView>
            <View className="mt-2 flex-row gap-1.5">
              {(['mcq', 'numerical', 'subjective'] as const).map((qt) => (
                <Pressable
                  key={qt}
                  onPress={() => setNewQType(qt)}
                  className={`flex-1 items-center rounded-lg border py-1.5 ${
                    newQType === qt ? 'border-brand-600 bg-brand-600' : 'border-slate-300 bg-white'
                  }`}
                >
                  <Text className={`text-[11px] font-semibold uppercase ${newQType === qt ? 'text-white' : 'text-slate-700'}`}>
                    {qt}
                  </Text>
                </Pressable>
              ))}
            </View>
            <View className="mt-2 flex-row gap-1.5">
              {(['easy', 'medium', 'hard'] as const).map((df) => (
                <Pressable
                  key={df}
                  onPress={() => setNewQDiff(df)}
                  className={`flex-1 items-center rounded-lg border py-1.5 ${
                    newQDiff === df ? 'border-slate-900 bg-slate-900' : 'border-slate-300 bg-white'
                  }`}
                >
                  <Text className={`text-[11px] font-semibold uppercase ${newQDiff === df ? 'text-white' : 'text-slate-700'}`}>
                    {df}
                  </Text>
                </Pressable>
              ))}
            </View>
            <TextInput
              value={newQPrompt}
              onChangeText={setNewQPrompt}
              placeholder="Enter question prompt..."
              className="mt-2 rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs"
            />
            {newQType === 'numerical' ? (
              <TextInput
                value={newQNumAns}
                onChangeText={setNewQNumAns}
                keyboardType="numeric"
                placeholder="Exact numerical answer (e.g., 14)"
                className="mt-2 rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs"
              />
            ) : newQType === 'mcq' ? (
              <View className="mt-2 space-y-1.5">
                <TextInput value={newQOptA} onChangeText={setNewQOptA} placeholder="Option A" className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs" />
                <TextInput value={newQOptB} onChangeText={setNewQOptB} placeholder="Option B" className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs" />
                <TextInput value={newQOptC} onChangeText={setNewQOptC} placeholder="Option C (optional)" className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs" />
                <TextInput value={newQOptD} onChangeText={setNewQOptD} placeholder="Option D (optional)" className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs" />
                <View className="flex-row gap-1.5">
                  {(['A', 'B', 'C', 'D'] as const).map((lbl) => (
                    <Pressable
                      key={lbl}
                      onPress={() => setNewQCorrect(lbl)}
                      className={`flex-1 items-center rounded-lg border py-1 ${
                        newQCorrect === lbl ? 'border-emerald-600 bg-emerald-600' : 'border-slate-300 bg-white'
                      }`}
                    >
                      <Text className={`text-[11px] font-bold ${newQCorrect === lbl ? 'text-white' : 'text-slate-700'}`}>
                        Ans: {lbl}
                      </Text>
                    </Pressable>
                  ))}
                </View>
              </View>
            ) : null}
            <TextInput
              value={newQExplanation}
              onChangeText={setNewQExplanation}
              placeholder={newQType === 'subjective' ? 'Rubric / model answer' : 'Short explanation'}
              className="mt-2 rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs"
            />
            <Pressable
              disabled={submitting}
              onPress={() => void handleAddTeacherQuestion()}
              className="mt-2 items-center rounded-xl bg-brand-600 py-2"
            >
              <Text className="text-xs font-semibold text-white">Save Question to Bank</Text>
            </Pressable>
          </View>
        ) : null}

        {academic && academic.subjects.length > 0 ? (
          <ScrollView horizontal showsHorizontalScrollIndicator={false} className="mt-3">
            {academic.subjects.map((subj) => {
              const active = activeSubjectId === subj.id;
              return (
                <Pressable
                  key={subj.id}
                  onPress={() => {
                    setSelectedSubjectId(subj.id);
                    setSelectedChapterId('');
                    setSelectedQuestionIds([]);
                  }}
                  className={`mr-2 rounded-full border px-3 py-1.5 ${
                    active ? 'border-brand-600 bg-brand-600' : 'border-slate-200 bg-slate-50'
                  }`}
                >
                  <Text className={`text-xs font-semibold ${active ? 'text-white' : 'text-slate-700'}`}>
                    {subj.name} ({subj.code})
                  </Text>
                </Pressable>
              );
            })}
          </ScrollView>
        ) : (
          <Text className="mt-2 text-xs text-slate-500">
            No assigned subjects yet. Ask admin to allocate students and subjects.
          </Text>
        )}

        {subjectChapters.length > 0 ? (
          <ScrollView horizontal showsHorizontalScrollIndicator={false} className="mt-2">
            <Pressable
              onPress={() => setSelectedChapterId('')}
              className={`mr-1.5 rounded-full border px-2.5 py-1 ${
                !activeChapterId ? 'border-slate-900 bg-slate-900' : 'border-slate-200 bg-slate-50'
              }`}
            >
              <Text className={`text-[11px] font-semibold ${!activeChapterId ? 'text-white' : 'text-slate-700'}`}>
                All Chapters
              </Text>
            </Pressable>
            {subjectChapters.map((ch) => {
              const active = activeChapterId === ch.id;
              return (
                <Pressable
                  key={ch.id}
                  onPress={() => setSelectedChapterId(ch.id)}
                  className={`mr-1.5 rounded-full border px-2.5 py-1 ${
                    active ? 'border-slate-900 bg-slate-900' : 'border-slate-200 bg-slate-50'
                  }`}
                >
                  <Text className={`text-[11px] font-semibold ${active ? 'text-white' : 'text-slate-700'}`}>
                    Ch {ch.chapter_number}: {ch.title}
                  </Text>
                </Pressable>
              );
            })}
          </ScrollView>
        ) : null}

        <View className="mt-3 flex-row gap-1.5">
          {(['weekly', 'chapter_mastery', 'practice'] as const).map((tt) => (
            <Pressable
              key={tt}
              onPress={() => setTestType(tt)}
              className={`flex-1 items-center rounded-lg border py-1.5 ${
                testType === tt ? 'border-brand-600 bg-brand-50' : 'border-slate-200 bg-white'
              }`}
            >
              <Text className={`text-[11px] font-semibold ${testType === tt ? 'text-brand-700' : 'text-slate-600'}`}>
                {tt === 'chapter_mastery' ? 'Chapter Mastery' : tt === 'weekly' ? 'Weekly Set' : 'Practice Set'}
              </Text>
            </Pressable>
          ))}
        </View>

        <View className="mt-2 flex-row rounded-xl bg-slate-100 p-1">
          <Pressable
            onPress={() => setBuilderMode('blueprint')}
            className={`flex-1 items-center rounded-lg py-1.5 ${builderMode === 'blueprint' ? 'bg-white' : ''}`}
          >
            <Text className={`text-xs font-semibold ${builderMode === 'blueprint' ? 'text-brand-700' : 'text-slate-600'}`}>
              Auto-Build Blueprint
            </Text>
          </Pressable>
          <Pressable
            onPress={() => setBuilderMode('manual')}
            className={`flex-1 items-center rounded-lg py-1.5 ${builderMode === 'manual' ? 'bg-white' : ''}`}
          >
            <Text className={`text-xs font-semibold ${builderMode === 'manual' ? 'text-brand-700' : 'text-slate-600'}`}>
              Manual Pick ({selectedQuestionIds.length})
            </Text>
          </Pressable>
        </View>

        <TextInput
          value={testTitle}
          onChangeText={setTestTitle}
          placeholder="Paper Set Title (e.g., Real Numbers Set A)"
          className="mt-2 rounded-xl border border-slate-300 px-3 py-2 text-sm"
        />
        <TextInput
          value={durationMins}
          onChangeText={setDurationMins}
          keyboardType="numeric"
          placeholder="Duration (minutes)"
          className="mt-2 rounded-xl border border-slate-300 px-3 py-2 text-sm"
        />

        {builderMode === 'blueprint' ? (
          <View className="mt-3 flex-row gap-2">
            <View className="flex-1 rounded-xl border border-emerald-200 bg-emerald-50 p-2">
              <Text className="text-[11px] font-semibold text-emerald-800">Easy</Text>
              <TextInput
                value={easyCount}
                onChangeText={setEasyCount}
                keyboardType="numeric"
                className="mt-1 rounded border border-emerald-300 bg-white px-2 py-1 text-xs"
              />
            </View>
            <View className="flex-1 rounded-xl border border-amber-200 bg-amber-50 p-2">
              <Text className="text-[11px] font-semibold text-amber-800">Medium</Text>
              <TextInput
                value={mediumCount}
                onChangeText={setMediumCount}
                keyboardType="numeric"
                className="mt-1 rounded border border-amber-300 bg-white px-2 py-1 text-xs"
              />
            </View>
            <View className="flex-1 rounded-xl border border-rose-200 bg-rose-50 p-2">
              <Text className="text-[11px] font-semibold text-rose-800">Hard</Text>
              <TextInput
                value={hardCount}
                onChangeText={setHardCount}
                keyboardType="numeric"
                className="mt-1 rounded border border-rose-300 bg-white px-2 py-1 text-xs"
              />
            </View>
          </View>
        ) : (
          <View className="mt-3">
            <View className="mb-2 flex-row items-center justify-between">
              <Text className="text-xs font-semibold text-slate-600">
                Matching Questions ({filteredQuestions.length})
              </Text>
              <View className="flex-row gap-1">
                {(['all', 'easy', 'medium', 'hard'] as const).map((df) => (
                  <Pressable
                    key={df}
                    onPress={() => setDiffFilter(df)}
                    className={`rounded-full px-2 py-0.5 ${
                      diffFilter === df ? 'bg-slate-900' : 'bg-slate-100'
                    }`}
                  >
                    <Text className={`text-[10px] font-semibold uppercase ${diffFilter === df ? 'text-white' : 'text-slate-600'}`}>
                      {df}
                    </Text>
                  </Pressable>
                ))}
              </View>
            </View>
            {filteredQuestions.length === 0 ? (
              <Text className="mb-2 text-xs text-slate-500">
                No questions match the selected subject/chapter filter yet.
              </Text>
            ) : (
              filteredQuestions.slice(0, 40).map((q) => {
                const checked = selectedQuestionIds.includes(q.id);
                return (
                  <Pressable
                    key={q.id}
                    onPress={() => toggleQuestion(q.id)}
                    className={`mb-2 rounded-xl border p-3 ${
                      checked ? 'border-brand-600 bg-brand-50' : 'border-slate-200 bg-slate-50'
                    }`}
                  >
                    <Text className="text-xs font-medium text-slate-900">
                      [{q.question_type.toUpperCase()} • {q.difficulty} • {q.marks}m] {q.prompt}
                    </Text>
                  </Pressable>
                );
              })
            )}
          </View>
        )}

        <Pressable
          disabled={submitting}
          onPress={() => void handleCreateQuestionSet()}
          className="mt-3 items-center rounded-xl bg-brand-600 py-3"
        >
          <Text className="text-xs font-semibold text-white">
            {submitting
              ? 'Publishing...'
              : builderMode === 'blueprint'
                ? 'Auto-Build & Publish Question Set'
                : 'Publish Selected Question Set'}
          </Text>
        </Pressable>
      </View>

      {inspectedTest ? (
        <View className="mb-4 rounded-2xl border border-brand-200 bg-brand-50/40 p-4">
          <View className="flex-row items-center justify-between">
            <Text className="flex-1 text-xs font-bold uppercase text-brand-700">
              Set Preview: {inspectedTest.title} ({inspectedTest.questions.length} Qs)
            </Text>
            <Pressable onPress={() => setInspectedTest(null)}>
              <Text className="text-xs font-semibold text-slate-500">Close</Text>
            </Pressable>
          </View>
          {inspectedTest.questions.map((q, idx) => (
            <View key={q.id} className="mt-2 rounded-xl border border-slate-200 bg-white p-2.5">
              <Text className="text-xs text-slate-800">
                <Text className="font-semibold">
                  Q{idx + 1} [{q.difficulty} • {q.question_type} • {q.marks}m]:{' '}
                </Text>
                {q.prompt}
              </Text>
            </View>
          ))}
        </View>
      ) : null}

      <Text className="mb-2 text-sm font-bold text-slate-900">
        Question Paper Sets ({tests.length})
      </Text>
      {tests.length === 0 ? (
        <EmptyState
          title="No Question Paper Sets yet"
          description="Use Auto-Build Blueprint or Manual Pick above to publish a question set."
        />
      ) : (
        tests.map((t) => {
          const subjLabel =
            t.subject_name ??
            academic?.subjects.find((s) => s.id === t.subject_id)?.name ??
            'Subject';
          return (
            <View key={t.id} className="mb-3 rounded-2xl border border-slate-200 bg-white p-4">
              <Text className="text-[11px] font-semibold uppercase text-brand-700">
                {subjLabel} {t.chapter_title ? `• ${t.chapter_title}` : '• Full Subject'} ({t.status})
              </Text>
              <Text className="text-sm font-bold text-slate-900">{t.title}</Text>
              <Text className="mt-0.5 text-xs text-slate-500">
                {t.test_type} • {t.question_count} questions • {t.total_marks} marks • {t.duration_minutes} mins
              </Text>
              <View className="mt-2 flex-row flex-wrap gap-2">
                <Pressable
                  onPress={() => void handleInspectTest(t.id)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5"
                >
                  <Text className="text-xs font-semibold text-slate-800">Inspect Set</Text>
                </Pressable>
                <Pressable
                  onPress={() => void handleLoadAttempts(t.id)}
                  className="rounded-lg bg-slate-100 px-3 py-1.5"
                >
                  <Text className="text-xs font-semibold text-slate-800">View Submissions</Text>
                </Pressable>
                <Pressable
                  onPress={() =>
                    void handleUpdateStatus(t.id, t.status === 'published' ? 'closed' : 'published')
                  }
                  className="rounded-lg bg-slate-900 px-3 py-1.5"
                >
                  <Text className="text-xs font-semibold text-white">
                    {t.status === 'published' ? 'Close' : 'Publish'}
                  </Text>
                </Pressable>
              </View>
              {attemptsByTest[t.id]?.map((att) => (
                <View key={att.attempt_id} className="mt-2 rounded-xl bg-slate-50 p-2.5">
                  <View className="flex-row items-center justify-between">
                    <Text className="flex-1 text-xs font-semibold text-slate-800">
                      {att.student_name}: {att.total_score}/{att.max_score} ({att.accuracy_pct}%) •{' '}
                      {att.status}
                    </Text>
                    <Pressable
                      onPress={() => void handleOpenGrading(att.attempt_id)}
                      className="rounded-lg bg-brand-600 px-2.5 py-1"
                    >
                      <Text className="text-[11px] font-semibold text-white">
                        {att.pending_subjective_count > 0 ? 'Grade Subjective' : 'Inspect'}
                      </Text>
                    </Pressable>
                  </View>
                </View>
              ))}
            </View>
          );
        })
      )}

      {gradingAttempt ? (
        <View className="mt-4 rounded-2xl border border-brand-200 bg-white p-4">
          <View className="flex-row items-center justify-between">
            <Text className="text-sm font-bold text-slate-900">
              Review: {gradingAttempt.student_name}
            </Text>
            <Pressable onPress={() => setGradingAttempt(null)}>
              <Text className="text-xs font-semibold text-slate-500">Close</Text>
            </Pressable>
          </View>
          {gradingAttempt.answers.map((a) => (
            <View key={a.question_id} className="mt-3 rounded-xl bg-slate-50 p-3">
              <Text className="text-xs font-semibold text-slate-900">{a.prompt}</Text>
              <Text className="mt-1 text-xs text-slate-600">
                Answer: {a.answer_text ?? 'Option selected'}
              </Text>
              {a.question_type === 'subjective' ? (
                <View className="mt-2 space-y-2">
                  <TextInput
                    value={gradeMarks[a.question_id] ?? '0'}
                    onChangeText={(v) =>
                      setGradeMarks((prev) => ({ ...prev, [a.question_id]: v }))
                    }
                    keyboardType="numeric"
                    placeholder={`Marks (max ${a.max_marks})`}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                  />
                  <TextInput
                    value={gradeNotes[a.question_id] ?? ''}
                    onChangeText={(v) =>
                      setGradeNotes((prev) => ({ ...prev, [a.question_id]: v }))
                    }
                    placeholder="Feedback note"
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                  />
                </View>
              ) : (
                <Text className="mt-1 text-[11px] text-slate-500">
                  Auto-graded: {a.marks_awarded}/{a.max_marks}
                </Text>
              )}
            </View>
          ))}
          {gradingAttempt.answers.some((a) => a.question_type === 'subjective') ? (
            <Pressable
              onPress={() => void handleSaveSubjectiveGrades()}
              className="mt-3 items-center rounded-xl bg-emerald-600 py-2.5"
            >
              <Text className="text-xs font-semibold text-white">Save Subjective Evaluation</Text>
            </Pressable>
          ) : null}
        </View>
      ) : null}
    </ScreenContainer>
  );
}
