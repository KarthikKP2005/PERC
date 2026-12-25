import { useFocusEffect } from '@react-navigation/native';
import { Calendar, ChevronLeft, ChevronRight } from 'lucide-react-native';
import { useCallback, useMemo, useRef, useState } from 'react';
import { Pressable, ScrollView, Text, View } from 'react-native';
import {
  fetchTeacherStudents,
  recordTeacherAttendance,
  type TeacherAssignedStudent,
} from '../../api/client';
import { NotificationBellButton } from '../../components/NotificationBellButton';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import { AppHeader } from '../../components/ui/AppHeader';
import { BottomSheetModal } from '../../components/ui/BottomSheetModal';
import { useTheme } from '../../context/ThemeContext';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';
import { haptics } from '../../utils/haptics';

type AttStatus = 'present' | 'absent' | 'late' | 'excused';

const MONTHS = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
];
const WEEKDAYS = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];

function toIsoDate(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(
    d.getDate(),
  ).padStart(2, '0')}`;
}

function formatDisplayDate(iso: string): string {
  const parts = iso.split('-');
  if (parts.length !== 3) return iso;
  return `${parts[2]}/${parts[1]}/${parts[0]}`;
}

export function TeacherAttendanceScreen() {
  const { colors, isDark } = useTheme();
  const [allocations, setAllocations] = useState<TeacherAssignedStudent[]>([]);
  const [selectedSubjectId, setSelectedSubjectId] = useState<string>('');
  const [attendanceDate, setAttendanceDate] = useState(() => toIsoDate(new Date()));
  const [showCalendar, setShowCalendar] = useState(false);
  const [calYear, setCalYear] = useState(() => new Date().getFullYear());
  const [calMonth, setCalMonth] = useState(() => new Date().getMonth());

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

  const calendarCells = useMemo(() => {
    const firstDay = new Date(calYear, calMonth, 1).getDay();
    const daysInMonth = new Date(calYear, calMonth + 1, 0).getDate();
    const cells: (number | null)[] = [];
    for (let i = 0; i < firstDay; i += 1) cells.push(null);
    for (let d = 1; d <= daysInMonth; d += 1) cells.push(d);
    while (cells.length % 7 !== 0) cells.push(null);
    return cells;
  }, [calMonth, calYear]);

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
      haptics.success();
      setNotice(`Attendance saved for ${formatDisplayDate(attendanceDate)}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save attendance.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState message="Loading class roll call..." />;

  const todayIso = toIsoDate(new Date());

  return (
    <ScreenContainer>
      <AppHeader
        eyebrow="Teacher Workspace"
        title="Attendance"
        subtitle="Record daily attendance for your assigned students."
        rightSlot={<NotificationBellButton />}
      />

      {notice ? (
        <View
          style={{ backgroundColor: colors.emeraldSoft, borderColor: '#10b98155' }}
          className="mb-3 rounded-xl border p-3"
        >
          <Text className="text-xs font-medium text-emerald-500">{notice}</Text>
        </View>
      ) : null}
      {error ? <ErrorState message={error} onRetry={() => void load()} /> : null}

      <View
        style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
        className="mb-4 rounded-2xl border p-4"
      >
        <Text style={{ color: colors.textMuted }} className="mb-1.5 text-xs font-semibold">
          Date (DD/MM/YYYY)
        </Text>
        <Pressable
          onPress={() => {
            haptics.selection();
            const [y, m] = attendanceDate.split('-').map(Number);
            if (y && m) {
              setCalYear(y);
              setCalMonth(m - 1);
            }
            setShowCalendar(true);
          }}
          style={{ backgroundColor: colors.inputBg, borderColor: colors.border }}
          className="flex-row items-center justify-between rounded-xl border px-3.5 py-2.5 active:opacity-80"
        >
          <Text style={{ color: colors.textPrimary }} className="text-sm font-bold">
            {formatDisplayDate(attendanceDate)}
          </Text>
          <Calendar color={colors.accent} size={18} />
        </Pressable>

        {subjectOptions.length > 0 ? (
          <View className="mt-3">
            <Text style={{ color: colors.textMuted }} className="mb-1.5 text-xs font-semibold">
              Subject Scope
            </Text>
            <ScrollView horizontal showsHorizontalScrollIndicator={false}>
              <Pressable
                onPress={() => setSelectedSubjectId('')}
                style={
                  selectedSubjectId === ''
                    ? { backgroundColor: colors.accent, borderColor: colors.accent }
                    : { backgroundColor: colors.cardElevated, borderColor: colors.border }
                }
                className="mr-2 rounded-full border px-3 py-1"
              >
                <Text
                  style={{ color: selectedSubjectId === '' ? '#ffffff' : colors.textSecondary }}
                  className="text-xs font-semibold"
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
                    style={
                      active
                        ? { backgroundColor: colors.accent, borderColor: colors.accent }
                        : { backgroundColor: colors.cardElevated, borderColor: colors.border }
                    }
                    className="mr-2 rounded-full border px-3 py-1"
                  >
                    <Text
                      style={{ color: active ? '#ffffff' : colors.textSecondary }}
                      className="text-xs font-semibold"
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
              style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
              className="mb-3 rounded-2xl border p-4"
            >
              <Text style={{ color: colors.textHeading }} className="text-sm font-bold">
                {st.full_name}
              </Text>
              <View className="mt-2.5 flex-row gap-2">
                {(['present', 'absent', 'late', 'excused'] as const).map((opt) => {
                  const active = statuses[st.student_id] === opt;
                  return (
                    <Pressable
                      key={opt}
                      onPress={() => {
                        haptics.selection();
                        setStatuses((prev) => ({ ...prev, [st.student_id]: opt }));
                      }}
                      style={{
                        backgroundColor: active
                          ? isDark
                            ? PERC_COLORS.indigo500
                            : PERC_COLORS.indigo600
                          : colors.cardElevated,
                      }}
                      className="flex-1 items-center rounded-lg py-2"
                    >
                      <Text
                        style={{ color: active ? '#ffffff' : colors.textSecondary }}
                        className="text-[11px] font-semibold capitalize"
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

      {/* Interactive Month-Grid Calendar Bottom Sheet */}
      <BottomSheetModal visible={showCalendar} onClose={() => setShowCalendar(false)}>
        <View className="mb-3 flex-row items-center justify-between">
          <Pressable
            onPress={() => {
              if (calMonth === 0) {
                setCalMonth(11);
                setCalYear((y) => y - 1);
              } else {
                setCalMonth((m) => m - 1);
              }
            }}
            style={{ backgroundColor: colors.cardElevated }}
            className="h-9 w-9 items-center justify-center rounded-full"
          >
            <ChevronLeft color={colors.textHeading} size={18} />
          </Pressable>
          <Text style={{ color: colors.textHeading }} className="text-base font-extrabold">
            {MONTHS[calMonth]} {calYear}
          </Text>
          <Pressable
            onPress={() => {
              if (calMonth === 11) {
                setCalMonth(0);
                setCalYear((y) => y + 1);
              } else {
                setCalMonth((m) => m + 1);
              }
            }}
            style={{ backgroundColor: colors.cardElevated }}
            className="h-9 w-9 items-center justify-center rounded-full"
          >
            <ChevronRight color={colors.textHeading} size={18} />
          </Pressable>
        </View>

        <View className="mb-1.5 flex-row">
          {WEEKDAYS.map((wd) => (
            <Text
              key={wd}
              style={{ color: colors.textMuted }}
              className="flex-1 text-center text-[11px] font-bold"
            >
              {wd}
            </Text>
          ))}
        </View>

        <View className="flex-row flex-wrap">
          {calendarCells.map((day, idx) => {
            if (day === null) {
              return <View key={`empty-${idx}`} style={{ width: '14.28%', height: 42 }} />;
            }
            const iso = `${calYear}-${String(calMonth + 1).padStart(2, '0')}-${String(
              day,
            ).padStart(2, '0')}`;
            const isSelected = iso === attendanceDate;
            const isToday = iso === todayIso;
            return (
              <View
                key={iso}
                style={{ width: '14.28%', height: 42 }}
                className="items-center justify-center"
              >
                <Pressable
                  onPress={() => {
                    haptics.selection();
                    setAttendanceDate(iso);
                    setShowCalendar(false);
                  }}
                  style={
                    isSelected
                      ? { backgroundColor: colors.accent }
                      : isToday
                      ? { borderColor: colors.accent, borderWidth: 1 }
                      : undefined
                  }
                  className="h-9 w-9 items-center justify-center rounded-full"
                >
                  <Text
                    style={{
                      color: isSelected
                        ? '#ffffff'
                        : isToday
                        ? colors.accent
                        : colors.textPrimary,
                    }}
                    className="text-xs font-bold"
                  >
                    {day}
                  </Text>
                </Pressable>
              </View>
            );
          })}
        </View>

        <Pressable
          onPress={() => {
            haptics.selection();
            setAttendanceDate(todayIso);
            setShowCalendar(false);
          }}
          style={{ backgroundColor: colors.accentSoft }}
          className="mt-3 items-center rounded-xl py-2.5"
        >
          <Text style={{ color: colors.accent }} className="text-xs font-bold">
            Jump to Today ({formatDisplayDate(todayIso)})
          </Text>
        </Pressable>
      </BottomSheetModal>
    </ScreenContainer>
  );
}
