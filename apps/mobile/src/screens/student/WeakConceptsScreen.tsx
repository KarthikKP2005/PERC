import { useFocusEffect, useNavigation } from '@react-navigation/native';
import { useCallback, useRef, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import { fetchStudentWeakConcepts, type WeakConceptsResponse } from '../../api/client';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';

export function WeakConceptsScreen() {
  const navigation = useNavigation<any>();
  const [data, setData] = useState<WeakConceptsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async () => {
    if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      setData(await fetchStudentWeakConcepts());
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load weak concepts.');
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  if (loading) return <LoadingState message="Analyzing weak concepts..." />;
  if (error) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!data) return null;

  return (
    <ScreenContainer>
      <Text className="text-xl font-bold text-slate-900">My Weak Concepts</Text>
      <Text className="mb-4 mt-1 text-xs text-slate-500">
        Concepts classified below 60% mastery after at least {data.min_attempts_required} attempts.
      </Text>

      {data.weak_concepts.length === 0 ? (
        <EmptyState
          title="No weak concepts flagged"
          description="Keep practicing across chapters! Concepts with insufficient attempts appear below."
        />
      ) : (
        data.weak_concepts.map((wc) => (
          <View
            key={wc.concept_id}
            className="mb-4 rounded-2xl border border-rose-200 bg-white p-4"
          >
            <Text className="text-xs font-semibold uppercase text-rose-700">
              {wc.subject_name} • {wc.chapter_title}
            </Text>
            <Text className="mt-1 text-base font-bold text-slate-900">{wc.concept_title}</Text>
            <Text className="mt-1 text-xs text-slate-600">
              Mastery Score: {wc.metrics.mastery_score} • Accuracy: {wc.metrics.raw_accuracy_pct}% •
              Recent: {wc.metrics.recent_accuracy_pct}% • Consistency: {wc.metrics.consistency_pct}%
            </Text>

            <View className="mt-3 rounded-xl bg-amber-50 p-3">
              <Text className="text-xs font-semibold text-amber-900">Revision Suggestion</Text>
              <Text className="mt-0.5 text-xs text-slate-700">{wc.revision_suggestion}</Text>
              {wc.scheduled_revision_date ? (
                <Text className="mt-1 text-[11px] font-medium text-amber-800">
                  Scheduled revision: {wc.scheduled_revision_date}
                </Text>
              ) : null}
            </View>

            {wc.incorrect_questions.length > 0 ? (
              <View className="mt-3">
                <Text className="mb-1 text-xs font-bold text-slate-800">
                  Recent Missed Questions ({wc.incorrect_questions.length})
                </Text>
                {wc.incorrect_questions.slice(0, 2).map((iq) => (
                  <View key={iq.question_id} className="mb-1.5 rounded-xl bg-slate-50 p-2.5">
                    <Text className="text-xs font-medium text-slate-900">{iq.prompt}</Text>
                    <Text className="mt-0.5 text-[11px] text-slate-500">{iq.explanation}</Text>
                  </View>
                ))}
              </View>
            ) : null}

            <Pressable
              onPress={() => {
                navigation.getParent()?.navigate('Practice', {
                  screen: 'PracticeSession',
                  params: {
                    conceptId: wc.concept_id,
                    conceptTitle: wc.concept_title,
                    difficulty: 'easy',
                  },
                });
              }}
              className="mt-3 items-center rounded-xl bg-brand-600 py-2.5 active:opacity-85"
            >
              <Text className="text-xs font-semibold text-white">
                Practice {wc.recommended_questions.length} Recommended Questions →
              </Text>
            </Pressable>
          </View>
        ))
      )}

      {data.cumulative_revision_questions && data.cumulative_revision_questions.length > 0 ? (
        <View className="mt-3 rounded-2xl border border-indigo-200 bg-white p-4">
          <Text className="text-xs font-bold uppercase text-indigo-700">
            Adaptive Cumulative Revision ({data.cumulative_revision_questions.length})
          </Text>
          <Text className="mb-3 mt-0.5 text-xs text-slate-500">
            Reinforcement from previously passed chapters prioritized by mistakes, recency, and low exposure.
          </Text>
          {data.cumulative_revision_questions.map((item) => (
            <Pressable
              key={item.question_id}
              onPress={() => {
                navigation.getParent()?.navigate('Practice', {
                  screen: 'PracticeSession',
                  params: {
                    conceptId: item.concept_id,
                    conceptTitle: item.concept_title,
                    difficulty: 'all',
                  },
                });
              }}
              className="mb-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3 active:opacity-80"
            >
              <Text className="text-[11px] font-semibold uppercase text-indigo-700">
                {item.subject_name} • Ch {item.chapter_number}: {item.chapter_title}
              </Text>
              <Text className="mt-0.5 text-xs font-bold text-slate-900">{item.concept_title}</Text>
              <Text className="mt-1 text-xs text-slate-700">{item.prompt}</Text>
              <Text className="mt-1 text-[11px] font-medium text-amber-800">{item.reason}</Text>
            </Pressable>
          ))}
        </View>
      ) : null}

      {data.insufficient_data_concepts.length > 0 ? (
        <View className="mt-3 rounded-2xl border border-slate-200 bg-white p-4">
          <Text className="mb-2 text-xs font-bold uppercase text-slate-500">
            Insufficient Data (&lt;{data.min_attempts_required} attempts)
          </Text>
          {data.insufficient_data_concepts.map((ic) => (
            <Text key={ic.concept_id} className="mb-1 text-xs text-slate-600">
              • {ic.concept_title}: {ic.attempted_count}/{data.min_attempts_required} attempts
            </Text>
          ))}
        </View>
      ) : null}
    </ScreenContainer>
  );
}
