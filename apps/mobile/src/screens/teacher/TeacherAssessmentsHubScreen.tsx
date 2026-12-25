import { useFocusEffect } from '@react-navigation/native';
import { CheckSquare, Square } from 'lucide-react-native';
import { useCallback, useRef, useState } from 'react';
import { Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import {
  assignTeacherTestToStudents,
  autoAssembleTeacherTest,
  createTeacherQuestion,
  createTeacherTest,
  evaluateSubjectiveAttempt,
  fetchTeacherAcademic,
  fetchTeacherAttemptDetail,
  fetchTeacherPendingGradingAttempts,
  fetchTeacherQuestions,
  fetchTeacherStudents,
  fetchTeacherTestAttempts,
  fetchTeacherTestDetail,
  fetchTeacherTests,
  updateTeacherTestStatus,
  type TeacherAcademicBundle,
  type TeacherAssignedStudent,
  type TeacherAttemptDetail,
  type TeacherAttemptSummary,
  type TeacherQuestionItem,
  type TeacherTestDetailItem,
  type TeacherTestItem,
} from '../../api/client';
import { NotificationBellButton } from '../../components/NotificationBellButton';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import { AppHeader } from '../../components/ui/AppHeader';
import { SlidingSegmentTabs } from '../../components/ui/SlidingSegmentTabs';
import { useTheme } from '../../context/ThemeContext';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';
import { haptics } from '../../utils/haptics';
import { TeacherAcademicScreen } from './TeacherAcademicScreen';

type HubTab = 'build' | 'sets' | 'assign' | 'responses';

export function TeacherAssessmentsHubScreen() {
  const { colors, isDark } = useTheme();
  const [section, setSection] = useState<'tests' | 'syllabus'>('tests');
  const [hubTab, setHubTab] = useState<HubTab>('build');

  const [academic, setAcademic] = useState<TeacherAcademicBundle | null>(null);
  const [assignedStudents, setAssignedStudents] = useState<TeacherAssignedStudent[]>([]);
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

  // Assign sub-dashboard state
  const [assignTestId, setAssignTestId] = useState('');
  const [assignStudentIds, setAssignStudentIds] = useState<string[]>([]);
  const [assignDueDays, setAssignDueDays] = useState('7');
  const [assignNote, setAssignNote] = useState('');

  // Teacher manual question creator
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
  const [pendingGrading, setPendingGrading] = useState<TeacherAttemptSummary[]>([]);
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
      const [acad, qList, tList, pendingList, stuList] = await Promise.all([
        fetchTeacherAcademic(),
        fetchTeacherQuestions(),
        fetchTeacherTests(),
        fetchTeacherPendingGradingAttempts(),
        fetchTeacherStudents(),
      ]);
      setAcademic(acad);
      setQuestions(qList);
      setTests(tList);
      setPendingGrading(pendingList);
      setAssignedStudents(stuList);
      setSelectedSubjectId((prev) =>
        acad.subjects.some((s) => s.id === prev) ? prev : acad.subjects[0]?.id ?? '',
      );
      setAssignTestId((prev) => (tList.some((t) => t.id === prev) ? prev : tList[0]?.id ?? ''));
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
      <View style={{ flex: 1, backgroundColor: colors.surface }}>
        <View className="px-4 pb-2 pt-12">
          <Pressable
            onPress={() => setSection('tests')}
            style={{ backgroundColor: colors.cardElevated }}
            className="self-start rounded-full px-3 py-1.5"
          >
            <Text style={{ color: colors.textHeading }} className="text-xs font-semibold">
              ← Back to Assessments
            </Text>
          </Pressable>
        </View>
        <TeacherAcademicScreen />
      </View>
    );
  }

  const activeSubjectId = selectedSubjectId || academic?.subjects[0]?.id || '';
  const subjectChapters = (academic?.chapters ?? []).filter((c) => c.subject_id === activeSubjectId);
  const activeChapterId =
    selectedChapterId && subjectChapters.some((c) => c.id === selectedChapterId)
      ? selectedChapterId
      : '';
  const subjectChapterIds = new Set(subjectChapters.map((c) => c.id));
  const eligibleConcepts = (academic?.concepts ?? []).filter((con) =>
    activeChapterId ? con.chapter_id === activeChapterId : subjectChapterIds.has(con.chapter_id),
  );

  const toggleQuestion = (id: string) => {
    haptics.selection();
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
          status: 'draft',
        });
        setInspectedTest(res);
        setNotice(
          `Built "${res.title}" (${res.question_count} questions, ${res.total_marks} marks). Open Sets tab to publish.`,
        );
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
          status: 'draft',
          questions: selectedPayload,
        });
        setNotice(
          `Built "${created.title}" (${created.question_count} questions, ${created.total_marks} marks). Open Sets tab to publish.`,
        );
        setSelectedQuestionIds([]);
      }
      setTestTitle('');
      haptics.success();
      await load();
      setHubTab('sets');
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

  const handleAssignToStudents = async () => {
    if (!assignTestId) {
      setError('Select a Question Paper Set to assign.');
      return;
    }
    if (assignStudentIds.length === 0) {
      setError('Select at least 1 student.');
      return;
    }
    setSubmitting(true);
    setError(null);
    setNotice(null);
    try {
      const res = await assignTeacherTestToStudents(assignTestId, {
        student_ids: assignStudentIds,
        due_days: Math.max(1, Number(assignDueDays) || 7),
        note: assignNote.trim() || undefined,
      });
      setAssignStudentIds([]);
      setAssignNote('');
      haptics.success();
      setNotice(`Assigned question paper set to ${res.assigned_count} student(s) and notified them.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to assign paper set.');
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
      haptics.success();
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
      haptics.success();
      setNotice('Subjective grades saved.');
      if (testId) await handleLoadAttempts(testId);
      setPendingGrading(await fetchTeacherPendingGradingAttempts());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to submit grades.');
    }
  };

  if (loading) return <LoadingState message="Loading assessments workspace..." />;

  const filteredQuestions = questions.filter((q) => {
    if (activeSubjectId && q.subject_id && q.subject_id !== activeSubjectId) return false;
    if (activeChapterId && q.chapter_id !== activeChapterId) return false;
    if (diffFilter !== 'all' && q.difficulty !== diffFilter) return false;
    return true;
  });

  const activeAssignTest = tests.find((t) => t.id === assignTestId);
  const eligibleAssignStudents = activeAssignTest
    ? Array.from(
        new Map(
          assignedStudents
            .filter((s) => s.subject_id === activeAssignTest.subject_id)
            .map((s) => [s.student_id, s]),
        ).values(),
      )
    : [];

  return (
    <ScreenContainer showScrollToTop>
      <AppHeader
        eyebrow="Teacher Workspace"
        title="Assessments"
        rightSlot={
          <View className="flex-row items-center gap-2">
            <Pressable
              onPress={() => setSection('syllabus')}
              style={{ backgroundColor: colors.accentSoft }}
              className="rounded-full px-3 py-1.5"
            >
              <Text style={{ color: colors.accent }} className="text-xs font-semibold">
                Syllabus →
              </Text>
            </Pressable>
            <NotificationBellButton />
          </View>
        }
      />

      {/* 4 Organized Sub-Dashboards */}
      <SlidingSegmentTabs<HubTab>
        className="mb-4"
        activeKey={hubTab}
        onChange={setHubTab}
        pillColor={isDark ? PERC_COLORS.indigo500 : PERC_COLORS.navy900}
        options={[
          { key: 'build', label: 'Build' },
          { key: 'sets', label: `Sets (${tests.length})` },
          { key: 'assign', label: 'Assign' },
          { key: 'responses', label: `Responses (${pendingGrading.length})` },
        ]}
      />

      {error ? <ErrorState message={error} onRetry={() => void load()} /> : null}
      {notice ? (
        <View
          style={{ backgroundColor: colors.emeraldSoft, borderColor: '#10b98155' }}
          className="mb-3 rounded-xl border p-3"
        >
          <Text className="text-xs font-semibold text-emerald-500">{notice}</Text>
        </View>
      ) : null}

      {/* SUB-DASHBOARD 1: BUILD QUESTION PAPER SET */}
      {hubTab === 'build' ? (
        <View
          style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
          className="mb-5 rounded-2xl border p-4"
        >
          <View className="flex-row items-center justify-between gap-2">
            <Text style={{ color: colors.textHeading }} className="text-sm font-bold">
              Build Question Paper Set
            </Text>
            <Pressable
              onPress={() => setShowAddQuestion((v) => !v)}
              style={{ backgroundColor: colors.accentSoft }}
              className="rounded-lg px-2.5 py-1"
            >
              <Text style={{ color: colors.accent }} className="text-[11px] font-semibold">
                {showAddQuestion ? 'Close + Question' : '+ Custom Question'}
              </Text>
            </Pressable>
          </View>

          {showAddQuestion ? (
            <View
              style={{ backgroundColor: colors.accentSoft, borderColor: colors.border }}
              className="mt-3 rounded-xl border p-3"
            >
              <Text style={{ color: colors.accent }} className="text-xs font-bold uppercase">
                Author Question Manually
              </Text>
              <ScrollView horizontal showsHorizontalScrollIndicator={false} className="mt-2">
                {eligibleConcepts.map((con) => {
                  const chosen = (newQConceptId || eligibleConcepts[0]?.id) === con.id;
                  return (
                    <Pressable
                      key={con.id}
                      onPress={() => setNewQConceptId(con.id)}
                      style={
                        chosen
                          ? { backgroundColor: colors.accent, borderColor: colors.accent }
                          : { backgroundColor: colors.card, borderColor: colors.border }
                      }
                      className="mr-1.5 rounded-full border px-2.5 py-1"
                    >
                      <Text
                        style={{ color: chosen ? '#ffffff' : colors.textSecondary }}
                        className="text-[11px] font-semibold"
                      >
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
                    style={
                      newQType === qt
                        ? { backgroundColor: colors.accent, borderColor: colors.accent }
                        : { backgroundColor: colors.card, borderColor: colors.border }
                    }
                    className="flex-1 items-center rounded-lg border py-1.5"
                  >
                    <Text
                      style={{ color: newQType === qt ? '#ffffff' : colors.textSecondary }}
                      className="text-[11px] font-semibold uppercase"
                    >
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
                    style={
                      newQDiff === df
                        ? {
                            backgroundColor: isDark ? PERC_COLORS.violet500 : PERC_COLORS.navy900,
                            borderColor: isDark ? PERC_COLORS.violet500 : PERC_COLORS.navy900,
                          }
                        : { backgroundColor: colors.card, borderColor: colors.border }
                    }
                    className="flex-1 items-center rounded-lg border py-1.5"
                  >
                    <Text
                      style={{ color: newQDiff === df ? '#ffffff' : colors.textSecondary }}
                      className="text-[11px] font-semibold uppercase"
                    >
                      {df}
                    </Text>
                  </Pressable>
                ))}
              </View>
              <TextInput
                value={newQPrompt}
                onChangeText={setNewQPrompt}
                placeholder="Enter question prompt..."
                placeholderTextColor="#94a3b8"
                style={{
                  backgroundColor: colors.inputBg,
                  borderColor: colors.border,
                  color: colors.textPrimary,
                }}
                className="mt-2 rounded-lg border px-2.5 py-2 text-xs"
              />
              {newQType === 'numerical' ? (
                <TextInput
                  value={newQNumAns}
                  onChangeText={setNewQNumAns}
                  keyboardType="numeric"
                  placeholder="Exact numerical answer (e.g., 14)"
                  placeholderTextColor="#94a3b8"
                  style={{
                    backgroundColor: colors.inputBg,
                    borderColor: colors.border,
                    color: colors.textPrimary,
                  }}
                  className="mt-2 rounded-lg border px-2.5 py-2 text-xs"
                />
              ) : newQType === 'mcq' ? (
                <View className="mt-2 gap-1.5">
                  <TextInput value={newQOptA} onChangeText={setNewQOptA} placeholder="Option A" placeholderTextColor="#94a3b8" style={{ backgroundColor: colors.inputBg, borderColor: colors.border, color: colors.textPrimary }} className="rounded-lg border px-2.5 py-1.5 text-xs" />
                  <TextInput value={newQOptB} onChangeText={setNewQOptB} placeholder="Option B" placeholderTextColor="#94a3b8" style={{ backgroundColor: colors.inputBg, borderColor: colors.border, color: colors.textPrimary }} className="rounded-lg border px-2.5 py-1.5 text-xs" />
                  <TextInput value={newQOptC} onChangeText={setNewQOptC} placeholder="Option C (optional)" placeholderTextColor="#94a3b8" style={{ backgroundColor: colors.inputBg, borderColor: colors.border, color: colors.textPrimary }} className="rounded-lg border px-2.5 py-1.5 text-xs" />
                  <TextInput value={newQOptD} onChangeText={setNewQOptD} placeholder="Option D (optional)" placeholderTextColor="#94a3b8" style={{ backgroundColor: colors.inputBg, borderColor: colors.border, color: colors.textPrimary }} className="rounded-lg border px-2.5 py-1.5 text-xs" />
                  <View className="flex-row gap-1.5">
                    {(['A', 'B', 'C', 'D'] as const).map((lbl) => (
                      <Pressable
                        key={lbl}
                        onPress={() => setNewQCorrect(lbl)}
                        style={
                          newQCorrect === lbl
                            ? { backgroundColor: '#059669', borderColor: '#059669' }
                            : { backgroundColor: colors.card, borderColor: colors.border }
                        }
                        className="flex-1 items-center rounded-lg border py-1"
                      >
                        <Text
                          style={{ color: newQCorrect === lbl ? '#ffffff' : colors.textSecondary }}
                          className="text-[11px] font-bold"
                        >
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
                placeholderTextColor="#94a3b8"
                style={{
                  backgroundColor: colors.inputBg,
                  borderColor: colors.border,
                  color: colors.textPrimary,
                }}
                className="mt-2 rounded-lg border px-2.5 py-2 text-xs"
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

          <Text style={{ color: colors.textMuted }} className="mt-3 text-[11px] font-bold uppercase">
            1. Subject
          </Text>
          {academic && academic.subjects.length > 0 ? (
            <ScrollView horizontal showsHorizontalScrollIndicator={false} className="mt-1.5">
              {academic.subjects.map((subj) => {
                const active = activeSubjectId === subj.id;
                return (
                  <Pressable
                    key={subj.id}
                    onPress={() => {
                      haptics.selection();
                      setSelectedSubjectId(subj.id);
                      setSelectedChapterId('');
                      setSelectedQuestionIds([]);
                    }}
                    style={
                      active
                        ? { backgroundColor: colors.accent, borderColor: colors.accent }
                        : { backgroundColor: colors.cardElevated, borderColor: colors.border }
                    }
                    className="mr-2 rounded-full border px-3 py-1.5"
                  >
                    <Text
                      style={{ color: active ? '#ffffff' : colors.textSecondary }}
                      className="text-xs font-semibold"
                    >
                      {subj.name} ({subj.code})
                    </Text>
                  </Pressable>
                );
              })}
            </ScrollView>
          ) : (
            <Text style={{ color: colors.textMuted }} className="mt-1 text-xs">
              No assigned subjects yet.
            </Text>
          )}

          <Text style={{ color: colors.textMuted }} className="mt-3 text-[11px] font-bold uppercase">
            2. Topic / Chapter
          </Text>
          {subjectChapters.length > 0 ? (
            <ScrollView horizontal showsHorizontalScrollIndicator={false} className="mt-1.5">
              <Pressable
                onPress={() => setSelectedChapterId('')}
                style={
                  !activeChapterId
                    ? {
                        backgroundColor: isDark ? PERC_COLORS.violet500 : PERC_COLORS.navy900,
                        borderColor: isDark ? PERC_COLORS.violet500 : PERC_COLORS.navy900,
                      }
                    : { backgroundColor: colors.cardElevated, borderColor: colors.border }
                }
                className="mr-1.5 rounded-full border px-2.5 py-1"
              >
                <Text
                  style={{ color: !activeChapterId ? '#ffffff' : colors.textSecondary }}
                  className="text-[11px] font-semibold"
                >
                  All Chapters
                </Text>
              </Pressable>
              {subjectChapters.map((ch) => {
                const active = activeChapterId === ch.id;
                return (
                  <Pressable
                    key={ch.id}
                    onPress={() => setSelectedChapterId(ch.id)}
                    style={
                      active
                        ? {
                            backgroundColor: isDark ? PERC_COLORS.violet500 : PERC_COLORS.navy900,
                            borderColor: isDark ? PERC_COLORS.violet500 : PERC_COLORS.navy900,
                          }
                        : { backgroundColor: colors.cardElevated, borderColor: colors.border }
                    }
                    className="mr-1.5 rounded-full border px-2.5 py-1"
                  >
                    <Text
                      style={{ color: active ? '#ffffff' : colors.textSecondary }}
                      className="text-[11px] font-semibold"
                    >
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
                style={
                  testType === tt
                    ? { backgroundColor: colors.accentSoft, borderColor: colors.accent }
                    : { backgroundColor: colors.cardElevated, borderColor: colors.border }
                }
                className="flex-1 items-center rounded-lg border py-1.5"
              >
                <Text
                  style={{ color: testType === tt ? colors.accent : colors.textSecondary }}
                  className="text-[11px] font-semibold"
                >
                  {tt === 'chapter_mastery'
                    ? 'Chapter Mastery'
                    : tt === 'weekly'
                    ? 'Weekly Set'
                    : 'Practice Set'}
                </Text>
              </Pressable>
            ))}
          </View>

          <SlidingSegmentTabs<'blueprint' | 'manual'>
            className="mt-3"
            activeKey={builderMode}
            onChange={setBuilderMode}
            pillColor={colors.accent}
            options={[
              { key: 'blueprint', label: 'Auto-Build Blueprint' },
              { key: 'manual', label: `Manual Pick (${selectedQuestionIds.length})` },
            ]}
          />

          <TextInput
            value={testTitle}
            onChangeText={setTestTitle}
            placeholder="Paper Set Title (e.g., Real Numbers Set A)"
            placeholderTextColor="#94a3b8"
            style={{
              backgroundColor: colors.inputBg,
              borderColor: colors.border,
              color: colors.textPrimary,
            }}
            className="mt-3 rounded-xl border px-3 py-2 text-sm"
          />
          <TextInput
            value={durationMins}
            onChangeText={setDurationMins}
            keyboardType="numeric"
            placeholder="Duration (minutes)"
            placeholderTextColor="#94a3b8"
            style={{
              backgroundColor: colors.inputBg,
              borderColor: colors.border,
              color: colors.textPrimary,
            }}
            className="mt-2 rounded-xl border px-3 py-2 text-sm"
          />

          {builderMode === 'blueprint' ? (
            <View className="mt-3 flex-row gap-2">
              <View
                style={{ backgroundColor: colors.emeraldSoft, borderColor: '#10b98155' }}
                className="flex-1 rounded-xl border p-2"
              >
                <Text className="text-[11px] font-semibold text-emerald-500">Easy</Text>
                <TextInput
                  value={easyCount}
                  onChangeText={setEasyCount}
                  keyboardType="numeric"
                  style={{
                    backgroundColor: colors.card,
                    borderColor: colors.border,
                    color: colors.textPrimary,
                  }}
                  className="mt-1 rounded border px-2 py-1 text-xs"
                />
              </View>
              <View
                style={{ backgroundColor: colors.amberSoft, borderColor: '#f59e0b55' }}
                className="flex-1 rounded-xl border p-2"
              >
                <Text className="text-[11px] font-semibold text-amber-500">Medium</Text>
                <TextInput
                  value={mediumCount}
                  onChangeText={setMediumCount}
                  keyboardType="numeric"
                  style={{
                    backgroundColor: colors.card,
                    borderColor: colors.border,
                    color: colors.textPrimary,
                  }}
                  className="mt-1 rounded border px-2 py-1 text-xs"
                />
              </View>
              <View
                style={{ backgroundColor: colors.roseSoft, borderColor: '#f43f5e55' }}
                className="flex-1 rounded-xl border p-2"
              >
                <Text className="text-[11px] font-semibold text-rose-500">Hard</Text>
                <TextInput
                  value={hardCount}
                  onChangeText={setHardCount}
                  keyboardType="numeric"
                  style={{
                    backgroundColor: colors.card,
                    borderColor: colors.border,
                    color: colors.textPrimary,
                  }}
                  className="mt-1 rounded border px-2 py-1 text-xs"
                />
              </View>
            </View>
          ) : (
            <View className="mt-3">
              <View className="mb-2 flex-row items-center justify-between">
                <Text style={{ color: colors.textMuted }} className="text-xs font-semibold">
                  Questions ({filteredQuestions.length})
                </Text>
                <View className="flex-row gap-1">
                  {(['all', 'easy', 'medium', 'hard'] as const).map((df) => (
                    <Pressable
                      key={df}
                      onPress={() => setDiffFilter(df)}
                      style={{
                        backgroundColor:
                          diffFilter === df ? colors.accent : colors.cardElevated,
                      }}
                      className="rounded-full px-2 py-0.5"
                    >
                      <Text
                        style={{ color: diffFilter === df ? '#ffffff' : colors.textMuted }}
                        className="text-[10px] font-semibold uppercase"
                      >
                        {df}
                      </Text>
                    </Pressable>
                  ))}
                </View>
              </View>
              {filteredQuestions.length === 0 ? (
                <Text style={{ color: colors.textMuted }} className="mb-2 text-xs">
                  No questions match the selected subject/chapter filter yet.
                </Text>
              ) : (
                filteredQuestions.slice(0, 40).map((q) => {
                  const checked = selectedQuestionIds.includes(q.id);
                  return (
                    <Pressable
                      key={q.id}
                      onPress={() => toggleQuestion(q.id)}
                      style={{
                        backgroundColor: checked ? colors.accentSoft : colors.cardElevated,
                        borderColor: checked ? colors.accent : colors.border,
                      }}
                      className="mb-2 flex-row items-start gap-2 rounded-xl border p-3"
                    >
                      {checked ? (
                        <CheckSquare color={colors.accent} size={16} />
                      ) : (
                        <Square color={colors.textMuted} size={16} />
                      )}
                      <Text style={{ color: colors.textPrimary }} className="flex-1 text-xs font-medium">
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
            className="mt-4 items-center rounded-xl bg-brand-600 py-3 active:opacity-85"
          >
            <Text className="text-xs font-semibold text-white">
              {submitting
                ? 'Building...'
                : builderMode === 'blueprint'
                ? 'Auto-Build Question Set (Draft)'
                : 'Save Selected Question Set (Draft)'}
            </Text>
          </Pressable>
        </View>
      ) : null}

      {/* SUB-DASHBOARD 2: BUILT QUESTION PAPER SETS & PUBLISH */}
      {hubTab === 'sets' ? (
        <View>
          {inspectedTest ? (
            <View
              style={{ backgroundColor: colors.accentSoft, borderColor: colors.accent }}
              className="mb-4 rounded-2xl border p-4"
            >
              <View className="flex-row items-center justify-between">
                <Text style={{ color: colors.accent }} className="flex-1 text-xs font-bold uppercase">
                  Set Preview: {inspectedTest.title} ({inspectedTest.questions.length} Qs)
                </Text>
                <Pressable onPress={() => setInspectedTest(null)}>
                  <Text style={{ color: colors.textMuted }} className="text-xs font-semibold">
                    Close
                  </Text>
                </Pressable>
              </View>
              {inspectedTest.questions.map((q, idx) => (
                <View
                  key={q.id}
                  style={{ backgroundColor: colors.card, borderColor: colors.border }}
                  className="mt-2 rounded-xl border p-2.5"
                >
                  <Text style={{ color: colors.textPrimary }} className="text-xs">
                    <Text className="font-semibold">
                      Q{idx + 1} [{q.difficulty} • {q.question_type} • {q.marks}m]:{' '}
                    </Text>
                    {q.prompt}
                  </Text>
                </View>
              ))}
            </View>
          ) : null}

          {tests.length === 0 ? (
            <EmptyState
              title="No Question Paper Sets yet"
              description="Use the Build tab to create a question paper set."
            />
          ) : (
            tests.map((t) => {
              const subjLabel =
                t.subject_name ??
                academic?.subjects.find((s) => s.id === t.subject_id)?.name ??
                'Subject';
              return (
                <View
                  key={t.id}
                  style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
                  className="mb-3 rounded-2xl border p-4"
                >
                  <Text style={{ color: colors.accent }} className="text-[11px] font-semibold uppercase">
                    {subjLabel} {t.chapter_title ? `• ${t.chapter_title}` : '• Full Subject'} ({t.status})
                  </Text>
                  <Text style={{ color: colors.textHeading }} className="mt-0.5 text-sm font-bold">
                    {t.title}
                  </Text>
                  <Text style={{ color: colors.textMuted }} className="mt-0.5 text-xs">
                    {t.test_type} • {t.question_count} questions • {t.total_marks} marks • {t.duration_minutes} mins
                  </Text>
                  <View className="mt-3 flex-row flex-wrap gap-2">
                    <Pressable
                      onPress={() => void handleInspectTest(t.id)}
                      style={{ backgroundColor: colors.cardElevated, borderColor: colors.border }}
                      className="rounded-lg border px-3 py-1.5"
                    >
                      <Text style={{ color: colors.textHeading }} className="text-xs font-semibold">
                        Inspect Set
                      </Text>
                    </Pressable>
                    <Pressable
                      onPress={() => {
                        setAssignTestId(t.id);
                        setAssignStudentIds([]);
                        setHubTab('assign');
                      }}
                      style={{ backgroundColor: colors.accentSoft }}
                      className="rounded-lg px-3 py-1.5"
                    >
                      <Text style={{ color: colors.accent }} className="text-xs font-semibold">
                        Assign Student →
                      </Text>
                    </Pressable>
                    <Pressable
                      onPress={() =>
                        void handleUpdateStatus(
                          t.id,
                          t.status === 'published' ? 'closed' : 'published',
                        )
                      }
                      style={{
                        backgroundColor:
                          t.status === 'published'
                            ? '#dc2626'
                            : isDark
                            ? PERC_COLORS.indigo500
                            : PERC_COLORS.navy900,
                      }}
                      className="rounded-lg px-3 py-1.5"
                    >
                      <Text className="text-xs font-semibold text-white">
                        {t.status === 'published' ? 'Unpublish' : 'Publish'}
                      </Text>
                    </Pressable>
                  </View>
                </View>
              );
            })
          )}
        </View>
      ) : null}

      {/* SUB-DASHBOARD 3: ASSIGN PAPER SET TO SPECIFIC STUDENT(S) */}
      {hubTab === 'assign' ? (
        <View
          style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
          className="rounded-2xl border p-4"
        >
          <Text style={{ color: colors.textHeading }} className="text-sm font-bold">
            Assign Question Paper to Specific Student(s)
          </Text>
          <Text style={{ color: colors.textMuted }} className="mt-1 text-xs">
            Choose a built question paper set and pick which student(s) should receive it.
          </Text>

          <Text style={{ color: colors.textMuted }} className="mt-3 text-[11px] font-bold uppercase">
            1. Select Paper Set
          </Text>
          {tests.length === 0 ? (
            <Text style={{ color: colors.textMuted }} className="mt-1 text-xs">
              Build a question paper set first.
            </Text>
          ) : (
            <View className="mt-1.5 gap-2">
              {tests.map((t) => {
                const active = assignTestId === t.id;
                return (
                  <Pressable
                    key={t.id}
                    onPress={() => {
                      haptics.selection();
                      setAssignTestId(t.id);
                      setAssignStudentIds([]);
                    }}
                    style={{
                      backgroundColor: active ? colors.accentSoft : colors.cardElevated,
                      borderColor: active ? colors.accent : colors.border,
                    }}
                    className="rounded-xl border p-3"
                  >
                    <Text
                      style={{ color: active ? colors.accent : colors.textHeading }}
                      className="text-xs font-bold"
                    >
                      {t.title} ({t.status})
                    </Text>
                    <Text style={{ color: colors.textMuted }} className="text-[11px]">
                      {t.question_count} Qs • {t.total_marks} marks • {t.duration_minutes} mins
                    </Text>
                  </Pressable>
                );
              })}
            </View>
          )}

          <Text style={{ color: colors.textMuted }} className="mt-3 text-[11px] font-bold uppercase">
            2. Choose Student(s)
          </Text>
          {eligibleAssignStudents.length === 0 ? (
            <Text style={{ color: colors.textMuted }} className="mt-1 text-xs">
              No students assigned to you for this set's subject yet.
            </Text>
          ) : (
            <View className="mt-1.5 gap-2">
              {eligibleAssignStudents.map((st) => {
                const checked = assignStudentIds.includes(st.student_id);
                return (
                  <Pressable
                    key={st.student_id}
                    onPress={() => {
                      haptics.selection();
                      setAssignStudentIds((prev) =>
                        prev.includes(st.student_id)
                          ? prev.filter((id) => id !== st.student_id)
                          : [...prev, st.student_id],
                      );
                    }}
                    style={{
                      backgroundColor: checked ? colors.emeraldSoft : colors.cardElevated,
                      borderColor: checked ? '#10b98166' : colors.border,
                    }}
                    className="flex-row items-center gap-2.5 rounded-xl border p-3"
                  >
                    {checked ? (
                      <CheckSquare color="#10b981" size={18} />
                    ) : (
                      <Square color={colors.textMuted} size={18} />
                    )}
                    <View className="flex-1">
                      <Text style={{ color: colors.textHeading }} className="text-xs font-bold">
                        {st.full_name}
                      </Text>
                      <Text style={{ color: colors.textMuted }} className="text-[11px]">
                        {st.class_name ?? 'Class'} • {st.subject_name}
                      </Text>
                    </View>
                  </Pressable>
                );
              })}
            </View>
          )}

          <TextInput
            value={assignDueDays}
            onChangeText={setAssignDueDays}
            keyboardType="numeric"
            placeholder="Due in days (e.g., 7)"
            placeholderTextColor="#94a3b8"
            style={{
              backgroundColor: colors.inputBg,
              borderColor: colors.border,
              color: colors.textPrimary,
            }}
            className="mt-3 rounded-xl border px-3 py-2 text-xs"
          />
          <TextInput
            value={assignNote}
            onChangeText={setAssignNote}
            placeholder="Optional instructions for student(s)..."
            placeholderTextColor="#94a3b8"
            style={{
              backgroundColor: colors.inputBg,
              borderColor: colors.border,
              color: colors.textPrimary,
            }}
            className="mt-2 rounded-xl border px-3 py-2 text-xs"
          />
          <Pressable
            disabled={submitting || !assignTestId || assignStudentIds.length === 0}
            onPress={() => void handleAssignToStudents()}
            className={`mt-3 items-center rounded-xl bg-brand-600 py-3 ${
              submitting || !assignTestId || assignStudentIds.length === 0
                ? 'opacity-50'
                : 'active:opacity-85'
            }`}
          >
            <Text className="text-xs font-bold text-white">
              {submitting ? 'Assigning...' : `Assign to ${assignStudentIds.length} Student(s)`}
            </Text>
          </Pressable>
        </View>
      ) : null}

      {/* SUB-DASHBOARD 4: ACCUMULATED STUDENT RESPONSES & GRADING */}
      {hubTab === 'responses' ? (
        <View>
          <Text style={{ color: colors.textHeading }} className="mb-2 text-sm font-bold">
            Pending Subjective Grading ({pendingGrading.length})
          </Text>
          {pendingGrading.length === 0 ? (
            <View
              style={{ backgroundColor: colors.card, borderColor: colors.border }}
              className="mb-4 rounded-2xl border p-3.5"
            >
              <Text style={{ color: colors.textMuted }} className="text-xs">
                No pending subjective submissions from your assigned students.
              </Text>
            </View>
          ) : (
            <View className="mb-4">
              {pendingGrading.map((att) => (
                <View
                  key={att.attempt_id}
                  style={{ backgroundColor: colors.amberSoft, borderColor: '#f59e0b55' }}
                  className="mb-2 rounded-2xl border p-3.5"
                >
                  <View className="flex-row items-center justify-between gap-2">
                    <View className="flex-1">
                      <Text className="text-[11px] font-semibold uppercase text-amber-500">
                        {att.subject_name ?? 'Subject'} •{' '}
                        {att.attempt_mode === 'chapter_mastery'
                          ? 'Chapter Mastery'
                          : 'Weekly Test'}
                      </Text>
                      <Text style={{ color: colors.textHeading }} className="text-xs font-bold">
                        {att.student_name} — {att.test_title ?? att.chapter_title ?? 'Assessment'}
                      </Text>
                      <Text style={{ color: colors.textSecondary }} className="mt-0.5 text-[11px]">
                        {att.pending_subjective_count} subjective answer(s) • Score: {att.total_score}/{att.max_score}
                      </Text>
                    </View>
                    <Pressable
                      onPress={() => void handleOpenGrading(att.attempt_id)}
                      className="rounded-lg bg-amber-600 px-3 py-1.5"
                    >
                      <Text className="text-[11px] font-semibold text-white">Grade</Text>
                    </Pressable>
                  </View>
                </View>
              ))}
            </View>
          )}

          <Text style={{ color: colors.textHeading }} className="mb-2 text-sm font-bold">
            Responses by Paper Set ({tests.length})
          </Text>
          {tests.map((t) => (
            <View
              key={t.id}
              style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
              className="mb-3 rounded-2xl border p-4"
            >
              <View className="flex-row items-center justify-between gap-2">
                <View className="flex-1">
                  <Text style={{ color: colors.textHeading }} className="text-sm font-bold">
                    {t.title}
                  </Text>
                  <Text style={{ color: colors.textMuted }} className="text-xs">
                    {t.total_marks} marks • {t.status}
                  </Text>
                </View>
                <Pressable
                  onPress={() => void handleLoadAttempts(t.id)}
                  style={{ backgroundColor: colors.accentSoft }}
                  className="rounded-lg px-3 py-1.5"
                >
                  <Text style={{ color: colors.accent }} className="text-xs font-semibold">
                    Load Responses
                  </Text>
                </Pressable>
              </View>
              {attemptsByTest[t.id]?.map((att) => (
                <View
                  key={att.attempt_id}
                  style={{ backgroundColor: colors.cardElevated }}
                  className="mt-2 rounded-xl p-2.5"
                >
                  <View className="flex-row items-center justify-between gap-2">
                    <Text style={{ color: colors.textPrimary }} className="flex-1 text-xs font-semibold">
                      {att.student_name}: {att.total_score}/{att.max_score} ({att.accuracy_pct}%) • {att.status}
                    </Text>
                    <Pressable
                      onPress={() => void handleOpenGrading(att.attempt_id)}
                      className="rounded-lg bg-brand-600 px-2.5 py-1"
                    >
                      <Text className="text-[11px] font-semibold text-white">
                        {att.pending_subjective_count > 0 ? 'Grade' : 'Inspect'}
                      </Text>
                    </Pressable>
                  </View>
                </View>
              ))}
            </View>
          ))}

          {gradingAttempt ? (
            <View
              style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.accent }]}
              className="mt-4 rounded-2xl border p-4"
            >
              <View className="flex-row items-center justify-between">
                <Text style={{ color: colors.textHeading }} className="text-sm font-bold">
                  Review: {gradingAttempt.student_name}
                </Text>
                <Pressable onPress={() => setGradingAttempt(null)}>
                  <Text style={{ color: colors.textMuted }} className="text-xs font-semibold">
                    Close
                  </Text>
                </Pressable>
              </View>
              {gradingAttempt.answers.map((a) => (
                <View
                  key={a.question_id}
                  style={{ backgroundColor: colors.cardElevated }}
                  className="mt-3 rounded-xl p-3"
                >
                  <Text style={{ color: colors.textHeading }} className="text-xs font-semibold">
                    {a.prompt}
                  </Text>
                  <Text style={{ color: colors.textSecondary }} className="mt-1 text-xs">
                    Answer: {a.answer_text ?? 'Option selected'}
                  </Text>
                  {a.question_type === 'subjective' ? (
                    <View className="mt-2 gap-2">
                      <TextInput
                        value={gradeMarks[a.question_id] ?? '0'}
                        onChangeText={(v) =>
                          setGradeMarks((prev) => ({ ...prev, [a.question_id]: v }))
                        }
                        keyboardType="numeric"
                        placeholder={`Marks (max ${a.max_marks})`}
                        placeholderTextColor="#94a3b8"
                        style={{
                          backgroundColor: colors.inputBg,
                          borderColor: colors.border,
                          color: colors.textPrimary,
                        }}
                        className="rounded-lg border px-2.5 py-1.5 text-xs"
                      />
                      <TextInput
                        value={gradeNotes[a.question_id] ?? ''}
                        onChangeText={(v) =>
                          setGradeNotes((prev) => ({ ...prev, [a.question_id]: v }))
                        }
                        placeholder="Feedback note"
                        placeholderTextColor="#94a3b8"
                        style={{
                          backgroundColor: colors.inputBg,
                          borderColor: colors.border,
                          color: colors.textPrimary,
                        }}
                        className="rounded-lg border px-2.5 py-1.5 text-xs"
                      />
                    </View>
                  ) : (
                    <Text style={{ color: colors.textMuted }} className="mt-1 text-[11px]">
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
        </View>
      ) : null}
    </ScreenContainer>
  );
}
