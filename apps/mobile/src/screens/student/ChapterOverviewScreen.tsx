import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import {
  ChevronDown,
  ChevronRight,
  ChevronUp,
  ClipboardCheck,
  FileText,
  Sparkles,
} from 'lucide-react-native';
import { useCallback, useEffect, useState } from 'react';
import { Linking, Pressable, Text, View } from 'react-native';
import Animated, { FadeIn, FadeOut, LinearTransition } from 'react-native-reanimated';
import {
  fetchStudentChapterDetail,
  type StudentChapterDetail,
  type StudentMaterialItem,
} from '../../api/client';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import { GradientCard } from '../../components/ui/GradientCard';
import { ProgressRing } from '../../components/ui/ProgressRing';
import { StatusPill } from '../../components/ui/StatusPill';
import type { LearnStackParamList } from '../../navigation/LearnStackNavigator';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';

type Props = NativeStackScreenProps<LearnStackParamList, 'ChapterOverview'>;

export function ChapterOverviewScreen({ route, navigation }: Props) {
  const { chapterId } = route.params;
  const [detail, setDetail] = useState<StudentChapterDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedMaterialId, setExpandedMaterialId] = useState<string | null>(null);
  const [showChapterRevision, setShowChapterRevision] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setDetail(await fetchStudentChapterDetail(chapterId));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load chapter details.');
    } finally {
      setLoading(false);
    }
  }, [chapterId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleOpenMaterial = async (material: StudentMaterialItem) => {
    if (material.signed_url) {
      await Linking.openURL(material.signed_url);
      return;
    }
    if (material.material_type === 'video_link' && material.content_body?.startsWith('http')) {
      await Linking.openURL(material.content_body);
      return;
    }
    setExpandedMaterialId((prev) => (prev === material.id ? null : material.id));
  };

  if (loading) return <LoadingState message="Loading chapter overview..." />;
  if (error) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!detail) return null;

  const { chapter, subject_name, concepts, materials, mastery } = detail;
  const threshold = mastery?.passing_threshold_pct ?? 80;
  const bestPct = mastery?.best_mastery_pct ?? 0;

  return (
    <ScreenContainer>
      <GradientCard idSuffix="chapter-hero" borderRadius={24} className="mb-4 p-5">
        <View className="flex-row items-start justify-between gap-3">
          <View className="flex-1">
            <Text className="text-[10px] font-bold uppercase tracking-widest text-violet-200">
              {subject_name} • Chapter {chapter.chapter_number}
            </Text>
            {chapter.unit_name ? (
              <Text className="mt-0.5 text-[11px] font-semibold text-white/80">
                Unit {chapter.unit_number ?? ''}: {chapter.unit_name}
                {chapter.unit_marks ? ` (${chapter.unit_marks} marks)` : ''}
              </Text>
            ) : null}
            <Text className="mt-1.5 text-xl font-extrabold leading-6 text-white">
              {chapter.title}
            </Text>
          </View>
          {mastery ? (
            <ProgressRing
              value={bestPct}
              size={68}
              strokeWidth={6}
              color={mastery.is_passed ? '#34d399' : '#c4b5fd'}
              trackColor="rgba(255,255,255,0.2)"
              textColor="#ffffff"
              sublabel={mastery.is_passed ? 'Passed' : `≥${threshold}%`}
              sublabelColor="rgba(255,255,255,0.75)"
            />
          ) : null}
        </View>

        <Text className="mt-2.5 text-xs leading-5 text-white/85">{chapter.glimpse}</Text>

        {mastery ? (
          <View className="mt-3 rounded-xl border border-white/15 bg-white/10 px-3 py-2">
            <Text className="text-[11px] font-semibold text-white">
              Best Score: {bestPct}% • Attempts: {mastery.total_attempts ?? 0}
              {mastery.latest_mastery_pct !== null && mastery.latest_mastery_pct !== undefined
                ? ` • Latest: ${mastery.latest_mastery_pct}%`
                : ''}
            </Text>
          </View>
        ) : null}

        <View className="mt-4 flex-row flex-wrap gap-2">
          <Pressable
            onPress={() => {
              const parentNav = navigation.getParent();
              parentNav?.navigate('Practice', {
                screen: 'WeeklyTestRunner',
                params: { chapterId: chapter.id },
              });
            }}
            className="flex-row items-center gap-1.5 rounded-xl bg-emerald-500 px-3.5 py-2.5 active:opacity-85"
          >
            <ClipboardCheck color="#ffffff" size={14} />
            <Text className="text-xs font-bold text-white">
              {mastery?.total_attempts && !mastery.is_passed
                ? 'Retake Chapter Assessment'
                : 'Take Chapter Assessment'}
            </Text>
          </Pressable>
          <Pressable
            onPress={() => {
              const parentNav = navigation.getParent();
              parentNav?.navigate('Home', {
                screen: 'AIDoubtSession',
                params: {
                  subjectId: chapter.subject_id,
                  chapterId: chapter.id,
                  topicTitle: chapter.title,
                },
              });
            }}
            className="flex-row items-center gap-1.5 rounded-xl border border-white/25 bg-white/15 px-3.5 py-2.5 active:opacity-85"
          >
            <Sparkles color="#ffffff" size={14} />
            <Text className="text-xs font-bold text-white">Ask AI Tutor</Text>
          </Pressable>
        </View>
      </GradientCard>

      {chapter.learning_objectives.length > 0 ? (
        <View
          style={CARD_SHADOW}
          className="mb-4 rounded-2xl border border-slate-200/80 bg-white p-4"
        >
          <Text className="mb-2.5 text-sm font-bold text-navy-900">Learning Objectives</Text>
          {chapter.learning_objectives.map((obj, idx) => (
            <View key={idx} className="mb-2 flex-row items-start">
              <View className="mr-2.5 mt-1.5 h-1.5 w-1.5 rounded-full bg-brand-600" />
              <Text className="flex-1 text-xs leading-5 text-slate-700">{obj}</Text>
            </View>
          ))}
        </View>
      ) : null}

      {concepts.some((c) => c.quick_revision_notes.trim().length > 0) ? (
        <Animated.View
          layout={LinearTransition.springify().damping(18)}
          className="mb-4 rounded-2xl border border-amber-200 bg-amber-50 p-4"
        >
          <Pressable
            onPress={() => setShowChapterRevision((prev) => !prev)}
            className="flex-row items-center justify-between"
          >
            <Text className="text-sm font-bold text-amber-900">
              Chapter Quick Revision Notes
            </Text>
            <View className="flex-row items-center gap-1">
              <Text className="text-xs font-bold text-amber-800">
                {showChapterRevision ? 'Hide' : 'Show'}
              </Text>
              {showChapterRevision ? (
                <ChevronUp color="#92400e" size={16} />
              ) : (
                <ChevronDown color="#92400e" size={16} />
              )}
            </View>
          </Pressable>
          {showChapterRevision ? (
            <Animated.View
              entering={FadeIn.duration(180)}
              exiting={FadeOut.duration(140)}
              className="mt-3 border-t border-amber-200/70 pt-3"
            >
              {concepts
                .filter((c) => c.quick_revision_notes.trim().length > 0)
                .map((c) => (
                  <View key={c.id} className="mb-2.5">
                    <Text className="text-xs font-bold text-navy-900">
                      {c.order_index}. {c.title}
                    </Text>
                    <Text className="mt-0.5 text-xs leading-5 text-slate-700">
                      {c.quick_revision_notes}
                    </Text>
                  </View>
                ))}
            </Animated.View>
          ) : null}
        </Animated.View>
      ) : null}

      <Text className="mb-2.5 text-sm font-bold text-navy-900">
        Concepts ({concepts.length})
      </Text>
      {concepts.length === 0 ? (
        <EmptyState
          title="No concepts published yet"
          description="Concepts for this chapter will appear once added by your teacher or admin."
        />
      ) : (
        concepts.map((c) => (
          <Pressable
            key={c.id}
            onPress={() => navigation.navigate('ConceptDetail', { conceptId: c.id })}
            style={CARD_SHADOW}
            className="mb-3 rounded-2xl border border-slate-200/80 bg-white p-4 active:opacity-85"
          >
            <View className="flex-row items-center justify-between gap-2.5">
              <View className="h-8 w-8 items-center justify-center rounded-xl bg-brand-50">
                <Text className="text-xs font-extrabold text-brand-700">{c.order_index}</Text>
              </View>
              <Text className="flex-1 text-sm font-bold text-navy-900">{c.title}</Text>
              {c.syllabus_status === 'enrichment' ? (
                <StatusPill label="Enrichment" tone="amber" uppercase={false} />
              ) : (
                <ChevronRight color={PERC_COLORS.indigo600} size={18} />
              )}
            </View>
            <Text className="mt-2 text-xs leading-5 text-slate-600" numberOfLines={2}>
              {c.simple_explanation}
            </Text>
          </Pressable>
        ))
      )}

      <Text className="mb-2.5 mt-3 text-sm font-bold text-navy-900">
        Learning Materials & PDFs ({materials.length})
      </Text>
      {materials.length === 0 ? (
        <EmptyState
          title="No extra materials attached"
          description="Teacher-uploaded PDFs, worksheets, and study notes will appear here."
        />
      ) : (
        materials.map((m) => (
          <Pressable
            key={m.id}
            onPress={() => void handleOpenMaterial(m)}
            style={CARD_SHADOW}
            className="mb-2.5 rounded-2xl border border-slate-200/80 bg-white p-4 active:opacity-85"
          >
            <View className="flex-row items-center justify-between gap-2.5">
              <View className="h-9 w-9 items-center justify-center rounded-xl bg-slate-100">
                <FileText color={PERC_COLORS.navy700} size={17} />
              </View>
              <Text className="flex-1 text-sm font-bold text-navy-900">{m.title}</Text>
              <StatusPill label={m.material_type} tone="slate" />
            </View>
            {m.storage_path && !m.signed_url ? (
              <Text className="mt-1.5 text-[11px] text-amber-700">
                Private PDF stored ({m.storage_path}) — signed download activates when Supabase
                Storage is linked.
              </Text>
            ) : null}
            {expandedMaterialId === m.id && m.content_body ? (
              <Text className="mt-2.5 border-t border-slate-100 pt-2.5 text-xs leading-5 text-slate-600">
                {m.content_body}
              </Text>
            ) : null}
          </Pressable>
        ))
      )}
    </ScreenContainer>
  );
}
