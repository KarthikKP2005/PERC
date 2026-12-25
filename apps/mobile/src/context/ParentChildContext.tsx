import { createContext, useCallback, useContext, useState, type ReactNode } from 'react';
import { fetchParentOverview, type LinkedChildSummary } from '../api/client';

interface ParentChildContextValue {
  childrenList: LinkedChildSummary[];
  selectedChildId: string | null;
  setSelectedChildId: (id: string) => void;
  refreshChildren: () => Promise<string | null>;
}

const ParentChildContext = createContext<ParentChildContextValue | null>(null);

export function ParentChildProvider({ children }: { children: ReactNode }) {
  const [childrenList, setChildrenList] = useState<LinkedChildSummary[]>([]);
  const [selectedChildId, setSelectedChildIdState] = useState<string | null>(null);

  const setSelectedChildId = useCallback((id: string) => {
    setSelectedChildIdState(id);
  }, []);

  const refreshChildren = useCallback(async (): Promise<string | null> => {
    const overview = await fetchParentOverview();
    const list = overview.children ?? [];
    setChildrenList(list);
    if (list.length === 0) {
      setSelectedChildIdState(null);
      return null;
    }
    let resolvedId = list[0].student_id;
    setSelectedChildIdState((prev) => {
      if (prev && list.some((c) => c.student_id === prev)) {
        resolvedId = prev;
        return prev;
      }
      return list[0].student_id;
    });
    return resolvedId;
  }, []);

  return (
    <ParentChildContext.Provider
      value={{
        childrenList,
        selectedChildId,
        setSelectedChildId,
        refreshChildren,
      }}
    >
      {children}
    </ParentChildContext.Provider>
  );
}

export function useParentChild(): ParentChildContextValue {
  const ctx = useContext(ParentChildContext);
  if (!ctx) {
    throw new Error('useParentChild must be used inside ParentChildProvider.');
  }
  return ctx;
}
