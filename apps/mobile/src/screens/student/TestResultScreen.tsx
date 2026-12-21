import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useCallback, useEffect, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import { fetchTestAttemptReview, type TestAttemptReview } from '../../api/client';
import { ErrorState, LoadingState, MetricCard, ScreenContainer } from '../../components/StateViews';
import type { PracticeStackParamList } from '../../navigation/PracticeStackNavigator';

type Props = NativeStackScreenProps<PracticeStackParamList, 'TestResult'>;

export function TestResultScreen({ route, navigation }: Props) {
  const { attemptId } = route.params;
  const [review, setReview] = useState<TestAttemptReview | null>(null);
  const [loading, setLoading] = useState(true);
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
    void load();
  }, [load]);

  if (loading) return <LoadingState message="Loading assessment results..." />;
  if (error) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!review) return null;

  const isMastery = Boolean(review.is_chapter_mastery);
  const threshold = review.passing_threshold_pct ?? 80;

  return (
    <ScreenContainer>
      <Text className="text-xl font-bold text-slate-900">{review.title}</Text>
      <Text className="mb-4 mt-1 text-xs uppercase text-brand-600">
        Status: {review.status.replace('_', ' ')}
      </Text>

      <MetricCard
        label="Marks Obtained & Accuracy"
        value={`${review.total_score} / ${review.max_score} (${review.accuracy_pct}%)`}
      />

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
          <Text className="text-xs font-bold uppercase text-slate-700">
            Chapter Mastery Progression Gate (Pass ≥{threshold}%)
          </Text>
          {review.status === 'pending_review' ? (
            <Text className="mt-1.5 text-sm font-semibold text-amber-900">
              Pending Teacher Subjective Review — chapter unlock is evaluated once grading completes.
            </Text>
          ) : (
            <>
              <Text className="mt-1.5 text-lg font-bold text-slate-900">
                Chapter Mastery: {review.chapter_mastery_pct ?? 0}% —{' '}
                {review.chapter_passed ? 'Passed' : `Below ${threshold}% (Not Passed)`}
              </Text>
              <View className="mt-2 space-y-1 rounded-xl bg-white/80 p-3">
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
                      score, but do not affect current-chapter unlocking.
                    </Text>
                  </>
                ) : null}
              </View>
              {review.next_chapter_unlocked && review.next_chapter_title ? (
                <Text className="mt-2 text-xs font-semibold text-emerald-800">
                  Unlocked Next Chapter: {review.next_chapter_title}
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
                  className="mt-3 self-start rounded-xl bg-brand-600 px-4 py-2 active:opacity-85"
                >
                  <Text className="text-xs font-semibold text-white">
                    Retake Chapter Assessment →
                  </Text>
                </Pressable>
              ) : null}
            </>
          )}
        </View>
      ) : null}

      <Text className="mb-2 mt-2 text-sm font-bold text-slate-900">Question Review</Text>
      {review.answers.map((ans, idx) => (
        <View key={ans.question_id} className="mb-3 rounded-2xl border border-slate-200 bg-white p-4">
          <View className="flex-row items-center justify-between gap-2">
            <View className="flex-row items-center gap-2">
              <Text className="text-xs font-bold text-slate-500">Q{idx + 1}</Text>
              {isMastery ? (
                <Text
                  className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                    ans.question_role === 'revision'
                      ? 'bg-indigo-100 text-indigo-800'
                      : 'bg-slate-100 text-slate-700'
                  }`}
                >
                  {ans.question_role === 'revision' ? 'Cumulative Revision' : 'Current Chapter'}
                </Text>
              ) : null}
            </View>
            <Text
              className={`text-xs font-semibold ${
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
                  : 'Pending Teacher Review'}
            </Text>
          </View>
          <Text className="mt-1 text-sm font-semibold text-slate-900">{ans.prompt}</Text>
          <Text className="mt-1.5 text-xs text-slate-600">
            Expected: {ans.correct_answer_display}
          </Text>
          {ans.explanation ? (
            <Text className="mt-1 text-xs leading-5 text-slate-500">{ans.explanation}</Text>
          ) : null}
          {ans.feedback_note ? (
            <Text className="mt-2 rounded-lg bg-brand-50 p-2 text-xs text-brand-700">
              Teacher feedback: {ans.feedback_note}
            </Text>
          ) : null}
        </View>
      ))}
    </ScreenContainer>
  );
}
