import { useCallback, useEffect, useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';
import {
  fetchTeacherStudents,
  recordTeacherAttendance,
  type TeacherAssignedStudent,
} from '../../api/client';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';

type AttStatus = 'present' | 'absent' | 'late' | 'excused';

export function TeacherAttendanceScreen() {
  const [students, setStudents] = useState<TeacherAssignedStudent[]>([]);
  const [attendanceDate, setAttendanceDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [statuses, setStatuses] = useState<Record<string, AttStatus>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await fetchTeacherStudents();
      // Deduplicate by student_id for daily roll call
      const unique = Array.from(new Map(list.map((s) => [s.student_id, s])).values());
      setStudents(unique);
      const init: Record<string, AttStatus> = {};
      unique.forEach((s) => {
        init[s.student_id] = 'present';
      });
      setStatuses(init);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load students.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSave = async () => {
    if (students.length === 0) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      await recordTeacherAttendance({
        attendance_date: attendanceDate,
        subject_id: students[0]?.subject_id ?? null,
        records: students.map((s) => ({
          student_id: s.student_id,
          status: statuses[s.student_id] ?? 'present',
        })),
      });
      setNotice(`Attendance saved for ${attendanceDate}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save attendance.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState message="Loading class roll call..." />;

  return (
    <ScreenContainer>
      <Text className="text-xl font-bold text-slate-900">Attendance</Text>
      <Text className="mb-4 mt-1 text-xs text-slate-500">
        Record daily attendance for your assigned students.
      </Text>

      {notice ? (
        <View className="mb-3 rounded-xl border border-emerald-200 bg-emerald-50 p-3">
          <Text className="text-xs font-medium text-emerald-800">{notice}</Text>
        </View>
      ) : null}
      {error ? <ErrorState message={error} onRetry={() => void load()} /> : null}

      <View className="mb-4 rounded-2xl border border-slate-200 bg-white p-4">
        <Text className="mb-1 text-xs font-semibold text-slate-600">Date (YYYY-MM-DD)</Text>
        <TextInput
          value={attendanceDate}
          onChangeText={setAttendanceDate}
          className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
        />
      </View>

      {students.length === 0 ? (
        <EmptyState
          title="No assigned students"
          description="Assigned students will appear here for attendance logging."
        />
      ) : (
        <>
          {students.map((st) => (
            <View
              key={st.student_id}
              className="mb-3 rounded-2xl border border-slate-200 bg-white p-4"
            >
              <Text className="text-sm font-bold text-slate-900">{st.full_name}</Text>
              <View className="mt-2.5 flex-row gap-2">
                {(['present', 'absent', 'late', 'excused'] as const).map((opt) => {
                  const active = statuses[st.student_id] === opt;
                  return (
                    <Pressable
                      key={opt}
                      onPress={() =>
                        setStatuses((prev) => ({ ...prev, [st.student_id]: opt }))
                      }
                      className={`flex-1 items-center rounded-lg py-2 ${
                        active ? 'bg-brand-600' : 'bg-slate-100'
                      }`}
                    >
                      <Text
                        className={`text-[11px] font-semibold capitalize ${
                          active ? 'text-white' : 'text-slate-700'
                        }`}
                      >
                        {opt}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>
            </View>
          ))}

          <Pressable
            disabled={saving}
            onPress={() => void handleSave()}
            className="mt-2 items-center rounded-xl bg-brand-600 py-3.5 active:opacity-85"
          >
            <Text className="text-sm font-semibold text-white">
              {saving ? 'Saving...' : 'Save Attendance'}
            </Text>
          </Pressable>
        </>
      )}
    </ScreenContainer>
  );
}
