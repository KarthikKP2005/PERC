import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useRef, useState } from 'react';
import { Text, View } from 'react-native';
import {
  fetchParentChildProgress,
  type ParentChildDetail,
} from '../../api/client';
import { ParentChildSelector } from '../../components/ParentChildSelector';
import { EmptyState, ErrorState, LoadingState, MetricCard, ScreenContainer } from '../../components/StateViews';
import { useParentChild } from '../../context/ParentChildContext';

export function ParentProgressScreen() {
  const { childrenList, selectedChildId, setSelectedChildId, refreshChildren } = useParentChild();
  const [detail, setDetail] = useState<ParentChildDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const loadForChild = useCallback(async (studentId: string) => {
    setError(null);
    setLoading(true);
    try {
      setDetail(await fetchParentChildProgress(studentId));
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load child progress.');
    } finally {
      setLoading(false);
    }
  }, []);

  const load = useCallback(async () => {
    if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      const resolvedId = await refreshChildren();
      if (!resolvedId) {
        setDetail(null);
        hasLoadedRef.current = true;
        return;
      }
      setDetail(await fetchParentChildProgress(resolvedId));
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load child progress.');
    } finally {
      setLoading(false);
    }
  }, [refreshChildren]);

  const handleSelectChild = (studentId: string) => {
    setSelectedChildId(studentId);
    void loadForChild(studentId);
  };

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  if (loading) return <LoadingState message="Loading academic progress..." />;
  if (error) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!detail) {
    return (
      <ScreenContainer>
        <EmptyState
          title="No linked child found"
          description="Contact your administrator to link your child's student profile."
        />
      </ScreenContainer>
    );
  }

  return (
    <ScreenContainer>
      <ParentChildSelector
        childrenList={childrenList}
        selectedChildId={selectedChildId}
        onSelect={handleSelectChild}
      />
      <Text className="text-xl font-bold text-slate-900">{detail.student_name} — Progress</Text>
      <Text className="mb-4 mt-1 text-xs text-slate-500">
        {detail.class_name ?? 'Active Class'} • Syllabus, Tests, Concepts & Teacher Feedback
      </Text>

      <MetricCard
        label="Chapters Covered & Attendance"
        value={`${detail.completed_chapters_count} / ${detail.total_chapters_count} chapters`}
        hint={`Attendance: ${
          detail.attendance_pct !== null ? `${detail.attendance_pct}%` : 'No logs yet'
        }`}
      />

      <Text className="mb-2 text-sm font-bold text-slate-900">
        Enrolled Subjects ({detail.subject_performance?.length ?? 0})
      </Text>
      {!detail.subject_performance || detail.subject_performance.length === 0 ? (
        <EmptyState
          title="No enrolled subjects yet"
          description="Subject-wise progress appears once subjects are assigned."
        />
      ) : (
        detail.subject_performance.map((sp) => (
          <View key={sp.subject_id} className="mb-2.5 rounded-2xl border border-slate-200 bg-white p-3.5">
            <View className="flex-row items-center justify-between">
              <Text className="text-sm font-semibold text-slate-900">{sp.subject_name}</Text>
              <Text className="text-xs font-bold text-brand-700">
                {sp.accuracy_pct !== null ? `${sp.accuracy_pct}%` : 'No attempts yet'}
              </Text>
            </View>
            <Text className="mt-1 text-xs text-slate-500">
              Mastered {sp.mastered_concepts}/{sp.total_core_concepts} core concepts •{' '}
              {sp.attempted_questions} attempted
            </Text>
          </View>
        ))
      )}

      <View className="mb-3 rounded-2xl border border-emerald-200 bg-emerald-50 p-4">
        <Text className="text-xs font-bold uppercase text-emerald-800">Strong Concepts</Text>
        <Text className="mt-1 text-xs text-slate-800">
          {detail.strong_concepts.length > 0
            ? detail.strong_concepts.join(', ')
            : 'Building mastery (requires ≥5 attempts per concept).'}
        </Text>
      </View>

      <View className="mb-4 rounded-2xl border border-rose-200 bg-rose-50 p-4">
        <Text className="text-xs font-bold uppercase text-rose-800">Weak Concepts</Text>
        <Text className="mt-1 text-xs text-slate-800">
          {detail.weak_concepts.length > 0
            ? detail.weak_concepts.join(', ')
            : 'No weak concepts flagged.'}
        </Text>
      </View>

      <Text className="mb-2 text-sm font-bold text-slate-900">
        Teacher Feedback ({detail.teacher_feedback.length})
      </Text>
      {detail.teacher_feedback.length === 0 ? (
        <EmptyState title="No teacher feedback yet" description="Teacher notes appear here." />
      ) : (
        detail.teacher_feedback.map((fb) => (
          <View key={fb.id} className="mb-2 rounded-2xl border border-slate-200 bg-white p-3.5">
            <Text className="text-xs font-bold text-brand-700">
              {fb.teacher_name ?? 'Teacher'} • {fb.category}
            </Text>
            <Text className="mt-1 text-xs text-slate-700">{fb.feedback_text}</Text>
          </View>
        ))
      )}

      {detail.upcoming_examinations.length > 0 ? (
        <View className="mt-3">
          <Text className="mb-2 text-sm font-bold text-slate-900">Upcoming Examinations</Text>
          {detail.upcoming_examinations.map((ex) => (
            <View key={ex.id} className="mb-2 rounded-xl border border-slate-200 bg-white p-3">
              <Text className="text-xs font-semibold text-slate-900">{ex.title}</Text>
              <Text className="text-[11px] text-slate-500">{ex.event_date}</Text>
            </View>
          ))}
        </View>
      ) : null}
    </ScreenContainer>
  );
}
