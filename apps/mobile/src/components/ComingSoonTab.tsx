import { Text, View } from 'react-native';
import { EmptyState, ScreenContainer } from './StateViews';

export function ComingSoonTab({
  title,
  scheduledDay,
  description,
}: {
  title: string;
  scheduledDay: string;
  description: string;
}) {
  return (
    <ScreenContainer>
      <View className="mb-4 flex-row items-center justify-between">
        <Text className="text-xl font-bold text-slate-900">{title}</Text>
        <View className="rounded-full bg-slate-200 px-3 py-1">
          <Text className="text-xs font-semibold text-slate-700">{scheduledDay}</Text>
        </View>
      </View>
      <EmptyState title={`${title} ready for ${scheduledDay}`} description={description} />
    </ScreenContainer>
  );
}
