import { Pressable, ScrollView, Text, View } from 'react-native';
import type { LinkedChildSummary } from '../api/client';

export function ParentChildSelector({
  childrenList,
  selectedChildId,
  onSelect,
}: {
  childrenList: LinkedChildSummary[];
  selectedChildId: string | null;
  onSelect: (studentId: string) => void;
}) {
  if (childrenList.length <= 1) return null;

  return (
    <View className="mb-3">
      <Text className="mb-1.5 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
        Select Child
      </Text>
      <ScrollView horizontal showsHorizontalScrollIndicator={false}>
        <View className="flex-row gap-2">
          {childrenList.map((child) => {
            const active = child.student_id === selectedChildId;
            return (
              <Pressable
                key={child.student_id}
                onPress={() => onSelect(child.student_id)}
                className={`rounded-full border px-3.5 py-1.5 ${
                  active
                    ? 'border-brand-600 bg-brand-600'
                    : 'border-slate-300 bg-white'
                }`}
              >
                <Text
                  className={`text-xs font-semibold ${
                    active ? 'text-white' : 'text-slate-700'
                  }`}
                >
                  {child.full_name}
                </Text>
              </Pressable>
            );
          })}
        </View>
      </ScrollView>
    </View>
  );
}
