import React from 'react';
import { ActivityIndicator, Pressable, ScrollView, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

export function ScreenContainer({ children }: { children: React.ReactNode }) {
  return (
    <SafeAreaView className="flex-1 bg-slate-50" edges={['top']}>
      <ScrollView className="flex-1 px-4 pt-4" contentContainerStyle={{ paddingBottom: 32 }}>
        {children}
      </ScrollView>
    </SafeAreaView>
  );
}

export function MetricCard({
  label,
  value,
  hint,
}: {
  label: string;
  value: string;
  hint?: string;
}) {
  return (
    <View className="mb-3 rounded-2xl border border-slate-200 bg-white p-4">
      <Text className="text-xs font-medium text-slate-500">{label}</Text>
      <Text className="mt-1 text-2xl font-bold text-slate-900">{value}</Text>
      {hint ? <Text className="mt-1 text-xs text-slate-400">{hint}</Text> : null}
    </View>
  );
}

export function LoadingState({ message = 'Loading...' }: { message?: string }) {
  return (
    <View className="flex-1 items-center justify-center bg-slate-50 p-6">
      <ActivityIndicator size="large" color="#2952e3" />
      <Text className="mt-3 text-sm font-medium text-slate-600">{message}</Text>
    </View>
  );
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <View className="items-center rounded-2xl border border-dashed border-slate-300 bg-white p-6">
      <Text className="text-center text-sm font-semibold text-slate-800">{title}</Text>
      <Text className="mt-1 text-center text-xs text-slate-500">{description}</Text>
    </View>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <View className="items-center rounded-2xl border border-rose-200 bg-rose-50 p-5">
      <Text className="text-center text-sm font-medium text-rose-800">{message}</Text>
      {onRetry ? (
        <Pressable
          onPress={onRetry}
          className="mt-3 rounded-xl bg-rose-600 px-4 py-2 active:opacity-80"
        >
          <Text className="text-xs font-semibold text-white">Retry</Text>
        </Pressable>
      ) : null}
    </View>
  );
}
