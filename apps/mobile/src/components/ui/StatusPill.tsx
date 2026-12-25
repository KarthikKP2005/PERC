import React from 'react';
import { Text, View } from 'react-native';

export type PillTone = 'brand' | 'violet' | 'emerald' | 'amber' | 'rose' | 'slate' | 'navy';

const TONE_MAP: Record<PillTone, { bg: string; text: string }> = {
  brand: { bg: 'bg-brand-100', text: 'text-brand-800' },
  violet: { bg: 'bg-violet-100', text: 'text-violet-700' },
  emerald: { bg: 'bg-emerald-100', text: 'text-emerald-800' },
  amber: { bg: 'bg-amber-100', text: 'text-amber-800' },
  rose: { bg: 'bg-rose-100', text: 'text-rose-800' },
  slate: { bg: 'bg-slate-200/80', text: 'text-slate-700' },
  navy: { bg: 'bg-navy-900', text: 'text-white' },
};

export function StatusPill({
  label,
  tone = 'brand',
  uppercase = true,
}: {
  label: string;
  tone?: PillTone;
  uppercase?: boolean;
}) {
  const style = TONE_MAP[tone];
  return (
    <View className={`rounded-full px-2.5 py-0.5 ${style.bg}`}>
      <Text
        className={`text-[10px] font-bold tracking-wide ${uppercase ? 'uppercase' : ''} ${style.text}`}
      >
        {label}
      </Text>
    </View>
  );
}
