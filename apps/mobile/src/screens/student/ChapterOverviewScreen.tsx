import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useCallback, useEffect, useState } from 'react';
import { Linking, Pressable, Text, View } from 'react-native';
import {
  fetchStudentChapterDetail,
  type StudentChapterDetail,
  type StudentMaterialItem,
} from '../../api/client';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import type { LearnStackParamList } from '../../navigation/LearnStackNavigator';

type Props = NativeStackScreenProps<LearnStackParamList, 'ChapterOverview'>;

export function ChapterOverviewScreen({ route, navigation }: Props) {
  const { chapterId } = route.params;
  const [detail, setDetail] = useState<StudentChapterDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [lockedMessage, setLockedMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [expandedMaterialId, setExpandedMaterialId] = useState<string | null>(null);
  const [showChapterRevision, setShowChapterRevision] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    setLockedMessage(null);
    try {
      setDetail(await fetchStudentChapterDetail(chapterId));
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Unable to load chapter details.';
      if (msg.toLowerCase().includes('locked')) {
        setLockedMessage(msg);
      } else {
        setError(msg);
      }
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
  if (lockedMessage) {
    return (
      <ScreenContainer>
        <View className="rounded-2xl border border-amber-200 bg-amber-50 p-5">
          <Text className="text-xs font-bold uppercase text-amber-800">Chapter Locked</Text>
          <Text className="mt-1 text-base font-bold text-slate-900">
            Progression Gate Active
          </Text>
          <Text className="mt-2 text-xs leading-5 text-slate-700">{lockedMessage}</Text>
          <Text className="mt-2 text-xs text-amber-900">
            Complete and pass the previous chapter assessment with at least 80% marks to unlock
            this chapter.
          </Text>
          <Pressable
            onPress={() => navigation.goBack()}
            className="mt-4 self-start rounded-xl bg-slate-900 px-4 py-2.5 active:opacity-85"
          >
            <Text className="text-xs font-semibold text-white">← Back to Chapters</Text>
          </Pressable>
        </View>
      </ScreenContainer>
    );
  }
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

  return (
    <ScreenContainer>
      <View className="mb-4 rounded-2xl border border-brand-100 bg-brand-50 p-4">
        <Text className="text-xs font-semibold uppercase text-brand-700">
          {subject_name} • Chapter {chapter.chapter_number}
        </Text>
        {chapter.unit_name ? (
          <Text className="mt-0.5 text-[11px] font-semibold text-brand-800">
            Unit {chapter.unit_number ?? ''}: {chapter.unit_name}
            {chapter.unit_marks ? ` (${chapter.unit_marks} marks)` : ''}
          </Text>
        ) : null}
        <Text className="mt-1 text-xl font-bold text-slate-900">{chapter.title}</Text>
        <Text className="mt-2 text-xs leading-5 text-slate-700">{chapter.glimpse}</Text>

        {mastery ? (
          <View className="mt-3 rounded-xl border border-slate-200 bg-white p-3">
            <View className="flex-row items-center justify-between gap-2">
              <Text className="text-xs font-bold text-slate-900">
                Chapter Mastery Status
              </Text>
              <Text
                className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                  mastery.is_passed
                    ? 'bg-emerald-100 text-emerald-800'
                    : 'bg-amber-100 text-amber-800'
                }`}
              >
                {mastery.is_passed ? 'Passed' : `Needs ≥${threshold}%`}
              </Text>
            </View>
            <Text className="mt-1 text-xs text-slate-600">
              Best Score: {mastery.best_mastery_pct ?? 0}% • Attempts:{' '}
              {mastery.total_attempts ?? 0}
              {mastery.latest_mastery_pct !== null && mastery.latest_mastery_pct !== undefined
                ? ` • Latest: ${mastery.latest_mastery_pct}%`
                : ''}
            </Text>
          </View>
        ) : null}

        <View className="mt-3 flex-row flex-wrap gap-2">
          <Pressable
            onPress={() => {
              const parentNav = navigation.getParent();
              parentNav?.navigate('Practice', {
                screen: 'WeeklyTestRunner',
                params: { chapterId: chapter.id },
              });
            }}
            className="rounded-xl bg-emerald-700 px-3.5 py-2 active:opacity-85"
          >
            <Text className="text-xs font-semibold text-white">
              {mastery?.total_attempts && !mastery.is_passed
                ? 'Retake Chapter Assessment →'
                : 'Take Chapter Assessment →'}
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
            className="rounded-xl bg-brand-600 px-3.5 py-2 active:opacity-85"
          >
            <Text className="text-xs font-semibold text-white">
              Ask AI Tutor →
            </Text>
          </Pressable>
        </View>
      </View>

      {chapter.learning_objectives.length > 0 ? (
        <View className="mb-4 rounded-2xl border border-slate-200 bg-white p-4">
          <Text className="mb-2 text-sm font-bold text-slate-900">Learning Objectives</Text>
          {chapter.learning_objectives.map((obj, idx) => (
            <View key={idx} className="mb-1.5 flex-row">
              <Text className="mr-2 text-xs font-bold text-brand-600">•</Text>
              <Text className="flex-1 text-xs leading-5 text-slate-700">{obj}</Text>
            </View>
          ))}
        </View>
      ) : null}

      {concepts.some((c) => c.quick_revision_notes.trim().length > 0) ? (
        <View className="mb-4 rounded-2xl border border-amber-200 bg-amber-50 p-4">
          <Pressable
            onPress={() => setShowChapterRevision((prev) => !prev)}
            className="flex-row items-center justify-between"
          >
            <Text className="text-sm font-bold text-amber-900">
              Chapter Quick Revision Notes
            </Text>
            <Text className="text-xs font-semibold text-amber-800">
              {showChapterRevision ? 'Hide' : 'Show'}
            </Text>
          </Pressable>
          {showChapterRevision ? (
            <View className="mt-3 border-t border-amber-200/70 pt-3">
              {concepts
                .filter((c) => c.quick_revision_notes.trim().length > 0)
                .map((c) => (
                  <View key={c.id} className="mb-2.5">
                    <Text className="text-xs font-bold text-slate-900">
                      {c.order_index}. {c.title}
                    </Text>
                    <Text className="mt-0.5 text-xs leading-5 text-slate-700">
                      {c.quick_revision_notes}
                    </Text>
                  </View>
                ))}
            </View>
          ) : null}
        </View>
      ) : null}

      <Text className="mb-2 text-sm font-bold text-slate-900">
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
            className="mb-3 rounded-2xl border border-slate-200 bg-white p-4 active:opacity-80"
          >
            <View className="flex-row items-center justify-between gap-2">
              <Text className="flex-1 text-sm font-bold text-slate-900">
                {c.order_index}. {c.title}
              </Text>
              {c.syllabus_status === 'enrichment' ? (
                <View className="rounded-full bg-amber-100 px-2.5 py-0.5">
                  <Text className="text-[10px] font-semibold text-amber-800">Enrichment</Text>
                </View>
              ) : (
                <Text className="text-xs font-semibold text-brand-600">Study →</Text>
              )}
            </View>
            <Text className="mt-1.5 text-xs leading-5 text-slate-600" numberOfLines={2}>
              {c.simple_explanation}
            </Text>
          </Pressable>
        ))
      )}

      <Text className="mb-2 mt-3 text-sm font-bold text-slate-900">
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
            className="mb-2.5 rounded-2xl border border-slate-200 bg-white p-4 active:opacity-80"
          >
            <View className="flex-row items-center justify-between">
              <Text className="flex-1 text-sm font-semibold text-slate-900">{m.title}</Text>
              <View className="rounded bg-slate-100 px-2 py-0.5">
                <Text className="text-[10px] font-semibold uppercase text-slate-600">
                  {m.material_type}
                </Text>
              </View>
            </View>
            {m.storage_path && !m.signed_url ? (
              <Text className="mt-1 text-[11px] text-amber-700">
                Private PDF stored ({m.storage_path}) — signed download activates when Supabase Storage is linked.
              </Text>
            ) : null}
            {expandedMaterialId === m.id && m.content_body ? (
              <Text className="mt-2 border-t border-slate-100 pt-2 text-xs leading-5 text-slate-600">
                {m.content_body}
              </Text>
            ) : null}
          </Pressable>
        ))
      )}
    </ScreenContainer>
  );
}
