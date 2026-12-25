import AsyncStorage from '@react-native-async-storage/async-storage';
import type { TopicDoubtItem } from '../api/client';

/**
 * WhatsApp-style offline message retention options (in days).
 * 0 = Off (keep offline copies until manually cleared).
 */
export type RetentionDays = 1 | 7 | 30 | 90 | 0;

export const RETENTION_OPTIONS: { days: RetentionDays; label: string; shortLabel: string }[] = [
  { days: 1, label: '24 hours', shortLabel: '24h' },
  { days: 7, label: '7 days', shortLabel: '7d' },
  { days: 30, label: '30 days', shortLabel: '30d' },
  { days: 90, label: '90 days', shortLabel: '90d' },
  { days: 0, label: 'Off (keep until cleared)', shortLabel: 'Off' },
];

export const DEFAULT_RETENTION_DAYS: RetentionDays = 7;

export interface OfflineDoubtRecord extends TopicDoubtItem {
  cached_at: string;
  is_offline_copy?: boolean;
}

const doubtsKey = (userId: string) => `perc_offline_doubts_v1:${userId}`;
const retentionKey = (userId: string) => `perc_offline_retention_days_v1:${userId}`;

export function formatRetentionLabel(days: RetentionDays): string {
  return RETENTION_OPTIONS.find((o) => o.days === days)?.label ?? '7 days';
}

export async function getRetentionDays(userId: string): Promise<RetentionDays> {
  try {
    const raw = await AsyncStorage.getItem(retentionKey(userId));
    if (raw === null) return DEFAULT_RETENTION_DAYS;
    const parsed = Number(raw);
    if ([0, 1, 7, 30, 90].includes(parsed)) return parsed as RetentionDays;
  } catch {
    // ignore storage errors
  }
  return DEFAULT_RETENTION_DAYS;
}

export async function setRetentionDays(userId: string, days: RetentionDays): Promise<void> {
  try {
    await AsyncStorage.setItem(retentionKey(userId), String(days));
    // Immediately prune existing offline messages to match the new timer
    const existing = await readRawOfflineDoubts(userId);
    const pruned = pruneByRetention(existing, days);
    await AsyncStorage.setItem(doubtsKey(userId), JSON.stringify(pruned));
  } catch {
    // ignore storage errors
  }
}

function doubtSortTs(d: OfflineDoubtRecord): number {
  return (
    Date.parse(d.resolved_at || '') ||
    Date.parse(d.answered_at || '') ||
    Date.parse(d.created_at || '') ||
    Date.parse(d.cached_at || '') ||
    0
  );
}

function pruneByRetention(
  items: OfflineDoubtRecord[],
  retentionDays: RetentionDays,
): OfflineDoubtRecord[] {
  if (retentionDays === 0) return items;
  const maxAgeMs = retentionDays * 24 * 60 * 60 * 1000;
  const cutoffMs = Date.now() - maxAgeMs;

  const out: OfflineDoubtRecord[] = [];
  for (const item of items) {
    const prunedMessages = (item.messages ?? []).filter((m) => {
      const ts = Date.parse(m.created_at || item.cached_at);
      return Number.isNaN(ts) || ts >= cutoffMs;
    });
    const latestTs = Math.max(
      Date.parse(item.cached_at) || 0,
      doubtSortTs(item),
      ...prunedMessages.map((m) => Date.parse(m.created_at) || 0),
    );
    if (latestTs > 0 && latestTs < cutoffMs) continue;
    out.push({
      ...item,
      messages: prunedMessages,
    });
  }
  return out;
}

async function readRawOfflineDoubts(userId: string): Promise<OfflineDoubtRecord[]> {
  try {
    const raw = await AsyncStorage.getItem(doubtsKey(userId));
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export async function getOfflineDoubts(userId: string): Promise<OfflineDoubtRecord[]> {
  const [days, existing] = await Promise.all([
    getRetentionDays(userId),
    readRawOfflineDoubts(userId),
  ]);
  const pruned = pruneByRetention(existing, days);
  if (pruned.length !== existing.length) {
    try {
      await AsyncStorage.setItem(doubtsKey(userId), JSON.stringify(pruned));
    } catch {
      // ignore storage errors
    }
  }
  return pruned.sort((a, b) => doubtSortTs(b) - doubtSortTs(a));
}

/**
 * Syncs fresh server doubts into offline storage and returns the merged list
 * (active server threads + retained offline copies that expired/deleted on server).
 */
export async function syncAndMergeDoubts(
  userId: string,
  serverDoubts: TopicDoubtItem[],
): Promise<OfflineDoubtRecord[]> {
  const [days, existing] = await Promise.all([
    getRetentionDays(userId),
    readRawOfflineDoubts(userId),
  ]);
  const nowIso = new Date().toISOString();
  const byId = new Map<string, OfflineDoubtRecord>();

  for (const prev of pruneByRetention(existing, days)) {
    byId.set(prev.id, { ...prev, is_offline_copy: true });
  }
  for (const fresh of serverDoubts) {
    byId.set(fresh.id, {
      ...fresh,
      cached_at: nowIso,
      is_offline_copy: false,
    });
  }

  const merged = pruneByRetention(Array.from(byId.values()), days).sort(
    (a, b) => doubtSortTs(b) - doubtSortTs(a),
  );
  try {
    await AsyncStorage.setItem(doubtsKey(userId), JSON.stringify(merged));
  } catch {
    // ignore storage errors
  }
  return merged;
}

export async function cacheSingleDoubt(
  userId: string,
  doubt: TopicDoubtItem,
): Promise<void> {
  const [days, existing] = await Promise.all([
    getRetentionDays(userId),
    readRawOfflineDoubts(userId),
  ]);
  const nowIso = new Date().toISOString();
  const next = existing.filter((d) => d.id !== doubt.id);
  next.unshift({ ...doubt, cached_at: nowIso, is_offline_copy: false });
  const pruned = pruneByRetention(next, days);
  try {
    await AsyncStorage.setItem(doubtsKey(userId), JSON.stringify(pruned));
  } catch {
    // ignore storage errors
  }
}

export async function getOfflineDoubtById(
  userId: string,
  doubtId: string,
): Promise<OfflineDoubtRecord | null> {
  const list = await getOfflineDoubts(userId);
  return list.find((d) => d.id === doubtId) ?? null;
}

export async function removeOfflineDoubtById(
  userId: string,
  doubtId: string,
): Promise<void> {
  try {
    const existing = await readRawOfflineDoubts(userId);
    const next = existing.filter((d) => d.id !== doubtId);
    await AsyncStorage.setItem(doubtsKey(userId), JSON.stringify(next));
  } catch {
    // ignore storage errors
  }
}

export async function clearOfflineDoubts(userId: string): Promise<void> {
  try {
    await AsyncStorage.removeItem(doubtsKey(userId));
  } catch {
    // ignore storage errors
  }
}
