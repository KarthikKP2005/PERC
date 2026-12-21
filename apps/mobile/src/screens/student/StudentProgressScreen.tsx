import { useFocusEffect, useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useCallback, useRef, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import {
  completeRevisionItem,
  fetchStudentProgress,
  type StudentProgress,
} from '../../api/client';
import {
  EmptyState,
  ErrorState,
  LoadingState,
  MetricCard,
  ScreenContainer,
} from '../../components/StateViews';
import type { ProgressStackParamList } from '../../navigation/ProgressStackNavigator';

const STATUS_COLORS: Record<string, { bg: string; text: string; label: string }> = {
  strong: { bg: 'bg-emerald-100', text: 'text-emerald-800', label: 'Strong' },
  developing: { bg: 'bg-blue-100', text: 'text-blue-800', label: 'Developing' },
  needs_improvement: { bg: 'bg-amber-100', text: 'text-amber-800', label: 'Needs Improvement' },
  requires_attention: { bg: 'bg-rose-100', text: 'text-rose-800', label: 'Requires Attention' },
  insufficient_data: { bg: 'bg-slate-200', text: 'text-slate-700', label: 'Insufficient Data' },
};

export function StudentProgressScreen() {
  const navigation = useNavigation<NativeStackNavigationProp<ProgressStackParamList>>();
  const [data, setData] = useState<StudentProgress | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async () => {
    if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      setData(await fetchStudentProgress());
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load progress analytics.');
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  if (loading) return <LoadingState message="Calculating concept mastery..." />;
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
      <View className="mb-4 flex-row items-center justify-between">
        <View>
          <Text className="text-xl font-bold text-slate-900">My Progress</Text>
          <Text className="text-xs text-slate-500">
            Requires ≥{data.min_attempts_required} evaluated attempts per concept
          </Text>
        </View>
        <Pressable
          onPress={() => navigation.navigate('WeakConcepts')}
          className="rounded-xl bg-rose-600 px-3 py-2 active:opacity-85"
        >
          <Text className="text-xs font-semibold text-white">Weak Concepts →</Text>
        </Pressable>
      </View>

      <MetricCard
        label="Overall Accuracy & Consistency"
        value={
          data.overall_accuracy_pct !== null
            ? `${data.overall_accuracy_pct}%`
            : 'No attempts yet'
        }
        hint={`Practice: ${
          data.practice_accuracy_pct !== null ? `${data.practice_accuracy_pct}%` : '—'
        } • Consistency: ${
          data.learning_consistency_pct !== null ? `${data.learning_consistency_pct}%` : '—'
        }`}
      />

      <Text className="mb-2 mt-2 text-sm font-bold text-slate-900">Subject Performance</Text>
      {data.subject_performance.length === 0 ? (
        <EmptyState
          title="No enrolled subjects"
          description="Subject analytics will appear once subjects are assigned."
        />
      ) : (
        data.subject_performance.map((s) => (
          <View key={s.subject_id} className="mb-3 rounded-2xl border border-slate-200 bg-white p-4">
            <View className="flex-row items-center justify-between">
              <Text className="text-sm font-bold text-slate-900">{s.subject_name}</Text>
              <Text className="text-xs font-semibold text-brand-700">
                {s.accuracy_pct !== null ? `${s.accuracy_pct}%` : 'No data'}
              </Text>
            </View>
            <View className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100">
              <View
                className="h-full rounded-full bg-brand-600"
                style={{ width: `${Math.min(100, s.accuracy_pct ?? 0)}%` }}
              />
            </View>
            <Text className="mt-1.5 text-xs text-slate-500">
              Mastered {s.mastered_concepts}/{s.total_core_concepts} core concepts •{' '}
              {s.attempted_questions} attempted
            </Text>
          </View>
        ))
      )}

      <Text className="mb-2 mt-2 text-sm font-bold text-slate-900">
        Chapter Completion (Mastery vs Teaching)
      </Text>
      {data.chapter_progress.map((ch) => (
        <View key={ch.chapter_id} className="mb-3 rounded-2xl border border-slate-200 bg-white p-4">
          <View className="flex-row items-center justify-between gap-2">
            <Text className="flex-1 text-sm font-bold text-slate-900">
              {ch.subject_name}: {ch.chapter_title}
            </Text>
            <Text
              className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                ch.is_passed
                  ? 'bg-emerald-100 text-emerald-800'
                  : ch.is_unlocked !== false
                  ? 'bg-brand-100 text-brand-800'
                  : 'bg-slate-200 text-slate-600'
              }`}
            >
              {ch.is_passed
                ? `Passed (${ch.chapter_mastery_pct ?? 0}%)`
                : ch.is_unlocked !== false
                ? 'Unlocked'
                : 'Locked'}
            </Text>
          </View>
          <Text className="mt-1 text-xs text-slate-600">
            Concept Mastery: {ch.student_mastery_pct}% ({ch.mastered_concepts}/{ch.total_core_concepts})
          </Text>
          <View className="mt-1 h-2 w-full overflow-hidden rounded-full bg-slate-100">
            <View
              className="h-full rounded-full bg-emerald-600"
              style={{ width: `${Math.min(100, ch.student_mastery_pct)}%` }}
            />
          </View>
          <Text className="mt-2 text-xs text-slate-500">
            Class Teaching Progress: {ch.teaching_completion_pct}% ({ch.teaching_completed_concepts}/
            {ch.total_core_concepts})
          </Text>
        </View>
      ))}

      <Text className="mb-2 mt-2 text-sm font-bold text-slate-900">Concept Mastery Breakdown</Text>
      {data.concept_mastery.map((c) => {
        const badge = STATUS_COLORS[c.mastery_status] ?? STATUS_COLORS.insufficient_data;
        return (
          <View key={c.concept_id} className="mb-2.5 rounded-2xl border border-slate-200 bg-white p-4">
            <View className="flex-row items-center justify-between gap-2">
              <Text className="flex-1 text-sm font-semibold text-slate-900">
                {c.concept_title}
              </Text>
              <View className={`rounded-full px-2.5 py-0.5 ${badge.bg}`}>
                <Text className={`text-[10px] font-semibold ${badge.text}`}>{badge.label}</Text>
              </View>
            </View>
            <Text className="mt-1 text-xs text-slate-500">
              {c.attempted_count} attempts • Raw: {c.raw_accuracy_pct}% • Recent:{' '}
              {c.recent_accuracy_pct}% • Score: {c.mastery_score}
            </Text>
          </View>
        );
      })}

      {data.pending_revisions.length > 0 ? (
        <View className="mt-3">
          <Text className="mb-2 text-sm font-bold text-slate-900">
            Scheduled Revisions ({data.pending_revisions.length})
          </Text>
          {data.pending_revisions.map((rev) => (
            <View key={rev.id} className="mb-2.5 rounded-2xl border border-amber-200 bg-amber-50 p-4">
              <View className="flex-row items-center justify-between">
                <View className="flex-1 pr-2">
                  <Text className="text-sm font-bold text-slate-900">{rev.concept_title}</Text>
                  <Text className="text-xs text-amber-900">
                    Due {rev.scheduled_for} • Priority: {rev.priority}
                  </Text>
                </View>
                <Pressable
                  onPress={() => void completeRevisionItem(rev.id).then(load)}
                  className="rounded-lg bg-slate-900 px-3 py-1.5"
                >
                  <Text className="text-xs font-semibold text-white">Done</Text>
                </Pressable>
              </View>
            </View>
          ))}
        </View>
      ) : null}

      {data.test_history.length > 0 ? (
        <View className="mt-3">
          <Text className="mb-2 text-sm font-bold text-slate-900">Test History</Text>
          {data.test_history.map((t) => (
            <View key={t.attempt_id} className="mb-2 rounded-xl border border-slate-200 bg-white p-3">
              <Text className="text-xs font-bold text-slate-900">{t.title}</Text>
              <Text className="mt-0.5 text-xs text-slate-500">
                Score: {t.total_score}/{t.max_score} ({t.accuracy_pct}%) • {t.status}
              </Text>
            </View>
          ))}
        </View>
      ) : null}
    </ScreenContainer>
  );
}
