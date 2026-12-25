import { Eye, EyeOff, GraduationCap, Lock, Mail } from 'lucide-react-native';
import { useState } from 'react';
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { GradientCard } from '../../components/ui/GradientCard';
import { useAuth } from '../../context/AuthContext';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';

export function LoginScreen() {
  const { signIn, isConfigured, error: authError } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleLogin = async () => {
    const trimmed = email.trim();
    if (!trimmed || !trimmed.includes('@')) {
      setValidationError('Enter a valid email address.');
      return;
    }
    if (password.length < 6) {
      setValidationError('Password must be at least 6 characters.');
      return;
    }

    setValidationError(null);
    setSubmitting(true);
    try {
      await signIn(trimmed, password);
    } catch (err) {
      setValidationError(err instanceof Error ? err.message : 'Unable to sign in.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <SafeAreaView className="flex-1 bg-surface">
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        className="flex-1"
      >
        <ScrollView
          contentContainerStyle={{ flexGrow: 1, justifyContent: 'center', padding: 20 }}
          keyboardShouldPersistTaps="handled"
        >
          <GradientCard idSuffix="login" borderRadius={28} className="mb-5 p-6">
            <View className="h-12 w-12 items-center justify-center rounded-2xl border border-white/25 bg-white/15">
              <GraduationCap color="#ffffff" size={24} />
            </View>
            <Text className="mt-4 text-xs font-bold uppercase tracking-widest text-violet-200">
              CBSE Class 10 Platform
            </Text>
            <Text className="mt-1 text-3xl font-extrabold tracking-tight text-white">
              PERC Learning
            </Text>
            <Text className="mt-1.5 text-xs leading-5 text-white/80">
              Personalized study guides, adaptive practice, mastery tracking, and guided AI doubt
              support.
            </Text>
          </GradientCard>

          <View
            style={CARD_SHADOW}
            className="rounded-3xl border border-slate-200/80 bg-white p-6"
          >
            <Text className="text-lg font-extrabold text-navy-900">Sign in to continue</Text>
            <Text className="mt-0.5 text-xs text-slate-500">
              Student • Teacher • Parent Mobile Portal
            </Text>

            {!isConfigured ? (
              <View className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-3">
                <Text className="text-xs leading-4 text-amber-800">
                  Supabase is not configured yet. Set EXPO_PUBLIC_SUPABASE_URL and
                  EXPO_PUBLIC_SUPABASE_ANON_KEY in apps/mobile/.env.
                </Text>
              </View>
            ) : null}

            {validationError || authError ? (
              <View className="mt-4 rounded-xl border border-rose-200 bg-rose-50 p-3">
                <Text className="text-xs font-medium text-rose-800">
                  {validationError ?? authError}
                </Text>
              </View>
            ) : null}

            <View className="mt-5">
              <Text className="mb-1.5 text-xs font-bold text-slate-700">Email</Text>
              <View className="flex-row items-center rounded-2xl border border-slate-200 bg-slate-50 px-3.5">
                <Mail color={PERC_COLORS.textMuted} size={17} />
                <TextInput
                  value={email}
                  onChangeText={setEmail}
                  placeholder="student@perc.edu"
                  placeholderTextColor="#94a3b8"
                  autoCapitalize="none"
                  keyboardType="email-address"
                  className="flex-1 px-2.5 py-3.5 text-sm text-slate-900"
                />
              </View>
            </View>

            <View className="mt-4">
              <Text className="mb-1.5 text-xs font-bold text-slate-700">Password</Text>
              <View className="flex-row items-center rounded-2xl border border-slate-200 bg-slate-50 px-3.5">
                <Lock color={PERC_COLORS.textMuted} size={17} />
                <TextInput
                  value={password}
                  onChangeText={setPassword}
                  placeholder="••••••••"
                  placeholderTextColor="#94a3b8"
                  secureTextEntry={!showPassword}
                  className="flex-1 px-2.5 py-3.5 text-sm text-slate-900"
                />
                <Pressable
                  onPress={() => setShowPassword((prev) => !prev)}
                  hitSlop={8}
                  accessibilityLabel={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? (
                    <EyeOff color={PERC_COLORS.textMuted} size={18} />
                  ) : (
                    <Eye color={PERC_COLORS.textMuted} size={18} />
                  )}
                </Pressable>
              </View>
            </View>

            <Pressable
              onPress={() => void handleLogin()}
              disabled={submitting || !isConfigured}
              className={`mt-6 items-center rounded-2xl py-3.5 ${
                submitting || !isConfigured
                  ? 'bg-brand-500/60'
                  : 'bg-brand-600 active:opacity-85'
              }`}
            >
              <Text className="text-sm font-bold text-white">
                {submitting ? 'Signing in...' : 'Sign In'}
              </Text>
            </Pressable>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
