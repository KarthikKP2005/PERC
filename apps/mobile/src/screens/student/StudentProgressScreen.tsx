import { useFocusEffect, useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { AlertTriangle, CheckCircle2 } from 'lucide-react-native';
import { useCallback, useRef, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import {
  completeRevisionItem,
  fetchStudentProgress,
  type StudentProgress,
} from '../../api/client';
import { NotificationBellButton } from '../../components/NotificationBellButton';
import {
  EmptyState,
  ErrorState,
  ScreenContainer,
} from '../../components/StateViews';
import { AppHeader } from '../../components/ui/AppHeader';
import { AnimatedCounter } from '../../components/ui/AnimatedCounter';
import { GradientCard } from '../../components/ui/GradientCard';
import { AnimatedEntry } from '../../components/ui/Motion';
import { ProgressRing } from '../../components/ui/ProgressRing';
import { CardListSkeleton } from '../../components/ui/Skeleton';
import { StatusPill, type PillTone } from '../../components/ui/StatusPill';
import type { ProgressStackParamList } from '../../navigation/ProgressStackNavigator';
import { useTheme } from '../../context/ThemeContext';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';

const STATUS_MAP: Record<string, { tone: PillTone; label: string }> = {
  strong: { tone: 'emerald', label: 'Strong' },
  developing: { tone: 'brand', label: 'Developing' },
  needs_improvement: { tone: 'amber', label: 'Needs Improvement' },
  requires_attention: { tone: 'rose', label: 'Requires Attention' },
  insufficient_data: { tone: 'slate', label: 'Insufficient Data' },
};

export function StudentProgressScreen() {
  const navigation = useNavigation<NativeStackNavigationProp<ProgressStackParamList>>();
  const { colors } = useTheme();
  const [data, setData] = useState<StudentProgress | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async (isPull = false) => {
    if (isPull) setRefreshing(true);
    else if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      setData(await fetchStudentProgress());
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load progress analytics.');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void load(false);
    }, [load]),
  );

  if (loading) return <CardListSkeleton count={3} />;
  if (error) {
    return (
      <ScreenContainer refreshing={refreshing} onRefresh={() => void load(true)}>
        <ErrorState message={error} onRetry={() => void load(false)} />
      </ScreenContainer>
    );
  }
  if (!data) return null;

  return (
    <ScreenContainer refreshing={refreshing} onRefresh={() => void load(true)}>
      <AppHeader
        eyebrow="Analytics"
        title="My Progress"
        subtitle={`Requires ≥${data.min_attempts_required} evaluated attempts per concept`}
        rightSlot={<NotificationBellButton />}
      />

      {/* Hero Progress Ring Card */}
      <AnimatedEntry index={0}>
      <GradientCard idSuffix="progress-hero" borderRadius={26} className="mb-4 p-5">
        <View className="flex-row items-center justify-between gap-4">
          <ProgressRing
            value={data.overall_accuracy_pct ?? 0}
            size={88}
            strokeWidth={8}
            color="#a78bfa"
            trackColor="rgba(255,255,255,0.2)"
            textColor="#ffffff"
            label={data.overall_accuracy_pct !== null ? `${data.overall_accuracy_pct}%` : '—'}
            sublabel="Overall"
            sublabelColor="rgba(255,255,255,0.75)"
          />
          <View className="flex-1 gap-2">
            <View className="rounded-xl border border-white/15 bg-white/10 px-3 py-2">
              <Text className="text-[10px] font-semibold uppercase text-violet-200">
                Practice Accuracy
              </Text>
              {data.practice_accuracy_pct !== null ? (
                <AnimatedCounter
                  value={data.practice_accuracy_pct}
                  decimals={data.practice_accuracy_pct % 1 === 0 ? 0 : 1}
                  suffix="%"
                  className="text-base font-extrabold text-white"
                />
              ) : (
                <Text className="text-base font-extrabold text-white">—</Text>
              )}
            </View>
            <View className="rounded-xl border border-white/15 bg-white/10 px-3 py-2">
              <Text className="text-[10px] font-semibold uppercase text-violet-200">
                Learning Consistency
              </Text>
              {data.learning_consistency_pct !== null ? (
                <AnimatedCounter
                  value={data.learning_consistency_pct}
                  decimals={data.learning_consistency_pct % 1 === 0 ? 0 : 1}
                  suffix="%"
                  className="text-base font-extrabold text-white"
                />
              ) : (
                <Text className="text-base font-extrabold text-white">—</Text>
              )}
            </View>
          </View>
        </View>
      </GradientCard>
      </AnimatedEntry>

      <Pressable
        onPress={() => navigation.navigate('WeakConcepts')}
        className="mb-5 flex-row items-center justify-between rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3.5 active:opacity-85"
      >
        <View className="flex-row items-center gap-2.5">
          <AlertTriangle color={PERC_COLORS.rose600} size={18} />
          <View>
            <Text className="text-xs font-extrabold text-rose-900">
              Review Weak Concepts & Adaptive Revision
            </Text>
            <Text className="text-[11px] text-rose-700">
              Targeted practice from mistakes & revision queue
            </Text>
          </View>
        </View>
        <Text className="text-xs font-extrabold text-rose-700">→</Text>
      </Pressable>

      <Text style={{ color: colors.textHeading }} className="mb-2.5 text-sm font-bold">
        Subject Performance
      </Text>
      {data.subject_performance.length === 0 ? (
        <EmptyState
          title="No enrolled subjects"
          description="Subject analytics will appear once subjects are assigned."
        />
      ) : (
        data.subject_performance.map((s) => (
          <View
            key={s.subject_id}
            style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
            className="mb-3 rounded-2xl border p-4"
          >
            <View className="flex-row items-center justify-between">
              <Text style={{ color: colors.textHeading }} className="text-sm font-bold">{s.subject_name}</Text>
              <Text style={{ color: colors.accent }} className="text-xs font-extrabold">
                {s.accuracy_pct !== null ? `${s.accuracy_pct}%` : 'No data'}
              </Text>
            </View>
            <View style={{ backgroundColor: colors.borderSubtle }} className="mt-2.5 h-2.5 w-full overflow-hidden rounded-full">
              <View
                className="h-full rounded-full bg-brand-600"
                style={{ width: `${Math.min(100, s.accuracy_pct ?? 0)}%` }}
              />
            </View>
            <Text style={{ color: colors.textMuted }} className="mt-2 text-xs">
              Mastered {s.mastered_concepts}/{s.total_core_concepts} core concepts •{' '}
              {s.attempted_questions} attempted
            </Text>
          </View>
        ))
      )}

      <Text style={{ color: colors.textHeading }} className="mb-2.5 mt-3 text-sm font-bold">
        Chapter Completion (Mastery vs Teaching)
      </Text>
      {data.chapter_progress.map((ch) => (
        <View
          key={ch.chapter_id}
          style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
          className="mb-3 rounded-2xl border p-4"
        >
          <View className="flex-row items-center justify-between gap-2">
            <Text style={{ color: colors.textHeading }} className="flex-1 text-sm font-bold">
              {ch.subject_name}: {ch.chapter_title}
            </Text>
            <StatusPill
              label={ch.is_passed ? `Passed (${ch.chapter_mastery_pct ?? 0}%)` : 'In Progress'}
              tone={ch.is_passed ? 'emerald' : 'brand'}
            />
          </View>
          <Text style={{ color: colors.textSecondary }} className="mt-2 text-xs font-medium">
            Concept Mastery: {ch.student_mastery_pct}% ({ch.mastered_concepts}/
            {ch.total_core_concepts})
          </Text>
          <View style={{ backgroundColor: colors.borderSubtle }} className="mt-1 h-2 w-full overflow-hidden rounded-full">
            <View
              className="h-full rounded-full bg-emerald-500"
              style={{ width: `${Math.min(100, ch.student_mastery_pct)}%` }}
            />
          </View>
          <Text style={{ color: colors.textMuted }} className="mt-2 text-xs">
            Class Teaching Progress: {ch.teaching_completion_pct}% ({ch.teaching_completed_concepts}
            /{ch.total_core_concepts})
          </Text>
        </View>
      ))}

      <Text style={{ color: colors.textHeading }} className="mb-2.5 mt-3 text-sm font-bold">Concept Mastery Breakdown</Text>
      {data.concept_mastery.map((c) => {
        const badge = STATUS_MAP[c.mastery_status] ?? STATUS_MAP.insufficient_data;
        return (
          <View
            key={c.concept_id}
            style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
            className="mb-2.5 rounded-2xl border p-4"
          >
            <View className="flex-row items-center justify-between gap-2">
              <Text style={{ color: colors.textHeading }} className="flex-1 text-sm font-bold">{c.concept_title}</Text>
              <StatusPill label={badge.label} tone={badge.tone} uppercase={false} />
            </View>
            <Text style={{ color: colors.textMuted }} className="mt-1 text-xs">
              {c.attempted_count} attempts • Raw: {c.raw_accuracy_pct}% • Recent:{' '}
              {c.recent_accuracy_pct}% • Score: {c.mastery_score}
            </Text>
          </View>
        );
      })}

      {data.pending_revisions.length > 0 ? (
        <View className="mt-3">
          <Text className="mb-2 text-sm font-bold text-navy-900">
            Scheduled Revisions ({data.pending_revisions.length})
          </Text>
          {data.pending_revisions.map((rev) => (
            <View
              key={rev.id}
              className="mb-2.5 rounded-2xl border border-amber-200 bg-amber-50 p-4"
            >
              <View className="flex-row items-center justify-between gap-2">
                <View className="flex-1 pr-2">
                  <Text className="text-sm font-bold text-navy-900">{rev.concept_title}</Text>
                  <Text className="mt-0.5 text-xs text-amber-900">
                    Due {rev.scheduled_for} • Priority: {rev.priority}
                  </Text>
                </View>
                <Pressable
                  onPress={() => void completeRevisionItem(rev.id).then(() => load(false))}
                  className="flex-row items-center gap-1 rounded-xl bg-navy-900 px-3 py-2 active:opacity-85"
                >
                  <CheckCircle2 color="#ffffff" size={13} />
                  <Text className="text-xs font-bold text-white">Done</Text>
                </Pressable>
              </View>
            </View>
          ))}
        </View>
      ) : null}

      {data.test_history.length > 0 ? (
        <View className="mt-3">
          <Text className="mb-2 text-sm font-bold text-navy-900">Test History</Text>
          {data.test_history.map((t) => (
            <View
              key={t.attempt_id}
              style={CARD_SHADOW}
              className="mb-2 rounded-2xl border border-slate-200/80 bg-white p-3.5"
            >
              <Text className="text-xs font-bold text-navy-900">{t.title}</Text>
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
