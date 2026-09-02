import type { LimitWindow, ProviderStatus } from "../status/models.ts";

export function panelSummary(provider: ProviderStatus): string {
  if (!provider.ok) return "!";
  return `${percent(findWindow(provider, "five_hour")?.used_percent)}/${percent(
    findWindow(provider, "weekly")?.used_percent,
  )}`;
}

export function formatReset(window: LimitWindow): string {
  if (window.reset_at === null) return "unknown";
  const date = new Date(window.reset_at * 1_000);
  return Number.isNaN(date.getTime()) ? "unknown" : `${formatDate(date)} (${formatDistance(date)})`;
}

export function formatTimestamp(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "unknown" : `${formatDate(date)} (${formatDistance(date)})`;
}

export function percent(value: number | null | undefined): string {
  return value === null || value === undefined ? "--" : `${value}%`;
}

function findWindow(provider: ProviderStatus, id: LimitWindow["id"]): LimitWindow | undefined {
  return provider.windows.find((window) => window.id === id);
}

function formatDate(date: Date): string {
  const months = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
  ] as const;
  const hours = date.getHours();
  const minutes = String(date.getMinutes()).padStart(2, "0");
  const suffix = hours >= 12 ? "PM" : "AM";
  return `${months[date.getMonth()]} ${date.getDate()}, ${date.getFullYear()}, ${hours % 12 || 12}:${minutes} ${suffix}`;
}

function formatDistance(date: Date): string {
  let seconds = Math.round((date.getTime() - Date.now()) / 1_000);
  const past = seconds < 0;
  seconds = Math.abs(seconds);

  let value: number;
  let unit: string;
  if (seconds < 60) {
    value = seconds;
    unit = "second";
  } else if (seconds < 3_600) {
    value = Math.round(seconds / 60);
    unit = "minute";
  } else if (seconds < 86_400) {
    value = Math.round(seconds / 3_600);
    unit = "hour";
  } else {
    value = Math.round(seconds / 86_400);
    unit = "day";
  }

  const text = `${value} ${unit}${value === 1 ? "" : "s"}`;
  return past ? `${text} ago` : `in ${text}`;
}
