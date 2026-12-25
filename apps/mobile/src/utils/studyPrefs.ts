import AsyncStorage from '@react-native-async-storage/async-storage';

export const DEFAULT_BOARD_EXAM_DATE = '2027-02-15'; // Editable CBSE Class 10 target date

const boardDateKey = (userId: string) => `perc_board_exam_date_v1:${userId}`;
const studyDaysKey = (userId: string) => `perc_study_days_v1:${userId}`;

function toLocalDateStr(d: Date): string {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

export function isValidIsoDate(val: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(val.trim())) return false;
  const parsed = new Date(`${val.trim()}T00:00:00`);
  return !Number.isNaN(parsed.getTime());
}

export async function getBoardExamDate(userId: string): Promise<string> {
  try {
    const stored = await AsyncStorage.getItem(boardDateKey(userId));
    if (stored && isValidIsoDate(stored)) return stored;
  } catch {
    // ignore storage errors
  }
  return DEFAULT_BOARD_EXAM_DATE;
}

export async function setBoardExamDate(userId: string, isoDate: string): Promise<string> {
  const clean = isoDate.trim();
  if (!isValidIsoDate(clean)) return DEFAULT_BOARD_EXAM_DATE;
  try {
    await AsyncStorage.setItem(boardDateKey(userId), clean);
  } catch {
    // ignore storage errors
  }
  return clean;
}

export function daysUntilDate(isoDate: string): number {
  const target = new Date(`${isoDate}T00:00:00`);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const diffMs = target.getTime() - today.getTime();
  return Math.max(0, Math.ceil(diffMs / (1000 * 60 * 60 * 24)));
}

async function getStoredStudyDays(userId: string): Promise<string[]> {
  try {
    const raw = await AsyncStorage.getItem(studyDaysKey(userId));
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.filter((x) => typeof x === 'string') : [];
  } catch {
    return [];
  }
}

export async function recordStudyActivityToday(userId?: string | null): Promise<void> {
  if (!userId) return;
  try {
    const existing = new Set(await getStoredStudyDays(userId));
    existing.add(toLocalDateStr(new Date()));
    const sorted = Array.from(existing).sort().slice(-120);
    await AsyncStorage.setItem(studyDaysKey(userId), JSON.stringify(sorted));
  } catch {
    // ignore storage errors
  }
}

/**
 * Computes consecutive daily streak using ONLY real recorded timestamps
 * (backend test history submission dates + locally recorded practice activity days).
 */
export async function computeStudyStreak(
  userId: string,
  submittedTimestamps: (string | null | undefined)[] = [],
): Promise<number> {
  const daySet = new Set(await getStoredStudyDays(userId));
  for (const ts of submittedTimestamps) {
    if (!ts) continue;
    const d = new Date(ts);
    if (!Number.isNaN(d.getTime())) daySet.add(toLocalDateStr(d));
  }
  if (daySet.size === 0) return 0;

  const cursor = new Date();
  cursor.setHours(0, 0, 0, 0);
  const todayStr = toLocalDateStr(cursor);
  const yesterday = new Date(cursor);
  yesterday.setDate(yesterday.getDate() - 1);
  const yesterdayStr = toLocalDateStr(yesterday);

  // Streak stays alive if student practiced today OR yesterday
  if (!daySet.has(todayStr) && !daySet.has(yesterdayStr)) return 0;
  if (!daySet.has(todayStr)) cursor.setDate(cursor.getDate() - 1);

  let streak = 0;
  while (daySet.has(toLocalDateStr(cursor))) {
    streak += 1;
    cursor.setDate(cursor.getDate() - 1);
  }
  return streak;
}
