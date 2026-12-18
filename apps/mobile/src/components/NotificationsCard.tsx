import { Pressable, Text, View } from 'react-native';
import type { NotificationItem } from '../api/client';

function formatNotifLabel(type: string): string {
  if (type.includes('reminder')) return 'Reminder';
  if (type.includes('doubt')) return 'Doubt';
  if (type.includes('intervention')) return 'Alert';
  if (type.includes('report')) return 'Report';
  return 'Update';
}

export function NotificationsCard({
  notifications,
  onMarkRead,
  title = 'Reminders & Notifications',
}: {
  notifications: NotificationItem[];
  onMarkRead: (id: string) => Promise<void>;
  title?: string;
}) {
  const unreadCount = notifications.filter((n) => !n.is_read).length;

  return (
    <View className="mb-4 rounded-2xl border border-slate-200 bg-white p-4">
      <View className="mb-2 flex-row items-center justify-between">
        <Text className="text-sm font-bold text-slate-900">{title}</Text>
        <View
          className={`rounded-full px-2.5 py-0.5 ${
            unreadCount > 0 ? 'bg-brand-600' : 'bg-slate-200'
          }`}
        >
          <Text
            className={`text-[10px] font-bold ${
              unreadCount > 0 ? 'text-white' : 'text-slate-600'
            }`}
          >
            {unreadCount} unread
          </Text>
        </View>
      </View>

      {notifications.length === 0 ? (
        <Text className="text-xs text-slate-500">
          Reminders for exams, revision tasks, doubt replies, and updates will appear here.
        </Text>
      ) : (
        notifications.slice(0, 6).map((item) => (
          <View
            key={item.id}
            className={`mt-2 rounded-xl border p-3 ${
              item.is_read ? 'border-slate-100 bg-slate-50' : 'border-brand-200 bg-brand-50/70'
            }`}
          >
            <View className="flex-row items-center justify-between gap-2">
              <Text className="flex-1 text-xs font-bold text-slate-900">{item.title}</Text>
              <Text className="rounded bg-white px-2 py-0.5 text-[10px] font-semibold uppercase text-brand-700">
                {formatNotifLabel(item.type)}
              </Text>
            </View>
            <Text className="mt-1 text-xs leading-4 text-slate-700">{item.body}</Text>
            {!item.is_read ? (
              <Pressable
                onPress={() => void onMarkRead(item.id)}
                className="mt-2 self-start rounded-lg bg-brand-600 px-2.5 py-1 active:opacity-80"
              >
                <Text className="text-[10px] font-semibold text-white">Mark Read</Text>
              </Pressable>
            ) : null}
          </View>
        ))
      )}
    </View>
  );
}
