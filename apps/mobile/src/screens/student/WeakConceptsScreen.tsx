import { useFocusEffect, useNavigation } from '@react-navigation/native';
import { Sparkles, Target } from 'lucide-react-native';
import { useCallback, useRef, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import { fetchStudentWeakConcepts, type WeakConceptsResponse } from '../../api/client';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import { StatusPill } from '../../components/ui/StatusPill';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';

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
      <Text className="text-xl font-extrabold text-navy-900">My Weak Concepts</Text>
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
            style={CARD_SHADOW}
            className="mb-4 rounded-2xl border border-rose-200/90 bg-white p-4"
          >
            <View className="flex-row items-center justify-between gap-2">
              <Text className="flex-1 text-[11px] font-bold uppercase tracking-wider text-rose-700">
                {wc.subject_name} • {wc.chapter_title}
              </Text>
              <StatusPill label={`Score ${wc.metrics.mastery_score}`} tone="rose" />
            </View>
            <Text className="mt-1.5 text-base font-extrabold text-navy-900">{wc.concept_title}</Text>
            <Text className="mt-1 text-xs text-slate-600">
              Accuracy: {wc.metrics.raw_accuracy_pct}% • Recent: {wc.metrics.recent_accuracy_pct}% •
              Consistency: {wc.metrics.consistency_pct}%
            </Text>

            <View className="mt-3 rounded-xl border border-amber-200/80 bg-amber-50 p-3">
              <Text className="text-xs font-bold text-amber-900">Revision Suggestion</Text>
              <Text className="mt-0.5 text-xs leading-5 text-slate-700">
                {wc.revision_suggestion}
              </Text>
              {wc.scheduled_revision_date ? (
                <Text className="mt-1 text-[11px] font-semibold text-amber-800">
                  Scheduled revision: {wc.scheduled_revision_date}
                </Text>
              ) : null}
            </View>

            {wc.incorrect_questions.length > 0 ? (
              <View className="mt-3">
                <Text className="mb-1.5 text-xs font-bold text-slate-800">
                  Recent Missed Questions ({wc.incorrect_questions.length})
                </Text>
                {wc.incorrect_questions.slice(0, 2).map((iq) => (
                  <View
                    key={iq.question_id}
                    className="mb-1.5 rounded-xl border border-slate-100 bg-slate-50 p-3"
                  >
                    <Text className="text-xs font-semibold text-navy-900">{iq.prompt}</Text>
                    <Text className="mt-0.5 text-[11px] leading-4 text-slate-500">
                      {iq.explanation}
                    </Text>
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
              className="mt-3 flex-row items-center justify-center gap-1.5 rounded-xl bg-brand-600 py-3 active:opacity-85"
            >
              <Target color="#ffffff" size={14} />
              <Text className="text-xs font-bold text-white">
                Practice {wc.recommended_questions.length} Recommended Questions →
              </Text>
            </Pressable>
          </View>
        ))
      )}

      {data.cumulative_revision_questions && data.cumulative_revision_questions.length > 0 ? (
        <View
          style={CARD_SHADOW}
          className="mt-3 rounded-2xl border border-violet-200/90 bg-white p-4"
        >
          <View className="flex-row items-center gap-1.5">
            <Sparkles color={PERC_COLORS.violet600} size={15} />
            <Text className="text-xs font-bold uppercase tracking-wider text-violet-700">
              Adaptive Cumulative Revision ({data.cumulative_revision_questions.length})
            </Text>
          </View>
          <Text className="mb-3 mt-1 text-xs leading-4 text-slate-500">
            Reinforcement from previously passed chapters prioritized by mistakes, recency, and low
            exposure.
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
              className="mb-2.5 rounded-xl border border-slate-200/80 bg-slate-50 p-3 active:opacity-85"
            >
              <Text className="text-[11px] font-bold uppercase text-brand-700">
                {item.subject_name} • Ch {item.chapter_number}: {item.chapter_title}
              </Text>
              <Text className="mt-0.5 text-xs font-bold text-navy-900">{item.concept_title}</Text>
              <Text className="mt-1 text-xs text-slate-700">{item.prompt}</Text>
              <Text className="mt-1 text-[11px] font-semibold text-amber-800">{item.reason}</Text>
            </Pressable>
          ))}
        </View>
      ) : null}

      {data.insufficient_data_concepts.length > 0 ? (
        <View
          style={CARD_SHADOW}
          className="mt-3 rounded-2xl border border-slate-200/80 bg-white p-4"
        >
          <Text className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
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
