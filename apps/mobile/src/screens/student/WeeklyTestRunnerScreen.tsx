import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { Clock } from 'lucide-react-native';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';
import Animated, {
  SlideInLeft,
  SlideInRight,
  SlideOutLeft,
  SlideOutRight,
} from 'react-native-reanimated';
import {
  ApiError,
  startChapterAssessment,
  startWeeklyTest,
  submitWeeklyTest,
  type TestAttemptStart,
} from '../../api/client';
import { ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import type { PracticeStackParamList } from '../../navigation/PracticeStackNavigator';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';
import { haptics } from '../../utils/haptics';

type Props = NativeStackScreenProps<PracticeStackParamList, 'WeeklyTestRunner'>;

export function WeeklyTestRunnerScreen({ route, navigation }: Props) {
  const { testId, chapterId } = route.params;
  const [attempt, setAttempt] = useState<TestAttemptStart | null>(null);
  const [remaining, setRemaining] = useState(0);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [slideDir, setSlideDir] = useState<'forward' | 'back'>('forward');
  const [selectedOptions, setSelectedOptions] = useState<Record<string, string>>({});
  const [textAnswers, setTextAnswers] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const submittingRef = useRef(false);
  const isMountedRef = useRef(true);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const started = chapterId
        ? await startChapterAssessment(chapterId)
        : await startWeeklyTest(testId ?? '');
      if (!isMountedRef.current) return;
      setAttempt(started);
      setRemaining(started.remaining_seconds);
      setCurrentIdx(0);
    } catch (err) {
      if (!isMountedRef.current) return;
      setError(err instanceof Error ? err.message : 'Unable to start assessment.');
    } finally {
      if (isMountedRef.current) setLoading(false);
    }
  }, [chapterId, testId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSubmit = useCallback(async () => {
    if (!attempt || submittingRef.current) return;
    submittingRef.current = true;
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
      if (!isMountedRef.current) return;
      navigation.replace('TestResult', {
        attemptId: result.attempt_id,
        initialReview: result,
      });
    } catch (err) {
      if (!isMountedRef.current) return;
      if (err instanceof ApiError && err.status === 409) {
        navigation.replace('TestResult', { attemptId: attempt.attempt_id });
        return;
      }
      setError(err instanceof Error ? err.message : 'Failed to submit test. Please try again.');
      submittingRef.current = false;
      setSubmitting(false);
    }
  }, [attempt, selectedOptions, textAnswers, navigation]);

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
      <ScreenContainer bottomPadding={40}>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!attempt || attempt.questions.length === 0) return null;

  const mins = Math.floor(remaining / 60);
  const secs = remaining % 60;
  const isUrgent = remaining > 0 && remaining <= 300;
  const safeIdx = Math.min(Math.max(0, currentIdx), attempt.questions.length - 1);
  const q = attempt.questions[safeIdx];
  const progressPct = Math.round(((safeIdx + 1) / attempt.questions.length) * 100);

  return (
    <ScreenContainer bottomPadding={40}>
      <View
        style={CARD_SHADOW}
        className="mb-4 rounded-2xl border border-slate-200/80 bg-white p-4"
      >
        <View className="flex-row items-start justify-between gap-2">
          <View className="flex-1 pr-2">
            <Text className="text-sm font-extrabold text-navy-900" numberOfLines={1}>
              {attempt.title}
            </Text>
            <Text className="mt-0.5 text-xs font-medium text-slate-500">
              Q {safeIdx + 1} of {attempt.questions.length} • {q.marks} mark(s)
              {attempt.is_chapter_mastery
                ? ` • Pass ≥${attempt.passing_threshold_pct ?? 80}%`
                : ''}
            </Text>
            {attempt.is_chapter_mastery && (attempt.revision_question_count ?? 0) > 0 ? (
              <Text className="mt-0.5 text-[11px] font-semibold text-brand-700">
                Mix: {attempt.current_chapter_question_count ?? attempt.questions.length} current
                chapter + {attempt.revision_question_count} cumulative revision
              </Text>
            ) : null}
          </View>
          <View
            className={`flex-row items-center gap-1 rounded-xl px-3 py-2 ${
              isUrgent ? 'bg-rose-100' : 'bg-amber-100'
            }`}
          >
            <Clock color={isUrgent ? PERC_COLORS.rose600 : PERC_COLORS.amber600} size={13} />
            <Text
              className={`font-mono text-xs font-extrabold ${
                isUrgent ? 'text-rose-800' : 'text-amber-900'
              }`}
            >
              {String(mins).padStart(2, '0')}:{String(secs).padStart(2, '0')}
            </Text>
          </View>
        </View>
        <View className="mt-3 h-2 w-full overflow-hidden rounded-full bg-slate-100">
          <View
            className="h-full rounded-full bg-brand-600"
            style={{ width: `${progressPct}%` }}
          />
        </View>
      </View>

      {error ? (
        <View className="mb-4">
          <ErrorState
            message={error}
            onRetry={submitting ? undefined : () => void handleSubmit()}
          />
        </View>
      ) : null}

      <Animated.View
        key={q.id}
        entering={
          slideDir === 'forward'
            ? SlideInRight.duration(250).springify().damping(20)
            : SlideInLeft.duration(250).springify().damping(20)
        }
        exiting={
          slideDir === 'forward'
            ? SlideOutLeft.duration(170)
            : SlideOutRight.duration(170)
        }
      >
      <View
        style={CARD_SHADOW}
        className="mb-4 rounded-2xl border border-slate-200/80 bg-white p-5"
      >
        <Text className="text-base font-bold leading-6 text-navy-900">{q.prompt}</Text>
      </View>

      {q.question_type === 'mcq' ? (
        <View className="mb-4">
          {q.options.map((opt) => {
            const active = selectedOptions[q.id] === opt.id;
            return (
              <Pressable
                key={opt.id}
                onPress={() => setSelectedOptions((prev) => ({ ...prev, [q.id]: opt.id }))}
                style={!active ? CARD_SHADOW : undefined}
                className={`mb-2.5 flex-row items-center gap-3 rounded-2xl border p-4 active:opacity-85 ${
                  active ? 'border-brand-600 bg-brand-50' : 'border-slate-200/80 bg-white'
                }`}
              >
                <View
                  className={`h-8 w-8 items-center justify-center rounded-xl ${
                    active ? 'bg-brand-600' : 'bg-slate-100'
                  }`}
                >
                  <Text
                    className={`text-xs font-extrabold ${
                      active ? 'text-white' : 'text-slate-700'
                    }`}
                  >
                    {opt.option_label}
                  </Text>
                </View>
                <Text
                  className={`flex-1 text-sm font-semibold leading-5 ${
                    active ? 'text-navy-900' : 'text-slate-800'
                  }`}
                >
                  {opt.option_text}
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
            placeholderTextColor="#94a3b8"
            className={`rounded-2xl border border-slate-300 bg-white px-4 py-3.5 text-sm text-navy-900 ${
              q.question_type === 'subjective' ? 'min-h-[120px]' : ''
            }`}
          />
        </View>
      )}

      </Animated.View>

      <View className="mb-4 flex-row justify-between gap-3">
        <Pressable
          disabled={safeIdx === 0 || submitting}
          onPress={() => {
            haptics.selection();
            setSlideDir('back');
            setCurrentIdx((i) => Math.max(0, i - 1));
          }}
          className={`flex-1 items-center rounded-2xl border py-3.5 ${
            safeIdx === 0 || submitting
              ? 'border-slate-200 bg-slate-100 opacity-50'
              : 'border-slate-300 bg-white active:opacity-85'
          }`}
        >
          <Text className="text-xs font-bold text-slate-800">← Previous</Text>
        </Pressable>

        {safeIdx + 1 < attempt.questions.length ? (
          <Pressable
            disabled={submitting}
            onPress={() => {
              haptics.selection();
              setSlideDir('forward');
              setCurrentIdx((i) => Math.min(attempt.questions.length - 1, i + 1));
            }}
            className="flex-1 items-center rounded-2xl bg-navy-900 py-3.5 active:opacity-85"
          >
            <Text className="text-xs font-bold text-white">Next →</Text>
          </Pressable>
        ) : (
          <Pressable
            disabled={submitting}
            onPress={() => void handleSubmit()}
            className={`flex-1 items-center rounded-2xl bg-brand-600 py-3.5 ${
              submitting ? 'opacity-70' : 'active:opacity-85'
            }`}
          >
            <Text className="text-xs font-bold text-white">
              {submitting ? 'Submitting...' : 'Submit Test'}
            </Text>
          </Pressable>
        )}
      </View>
    </ScreenContainer>
  );
}
