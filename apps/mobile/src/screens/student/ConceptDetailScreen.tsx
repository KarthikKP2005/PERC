import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useCallback, useEffect, useState } from 'react';
import { Linking, Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import {
  createStudentDoubt,
  fetchStudentConceptDetail,
  fetchStudentDoubts,
  markStudentDoubtRead,
  sendStudentDoubtMessage,
  type ConceptFormula,
  type StudentConceptDetail,
  type StudentMaterialItem,
  type TopicDoubtItem,
} from '../../api/client';
import { ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import { TopicDoubtThreadCard } from '../../components/TopicDoubtThreadCard';
import type { LearnStackParamList } from '../../navigation/LearnStackNavigator';

type Props = NativeStackScreenProps<LearnStackParamList, 'ConceptDetail'>;
type StudyTab = 'learn' | 'examples' | 'formulas' | 'revision' | 'doubts';

export function ConceptDetailScreen({ route, navigation }: Props) {
  const { conceptId } = route.params;
  const [detail, setDetail] = useState<StudentConceptDetail | null>(null);
  const [doubts, setDoubts] = useState<TopicDoubtItem[]>([]);
  const [doubtText, setDoubtText] = useState('');
  const [replyDrafts, setReplyDrafts] = useState<Record<string, string>>({});
  const [doubtSubmitting, setDoubtSubmitting] = useState(false);
  const [doubtNotice, setDoubtNotice] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<StudyTab>('learn');
  const [expandedMaterialId, setExpandedMaterialId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [res, doubtRows] = await Promise.all([
        fetchStudentConceptDetail(conceptId),
        fetchStudentDoubts(conceptId),
      ]);
      setDetail(res);
      setDoubts(doubtRows);
      setActiveTab('learn');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load concept.');
    } finally {
      setLoading(false);
    }
  }, [conceptId]);

  const handleSubmitDoubt = async () => {
    if (doubtText.trim().length < 3) {
      setDoubtNotice('Enter at least 3 characters describing your doubt.');
      return;
    }
    setDoubtSubmitting(true);
    setDoubtNotice(null);
    try {
      const created = await createStudentDoubt({
        concept_id: conceptId,
        doubt_text: doubtText.trim(),
      });
      setDoubts((prev) => [created, ...prev]);
      setDoubtText('');
      setDoubtNotice('Doubt submitted! Your teacher has been notified.');
    } catch (err) {
      setDoubtNotice(err instanceof Error ? err.message : 'Unable to submit doubt.');
    } finally {
      setDoubtSubmitting(false);
    }
  };

  const handleSendFollowUp = async (doubtId: string) => {
    const draft = (replyDrafts[doubtId] ?? '').trim();
    if (!draft) {
      setDoubtNotice('Enter a follow-up message before sending.');
      return;
    }
    setDoubtSubmitting(true);
    setDoubtNotice(null);
    try {
      const updated = await sendStudentDoubtMessage(doubtId, draft);
      setDoubts((prev) => prev.map((d) => (d.id === doubtId ? updated : d)));
      setReplyDrafts((prev) => ({ ...prev, [doubtId]: '' }));
      setDoubtNotice('Follow-up sent to your teacher.');
    } catch (err) {
      setDoubtNotice(err instanceof Error ? err.message : 'Unable to send follow-up.');
    } finally {
      setDoubtSubmitting(false);
    }
  };

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingState message="Loading concept study material..." />;
  if (error) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!detail) return null;

  const { concept, subject_name, chapter_number, chapter_title, previous_concept_id, next_concept_id, materials } =
    detail;

  const handleOpenMaterial = async (m: StudentMaterialItem) => {
    if (m.signed_url) {
      await Linking.openURL(m.signed_url);
      return;
    }
    if (m.material_type === 'video_link' && m.content_body?.startsWith('http')) {
      await Linking.openURL(m.content_body);
      return;
    }
    setExpandedMaterialId((prev) => (prev === m.id ? null : m.id));
  };

  const tabs: { key: StudyTab; label: string }[] = [
    { key: 'learn', label: 'Study Guide' },
    { key: 'examples', label: `Examples (${concept.examples.length})` },
    { key: 'formulas', label: 'Formulas' },
    { key: 'revision', label: 'Revision' },
    { key: 'doubts', label: `Doubts (${doubts.length})` },
  ];

  const importantPoints = concept.important_points ?? [];
  const revisionBullets = concept.quick_revision_bullets ?? [];
  const commonMistakes = concept.common_mistakes ?? [];
  const examPrep = concept.exam_preparation ?? [];

  const renderExamplesSection = () =>
    concept.examples.length === 0 ? (
      <View className="mb-3 rounded-2xl border border-dashed border-slate-300 bg-white p-5">
        <Text className="text-center text-xs text-slate-500">
          No worked examples added for this concept yet.
        </Text>
      </View>
    ) : (
      <View>
        {concept.examples.map((ex, idx) => (
          <View key={idx} className="mb-3 rounded-2xl border border-slate-200 bg-white p-4">
            <Text className="text-xs font-bold uppercase text-brand-600">
              Example {idx + 1} {ex.title ? `• ${ex.title}` : ''}
            </Text>
            <Text className="mt-1.5 text-sm font-semibold text-slate-900">{ex.problem}</Text>
            {ex.steps && ex.steps.length > 0 ? (
              <View className="mt-3 space-y-1.5">
                {ex.steps.map((step, sIdx) => (
                  <View key={sIdx} className="mb-1 flex-row">
                    <Text className="mr-2 text-xs font-bold text-slate-400">{sIdx + 1}.</Text>
                    <Text className="flex-1 text-xs leading-5 text-slate-700">{step}</Text>
                  </View>
                ))}
              </View>
            ) : null}
            <View className="mt-3 rounded-xl bg-emerald-50 p-3">
              <Text className="text-xs font-semibold text-emerald-800">
                Answer: {ex.solution}
              </Text>
            </View>
          </View>
        ))}
      </View>
    );

  const renderFormulasSection = () =>
    concept.formulas_definitions.length === 0 ? (
      <View className="mb-3 rounded-2xl border border-dashed border-slate-300 bg-white p-5">
        <Text className="text-center text-xs text-slate-500">
          No formulas or definitions recorded yet.
        </Text>
      </View>
    ) : (
      <View>
        {concept.formulas_definitions.map((item, idx) => {
          const obj: ConceptFormula =
            typeof item === 'string'
              ? { label: `Key Point ${idx + 1}`, expression: item }
              : item;
          return (
            <View key={idx} className="mb-3 rounded-2xl border border-slate-200 bg-white p-4">
              <Text className="text-xs font-bold uppercase text-brand-700">
                {obj.kind ? `${obj.kind} • ` : ''}
                {obj.label}
              </Text>
              <Text className="mt-1.5 rounded-lg bg-slate-50 p-2.5 font-mono text-xs font-semibold text-slate-900">
                {obj.expression}
              </Text>
              {obj.notes ? (
                <Text className="mt-1.5 text-xs leading-5 text-slate-600">{obj.notes}</Text>
              ) : null}
            </View>
          );
        })}
      </View>
    );

  const renderBulletCard = (
    title: string,
    items: string[],
    containerClass: string,
    titleClass: string,
    bulletChar = '•',
  ) =>
    items.length === 0 ? null : (
      <View className={`mb-3 rounded-2xl border p-4 ${containerClass}`}>
        <Text className={`text-xs font-bold uppercase ${titleClass}`}>{title}</Text>
        <View className="mt-2 space-y-1.5">
          {items.map((pt, idx) => (
            <View key={idx} className="mb-1 flex-row">
              <Text className={`mr-2 text-xs font-bold ${titleClass}`}>{bulletChar}</Text>
              <Text className="flex-1 text-xs leading-5 text-slate-800">{pt}</Text>
            </View>
          ))}
        </View>
      </View>
    );

  return (
    <ScreenContainer>
      <View className="mb-3">
        <Text className="text-xs font-semibold uppercase text-brand-600">
          {subject_name} • Ch {chapter_number}: {chapter_title}
        </Text>
        <Text className="mt-1 text-xl font-bold text-slate-900">
          {concept.order_index}. {concept.title}
        </Text>
        {concept.syllabus_status === 'enrichment' ? (
          <View className="mt-2 self-start rounded-full bg-amber-100 px-3 py-1">
            <Text className="text-xs font-semibold text-amber-800">
              Optional Enrichment (Outside Core CBSE Board Exam)
            </Text>
          </View>
        ) : null}
      </View>

      {/* Study Mode Switcher */}
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        className="mb-4 rounded-xl bg-slate-200/70 p-1"
      >
        {tabs.map((tab) => (
          <Pressable
            key={tab.key}
            onPress={() => setActiveTab(tab.key)}
            className={`mr-1 rounded-lg px-3 py-2 ${
              activeTab === tab.key ? 'bg-white' : ''
            }`}
          >
            <Text
              className={`text-xs font-semibold ${
                activeTab === tab.key ? 'text-brand-700' : 'text-slate-600'
              }`}
            >
              {tab.label}
            </Text>
          </Pressable>
        ))}
      </ScrollView>

      {activeTab === 'learn' ? (
        <View>
          <View className="mb-3 rounded-2xl border border-brand-100 bg-brand-50 p-4">
            <Text className="text-xs font-bold uppercase text-brand-700">Simple Explanation</Text>
            <Text className="mt-1.5 text-sm leading-6 text-slate-800">
              {concept.simple_explanation}
            </Text>
          </View>

          <View className="mb-3 rounded-2xl border border-slate-200 bg-white p-4">
            <Text className="text-xs font-bold uppercase text-slate-500">
              Detailed Explanation
            </Text>
            <Text className="mt-1.5 text-sm leading-6 text-slate-700">
              {concept.detailed_explanation}
            </Text>
          </View>

          {renderBulletCard(
            'Important Points',
            importantPoints,
            'border-sky-200 bg-sky-50',
            'text-sky-800',
          )}

          {concept.examples.length > 0 ? (
            <View className="mt-1">
              <Text className="mb-2 text-xs font-bold uppercase text-slate-600">
                Worked Examples ({concept.examples.length})
              </Text>
              {renderExamplesSection()}
            </View>
          ) : null}

          {concept.formulas_definitions.length > 0 ? (
            <View className="mt-1">
              <Text className="mb-2 text-xs font-bold uppercase text-slate-600">
                Formulas & Definitions ({concept.formulas_definitions.length})
              </Text>
              {renderFormulasSection()}
            </View>
          ) : null}

          {renderBulletCard(
            'Common Mistakes to Avoid',
            commonMistakes,
            'border-rose-200 bg-rose-50',
            'text-rose-800',
            '!',
          )}

          {revisionBullets.length > 0 ? (
            renderBulletCard(
              'Quick Revision Notes',
              revisionBullets,
              'border-amber-200 bg-amber-50',
              'text-amber-800',
            )
          ) : (
            <View className="mb-3 rounded-2xl border border-amber-200 bg-amber-50 p-4">
              <Text className="text-xs font-bold uppercase text-amber-800">
                Quick Revision Notes
              </Text>
              <Text className="mt-2 text-sm leading-6 text-slate-800">
                {concept.quick_revision_notes || 'No quick revision notes added yet.'}
              </Text>
            </View>
          )}

          {renderBulletCard(
            'CBSE Exam Preparation',
            examPrep,
            'border-emerald-200 bg-emerald-50',
            'text-emerald-800',
          )}
        </View>
      ) : null}

      {activeTab === 'examples' ? renderExamplesSection() : null}

      {activeTab === 'formulas' ? renderFormulasSection() : null}

      {activeTab === 'revision' ? (
        <View>
          {renderBulletCard(
            'Important Points',
            importantPoints,
            'border-sky-200 bg-sky-50',
            'text-sky-800',
          )}
          {revisionBullets.length > 0 ? (
            renderBulletCard(
              'Quick Revision Notes',
              revisionBullets,
              'border-amber-200 bg-amber-50',
              'text-amber-800',
            )
          ) : (
            <View className="mb-3 rounded-2xl border border-amber-200 bg-amber-50 p-4">
              <Text className="text-xs font-bold uppercase text-amber-800">
                Quick Revision Notes
              </Text>
              <Text className="mt-2 text-sm leading-6 text-slate-800">
                {concept.quick_revision_notes || 'No quick revision notes added yet.'}
              </Text>
            </View>
          )}
          {renderBulletCard(
            'Common Mistakes to Avoid',
            commonMistakes,
            'border-rose-200 bg-rose-50',
            'text-rose-800',
            '!',
          )}
          {renderBulletCard(
            'CBSE Exam Preparation',
            examPrep,
            'border-emerald-200 bg-emerald-50',
            'text-emerald-800',
          )}
        </View>
      ) : null}

      {activeTab === 'doubts' ? (
        <View className="mb-3 space-y-3">
          <View className="rounded-2xl border border-slate-200 bg-white p-4">
            <Text className="text-xs font-bold uppercase text-brand-700">
              Ask a Doubt on {concept.title}
            </Text>
            <TextInput
              value={doubtText}
              onChangeText={setDoubtText}
              placeholder="Mention the exact step or concept you need cleared..."
              multiline
              className="mt-2 rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900"
            />
            {doubtNotice ? (
              <Text className="mt-2 text-xs text-brand-700">{doubtNotice}</Text>
            ) : null}
            <Pressable
              disabled={doubtSubmitting}
              onPress={() => void handleSubmitDoubt()}
              className={`mt-3 items-center rounded-xl py-2.5 ${
                doubtSubmitting ? 'bg-brand-500/60' : 'bg-brand-600 active:opacity-80'
              }`}
            >
              <Text className="text-xs font-semibold text-white">
                {doubtSubmitting ? 'Sending...' : 'Ask Teacher'}
              </Text>
            </Pressable>
          </View>

          {doubts.length === 0 ? (
            <View className="rounded-2xl border border-slate-200 bg-white p-4">
              <Text className="text-center text-xs text-slate-500">
                No doubts posted on this topic yet.
              </Text>
            </View>
          ) : (
            doubts.map((d) => (
              <TopicDoubtThreadCard
                key={d.id}
                doubt={d}
                viewerRole="student"
                draftText={replyDrafts[d.id] ?? ''}
                onChangeDraft={(txt) => setReplyDrafts((prev) => ({ ...prev, [d.id]: txt }))}
                onSendMessage={() => void handleSendFollowUp(d.id)}
                submitting={doubtSubmitting}
                onMarkRead={() => {
                  void markStudentDoubtRead(d.id).then((upd) =>
                    setDoubts((prev) => prev.map((x) => (x.id === d.id ? upd : x))),
                  );
                }}
              />
            ))
          )}
        </View>
      ) : null}

      {materials.length > 0 ? (
        <View className="mt-2 mb-4">
          <Text className="mb-2 text-xs font-bold uppercase text-slate-500">
            Concept Materials
          </Text>
          {materials.map((m) => (
            <Pressable
              key={m.id}
              onPress={() => void handleOpenMaterial(m)}
              className="mb-2 rounded-xl border border-slate-200 bg-white p-3 active:opacity-80"
            >
              <View className="flex-row items-center justify-between">
                <Text className="flex-1 text-xs font-semibold text-slate-900">{m.title}</Text>
                <Text className="text-[10px] font-semibold uppercase text-slate-500">
                  {m.material_type}
                </Text>
              </View>
              {m.storage_path && !m.signed_url ? (
                <Text className="mt-1 text-[11px] text-amber-700">
                  Private file ({m.storage_path}) — signed link activates when Supabase Storage is configured.
                </Text>
              ) : null}
              {expandedMaterialId === m.id && m.content_body ? (
                <Text className="mt-2 border-t border-slate-100 pt-2 text-xs text-slate-600">
                  {m.content_body}
                </Text>
              ) : null}
            </Pressable>
          ))}
        </View>
      ) : null}

      <Pressable
        onPress={() => {
          const parentNav = navigation.getParent();
          parentNav?.navigate('Home', {
            screen: 'AIDoubtSession',
            params: {
              chapterId: concept.chapter_id,
              conceptId: concept.id,
              topicTitle: concept.title,
            },
          });
        }}
        className="mt-2 items-center rounded-xl bg-slate-900 py-3 active:opacity-80"
      >
        <Text className="text-xs font-semibold text-white">
          Ask PERC AI Tutor About This Concept
        </Text>
      </Pressable>

      <Pressable
        onPress={() => {
          const parentNav = navigation.getParent();
          parentNav?.navigate('Practice', {
            screen: 'PracticeSession',
            params: {
              conceptId: concept.id,
              conceptTitle: concept.title,
              difficulty: 'all',
            },
          });
        }}
        className="mt-2 items-center rounded-xl border border-brand-600 bg-brand-50 py-3 active:opacity-80"
      >
        <Text className="text-xs font-semibold text-brand-700">
          Practice Questions for This Concept →
        </Text>
      </Pressable>

      {/* Concept Navigation Footer */}
      <View className="mt-4 flex-row justify-between gap-3">
        <Pressable
          disabled={!previous_concept_id}
          onPress={() => {
            if (previous_concept_id) {
              navigation.replace('ConceptDetail', { conceptId: previous_concept_id });
            }
          }}
          className={`flex-1 items-center rounded-xl border py-3 ${
            previous_concept_id
              ? 'border-slate-300 bg-white active:opacity-80'
              : 'border-slate-200 bg-slate-100 opacity-50'
          }`}
        >
          <Text className="text-xs font-semibold text-slate-800">← Previous</Text>
        </Pressable>

        {next_concept_id ? (
          <Pressable
            onPress={() => navigation.replace('ConceptDetail', { conceptId: next_concept_id })}
            className="flex-1 items-center rounded-xl bg-brand-600 py-3 active:opacity-80"
          >
            <Text className="text-xs font-semibold text-white">Next Concept →</Text>
          </Pressable>
        ) : (
          <Pressable
            onPress={() => navigation.goBack()}
            className="flex-1 items-center rounded-xl bg-emerald-600 py-3 active:opacity-80"
          >
            <Text className="text-xs font-semibold text-white">Finish Chapter ✓</Text>
          </Pressable>
        )}
      </View>
    </ScreenContainer>
  );
}
