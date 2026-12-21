import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';
import {
  startChapterAssessment,
  startWeeklyTest,
  submitWeeklyTest,
  type TestAttemptStart,
} from '../../api/client';
import { ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import type { PracticeStackParamList } from '../../navigation/PracticeStackNavigator';

type Props = NativeStackScreenProps<PracticeStackParamList, 'WeeklyTestRunner'>;

export function WeeklyTestRunnerScreen({ route, navigation }: Props) {
  const { testId, chapterId } = route.params;
  const [attempt, setAttempt] = useState<TestAttemptStart | null>(null);
  const [remaining, setRemaining] = useState(0);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [selectedOptions, setSelectedOptions] = useState<Record<string, string>>({});
  const [textAnswers, setTextAnswers] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const started = chapterId
        ? await startChapterAssessment(chapterId)
        : await startWeeklyTest(testId ?? '');
      setAttempt(started);
      setRemaining(started.remaining_seconds);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to start assessment.');
    } finally {
      setLoading(false);
    }
  }, [chapterId, testId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSubmit = useCallback(async () => {
    if (!attempt || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      const answers = attempt.questions.map((q) => ({
        question_id: q.id,
        selected_option_id: selectedOptions[q.id] ?? null,
        answer_text: textAnswers[q.id] ?? null,
        time_taken_seconds: 0,
      }));
      const result = await submitWeeklyTest(attempt.attempt_id, answers);
      navigation.replace('TestResult', { attemptId: result.attempt_id });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to submit test.');
      setSubmitting(false);
    }
  }, [attempt, submitting, selectedOptions, textAnswers, navigation]);

  const handleSubmitRef = useRef(handleSubmit);
  handleSubmitRef.current = handleSubmit;
  const autoSubmittedRef = useRef(false);

  const hasAttempt = Boolean(attempt);
  useEffect(() => {
    autoSubmittedRef.current = false;
  }, [attempt?.attempt_id]);

  useEffect(() => {
    if (!hasAttempt || remaining <= 0) return;
    const timer = setInterval(() => {
      setRemaining((prev) => (prev <= 1 ? 0 : prev - 1));
    }, 1000);
    return () => clearInterval(timer);
  }, [hasAttempt, remaining > 0]);

  useEffect(() => {
    if (attempt && remaining === 0 && !submitting && !autoSubmittedRef.current) {
      autoSubmittedRef.current = true;
      void handleSubmitRef.current();
    }
  }, [attempt, remaining, submitting]);

  if (loading) return <LoadingState message="Preparing timed assessment..." />;
  if (error && !attempt) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!attempt || attempt.questions.length === 0) return null;

  const mins = Math.floor(remaining / 60);
  const secs = remaining % 60;
  const q = attempt.questions[currentIdx];

  return (
    <ScreenContainer>
      <View className="mb-4 flex-row items-center justify-between rounded-2xl border border-slate-200 bg-white p-3.5">
        <View className="flex-1 pr-2">
          <Text className="text-sm font-bold text-slate-900" numberOfLines={1}>
            {attempt.title}
          </Text>
          <Text className="text-xs text-slate-500">
            Q {currentIdx + 1} of {attempt.questions.length} • {q.marks} mark(s)
            {attempt.is_chapter_mastery
              ? ` • Pass ≥${attempt.passing_threshold_pct ?? 80}%`
              : ''}
          </Text>
          {attempt.is_chapter_mastery && (attempt.revision_question_count ?? 0) > 0 ? (
            <Text className="mt-0.5 text-[11px] font-medium text-brand-700">
              Mix: {attempt.current_chapter_question_count ?? attempt.questions.length} current
              chapter + {attempt.revision_question_count} cumulative revision
            </Text>
          ) : null}
        </View>
        <View className="rounded-xl bg-amber-100 px-3 py-1.5">
          <Text className="font-mono text-xs font-bold text-amber-900">
            {String(mins).padStart(2, '0')}:{String(secs).padStart(2, '0')}
          </Text>
        </View>
      </View>

      {error ? <ErrorState message={error} /> : null}

      <View className="mb-4 rounded-2xl border border-slate-200 bg-white p-5">
        <Text className="text-base font-semibold leading-6 text-slate-900">{q.prompt}</Text>
      </View>

      {q.question_type === 'mcq' ? (
        <View className="mb-4">
          {q.options.map((opt) => {
            const active = selectedOptions[q.id] === opt.id;
            return (
              <Pressable
                key={opt.id}
                onPress={() => setSelectedOptions((prev) => ({ ...prev, [q.id]: opt.id }))}
                className={`mb-2.5 rounded-2xl border p-4 ${
                  active ? 'border-brand-600 bg-brand-50' : 'border-slate-200 bg-white'
                }`}
              >
                <Text className="text-sm font-medium text-slate-900">
                  {opt.option_label}. {opt.option_text}
                </Text>
              </Pressable>
            );
          })}
        </View>
      ) : (
        <View className="mb-4">
          <TextInput
            value={textAnswers[q.id] ?? ''}
            onChangeText={(txt) => setTextAnswers((prev) => ({ ...prev, [q.id]: txt }))}
            keyboardType={q.question_type === 'numerical' ? 'numeric' : 'default'}
            multiline={q.question_type === 'subjective'}
            placeholder={
              q.question_type === 'numerical'
                ? 'Enter numerical answer'
                : 'Write your step-by-step answer'
            }
            className="rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-900"
          />
        </View>
      )}

      <View className="mb-4 flex-row justify-between gap-3">
        <Pressable
          disabled={currentIdx === 0}
          onPress={() => setCurrentIdx((i) => Math.max(0, i - 1))}
          className={`flex-1 items-center rounded-xl border py-3 ${
            currentIdx === 0 ? 'border-slate-200 bg-slate-100 opacity-50' : 'border-slate-300 bg-white'
          }`}
        >
          <Text className="text-xs font-semibold text-slate-800">← Previous</Text>
        </Pressable>

        {currentIdx + 1 < attempt.questions.length ? (
          <Pressable
            onPress={() => setCurrentIdx((i) => i + 1)}
            className="flex-1 items-center rounded-xl bg-slate-900 py-3"
          >
            <Text className="text-xs font-semibold text-white">Next →</Text>
          </Pressable>
        ) : (
          <Pressable
            disabled={submitting}
            onPress={() => void handleSubmit()}
            className="flex-1 items-center rounded-xl bg-brand-600 py-3"
          >
            <Text className="text-xs font-semibold text-white">
              {submitting ? 'Submitting...' : 'Submit Test'}
            </Text>
          </Pressable>
        )}
      </View>
    </ScreenContainer>
  );
}
