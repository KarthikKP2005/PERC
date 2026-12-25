export const PERC_COLORS = {
  navy900: '#0f1b3d',
  navy800: '#172554',
  navy700: '#1e326b',
  indigo600: '#4640d4',
  indigo500: '#5b5ce6',
  violet600: '#6d28d9',
  violet500: '#7c3aed',
  violet100: '#ede9fe',
  violet50: '#f5f3ff',
  brand50: '#f2f1ff',
  brand100: '#e5e3ff',
  brand200: '#ccc8ff',
  surface: '#f6f7fb',
  card: '#ffffff',
  border: '#e5e7f0',
  textPrimary: '#0f172a',
  textSecondary: '#475569',
  textMuted: '#64748b',
  emerald600: '#059669',
  emerald50: '#ecfdf5',
  amber600: '#d97706',
  amber50: '#fffbeb',
  rose600: '#e11d48',
  rose50: '#fff1f2',
} as const;

export interface PercThemeColors {
  surface: string;
  card: string;
  cardElevated: string;
  headerBg: string;
  tabBarBg: string;
  inputBg: string;
  border: string;
  borderSubtle: string;
  textPrimary: string;
  textHeading: string;
  textSecondary: string;
  textMuted: string;
  accent: string;
  accentSoft: string;
  violet: string;
  violetSoft: string;
  emeraldSoft: string;
  amberSoft: string;
  roseSoft: string;
  skeleton: string;
}

export const PERC_LIGHT_THEME: PercThemeColors = {
  surface: PERC_COLORS.surface,
  card: '#ffffff',
  cardElevated: '#f8fafc',
  headerBg: '#ffffff',
  tabBarBg: '#ffffff',
  inputBg: '#f8fafc',
  border: '#e5e7f0',
  borderSubtle: '#f1f5f9',
  textPrimary: '#0f172a',
  textHeading: PERC_COLORS.navy900,
  textSecondary: '#475569',
  textMuted: '#64748b',
  accent: PERC_COLORS.indigo600,
  accentSoft: PERC_COLORS.brand50,
  violet: PERC_COLORS.violet600,
  violetSoft: PERC_COLORS.violet50,
  emeraldSoft: PERC_COLORS.emerald50,
  amberSoft: PERC_COLORS.amber50,
  roseSoft: PERC_COLORS.rose50,
  skeleton: '#e2e8f0',
};

export const PERC_DARK_THEME: PercThemeColors = {
  surface: '#0b1120',
  card: '#131d36',
  cardElevated: '#1a2744',
  headerBg: '#0f172a',
  tabBarBg: '#0f172a',
  inputBg: '#0f172a',
  border: '#243252',
  borderSubtle: '#1e2b47',
  textPrimary: '#f1f5f9',
  textHeading: '#f8fafc',
  textSecondary: '#cbd5e1',
  textMuted: '#94a3b8',
  accent: '#818cf8',
  accentSoft: '#1e2552',
  violet: '#a78bfa',
  violetSoft: '#271e4a',
  emeraldSoft: '#0c2b26',
  amberSoft: '#2f220c',
  roseSoft: '#351423',
  skeleton: '#1e2b47',
};

export const CARD_SHADOW = {
  shadowColor: '#0f1b3d',
  shadowOffset: { width: 0, height: 4 },
  shadowOpacity: 0.06,
  shadowRadius: 12,
  elevation: 2,
} as const;

export const ELEVATED_SHADOW = {
  shadowColor: '#1e1b4b',
  shadowOffset: { width: 0, height: 8 },
  shadowOpacity: 0.16,
  shadowRadius: 16,
  elevation: 6,
} as const;

export const TAB_BAR_HEIGHT = 64;
