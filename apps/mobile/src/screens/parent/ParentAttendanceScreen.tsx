import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useRef, useState } from 'react';
import { Text, View } from 'react-native';
import {
  fetchParentChildAttendance,
  type ParentAttendanceSummary,
} from '../../api/client';
import { ParentChildSelector } from '../../components/ParentChildSelector';
import { EmptyState, ErrorState, LoadingState, MetricCard, ScreenContainer } from '../../components/StateViews';
import { useParentChild } from '../../context/ParentChildContext';

export function ParentAttendanceScreen() {
  const { childrenList, selectedChildId, setSelectedChildId, refreshChildren } = useParentChild();
  const [summary, setSummary] = useState<ParentAttendanceSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const loadForChild = useCallback(async (studentId: string) => {
    setError(null);
    setLoading(true);
    try {
      setSummary(await fetchParentChildAttendance(studentId));
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load attendance.');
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
        setSummary(null);
        hasLoadedRef.current = true;
        return;
      }
      setSummary(await fetchParentChildAttendance(resolvedId));
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load attendance.');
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

  if (loading) return <LoadingState message="Loading attendance history..." />;
  if (error) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!summary) {
    return (
      <ScreenContainer>
        <EmptyState
          title="No linked child found"
          description="Contact your administrator to link your child's profile."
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
      <Text className="text-xl font-bold text-slate-900">{summary.student_name} — Attendance</Text>
      <Text className="mb-4 mt-1 text-xs text-slate-500">
        Present: {summary.present_days} • Absent: {summary.absent_days} • Late: {summary.late_days}
      </Text>

      <MetricCard
        label="Overall Attendance Rate"
        value={summary.attendance_pct !== null ? `${summary.attendance_pct}%` : 'No logs yet'}
        hint={`${summary.total_days} recorded session(s)`}
      />

      {summary.records.length === 0 ? (
        <EmptyState
          title="No attendance records yet"
          description="Daily attendance marked by teachers will appear here."
        />
      ) : (
        summary.records.map((rec) => (
          <View
            key={rec.id}
            className="mb-2 flex-row items-center justify-between rounded-xl border border-slate-200 bg-white p-3.5"
          >
            <View>
              <Text className="text-xs font-bold text-slate-900">{rec.attendance_date}</Text>
              {rec.remarks ? <Text className="text-[11px] text-slate-500">{rec.remarks}</Text> : null}
            </View>
            <View className="rounded-full bg-slate-100 px-3 py-1">
              <Text className="text-xs font-semibold uppercase text-slate-800">{rec.status}</Text>
            </View>
          </View>
        ))
      )}
    </ScreenContainer>
  );
}
