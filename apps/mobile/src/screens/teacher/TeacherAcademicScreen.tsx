import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useRef, useState } from 'react';
import { Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import {
  fetchTeacherAcademic,
  toggleConceptTeachingStatus,
  uploadTeacherMaterial,
  type TeacherAcademicBundle,
} from '../../api/client';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';

export function TeacherAcademicScreen() {
  const [bundle, setBundle] = useState<TeacherAcademicBundle | null>(null);
  const [selectedNoteChapterId, setSelectedNoteChapterId] = useState<string>('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [materialTitle, setMaterialTitle] = useState('');
  const [materialBody, setMaterialBody] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async () => {
    if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      const nextBundle = await fetchTeacherAcademic();
      setBundle(nextBundle);
      setSelectedNoteChapterId((prev) =>
        nextBundle.chapters.some((ch) => ch.id === prev) ? prev : nextBundle.chapters[0]?.id ?? '',
      );
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load assigned academic content.');
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  const handleMarkTaught = async (conceptId: string, classId: string, current: boolean | null) => {
    try {
      await toggleConceptTeachingStatus(conceptId, classId, !current);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update teaching status.');
    }
  };

  const handleAddNote = async (chapterId: string) => {
    if (!materialTitle.trim()) {
      setError('Enter a material title before uploading.');
      return;
    }
    setSubmitting(true);
    try {
      await uploadTeacherMaterial({
        chapter_id: chapterId,
        title: materialTitle.trim(),
        material_type: 'note',
        content_body: materialBody.trim() || undefined,
      });
      setMaterialTitle('');
      setMaterialBody('');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to upload material.');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <LoadingState message="Loading assigned syllabus..." />;
  if (error && !bundle) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }

  if (!bundle || bundle.subjects.length === 0) {
    return (
      <ScreenContainer>
        <EmptyState
          title="No assigned subjects yet"
          description="Subjects appear once an admin assigns students to you."
        />
      </ScreenContainer>
    );
  }

  const activeChapter =
    bundle.chapters.find((ch) => ch.id === selectedNoteChapterId) ?? bundle.chapters[0];

  return (
    <ScreenContainer>
      <Text className="text-xl font-bold text-slate-900">Syllabus & Materials</Text>
      <Text className="mb-4 mt-1 text-xs text-slate-500">
        Scoped to your assigned subjects. Marking taught does not auto-mark student mastery.
      </Text>

      {error ? <ErrorState message={error} onRetry={() => void load()} /> : null}

      {bundle.subjects.map((subj) => {
        const subjChapters = bundle.chapters.filter((ch) => ch.subject_id === subj.id);
        return (
          <View key={subj.id} className="mb-5">
            <Text className="mb-2 text-base font-bold text-brand-700">
              {subj.name} ({subj.code})
            </Text>
            {subjChapters.length === 0 ? (
              <EmptyState
                title={`No chapters in ${subj.name} yet`}
                description="Chapters added by your administrator for this subject will appear here."
              />
            ) : (
              subjChapters.map((ch, idx) => {
              const chConcepts = bundle.concepts.filter((c) => c.chapter_id === ch.id);
              const prevUnit = idx > 0 ? subjChapters[idx - 1].unit_name : null;
              const showUnitHeader = Boolean(ch.unit_name) && ch.unit_name !== prevUnit;
              return (
                <View key={ch.id}>
                  {showUnitHeader ? (
                    <View className="mb-2 mt-1 rounded-xl border border-slate-200 bg-slate-100 px-3 py-1.5">
                      <Text className="text-[11px] font-bold uppercase text-slate-700">
                        Unit {ch.unit_number ?? ''}: {ch.unit_name}
                        {ch.unit_marks ? ` • ${ch.unit_marks} marks` : ''}
                      </Text>
                    </View>
                  ) : null}
                  <View className="mb-3 rounded-2xl border border-slate-200 bg-white p-4">
                  <Text className="text-sm font-bold text-slate-900">
                    Ch {ch.chapter_number}: {ch.title}
                  </Text>
                  <View className="mt-3 space-y-2">
                    {chConcepts.map((c) => (
                      <View
                        key={c.id}
                        className="mb-2 flex-row items-center justify-between rounded-xl border border-slate-100 bg-slate-50 p-3"
                      >
                        <View className="flex-1 pr-2">
                          <Text className="text-xs font-semibold text-slate-800">
                            {c.order_index}. {c.title}
                          </Text>
                          {c.syllabus_status === 'enrichment' ? (
                            <Text className="mt-0.5 text-[11px] font-medium text-amber-700">
                              Optional Enrichment
                            </Text>
                          ) : null}
                        </View>
                        <Pressable
                          onPress={() => void handleMarkTaught(c.id, subj.class_id, c.is_taught)}
                          className={`rounded-lg px-3 py-1.5 ${
                            c.is_taught ? 'bg-emerald-600' : 'bg-slate-200'
                          }`}
                        >
                          <Text
                            className={`text-xs font-semibold ${
                              c.is_taught ? 'text-white' : 'text-slate-700'
                            }`}
                          >
                            {c.is_taught ? 'Taught ✓' : 'Mark Taught'}
                          </Text>
                        </Pressable>
                      </View>
                    ))}
                  </View>
                  </View>
                </View>
              );
              })
            )}
          </View>
        );
      })}

      {activeChapter ? (
        <View className="mb-4 rounded-2xl border border-slate-200 bg-white p-4">
          <Text className="text-sm font-bold text-slate-900">
            Add Quick Note to {activeChapter.title}
          </Text>
          {bundle.chapters.length > 1 ? (
            <ScrollView horizontal showsHorizontalScrollIndicator={false} className="mt-2">
              {bundle.chapters.map((ch) => {
                const subj = bundle.subjects.find((s) => s.id === ch.subject_id);
                const selected = activeChapter.id === ch.id;
                return (
                  <Pressable
                    key={ch.id}
                    onPress={() => setSelectedNoteChapterId(ch.id)}
                    className={`mr-2 rounded-full border px-3 py-1 ${
                      selected ? 'border-brand-600 bg-brand-600' : 'border-slate-200 bg-slate-50'
                    }`}
                  >
                    <Text
                      className={`text-[11px] font-semibold ${
                        selected ? 'text-white' : 'text-slate-700'
                      }`}
                    >
                      {subj ? `${subj.code}: ` : ''}Ch {ch.chapter_number}
                    </Text>
                  </Pressable>
                );
              })}
            </ScrollView>
          ) : null}
          <TextInput
            value={materialTitle}
            onChangeText={setMaterialTitle}
            placeholder="Note title"
            className="mt-2 rounded-xl border border-slate-300 px-3 py-2 text-sm"
          />
          <TextInput
            value={materialBody}
            onChangeText={setMaterialBody}
            placeholder="Key explanation or practice prompt"
            multiline
            className="mt-2 rounded-xl border border-slate-300 px-3 py-2 text-sm"
          />
          <Pressable
            disabled={submitting}
            onPress={() => void handleAddNote(activeChapter.id)}
            className="mt-3 items-center rounded-xl bg-brand-600 py-2.5"
          >
            <Text className="text-xs font-semibold text-white">
              {submitting ? 'Uploading...' : 'Publish Note'}
            </Text>
          </Pressable>
        </View>
      ) : null}

      <Text className="mb-2 text-sm font-semibold text-slate-800">
        Uploaded Materials ({bundle.materials.length})
      </Text>
      {bundle.materials.map((m) => (
        <View key={m.id} className="mb-2 rounded-xl border border-slate-200 bg-white p-3">
          <Text className="text-xs font-semibold text-slate-900">{m.title}</Text>
          {m.content_body ? (
            <Text className="mt-1 text-xs text-slate-500">{m.content_body}</Text>
          ) : null}
        </View>
      ))}
    </ScreenContainer>
  );
}
