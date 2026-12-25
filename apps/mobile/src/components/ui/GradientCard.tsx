import React from 'react';
import { StyleSheet, View, type StyleProp, type ViewStyle } from 'react-native';
import Svg, { Defs, LinearGradient, Rect, Stop } from 'react-native-svg';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';

interface GradientCardProps {
  children: React.ReactNode;
  colors?: [string, string, ...string[]];
  borderRadius?: number;
  className?: string;
  style?: StyleProp<ViewStyle>;
  idSuffix?: string;
}

export function GradientCard({
  children,
  colors = [PERC_COLORS.navy900, PERC_COLORS.indigo600, PERC_COLORS.violet600],
  borderRadius = 24,
  className = '',
  style,
  idSuffix = 'hero',
}: GradientCardProps) {
  const gradId = `perc-grad-${idSuffix}`;
  return (
    <View
      style={[
        {
          borderRadius,
          overflow: 'hidden',
          position: 'relative',
        },
        CARD_SHADOW,
        style,
      ]}
      className={className}
    >
      <View style={StyleSheet.absoluteFill} pointerEvents="none">
        <Svg width="100%" height="100%" preserveAspectRatio="none">
          <Defs>
            <LinearGradient id={gradId} x1="0%" y1="0%" x2="100%" y2="100%">
              {colors.map((c, idx) => (
                <Stop
                  key={`${gradId}-${idx}`}
                  offset={`${Math.round((idx / Math.max(1, colors.length - 1)) * 100)}%`}
                  stopColor={c}
                />
              ))}
            </LinearGradient>
          </Defs>
          <Rect x="0" y="0" width="100%" height="100%" fill={`url(#${gradId})`} />
        </Svg>
      </View>
      <View>{children}</View>
    </View>
  );
}
