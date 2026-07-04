"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { getClientToken } from "./cookies";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8001";

export type MarginUpdateEvent = {
  event: string;
  [key: string]: unknown;
};

export function useMarginUpdates() {
  const queryClient = useQueryClient();
  const [connected, setConnected] = useState(false);
  const [lastEvent, setLastEvent] = useState<MarginUpdateEvent | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    const token = getClientToken();
    if (!token) return;

    const ws = new WebSocket(`${WS_URL}/ws/margin-updates?token=${encodeURIComponent(token)}`);
    wsRef.current = ws;

    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onmessage = (msg) => {
      try {
        const data = JSON.parse(msg.data) as MarginUpdateEvent;
        setLastEvent(data);
        queryClient.invalidateQueries({ queryKey: ["reports"] });
      } catch {
        // ignore malformed messages
      }
    };

    return () => ws.close();
  }, [queryClient]);

  return { connected, lastEvent };
}
