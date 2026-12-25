import { Bell, CheckCheck, ChevronRight } from 'lucide-react-native';
import { Pressable, Text, View } from 'react-native';
import type { NotificationItem } from '../api/client';
import { useTheme } from '../context/ThemeContext';
import { CARD_SHADOW, PERC_COLORS } from '../theme/tokens';
import { StatusPill } from './ui/StatusPill';

function formatNotifLabel(type: string): string {
  if (type.includes('doubt')) return 'Doubt';
  if (type.includes('exam')) return 'Exam';
  if (type.includes('revision')) return 'Revision';
  if (type.includes('reminder')) return 'Reminder';
  if (type.includes('intervention')) return 'Alert';
  if (type.includes('feedback')) return 'Feedback';
  if (type.includes('report')) return 'Report';
  return 'Update';
}

export function NotificationsCard({
  notifications,
  onMarkRead,
  onViewAll,
  title = 'Reminders & Notifications',
}: {
  notifications: NotificationItem[];
  onMarkRead: (id: string) => Promise<void>;
  onViewAll?: () => void;
  title?: string;
}) {
  const { colors } = useTheme();
  const unreadCount = notifications.filter((n) => !n.is_read).length;

  return (
    <View
      style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
      className="mb-4 rounded-2xl border p-4"
    >
      <View className="mb-2.5 flex-row items-center justify-between gap-2">
        <View className="flex-row items-center gap-2">
          <View
            style={{ backgroundColor: colors.accentSoft }}
            className="h-8 w-8 items-center justify-center rounded-xl"
          >
            <Bell color={colors.accent} size={16} />
          </View>
          <Text style={{ color: colors.textHeading }} className="text-sm font-bold">
            {title}
          </Text>
        </View>
        <StatusPill
          label={`${unreadCount} unread`}
          tone={unreadCount > 0 ? 'violet' : 'slate'}
          uppercase={false}
        />
      </View>

      {notifications.length === 0 ? (
        <Text style={{ color: colors.textMuted }} className="text-xs leading-5">
          Reminders for exams, revision tasks, doubt replies, and updates will appear here.
        </Text>
      ) : (
        notifications.slice(0, 4).map((item) => (
          <View
            key={item.id}
            style={{
              backgroundColor: item.is_read ? colors.cardElevated : colors.accentSoft,
              borderColor: item.is_read ? colors.borderSubtle : colors.accent,
            }}
            className="mt-2 rounded-xl border p-3"
          >
            <View className="flex-row items-center justify-between gap-2">
              <View className="flex-1 flex-row items-center gap-1.5">
                {!item.is_read ? <View className="h-1.5 w-1.5 rounded-full bg-violet-500" /> : null}
                <Text
                  style={{ color: colors.textHeading }}
                  className="flex-1 text-xs font-bold"
                  numberOfLines={1}
                >
                  {item.title}
                </Text>
              </View>
              <Text
                style={{ backgroundColor: colors.card, color: colors.accent }}
                className="rounded-full px-2 py-0.5 text-[10px] font-bold uppercase"
              >
                {formatNotifLabel(item.type)}
              </Text>
            </View>
            <Text
              style={{ color: colors.textSecondary }}
              className="mt-1 text-xs leading-4"
              numberOfLines={2}
            >
              {item.body}
            </Text>
            {!item.is_read ? (
              <Pressable
                onPress={() => void onMarkRead(item.id)}
                className="mt-2 flex-row items-center gap-1 self-start rounded-lg bg-brand-600 px-2.5 py-1 active:opacity-80"
              >
                <CheckCheck color="#ffffff" size={11} />
                <Text className="text-[10px] font-bold text-white">Mark Read</Text>
              </Pressable>
            ) : null}
          </View>
        ))
      )}

      {onViewAll ? (
        <Pressable
          onPress={onViewAll}
          style={{ backgroundColor: colors.accentSoft, borderColor: colors.border }}
          className="mt-3 flex-row items-center justify-center gap-1 rounded-xl border py-2.5 active:opacity-80"
        >
          <Text style={{ color: colors.accent }} className="text-xs font-bold">
            Open Notification Centre{notifications.length > 4 ? ` (${notifications.length})` : ''}
          </Text>
          <ChevronRight color={colors.accent} size={14} />
        </Pressable>
      ) : null}
    </View>
  );
}
