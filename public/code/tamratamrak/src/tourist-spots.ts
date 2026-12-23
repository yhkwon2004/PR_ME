export type TouristSpot = {
  id: string;
  title: string;
  lat: number;
  lng: number;
  rank: number;
  visitorCount: number;
  baseDate: string;
  thumbnail?: string;
  visitorChange?: number;
  visitorChangeRate?: number;
  scope?: string;
  source?: "jeju-bigdata" | "google-places";
  rating?: number;
  reviewCount?: number;
  address?: string;
  googleMapsUri?: string;
};

export function distanceKm(aLat: number, aLng: number, bLat: number, bLng: number) {
  const toRad = (value: number) => (value * Math.PI) / 180;
  const dLat = toRad(bLat - aLat);
  const dLng = toRad(bLng - aLng);
  const value = Math.sin(dLat / 2) ** 2 + Math.cos(toRad(aLat)) * Math.cos(toRad(bLat)) * Math.sin(dLng / 2) ** 2;
  return 6371 * 2 * Math.atan2(Math.sqrt(value), Math.sqrt(1 - value));
}

export function pickSpotsWithinRadius(
  spots: TouristSpot[],
  center: { lat: number; lng: number },
  radiusKm: number,
  limit = 4,
  random = Math.random,
) {
  const eligible = spots
    .map((spot) => ({ ...spot, distanceKm: distanceKm(center.lat, center.lng, spot.lat, spot.lng) }))
    .filter((spot) => spot.distanceKm <= radiusKm);
  const maxVisitors = Math.max(1, ...eligible.map((spot) => spot.visitorCount || 0));
  const remaining = eligible
    .map((spot) => {
      const crowd = (spot.visitorCount || 0) / maxVisitors;
      const popularity = Math.min(1, Math.log10((spot.reviewCount || 0) + 1) / 4);
      const rating = Math.max(0, ((spot.rating || 0) - 3) / 2);
      const distance = Math.max(0, 1 - spot.distanceKm / Math.max(1, radiusKm));
      const trend = Math.max(-1, Math.min(1, (spot.visitorChangeRate || 0) / 25));
      return { ...spot, recommendationScore: crowd * 0.34 + popularity * 0.22 + rating * 0.14 + distance * 0.2 + trend * 0.06 + random() * 0.04 };
    })
    .sort((a, b) => b.recommendationScore - a.recommendationScore)
    .slice(0, limit);
  const route = [] as typeof remaining;
  let current = center;
  while (remaining.length) {
    const nearestIndex = remaining.reduce((best, spot, index) =>
      distanceKm(current.lat, current.lng, spot.lat, spot.lng) < distanceKm(current.lat, current.lng, remaining[best].lat, remaining[best].lng) ? index : best,
    0);
    const [next] = remaining.splice(nearestIndex, 1);
    route.push(next);
    current = next;
  }
  return route;
}
