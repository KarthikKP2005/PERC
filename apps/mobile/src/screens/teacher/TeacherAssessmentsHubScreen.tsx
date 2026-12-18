import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useRef, useState } from 'react';
import { Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import {
  createTeacherTest,
  evaluateSubjectiveAttempt,
  fetchTeacherAcademic,
  fetchTeacherAttemptDetail,
  fetchTeacherQuestions,
  fetchTeacherTestAttempts,
  fetchTeacherTests,
  type TeacherAcademicBundle,
  type TeacherAttemptDetail,
  type TeacherAttemptSummary,
  type TeacherQuestionItem,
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
  const [selectedQuestionIds, setSelectedQuestionIds] = useState<string[]>([]);
  const [testTitle, setTestTitle] = useState('');
  const [durationMins, setDurationMins] = useState('20');
  const [attemptsByTest, setAttemptsByTest] = useState<Record<string, TeacherAttemptSummary[]>>({});
  const [gradingAttempt, setGradingAttempt] = useState<TeacherAttemptDetail | null>(null);
  const [gradeMarks, setGradeMarks] = useState<Record<string, string>>({});
  const [gradeNotes, setGradeNotes] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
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
            <Text className="text-xs font-semibold text-slate-800">← Back to Weekly Tests</Text>
          </Pressable>
        </View>
        <TeacherAcademicScreen />
      </View>
    );
  }

  const toggleQuestion = (id: string) => {
    setSelectedQuestionIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    );
  };

  const handleCreateTest = async () => {
    const subjectId = selectedSubjectId || academic?.subjects[0]?.id;
    if (!subjectId) {
      setError('No assigned subject found.');
      return;
    }
    if (testTitle.trim().length < 3 || selectedQuestionIds.length === 0) {
      setError('Enter a test title (at least 3 chars) and select at least 1 question.');
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const selectedPayload = selectedQuestionIds.map((qid, idx) => {
        const q = questions.find((item) => item.id === qid);
        return { question_id: qid, order_index: idx + 1, marks: q?.marks ?? 1 };
      });
      await createTeacherTest({
        subject_id: subjectId,
        title: testTitle.trim(),
        duration_minutes: Math.max(5, Number(durationMins) || 20),
        questions: selectedPayload,
      });
      setTestTitle('');
      setSelectedQuestionIds([]);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create test.');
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
      await handleLoadAttempts(testId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to submit grades.');
    }
  };

  if (loading) return <LoadingState message="Loading teacher assessments..." />;

  return (
    <ScreenContainer>
      <View className="mb-4 flex-row items-center justify-between">
        <Text className="text-xl font-bold text-slate-900">Assessments</Text>
        <Pressable
          onPress={() => setSection('syllabus')}
          className="rounded-full bg-brand-50 px-3 py-1.5"
        >
          <Text className="text-xs font-semibold text-brand-700">Syllabus & Notes →</Text>
        </Pressable>
      </View>

      {error ? <ErrorState message={error} onRetry={() => void load()} /> : null}

      <View className="mb-5 rounded-2xl border border-slate-200 bg-white p-4">
        <Text className="text-sm font-bold text-slate-900">Create Weekly Test</Text>
        {academic && academic.subjects.length > 0 ? (
          <ScrollView horizontal showsHorizontalScrollIndicator={false} className="mt-2">
            {academic.subjects.map((subj) => {
              const active = (selectedSubjectId || academic.subjects[0]?.id) === subj.id;
              return (
                <Pressable
                  key={subj.id}
                  onPress={() => {
                    setSelectedSubjectId(subj.id);
                    setSelectedQuestionIds([]);
                  }}
                  className={`mr-2 rounded-full border px-3 py-1.5 ${
                    active ? 'border-brand-600 bg-brand-600' : 'border-slate-200 bg-slate-50'
                  }`}
                >
                  <Text
                    className={`text-xs font-semibold ${active ? 'text-white' : 'text-slate-700'}`}
                  >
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
        <TextInput
          value={testTitle}
          onChangeText={setTestTitle}
          placeholder="Test title (e.g., Weekly Assessment 1)"
          className="mt-2 rounded-xl border border-slate-300 px-3 py-2 text-sm"
        />
        <TextInput
          value={durationMins}
          onChangeText={setDurationMins}
          keyboardType="numeric"
          placeholder="Duration (minutes)"
          className="mt-2 rounded-xl border border-slate-300 px-3 py-2 text-sm"
        />
        <Text className="mt-3 mb-2 text-xs font-semibold text-slate-600">
          Select Questions ({selectedQuestionIds.length} selected):
        </Text>
        {(() => {
          const activeSubjId = selectedSubjectId || academic?.subjects[0]?.id;
          const filteredQuestions = activeSubjId
            ? questions.filter((q) => !q.subject_id || q.subject_id === activeSubjId)
            : questions;
          if (filteredQuestions.length === 0) {
            return (
              <Text className="mb-2 text-xs text-slate-500">
                No questions in bank for the selected subject yet.
              </Text>
            );
          }
          return filteredQuestions.map((q) => {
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
                  [{q.question_type.toUpperCase()} • {q.difficulty}] {q.prompt}
                </Text>
              </Pressable>
            );
          });
        })()}
        <Pressable
          disabled={submitting}
          onPress={() => void handleCreateTest()}
          className="mt-2 items-center rounded-xl bg-brand-600 py-3"
        >
          <Text className="text-xs font-semibold text-white">
            {submitting ? 'Publishing...' : 'Publish Weekly Test'}
          </Text>
        </Pressable>
      </View>

      <Text className="mb-2 text-sm font-bold text-slate-900">
        Published Tests ({tests.length})
      </Text>
      {tests.length === 0 ? (
        <EmptyState
          title="No tests created yet"
          description="Select questions above to publish your first weekly test."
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
                {subjLabel}
              </Text>
              <Text className="text-sm font-bold text-slate-900">{t.title}</Text>
              <Text className="mt-0.5 text-xs text-slate-500">
                {t.question_count} questions • {t.total_marks} marks • {t.duration_minutes} mins
              </Text>
            <Pressable
              onPress={() => void handleLoadAttempts(t.id)}
              className="mt-2 self-start rounded-lg bg-slate-100 px-3 py-1.5"
            >
              <Text className="text-xs font-semibold text-slate-800">View Submissions</Text>
            </Pressable>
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
