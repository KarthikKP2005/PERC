import React from 'react';
import { Pressable, SafeAreaView, Text, View } from 'react-native';

interface ErrorBoundaryState {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  ErrorBoundaryState
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false, message: '' };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      message: error?.message || 'An unexpected error occurred in the app.',
    };
  }

  componentDidCatch(error: Error) {
    if (__DEV__) {
      console.error('PERC ErrorBoundary caught:', error);
    }
  }

  handleReset = () => {
    this.setState({ hasError: false, message: '' });
  };

  render() {
    if (this.state.hasError) {
      return (
        <SafeAreaView className="flex-1 bg-slate-50">
          <View className="flex-1 items-center justify-center p-6">
            <View className="w-full max-w-sm rounded-2xl border border-rose-200 bg-white p-6">
              <Text className="text-lg font-bold text-slate-900">Something went wrong</Text>
              <Text className="mt-2 text-xs leading-5 text-slate-600">
                {this.state.message}
              </Text>
              <Pressable
                onPress={this.handleReset}
                className="mt-5 items-center rounded-xl bg-brand-600 px-4 py-3 active:opacity-85"
              >
                <Text className="text-xs font-semibold text-white">Try Again</Text>
              </Pressable>
            </View>
          </View>
        </SafeAreaView>
      );
    }

    return this.props.children;
  }
}
