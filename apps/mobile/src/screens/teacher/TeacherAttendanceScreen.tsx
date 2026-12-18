import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useRef, useState } from 'react';
import { Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import {
  fetchTeacherStudents,
  recordTeacherAttendance,
  type TeacherAssignedStudent,
} from '../../api/client';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';

type AttStatus = 'present' | 'absent' | 'late' | 'excused';

export function TeacherAttendanceScreen() {
  const [allocations, setAllocations] = useState<TeacherAssignedStudent[]>([]);
  const [selectedSubjectId, setSelectedSubjectId] = useState<string>('');
  const [attendanceDate, setAttendanceDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [statuses, setStatuses] = useState<Record<string, AttStatus>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async () => {
    if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      const list = await fetchTeacherStudents();
      setAllocations(list);
      setStatuses((prev) => {
        const next: Record<string, AttStatus> = { ...prev };
        list.forEach((s) => {
          if (!next[s.student_id]) next[s.student_id] = 'present';
        });
        return next;
      });
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load students.');
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  const subjectOptions = Array.from(
    new Map(allocations.map((a) => [a.subject_id, { id: a.subject_id, name: a.subject_name }])).values(),
  );
  const scopedAllocations = selectedSubjectId
    ? allocations.filter((a) => a.subject_id === selectedSubjectId)
    : allocations;
  const students = Array.from(new Map(scopedAllocations.map((s) => [s.student_id, s])).values());

  const handleSave = async () => {
    if (students.length === 0) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      await recordTeacherAttendance({
        attendance_date: attendanceDate,
        subject_id: selectedSubjectId || null,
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
        {subjectOptions.length > 0 ? (
          <View className="mt-3">
            <Text className="mb-1.5 text-xs font-semibold text-slate-600">Subject Scope</Text>
            <ScrollView horizontal showsHorizontalScrollIndicator={false}>
              <Pressable
                onPress={() => setSelectedSubjectId('')}
                className={`mr-2 rounded-full border px-3 py-1 ${
                  selectedSubjectId === '' ? 'border-brand-600 bg-brand-600' : 'border-slate-200 bg-slate-50'
                }`}
              >
                <Text
                  className={`text-xs font-semibold ${
                    selectedSubjectId === '' ? 'text-white' : 'text-slate-700'
                  }`}
                >
                  All Assigned Students
                </Text>
              </Pressable>
              {subjectOptions.map((subj) => {
                const active = selectedSubjectId === subj.id;
                return (
                  <Pressable
                    key={subj.id}
                    onPress={() => setSelectedSubjectId(subj.id)}
                    className={`mr-2 rounded-full border px-3 py-1 ${
                      active ? 'border-brand-600 bg-brand-600' : 'border-slate-200 bg-slate-50'
                    }`}
                  >
                    <Text
                      className={`text-xs font-semibold ${active ? 'text-white' : 'text-slate-700'}`}
                    >
                      {subj.name}
                    </Text>
                  </Pressable>
                );
              })}
            </ScrollView>
          </View>
        ) : null}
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
