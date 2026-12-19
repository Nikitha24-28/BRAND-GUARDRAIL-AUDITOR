import { createContext, useContext, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type { Advertiser } from "../api/types";

interface AdvertiserContextValue {
  advertisers: Advertiser[];
  selectedId: number | "";
  setSelectedId: (id: number) => void;
  loading: boolean;
}

const AdvertiserContext = createContext<AdvertiserContextValue>({
  advertisers: [],
  selectedId: "",
  setSelectedId: () => {},
  loading: true,
});

const STORAGE_KEY = "bga_selected_advertiser_id";

export function AdvertiserProvider({ children }: { children: React.ReactNode }) {
  const [advertisers, setAdvertisers] = useState<Advertiser[]>([]);
  const [selectedId, setSelectedIdState] = useState<number | "">("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiClient
      .listAdvertisers()
      .then((list) => {
        setAdvertisers(list);
        const saved = Number(localStorage.getItem(STORAGE_KEY));
        if (saved && list.some((a) => a.id === saved)) {
          setSelectedIdState(saved);
        } else if (list.length > 0) {
          setSelectedIdState(list[0].id);
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  function setSelectedId(id: number) {
    setSelectedIdState(id);
    localStorage.setItem(STORAGE_KEY, String(id));
  }

  return (
    <AdvertiserContext.Provider value={{ advertisers, selectedId, setSelectedId, loading }}>
      {children}
    </AdvertiserContext.Provider>
  );
}

export function useAdvertiser() {
  return useContext(AdvertiserContext);
}
