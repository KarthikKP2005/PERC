import { Platform, Vibration } from 'react-native';

/**
 * Lightweight zero-dependency tactile feedback helper.
 * Uses subtle short vibration pulses on Android (safe no-op on web/unsupported).
 * Can be swapped to expo-haptics later without touching callers.
 */
function pulse(durationMs: number | number[]) {
  if (Platform.OS === 'web') return;
  try {
    Vibration.vibrate(durationMs);
  } catch {
    // ignore on devices without vibration permission/hardware
  }
}

export const haptics = {
  /** Subtle click for cards, buttons, FAB, and chips */
  tapLight() {
    pulse(Platform.OS === 'android' ? 12 : 10);
  },
  /** Very crisp tick for selecting a quiz option or tab */
  selection() {
    pulse(Platform.OS === 'android' ? 8 : 6);
  },
  /** Gentle double-tap celebration for correct answers / resolved actions */
  success() {
    pulse(Platform.OS === 'android' ? [0, 14, 45, 18] : 20);
  },
  /** Soft warning tap for wrong answers / validation alerts */
  warning() {
    pulse(Platform.OS === 'android' ? [0, 26, 40, 26] : 30);
  },
};
