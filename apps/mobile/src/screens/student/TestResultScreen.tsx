import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { CheckCircle2, Clock, XCircle } from 'lucide-react-native';
import { useCallback, useEffect, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import { fetchTestAttemptReview, type TestAttemptReview } from '../../api/client';
import { ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import { CelebrationBurst } from '../../components/ui/CelebrationBurst';
import { GradientCard } from '../../components/ui/GradientCard';
import { ProgressRing } from '../../components/ui/ProgressRing';
import { StatusPill } from '../../components/ui/StatusPill';
import type { PracticeStackParamList } from '../../navigation/PracticeStackNavigator';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';

type Props = NativeStackScreenProps<PracticeStackParamList, 'TestResult'>;

export function TestResultScreen({ route, navigation }: Props) {
  const { attemptId, initialReview } = route.params;
  const [review, setReview] = useState<TestAttemptReview | null>(initialReview ?? null);
  const [loading, setLoading] = useState(!initialReview);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setReview(await fetchTestAttemptReview(attemptId));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load test review.');
    } finally {
      setLoading(false);
    }
  }, [attemptId]);

  useEffect(() => {
    if (initialReview && initialReview.attempt_id === attemptId) {
      setReview(initialReview);
      setLoading(false);
      setError(null);
      return;
    }
    void load();
  }, [attemptId, initialReview, load]);

  if (loading) return <LoadingState message="Loading assessment results..." />;
  if (error) {
    return (
      <ScreenContainer bottomPadding={40}>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!review) return null;

  const isMastery = Boolean(review.is_chapter_mastery);
  const threshold = review.passing_threshold_pct ?? 80;

  return (
    <ScreenContainer bottomPadding={40}>
      <View className="relative">
      <CelebrationBurst active={Boolean(isMastery && review.chapter_passed)} triggerKey={review.attempt_id} />
      <GradientCard idSuffix="test-result" borderRadius={26} className="mb-4 p-5">
        <View className="flex-row items-center justify-between gap-4">
          <View className="flex-1">
            <Text className="text-[10px] font-bold uppercase tracking-widest text-violet-200">
              Status: {review.status.replace('_', ' ')}
            </Text>
            <Text className="mt-1 text-xl font-extrabold leading-6 text-white">
              {review.title}
            </Text>
            <Text className="mt-2 text-xs font-semibold text-white/85">
              Marks: {review.total_score} / {review.max_score}
            </Text>
          </View>
          <ProgressRing
            value={review.accuracy_pct}
            size={84}
            strokeWidth={7}
            color={review.accuracy_pct >= threshold ? '#34d399' : '#c4b5fd'}
            trackColor="rgba(255,255,255,0.2)"
            textColor="#ffffff"
            sublabel="Score"
            sublabelColor="rgba(255,255,255,0.75)"
          />
        </View>
      </GradientCard>
      </View>

      {isMastery ? (
        <View
          className={`mb-4 rounded-2xl border p-4 ${
            review.status === 'pending_review'
              ? 'border-amber-200 bg-amber-50'
              : review.chapter_passed
              ? 'border-emerald-200 bg-emerald-50'
              : 'border-rose-200 bg-rose-50'
          }`}
        >
          <Text className="text-[11px] font-bold uppercase tracking-wider text-slate-700">
            Chapter Mastery Summary (Pass ≥{threshold}%)
          </Text>
          {review.status === 'pending_review' ? (
            <Text className="mt-1.5 text-sm font-bold text-amber-900">
              Pending Teacher Subjective Review — chapter mastery is finalized once grading
              completes.
            </Text>
          ) : (
            <>
              <Text className="mt-1.5 text-lg font-extrabold text-navy-900">
                Chapter Mastery: {review.chapter_mastery_pct ?? 0}% —{' '}
                {review.chapter_passed ? 'Passed' : `Below ${threshold}% (Not Passed)`}
              </Text>
              <View className="mt-2.5 gap-1.5 rounded-xl bg-white/85 p-3">
                <Text className="text-xs text-slate-700">
                  Current Chapter Questions ({review.current_chapter_question_count ?? 0}):{' '}
                  {review.current_chapter_score ?? review.total_score} /{' '}
                  {review.current_chapter_max_score ?? review.max_score} marks (counts toward{' '}
                  {threshold}% mastery)
                </Text>
                {(review.revision_question_count ?? 0) > 0 ||
                (review.revision_max_score ?? 0) > 0 ? (
                  <>
                    <Text className="text-xs text-slate-700">
                      Revision Questions ({review.revision_question_count ?? 0}):{' '}
                      {review.revision_score ?? 0} / {review.revision_max_score ?? 0} marks
                    </Text>
                    <Text className="text-[11px] text-slate-500">
                      Previous-chapter revision questions contribute to your overall assessment
                      score, but do not affect current-chapter mastery.
                    </Text>
                  </>
                ) : null}
              </View>
              {review.chapter_passed && review.next_chapter_title ? (
                <Text className="mt-2.5 text-xs font-bold text-emerald-800">
                  Great job! Recommended next chapter: {review.next_chapter_title}
                </Text>
              ) : null}
              {!review.chapter_passed && (review.chapter_id || review.test_id) ? (
                <Pressable
                  onPress={() =>
                    navigation.replace('WeeklyTestRunner', {
                      testId: review.test_id ?? undefined,
                      chapterId: review.chapter_id ?? undefined,
                    })
                  }
                  className="mt-3 self-start rounded-xl bg-brand-600 px-4 py-2.5 active:opacity-85"
                >
                  <Text className="text-xs font-bold text-white">
                    Retake Chapter Assessment →
                  </Text>
                </Pressable>
              ) : null}
            </>
          )}
        </View>
      ) : null}

      <Text className="mb-2.5 mt-1 text-sm font-bold text-navy-900">Question Review</Text>
      {review.answers.map((ans, idx) => (
        <View
          key={ans.question_id}
          style={CARD_SHADOW}
          className="mb-3 rounded-2xl border border-slate-200/80 bg-white p-4"
        >
          <View className="flex-row items-center justify-between gap-2">
            <View className="flex-row items-center gap-2">
              <Text className="text-xs font-extrabold text-slate-500">Q{idx + 1}</Text>
              {isMastery ? (
                <StatusPill
                  label={
                    ans.question_role === 'revision' ? 'Cumulative Revision' : 'Current Chapter'
                  }
                  tone={ans.question_role === 'revision' ? 'violet' : 'slate'}
                  uppercase={false}
                />
              ) : null}
            </View>
            <View className="flex-row items-center gap-1">
              {ans.is_correct === true ? (
                <CheckCircle2 color={PERC_COLORS.emerald600} size={14} />
              ) : ans.is_correct === false ? (
                <XCircle color={PERC_COLORS.rose600} size={14} />
              ) : (
                <Clock color={PERC_COLORS.amber600} size={14} />
              )}
              <Text
                className={`text-xs font-bold ${
                  ans.is_correct === true
                    ? 'text-emerald-700'
                    : ans.is_correct === false
                    ? 'text-rose-700'
                    : 'text-amber-700'
                }`}
              >
                {ans.is_correct === true
                  ? `Correct (${ans.marks_awarded}/${ans.max_marks})`
                  : ans.is_correct === false
                  ? `Incorrect (0/${ans.max_marks})`
                  : 'Pending Review'}
              </Text>
            </View>
          </View>
          <Text className="mt-1.5 text-sm font-bold leading-5 text-navy-900">{ans.prompt}</Text>
          <Text className="mt-1.5 text-xs font-medium text-slate-600">
            Expected: {ans.correct_answer_display}
          </Text>
          {ans.explanation ? (
            <Text className="mt-1 text-xs leading-5 text-slate-500">{ans.explanation}</Text>
          ) : null}
          {ans.feedback_note ? (
            <Text className="mt-2 rounded-xl bg-brand-50 p-2.5 text-xs font-medium text-brand-800">
              Teacher feedback: {ans.feedback_note}
            </Text>
          ) : null}
        </View>
      ))}

      <Pressable
        onPress={() => navigation.navigate('PracticeHome')}
        className="mb-6 mt-2 items-center rounded-2xl bg-navy-900 px-4 py-3.5 active:opacity-85"
      >
        <Text className="text-xs font-bold text-white">← Back to Practice & Tests</Text>
      </Pressable>
    </ScreenContainer>
  );
}
