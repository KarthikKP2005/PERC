import { useState } from 'react';
import { KeyboardAvoidingView, Platform, Pressable, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useAuth } from '../../context/AuthContext';

export function LoginScreen() {
  const { signIn, isConfigured, error: authError } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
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
    <SafeAreaView className="flex-1 bg-slate-50">
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        className="flex-1 justify-center px-6"
      >
        <View className="rounded-3xl border border-slate-200 bg-white p-6">
          <Text className="text-2xl font-bold text-slate-900">PERC Learning</Text>
          <Text className="mt-1 text-xs text-slate-500">
            Student • Teacher • Parent Mobile Portal
          </Text>

          {!isConfigured ? (
            <View className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-3">
              <Text className="text-xs text-amber-800">
                Supabase is not configured yet. Set EXPO_PUBLIC_SUPABASE_URL and
                EXPO_PUBLIC_SUPABASE_ANON_KEY in apps/mobile/.env.
              </Text>
            </View>
          ) : null}

          {validationError || authError ? (
            <View className="mt-4 rounded-xl border border-rose-200 bg-rose-50 p-3">
              <Text className="text-xs text-rose-700">{validationError ?? authError}</Text>
            </View>
          ) : null}

          <View className="mt-5">
            <Text className="mb-1.5 text-xs font-semibold text-slate-700">Email</Text>
            <TextInput
              value={email}
              onChangeText={setEmail}
              placeholder="student@perc.edu"
              autoCapitalize="none"
              keyboardType="email-address"
              className="rounded-xl border border-slate-300 bg-white px-3.5 py-3 text-sm text-slate-900"
            />
          </View>

          <View className="mt-4">
            <Text className="mb-1.5 text-xs font-semibold text-slate-700">Password</Text>
            <TextInput
              value={password}
              onChangeText={setPassword}
              placeholder="••••••••"
              secureTextEntry
              className="rounded-xl border border-slate-300 bg-white px-3.5 py-3 text-sm text-slate-900"
            />
          </View>

          <Pressable
            onPress={() => void handleLogin()}
            disabled={submitting || !isConfigured}
            className={`mt-6 items-center rounded-xl py-3.5 ${
              submitting || !isConfigured ? 'bg-brand-500/60' : 'bg-brand-600 active:opacity-85'
            }`}
          >
            <Text className="text-sm font-semibold text-white">
              {submitting ? 'Signing in...' : 'Sign In'}
            </Text>
          </Pressable>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
