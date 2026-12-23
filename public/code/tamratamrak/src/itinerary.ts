export type ItineraryPace = "relaxed" | "balanced" | "packed";

export type PlannedStop = {
  id: string;
  name: string;
  lat: number;
  lng: number;
  address?: string;
  crowdLabel?: string;
  parking?: string;
  date?: string;
  time: string;
  durationMinutes: number;
  note: string;
};

export type TripPlan = {
  id: string;
  title: string;
  date: string;
  endDate: string;
  startTime: string;
  theme: string;
  pace: ItineraryPace;
  source: "manual" | "smart" | "ai";
  summary: string;
  stops: PlannedStop[];
  createdAt: string;
};

export type ItineraryInput = {
  title?: string;
  date: string;
  endDate: string;
  startTime: string;
  theme: string;
  pace: ItineraryPace;
  center: { name: string; lat: number; lng: number };
  stops: Array<Omit<PlannedStop, "time" | "durationMinutes" | "note">>;
};

function distanceSquared(a: { lat: number; lng: number }, b: { lat: number; lng: number }) {
  const latScale = Math.cos(((a.lat + b.lat) / 2) * Math.PI / 180);
  return (a.lat - b.lat) ** 2 + ((a.lng - b.lng) * latScale) ** 2;
}

function addMinutes(time: string, minutes: number) {
  const [hour, minute] = time.split(":").map(Number);
  const total = ((hour || 9) * 60 + (minute || 0) + minutes) % (24 * 60);
  return `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
}

function itineraryDates(startDate: string, endDate: string) {
  const start = new Date(`${startDate}T00:00:00Z`);
  const requestedEnd = new Date(`${endDate}T00:00:00Z`);
  const end = Number.isFinite(requestedEnd.getTime()) && requestedEnd >= start ? requestedEnd : start;
  const dates: string[] = [];
  for (let cursor = start.getTime(); cursor <= end.getTime() && dates.length < 14; cursor += 86_400_000) {
    dates.push(new Date(cursor).toISOString().slice(0, 10));
  }
  return dates.length ? dates : [startDate];
}

export function orderStopsByDistance(input: ItineraryInput) {
  const remaining = [...input.stops];
  const ordered: ItineraryInput["stops"] = [];
  let cursor = input.center;
  while (remaining.length) {
    let nearestIndex = 0;
    for (let index = 1; index < remaining.length; index += 1) {
      if (distanceSquared(cursor, remaining[index]) < distanceSquared(cursor, remaining[nearestIndex])) nearestIndex = index;
    }
    const [next] = remaining.splice(nearestIndex, 1);
    ordered.push(next);
    cursor = next;
  }
  return ordered;
}

export function buildFallbackItinerary(input: ItineraryInput): TripPlan {
  const duration = input.pace === "relaxed" ? 105 : input.pace === "packed" ? 60 : 80;
  const dates = itineraryDates(input.date, input.endDate);
  const stopsPerDay = Math.max(1, Math.ceil(input.stops.length / dates.length));
  const stops = orderStopsByDistance(input).map((stop, index) => ({
    ...stop,
    date: dates[Math.min(dates.length - 1, Math.floor(index / stopsPerDay))],
    time: addMinutes(input.startTime, (index % stopsPerDay) * duration),
    durationMinutes: Math.max(35, duration - 20),
    note: [stop.crowdLabel && `${stop.crowdLabel} 시간대를 확인하세요`, stop.parking && `${stop.parking} 이용 가능`, index === 0 ? `${input.center.name}에서 출발` : "앞 장소에서 가까운 순서로 이동"].filter(Boolean).join(" · "),
  }));
  return {
    id: `plan-${Date.now()}`,
    title: input.title?.trim() || `${input.center.name} ${input.theme} 일정`,
    date: input.date,
    endDate: input.endDate,
    startTime: input.startTime,
    theme: input.theme,
    pace: input.pace,
    source: "smart",
    summary: `${input.center.name}에서 시작해 이동 거리를 줄인 ${dates.length}일 ${stops.length}개 장소 일정입니다.`,
    stops,
    createdAt: new Date().toISOString(),
  };
}

export function mergeAIItinerary(
  input: ItineraryInput,
  result: { title?: string; summary?: string; stops?: Array<{ id?: string; date?: string; time?: string; durationMinutes?: number; note?: string }> },
): TripPlan | null {
  if (!Array.isArray(result.stops) || result.stops.length < 1) return null;
  const sourceById = new Map(input.stops.map((stop) => [stop.id, stop]));
  const used = new Set<string>();
  const stops = result.stops.flatMap((item) => {
    const source = item.id ? sourceById.get(item.id) : undefined;
    if (!source || used.has(source.id) || !/^\d{2}:\d{2}$/.test(item.time || "")) return [];
    used.add(source.id);
    return [{
      ...source,
      date: /^\d{4}-\d{2}-\d{2}$/.test(item.date || "") && item.date! >= input.date && item.date! <= input.endDate ? item.date : input.date,
      time: item.time!,
      durationMinutes: Math.min(240, Math.max(20, Math.round(item.durationMinutes || 60))),
      note: String(item.note || "제주 현장 상황에 맞춰 여유 있게 이동하세요.").slice(0, 120),
    }];
  });
  if (!stops.length) return null;
  return {
    id: `plan-${Date.now()}`,
    title: String(result.title || input.title || `${input.center.name} AI 일정`).slice(0, 40),
    date: input.date,
    endDate: input.endDate,
    startTime: input.startTime,
    theme: input.theme,
    pace: input.pace,
    source: "ai",
    summary: String(result.summary || "제주 이동 거리와 현장 정보를 반영한 일정입니다.").slice(0, 180),
    stops,
    createdAt: new Date().toISOString(),
  };
}
