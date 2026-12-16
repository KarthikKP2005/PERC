import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useCallback, useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { fetchTestAttemptReview, type TestAttemptReview } from '../../api/client';
import { ErrorState, LoadingState, MetricCard, ScreenContainer } from '../../components/StateViews';
import type { PracticeStackParamList } from '../../navigation/PracticeStackNavigator';

type Props = NativeStackScreenProps<PracticeStackParamList, 'TestResult'>;

export function TestResultScreen({ route }: Props) {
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

  return (
    <ScreenContainer>
      <Text className="text-xl font-bold text-slate-900">{review.title}</Text>
      <Text className="mb-4 mt-1 text-xs uppercase text-brand-600">
        Status: {review.status.replace('_', ' ')}
      </Text>

      <MetricCard
        label="Score & Accuracy"
        value={`${review.total_score} / ${review.max_score} (${review.accuracy_pct}%)`}
      />

      <Text className="mb-2 mt-2 text-sm font-bold text-slate-900">Question Review</Text>
      {review.answers.map((ans, idx) => (
        <View key={ans.question_id} className="mb-3 rounded-2xl border border-slate-200 bg-white p-4">
          <View className="flex-row items-center justify-between">
            <Text className="text-xs font-bold text-slate-500">Q{idx + 1}</Text>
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
