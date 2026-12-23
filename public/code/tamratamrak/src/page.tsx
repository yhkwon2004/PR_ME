"use client";

import { useEffect, useMemo, useRef, useState, type ComponentType, type CSSProperties, type FormEvent, type PointerEvent } from "react";
import {
  BadgeCheck,
  BookOpen,
  Bus,
  Camera,
  CalendarDays,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  CircleUserRound,
  CreditCard,
  Crosshair,
  Crown,
  Footprints,
  Gem,
  Heart,
  KeyRound,
  Languages,
  LocateFixed,
  LogOut,
  LockKeyhole,
  Map,
  MapPin,
  Mountain,
  Navigation,
  Plus,
  PenLine,
  Route,
  RotateCcw,
  Search,
  Sparkles,
  Star,
  Store,
  Trash2,
  Timer,
  Trophy,
  Users,
  Waves,
  X,
} from "lucide-react";
import InteractiveMap, { type MapLocation } from "@/components/interactive-map";

type Tab = "map" | "mission" | "dex" | "record";
type ChapterId = "myth" | "folk";
type RouteTheme = "legend" | "sea" | "nature";
type MissionType = "quiz" | "photo" | "location";
type SheetLevel = "collapsed" | "half" | "expanded";
type IconComponent = ComponentType<{ size?: number; className?: string; strokeWidth?: number }>;

type Spot = {
  id: string;
  chapterId: ChapterId;
  type: MissionType;
  name: string;
  area: string;
  lat: number;
  lng: number;
  title: string;
  clue: string;
  dialect: string;
  dialectHelp: string;
  partner: string;
  rewardId: string;
  answer?: string;
  options?: string[];
};

type Chapter = {
  id: ChapterId;
  title: string;
  subtitle: string;
  price: string;
  locked: boolean;
  spotIds: string[];
};

type Reward = {
  id: string;
  name: string;
  group: string;
  icon: string;
  image?: string;
  description: string;
};

type CommunityRoute = {
  id: string;
  title: string;
  creator: string;
  theme: string;
  spots: number;
  places: string[];
  locations?: RoutePlace[];
  spotIds?: string[];
  likes: number;
  players: number;
  sponsored: boolean;
  characterImage?: string;
  ordered?: boolean;
};

type VisitJejuPlace = {
  id: string;
  title: string;
  area: string;
  address: string;
  introduction: string;
  lat: number;
  lng: number;
  tag: string;
  thumbnail: string;
  rank?: number;
  visitorCount?: number;
  distanceKm?: number;
};

type RoutePlace = MapLocation & { address?: string; thumbnail?: string };

type UserState = {
  chapterId: ChapterId;
  premiumDays: number | null;
  arrivedSpotIds: string[];
  clearedSpotIds: string[];
  likedRouteIds: string[];
  onboardingComplete: boolean;
  routeTheme: RouteTheme;
  routeRadiusKm: number;
  routeCenter: { name: string; lat: number; lng: number };
};

type AuthUser = {
  id: string;
  email: string;
  name: string;
  picture: string | null;
  isDemo: boolean;
  state: UserState;
};

declare global {
  interface Window {
    google?: {
      accounts: {
        id: {
          initialize: (options: { client_id: string; callback: (response: { credential: string }) => void }) => void;
          renderButton: (element: HTMLElement, options: Record<string, unknown>) => void;
        };
      };
    };
  }
}

const spots: Spot[] = [
  {
    id: "yongduam",
    chapterId: "myth",
    type: "quiz",
    name: "용두암",
    area: "제주시",
    lat: 33.5165,
    lng: 126.5132,
    title: "용의 여의주 암호",
    clue: "바다 바람 앞에서 첫 제주어 인사를 맞히면 돌문이 열린다.",
    dialect: "혼저옵서예",
    dialectHelp: "어서 오세요.",
    partner: "해안 카페 스탬프",
    rewardId: "dragon-orb",
    answer: "혼저옵서예",
    options: ["혼저옵서예", "곱들락", "하영"],
  },
  {
    id: "samsunghyeol",
    chapterId: "myth",
    type: "quiz",
    name: "삼성혈",
    area: "제주시",
    lat: 33.4981,
    lng: 126.5284,
    title: "삼신인의 씨앗",
    clue: "세 구멍의 기원을 읽고 '왜?'를 뜻하는 제주어를 고른다.",
    dialect: "무사?",
    dialectHelp: "왜요? / 어째서요?",
    partner: "전통차 10% 혜택",
    rewardId: "seed-stone",
    answer: "무사?",
    options: ["무사?", "바당", "맨도롱"],
  },
  {
    id: "seongsan",
    chapterId: "myth",
    type: "photo",
    name: "성산일출봉",
    area: "성산",
    lat: 33.4581,
    lng: 126.9425,
    title: "영등 바람 사진",
    clue: "일출봉 능선이 보이는 방향으로 사진 인증을 남긴다.",
    dialect: "곱들락",
    dialectHelp: "아름답다.",
    partner: "기념 엽서 제공",
    rewardId: "wind-fan",
  },
  {
    id: "eoseungsaengak",
    chapterId: "myth",
    type: "location",
    name: "어승생악",
    area: "한라산",
    lat: 33.385,
    lng: 126.495,
    title: "설문대 위치 봉인",
    clue: "정상 근처 체크포인트에 도착하면 봉인이 풀린다.",
    dialect: "맨도롱 따똣",
    dialectHelp: "먹기 좋게 따뜻하다.",
    partner: "오메기떡 쿠폰",
    rewardId: "grandmother-basket",
  },
  {
    id: "folk-village",
    chapterId: "folk",
    type: "quiz",
    name: "제주민속촌",
    area: "표선",
    lat: 33.3224,
    lng: 126.8429,
    title: "무속 가면 문답",
    clue: "굿판의 북소리를 따라 감사 인사를 뜻하는 제주어를 찾는다.",
    dialect: "폭싹 속았수다",
    dialectHelp: "정말 수고 많으셨습니다.",
    partner: "민속 소품샵 제휴",
    rewardId: "folk-mask",
    answer: "폭싹 속았수다",
    options: ["폭싹 속았수다", "혼저옵서예", "오름"],
  },
  {
    id: "sanbangsan",
    chapterId: "folk",
    type: "photo",
    name: "산방산",
    area: "안덕",
    lat: 33.2418,
    lng: 126.3127,
    title: "산방굴사 그림자",
    clue: "산방산 능선과 돌길을 한 장에 담아 사진 보물을 해금한다.",
    dialect: "하영",
    dialectHelp: "많이.",
    partner: "지역 디저트 교환권",
    rewardId: "cave-shadow",
  },
  {
    id: "aewol",
    chapterId: "folk",
    type: "photo",
    name: "애월 한담",
    area: "애월",
    lat: 33.4592,
    lng: 126.3096,
    title: "바당 기념 사진",
    clue: "해안 산책로에서 바다 수평선을 맞춰 인증한다.",
    dialect: "바당",
    dialectHelp: "바다.",
    partner: "해안 굿즈 스탬프",
    rewardId: "sea-salt",
  },
  {
    id: "gwandeokjeong",
    chapterId: "folk",
    type: "location",
    name: "관덕정",
    area: "제주시",
    lat: 33.5138,
    lng: 126.5219,
    title: "탐라 관문 해금",
    clue: "도착 체크를 하면 마지막 돌하르방 표식이 열린다.",
    dialect: "오라방",
    dialectHelp: "오빠 / 친근한 남성 호칭.",
    partner: "중앙로 매장 제휴",
    rewardId: "gate-map",
  },
];

const chapters: Chapter[] = [
  {
    id: "myth",
    title: "설화편",
    subtitle: "돌하르방이 깨운 탐라 보물길",
    price: "무료 데모",
    locked: false,
    spotIds: ["yongduam", "samsunghyeol", "seongsan", "eoseungsaengak"],
  },
  {
    id: "folk",
    title: "무속·민속편",
    subtitle: "굿, 바람, 마을 신앙의 숨은 루트",
    price: "₩6,900",
    locked: true,
    spotIds: ["folk-village", "sanbangsan", "aewol", "gwandeokjeong"],
  },
];

const rewards: Reward[] = [
  { id: "dragon-orb", name: "바당돌이", group: "제주 바다 수호령", icon: "◆", image: "/treasure-dolphin.png", description: "제주 연안을 누비는 남방큰돌고래의 푸른 숨결. 길을 잃은 탐험가를 잔잔한 물길로 이끈다." },
  { id: "seed-stone", name: "탐라 흑우", group: "제주 목축 문화", icon: "✦", image: "/treasure-black-cow.png", description: "검은 털에 한라산 바람을 품은 듬직한 흑우. 오래 걸어도 지치지 않는 탐험의 기운을 전한다." },
  { id: "wind-fan", name: "구좌 당근이", group: "밭담 특산물", icon: "✺", image: "/treasure-carrot.png", description: "화산회토에서 단단하게 자란 구좌 당근 요정. 밭담 사이에 숨은 주황빛 단서를 찾아낸다." },
  { id: "grandmother-basket", name: "우도 땅콩망", group: "섬마을 특산물", icon: "▣", image: "/treasure-peanut.png", description: "거센 바람에도 알맹이를 지키는 우도 땅콩 수호망. 소중한 보물을 안전하게 감싸 준다." },
  { id: "folk-mask", name: "숨비 해녀", group: "제주 해녀 문화", icon: "◈", image: "/treasure-haenyeo.png", description: "바당에서 긴 숨을 고르고 다시 떠오르는 해녀 수호자. 숨비소리로 다음 미션의 방향을 알려 준다." },
  { id: "cave-shadow", name: "한라 오름이", group: "화산 지형", icon: "◐", image: "/treasure-oreum.png", description: "한라산과 오름의 능선을 닮은 초록 정령. 구름과 바람의 변화를 읽어 안전한 길을 고른다." },
  { id: "sea-salt", name: "동백 아씨", group: "제주 겨울꽃", icon: "◇", image: "/treasure-camellia.png", description: "찬 바람 속에서도 붉게 피는 동백 정령. 완주를 포기하지 않는 따뜻한 용기를 건넨다." },
  { id: "gate-map", name: "귤몽이", group: "제주 대표 특산물", icon: "●", image: "/treasure-tangerine.png", description: "햇살과 해풍을 머금은 제주 감귤 정령. 마지막 관문을 통과한 탐험가에게 달콤한 완주의 기쁨을 전한다." },
];

const treasureLaneAnchors = [
  { left: 2, bottom: 7 }, { left: 34, bottom: 10 }, { left: 66, bottom: 7 }, { left: 10, bottom: 23 },
  { left: 50, bottom: 24 }, { left: 2, bottom: 38 }, { left: 34, bottom: 36 }, { left: 66, bottom: 39 },
];

function randomBetween(min: number, max: number) {
  return Math.random() * (max - min) + min;
}

const demoStateStorageKey = "tamratamrak-demo-state";

const initialCommunityRoutes: CommunityRoute[] = [
  { id: "route-haenyeo", title: "해녀의 숨비소리", creator: "바당지기", theme: "해녀 설화", spots: 4, places: ["용두암", "애월 한담", "성산일출봉", "산방산"], spotIds: ["yongduam", "aewol", "seongsan", "sanbangsan"], likes: 1284, players: 386, sponsored: true },
  { id: "route-night", title: "원도심 야간 암호", creator: "제주밤길", theme: "야간 탐험", spots: 3, places: ["관덕정", "삼성혈", "용두암"], spotIds: ["gwandeokjeong", "samsunghyeol", "yongduam"], likes: 942, players: 271, sponsored: false },
  { id: "route-oreum", title: "오름 바람의 문", creator: "오름소년", theme: "자연 미션", spots: 4, places: ["어승생악", "성산일출봉", "산방산", "제주민속촌"], spotIds: ["eoseungsaengak", "seongsan", "sanbangsan", "folk-village"], likes: 731, players: 198, sponsored: true },
];

const tabs: Array<{ id: Tab; label: string; icon: IconComponent }> = [
  { id: "map", label: "지도", icon: Map },
  { id: "mission", label: "미션", icon: KeyRound },
  { id: "dex", label: "도감", icon: BookOpen },
  { id: "record", label: "기록", icon: CircleUserRound },
];

const missionMeta: Record<MissionType, { label: string; icon: IconComponent; color: string }> = {
  quiz: { label: "퀴즈", icon: Languages, color: "bg-[#fff0c7] text-[#9a5a00]" },
  photo: { label: "사진", icon: Camera, color: "bg-[#e7f7ff] text-[#166aa7]" },
  location: { label: "위치", icon: MapPin, color: "bg-[#e8f8e9] text-[#147241]" },
};

const routeThemeMeta: Record<RouteTheme, { title: string; subtitle: string; icon: IconComponent; dialect: string; help: string }> = {
  legend: { title: "제주 설화", subtitle: "돌과 바람의 암호", icon: Sparkles, dialect: "혼저옵서예", help: "어서 오세요." },
  sea: { title: "해녀와 바당", subtitle: "해안 마을의 숨은 이야기", icon: Waves, dialect: "바당", help: "바다." },
  nature: { title: "오름과 숲", subtitle: "제주 자연의 흔적", icon: Mountain, dialect: "곱들락", help: "예쁘고 아름답다." },
};

function getSpot(id: string) {
  return spots.find((spot) => spot.id === id) ?? spots[0];
}

function getReward(id: string) {
  return rewards.find((reward) => reward.id === id) ?? rewards[0];
}

function spotLocation(spot: Spot, index?: number): MapLocation {
  return {
    id: spot.id,
    name: spot.name,
    subtitle: `${missionMeta[spot.type].label} · ${spot.title}`,
    lat: spot.lat,
    lng: spot.lng,
    index,
  };
}

function communityLocations(route: CommunityRoute) {
  if (route.locations?.length) return route.locations;
  return (route.spotIds ?? []).map((id, index) => spotLocation(getSpot(id), index + 1));
}

function distanceInMeters(fromLat: number, fromLng: number, toLat: number, toLng: number) {
  const earthRadius = 6_371_000;
  const toRadians = (value: number) => (value * Math.PI) / 180;
  const latDelta = toRadians(toLat - fromLat);
  const lngDelta = toRadians(toLng - fromLng);
  const a =
    Math.sin(latDelta / 2) ** 2 +
    Math.cos(toRadians(fromLat)) * Math.cos(toRadians(toLat)) * Math.sin(lngDelta / 2) ** 2;
  return earthRadius * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function spotToVisitPlace(spot: Spot): VisitJejuPlace {
  return {
    id: spot.id,
    title: spot.name,
    area: spot.area,
    address: "제주특별자치도",
    introduction: spot.clue,
    lat: spot.lat,
    lng: spot.lng,
    tag: `${spot.dialect},${missionMeta[spot.type].label},${spot.partner}`,
    thumbnail: "",
  };
}

function touristPlaceToSpot(place: VisitJejuPlace, index: number, theme: RouteTheme, chapterId: ChapterId): Spot {
  const meta = routeThemeMeta[theme];
  const types: MissionType[] = ["quiz", "photo", "quiz", "location"];
  const type = types[index % types.length];
  const folk = chapterId === "folk";
  return {
    id: `${chapterId}-bigdata-${place.id}`,
    chapterId,
    type,
    name: place.title,
    area: place.lat < 33.35 ? "서귀포시" : "제주시",
    lat: place.lat,
    lng: place.lng,
    title: `${folk ? "마을 수호" : meta.title} ${missionMeta[type].label}`,
    clue: `${place.title}에서 ${folk ? "굿과 마을 신앙의 흔적" : meta.subtitle}을 찾아 미션을 완성한다.`,
    dialect: folk ? "폭싹 속았수다" : meta.dialect,
    dialectHelp: folk ? "정말 수고하셨습니다." : meta.help,
    partner: `관광빅데이터 ${place.rank ? `${place.rank}위` : "추천"} · ${place.visitorCount?.toLocaleString("ko-KR") || 0}명`,
    rewardId: rewards[(chapterId === "folk" ? 4 : 0) + (index % 4)].id,
    answer: type === "quiz" ? (folk ? "폭싹 속았수다" : meta.dialect) : undefined,
    options: type === "quiz" ? [folk ? "폭싹 속았수다" : meta.dialect, "하영", "맨도롱"].filter((value, optionIndex, values) => values.indexOf(value) === optionIndex) : undefined,
  };
}

function formatTime(totalSeconds: number) {
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${minutes}:${seconds.toString().padStart(2, "0")}`;
}

function BrandLogo({ className = "" }: { className?: string }) {
  return (
    <span
      role="img"
      aria-label="탐라탐락 돌하르방 로고"
      className={`block overflow-hidden bg-white bg-no-repeat ${className}`}
      style={{ backgroundImage: "url(/tamtamrak-logo.png)", backgroundPosition: "center", backgroundSize: "108%" }}
    />
  );
}

export default function Home() {
  const [authScreen, setAuthScreen] = useState<"app" | "splash" | "login" | "onboarding">("splash");
  const [currentUser, setCurrentUser] = useState<AuthUser | null>(null);
  const [googleClientId, setGoogleClientId] = useState("");
  const [tab, setTab] = useState<Tab>("map");
  const [chapterId, setChapterId] = useState<ChapterId>("myth");
  const [unlockedChapterIds, setUnlockedChapterIds] = useState<ChapterId[]>(["myth"]);
  const [premiumDays, setPremiumDays] = useState<number | null>(null);
  const [purchaseOpen, setPurchaseOpen] = useState(false);
  const [navOpen, setNavOpen] = useState(false);
  const [communityOpen, setCommunityOpen] = useState(false);
  const [communityRoutes, setCommunityRoutes] = useState<CommunityRoute[]>(initialCommunityRoutes);
  const [likedRouteIds, setLikedRouteIds] = useState<string[]>([]);
  const [slideDirection, setSlideDirection] = useState<"left" | "right">("left");
  const [spotId, setSpotId] = useState(spots[0].id);
  const [answer, setAnswer] = useState("");
  const [showDialect, setShowDialect] = useState(false);
  const [profileName, setProfileName] = useState("탐라 탐험가");
  const [profilePhoto, setProfilePhoto] = useState<string | null>(null);
  const [arrivedSpotIds, setArrivedSpotIds] = useState<string[]>([]);
  const [clearedSpotIds, setClearedSpotIds] = useState<string[]>([]);
  const seconds = 1460;
  const [visitPlaces, setVisitPlaces] = useState<VisitJejuPlace[]>([]);
  const [visitStatus, setVisitStatus] = useState<"loading" | "live" | "fallback">("loading");
  const [recommendedSpots, setRecommendedSpots] = useState<Spot[]>([]);
  const [recommendedFolkSpots, setRecommendedFolkSpots] = useState<Spot[]>([]);
  const [routeTheme, setRouteTheme] = useState<RouteTheme>("legend");
  const [routeRadiusKm, setRouteRadiusKm] = useState(30);
  const [routeCenter, setRouteCenter] = useState({ name: "제주시청", lat: 33.4996, lng: 126.5312 });

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      fetch("/api/auth/session", { cache: "no-store" }).then((response) => response.json() as Promise<{ user?: AuthUser | null; googleClientId?: string }>),
      new Promise((resolve) => window.setTimeout(resolve, 1000)),
    ])
      .then(([data]) => {
        if (cancelled) return;
        setGoogleClientId(data.googleClientId || "");
        if (data.user) {
          hydrateUser(data.user);
          setAuthScreen(data.user.state.onboardingComplete ? "app" : "onboarding");
        } else {
          setAuthScreen("login");
        }
      })
      .catch(() => {
        if (!cancelled) setAuthScreen("login");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;

    if (!currentUser?.state.onboardingComplete) return;
    const params = new URLSearchParams({
      lat: String(routeCenter.lat),
      lng: String(routeCenter.lng),
      radiusKm: String(routeRadiusKm),
      limit: "4",
    });
    fetch(`/api/tourist-spots?${params}`)
      .then((response) => response.json() as Promise<{ items?: VisitJejuPlace[]; source?: string }>)
      .then((data) => {
        if (cancelled) return;
        const nextPlaces = Array.isArray(data.items)
          ? data.items.filter(
              (item) => item.lat && item.lng && distanceInMeters(routeCenter.lat, routeCenter.lng, item.lat, item.lng) <= routeRadiusKm * 1000 + 25,
            )
          : [];
        setVisitPlaces(nextPlaces);
        const nextMythSpots = nextPlaces.map((place, index) => touristPlaceToSpot(place, index, routeTheme, "myth"));
        const nextFolkSpots = nextPlaces.map((place, index) => touristPlaceToSpot(place, index, routeTheme, "folk"));
        setRecommendedSpots(nextMythSpots);
        setRecommendedFolkSpots(nextFolkSpots);
        const nextSpot = chapterId === "myth" ? nextMythSpots[0] : nextFolkSpots[0];
        if (nextSpot) setSpotId(nextSpot.id);
        setVisitStatus(nextPlaces.length > 0 ? "live" : "fallback");
      })
      .catch(() => {
        if (!cancelled) setVisitStatus("fallback");
      });

    return () => {
      cancelled = true;
    };
  }, [chapterId, currentUser?.state.onboardingComplete, routeCenter.lat, routeCenter.lng, routeRadiusKm, routeTheme]);

  useEffect(() => {
    let cancelled = false;
    fetch("/api/community-routes")
      .then((response) => response.json() as Promise<{ routes?: CommunityRoute[] }>)
      .then((data) => {
        if (!cancelled && Array.isArray(data.routes)) setCommunityRoutes(data.routes);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  const chapter = chapters.find((item) => item.id === chapterId) ?? chapters[0];
  const chapterSpots = chapterId === "myth" ? recommendedSpots : recommendedFolkSpots;
  const selectedSpot = chapterSpots.find((spot) => spot.id === spotId) ?? getSpot(spotId);
  const selectedReward = getReward(selectedSpot.rewardId);
  const clearedRewards = useMemo(
    () => new Set(clearedSpotIds.map((id) => getReward(([...recommendedSpots, ...recommendedFolkSpots].find((spot) => spot.id === id) ?? getSpot(id)).rewardId).id)),
    [clearedSpotIds, recommendedFolkSpots, recommendedSpots],
  );
  const isCorrect = selectedSpot.type !== "quiz" || answer === selectedSpot.answer;
  const isCleared = clearedSpotIds.includes(selectedSpot.id);
  const distance = Math.max(1.2, seconds * 0.0024).toFixed(1);
  const steps = Math.round(Number(distance) * 1320);
  const premium = unlockedChapterIds.includes("folk") && premiumDays !== null;

  function hydrateUser(user: AuthUser) {
    let nextUser = user;
    if (user.isDemo) {
      try {
        const storedState = JSON.parse(window.localStorage.getItem(demoStateStorageKey) || "null") as Partial<UserState> | null;
        if (storedState) nextUser = { ...user, state: { ...user.state, ...storedState } };
        window.localStorage.setItem(demoStateStorageKey, JSON.stringify(nextUser.state));
      } catch {
        window.localStorage.removeItem(demoStateStorageKey);
      }
    }
    setCurrentUser(nextUser);
    setProfileName(nextUser.name);
    setProfilePhoto(nextUser.picture);
    setChapterId(nextUser.state.chapterId);
    setPremiumDays(nextUser.state.premiumDays);
    setUnlockedChapterIds(nextUser.state.premiumDays ? ["myth", "folk"] : ["myth"]);
    setArrivedSpotIds(nextUser.state.arrivedSpotIds);
    setClearedSpotIds(nextUser.state.clearedSpotIds);
    setLikedRouteIds(nextUser.state.likedRouteIds);
    setRouteTheme(nextUser.state.routeTheme);
    setRouteRadiusKm(nextUser.state.routeRadiusKm);
    setRouteCenter(nextUser.state.routeCenter);
    const firstSpot = chapters.find((item) => item.id === nextUser.state.chapterId)?.spotIds[0];
    if (firstSpot) setSpotId(firstSpot);
  }

  function persistState(patch: Partial<UserState>) {
    if (currentUser?.isDemo) {
      const nextUser = { ...currentUser, state: { ...currentUser.state, ...patch } };
      setCurrentUser(nextUser);
      window.localStorage.setItem(demoStateStorageKey, JSON.stringify(nextUser.state));
    }
    void fetch("/api/user/state", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch),
    });
  }

  function updateRoutePreferences(theme: RouteTheme, radiusKm: number) {
    setVisitStatus("loading");
    setRecommendedSpots([]);
    setRecommendedFolkSpots([]);
    setRouteTheme(theme);
    setRouteRadiusKm(radiusKm);
    persistState({ routeTheme: theme, routeRadiusKm: radiusKm });
  }

  function navigateTab(nextTab: Tab) {
    setCommunityOpen(false);
    if (nextTab === tab) {
      setNavOpen(false);
      return;
    }
    const currentIndex = tabs.findIndex((item) => item.id === tab);
    const nextIndex = tabs.findIndex((item) => item.id === nextTab);
    setSlideDirection(nextIndex > currentIndex ? "left" : "right");
    setTab(nextTab);
    setNavOpen(false);
  }

  function chooseSpot(nextId: string) {
    setSpotId(nextId);
    setAnswer("");
    setShowDialect(false);
    navigateTab("mission");
  }

  function selectMapSpot(nextId: string) {
    setSpotId(nextId);
    setAnswer("");
    setShowDialect(false);
  }

  function chooseChapter(nextId: ChapterId) {
    setChapterId(nextId);
    persistState({ chapterId: nextId });
    const firstSpot = nextId === "myth" ? recommendedSpots[0]?.id : recommendedFolkSpots[0]?.id;
    if (firstSpot) selectMapSpot(firstSpot);
  }

  function requestChapter(nextId: ChapterId) {
    const nextChapter = chapters.find((item) => item.id === nextId);
    if (nextChapter?.locked && !unlockedChapterIds.includes(nextId)) {
      setPurchaseOpen(true);
      return;
    }
    chooseChapter(nextId);
  }

  function unlockFolkChapter(days: number) {
    setUnlockedChapterIds((current) => (current.includes("folk") ? current : [...current, "folk"]));
    setPremiumDays(days);
    persistState({ premiumDays: days });
  }

  function exploreFolkChapter() {
    chooseChapter("folk");
    setPurchaseOpen(false);
    navigateTab("map");
  }

  function toggleCommunityLike(routeId: string) {
    const liked = likedRouteIds.includes(routeId);
    const nextLiked = liked ? likedRouteIds.filter((id) => id !== routeId) : [...likedRouteIds, routeId];
    setLikedRouteIds(nextLiked);
    persistState({ likedRouteIds: nextLiked });
    setCommunityRoutes((current) => current.map((route) => (route.id === routeId ? { ...route, likes: route.likes + (liked ? -1 : 1) } : route)));
    void fetch("/api/community-routes", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: routeId, liked: !liked }),
    });
  }

  function addCommunityRoute(route: CommunityRoute) {
    void fetch("/api/community-routes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(route),
    })
      .then((response) => response.json() as Promise<{ route?: CommunityRoute }>)
      .then((data) => {
        if (data.route) setCommunityRoutes((current) => [data.route as CommunityRoute, ...current]);
      });
  }

  function clearMission() {
    if (!isCorrect) return;
    const nextIds = clearedSpotIds.includes(selectedSpot.id) ? clearedSpotIds : [...clearedSpotIds, selectedSpot.id];
    setClearedSpotIds(nextIds);
    persistState({ clearedSpotIds: nextIds });
  }

  function unlockMission(nextId: string) {
    const nextIds = arrivedSpotIds.includes(nextId) ? arrivedSpotIds : [...arrivedSpotIds, nextId];
    setArrivedSpotIds(nextIds);
    persistState({ arrivedSpotIds: nextIds });
  }

  if (authScreen === "splash") return <SplashScreen />;
  if (authScreen === "login") return <LoginScreen clientId={googleClientId} onLogin={(user) => { hydrateUser(user); setAuthScreen(user.state.onboardingComplete ? "app" : "onboarding"); }} />;
  if (authScreen === "onboarding" && currentUser) {
    return <StartSetupScreen user={currentUser} onComplete={(user) => { hydrateUser(user); setAuthScreen("app"); }} />;
  }

  return (
    <main className="game-stage grid h-[100dvh] place-items-center overflow-hidden">
      <section
        className={`phone-shell relative grid h-[100dvh] w-full overflow-hidden bg-white text-[#212124] sm:h-[860px] sm:max-h-[96dvh] sm:w-[420px] sm:rounded-[32px] ${
          tab === "map" ? "grid-rows-[minmax(0,1fr)_64px]" : "grid-rows-[64px_minmax(0,1fr)_64px]"
        }`}
      >
        {tab !== "map" && (
          <AppHeader
            clearedCount={clearedSpotIds.length}
            premium={premium}
            profilePhoto={profilePhoto}
            onToggleNav={() => setNavOpen((current) => !current)}
          />
        )}
        <div key={tab} className={`min-h-0 overflow-hidden ${tab === "map" ? "" : "px-5 pb-2"} ${slideDirection === "left" ? "screen-enter-left" : "screen-enter-right"}`}>
          {tab === "map" && (
            <MapScreen
              key={chapter.id}
              chapter={chapter}
              selectedSpot={selectedSpot}
              routeSpots={chapterSpots}
              visitPlaces={visitPlaces}
              visitStatus={visitStatus}
              clearedCount={clearedSpotIds.length}
              arrivedSpotIds={arrivedSpotIds}
              unlockedChapterIds={unlockedChapterIds}
              premium={premium}
              profilePhoto={profilePhoto}
              routeTheme={routeTheme}
              routeRadiusKm={routeRadiusKm}
              routeCenter={routeCenter}
              onChooseChapter={requestChapter}
              onSelectSpot={selectMapSpot}
              onUnlockMission={unlockMission}
              onOpenMission={chooseSpot}
              onToggleNav={() => setNavOpen((current) => !current)}
              onUpdatePreferences={updateRoutePreferences}
            />
          )}
          {tab === "mission" && (
            <MissionScreen
              spot={selectedSpot}
              reward={selectedReward}
              answer={answer}
              showDialect={showDialect}
              cleared={isCleared}
              correct={isCorrect}
              arrived={arrivedSpotIds.includes(selectedSpot.id)}
              onAnswer={setAnswer}
              onClear={clearMission}
              onBackToMap={() => navigateTab("map")}
              onViewDex={() => navigateTab("dex")}
              onToggleDialect={() => setShowDialect((value) => !value)}
              onDemoArrive={() => unlockMission(selectedSpot.id)}
              premium={premium}
            />
          )}
          {tab === "dex" && <DexScreen clearedRewards={clearedRewards} />}
          {tab === "record" && (
            <RecordScreen
              clearedSpotCount={clearedSpotIds.length}
              clearedRewards={clearedRewards}
              distance={distance}
              steps={steps}
              seconds={seconds}
              folkUnlocked={unlockedChapterIds.includes("folk")}
              premiumDays={premiumDays}
              onUnlockChapter={() => setPurchaseOpen(true)}
            />
          )}
        </div>
        <BottomNav
          active={tab}
          communityOpen={communityOpen}
          onChange={navigateTab}
          onCommunity={() => setCommunityOpen(true)}
        />
        {navOpen && (
          <ProfilePanel
            premium={premium}
            premiumDays={premiumDays}
            profileName={profileName}
            profilePhoto={profilePhoto}
            isDemo={Boolean(currentUser?.isDemo)}
            onClose={() => setNavOpen(false)}
            onLogout={() => {
              setNavOpen(false);
              void fetch("/api/auth/logout", { method: "POST" }).finally(() => {
                setCurrentUser(null);
                setAuthScreen("login");
              });
            }}
            onOpenCommunity={() => {
              setNavOpen(false);
              setCommunityOpen(true);
            }}
            onSaveProfile={(name, photo) => {
              setProfileName(name);
              setProfilePhoto(photo);
              void fetch("/api/user/profile", {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ name, picture: photo }),
              });
            }}
            onResetDemo={() =>
              fetch("/api/user/reset", { method: "POST" })
                .then((response) => response.json() as Promise<{ user?: AuthUser }>)
                .then((data) => {
                  if (data.user) {
                    hydrateUser(data.user);
                    setNavOpen(false);
                    setAuthScreen("onboarding");
                  }
                })
            }
          />
        )}
        {purchaseOpen && (
          <ChapterUnlockModal
            onClose={() => setPurchaseOpen(false)}
            onUnlock={unlockFolkChapter}
            onExplore={exploreFolkChapter}
          />
        )}
        {communityOpen && (
          <CommunityRoutePanel
            routes={communityRoutes}
            likedRouteIds={likedRouteIds}
            onClose={() => setCommunityOpen(false)}
            onLike={toggleCommunityLike}
            onCreate={addCommunityRoute}
          />
        )}
      </section>
    </main>
  );
}

function SplashScreen() {
  return (
    <main className="game-stage grid h-[100dvh] place-items-center overflow-hidden">
      <section className="phone-shell splash-screen grid h-[100dvh] w-full place-items-center bg-[#ff6f0f] text-white sm:h-[860px] sm:max-h-[96dvh] sm:w-[420px] sm:rounded-[32px]">
        <div className="text-center">
          <BrandLogo className="splash-mark mx-auto h-24 w-24 rounded-[24px] shadow-[0_18px_40px_rgba(63,38,20,0.2)]" />
          <p className="mt-5 text-[11px] font-black text-white/78">JEJU OUTDOOR QUEST</p>
          <h1 className="mt-1 text-[30px] font-black">탐라탐락</h1>
          <p className="mt-2 text-[11px] font-bold text-white/72">제주 설화를 걷고 보물을 모아요</p>
        </div>
      </section>
    </main>
  );
}

function LoginScreen({ clientId, onLogin }: { clientId: string; onLogin: (user: AuthUser) => void }) {
  const googleButtonRef = useRef<HTMLDivElement>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!clientId) return;
    const renderGoogleButton = () => {
      if (!window.google || !googleButtonRef.current) return;
      window.google.accounts.id.initialize({
        client_id: clientId,
        callback: ({ credential }) => {
          setLoading(true);
          setError("");
          void fetch("/api/auth/google", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ credential }),
          })
            .then(async (response) => {
              const data = (await response.json()) as { user?: AuthUser; error?: string };
              if (!response.ok || !data.user) throw new Error(data.error || "로그인하지 못했습니다.");
              onLogin(data.user);
            })
            .catch((reason: Error) => setError(reason.message))
            .finally(() => setLoading(false));
        },
      });
      googleButtonRef.current.replaceChildren();
      window.google.accounts.id.renderButton(googleButtonRef.current, {
        type: "standard",
        theme: "outline",
        size: "large",
        shape: "rectangular",
        text: "signin_with",
        locale: "ko",
        width: 324,
      });
    };
    const existing = document.querySelector<HTMLScriptElement>('script[src="https://accounts.google.com/gsi/client"]');
    if (existing) {
      if (window.google) renderGoogleButton();
      else existing.addEventListener("load", renderGoogleButton, { once: true });
      return;
    }
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.onload = renderGoogleButton;
    script.onerror = () => setError("Google 로그인 모듈을 불러오지 못했습니다.");
    document.head.appendChild(script);
  }, [clientId, onLogin]);

  function loginDemo() {
    setLoading(true);
    setError("");
    void fetch("/api/auth/demo", { method: "POST" })
      .then(async (response) => {
        const data = (await response.json()) as { user?: AuthUser; error?: string };
        if (!response.ok || !data.user) throw new Error(data.error || "데모 로그인을 시작하지 못했습니다.");
        onLogin(data.user);
      })
      .catch((reason: Error) => setError(reason.message))
      .finally(() => setLoading(false));
  }

  return (
    <main className="game-stage grid h-[100dvh] place-items-center overflow-hidden">
      <section className="phone-shell grid h-[100dvh] w-full grid-rows-[1fr_auto] overflow-hidden bg-[#fffaf7] p-6 text-[#212124] sm:h-[860px] sm:max-h-[96dvh] sm:w-[420px] sm:rounded-[32px]">
        <div className="grid place-items-center text-center">
          <div>
            <BrandLogo className="mx-auto h-24 w-24 rounded-[24px] border border-[#f1e5dc] shadow-[0_16px_38px_rgba(255,111,15,0.2)]" />
            <p className="mt-5 text-[11px] font-black text-[#ff6f0f]">다시 혼저옵서예</p>
            <h1 className="mt-1 text-[27px] font-black">탐라탐락에 로그인</h1>
            <p className="mx-auto mt-2 max-w-[270px] text-[12px] font-bold leading-5 text-[#76818c]">도감과 미션 기록을 이어서 탐험합니다.</p>
          </div>
        </div>
        <div className="grid gap-2 pb-2">
          {clientId ? <div ref={googleButtonRef} className="grid min-h-11 place-items-center overflow-hidden rounded-lg bg-white" /> : (
            <p className="rounded-lg bg-[#fff0e5] px-3 py-2 text-center text-[10px] font-bold leading-4 text-[#9a4b16]">Google Client ID를 설정하면 실제 Google 로그인이 표시됩니다.</p>
          )}
          <button disabled={loading} onClick={loginDemo} className="h-12 rounded-lg bg-[#ff6f0f] text-[14px] font-black text-white shadow-[0_10px_24px_rgba(255,111,15,0.2)] disabled:opacity-60">
            {loading ? "로그인 확인 중" : "데모 계정으로 둘러보기"}
          </button>
          {error && <p role="alert" className="text-center text-[10px] font-bold text-[#d24624]">{error}</p>}
          <p className="text-center text-[9px] font-bold text-[#9a9ca2]">로그인하면 이용약관과 개인정보 처리방침에 동의하게 됩니다.</p>
        </div>
      </section>
    </main>
  );
}

function StartSetupScreen({ user, onComplete }: { user: AuthUser; onComplete: (user: AuthUser) => void }) {
  const [theme, setTheme] = useState<RouteTheme>(user.state.routeTheme || "legend");
  const [radiusKm, setRadiusKm] = useState(user.state.routeRadiusKm || 30);
  const [center, setCenter] = useState(user.state.routeCenter || { name: "제주시청", lat: 33.4996, lng: 126.5312 });
  const [locationQuery, setLocationQuery] = useState(center.name);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");

  async function searchCenter() {
    const query = locationQuery.trim();
    if (!query) return;
    setMessage("장소를 찾고 있어요.");
    const response = await fetch(`/api/places?q=${encodeURIComponent(query)}`);
    const data = (await response.json()) as { items?: RoutePlace[] };
    const place = data.items?.[0];
    if (!place) {
      setMessage("제주 안에서 장소를 찾지 못했습니다.");
      return;
    }
    setCenter({ name: place.name, lat: place.lat, lng: place.lng });
    setLocationQuery(place.name);
    setMessage(`${place.name}을 중심으로 설정했습니다.`);
  }

  function useCurrentLocation() {
    if (!navigator.geolocation) {
      setMessage("이 기기에서는 위치를 사용할 수 없습니다.");
      return;
    }
    setMessage("현재 위치를 확인하고 있어요.");
    navigator.geolocation.getCurrentPosition(
      (position) => {
        const next = { name: "현재 위치", lat: position.coords.latitude, lng: position.coords.longitude };
        setCenter(next);
        setLocationQuery(next.name);
        setMessage("현재 위치를 중심으로 설정했습니다.");
      },
      () => setMessage("위치 권한을 허용하거나 장소명을 검색해 주세요."),
      { enableHighAccuracy: true, timeout: 10_000 },
    );
  }

  async function completeSetup() {
    setLoading(true);
    setMessage("");
    try {
      const previewParams = new URLSearchParams({ lat: String(center.lat), lng: String(center.lng), radiusKm: String(radiusKm), limit: "4" });
      const previewResponse = await fetch(`/api/tourist-spots?${previewParams}`);
      const preview = (await previewResponse.json()) as { items?: VisitJejuPlace[] };
      if (!preview.items?.length) throw new Error("선택한 반경 안에 현재 추천 관광지가 없습니다. 반경을 넓혀 주세요.");
      const response = await fetch("/api/user/state", {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ onboardingComplete: true, routeTheme: theme, routeRadiusKm: radiusKm, routeCenter: center, chapterId: "myth" }),
      });
      const data = (await response.json()) as { user?: AuthUser; error?: string };
      if (!response.ok || !data.user) throw new Error(data.error || "초기 설정을 저장하지 못했습니다.");
      onComplete(data.user);
    } catch (reason) {
      setMessage(reason instanceof Error ? reason.message : "초기 설정을 저장하지 못했습니다.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="game-stage grid h-[100dvh] place-items-center overflow-hidden">
      <section className="phone-shell grid h-[100dvh] w-full grid-rows-[70px_minmax(0,1fr)_72px] overflow-hidden bg-[#fffaf7] text-[#212124] sm:h-[860px] sm:max-h-[96dvh] sm:w-[420px] sm:rounded-[32px]">
        <header className="flex items-center gap-3 border-b border-[#f0e8e2] px-5">
          <div className="grid h-10 w-10 place-items-center rounded-lg bg-[#ff6f0f] text-white"><Crosshair size={20} /></div>
          <div><p className="text-[10px] font-black text-[#ff6f0f]">첫 탐험 설정</p><h1 className="text-[18px] font-black">어디서 어떤 제주를 만날까요?</h1></div>
        </header>

        <div className="min-h-0 overflow-y-auto px-5 py-4">
          <p className="text-[11px] font-black text-[#565b61]">탐험 시작 위치</p>
          <div className="mt-2 grid grid-cols-[1fr_44px] gap-2">
            <form onSubmit={(event) => { event.preventDefault(); void searchCenter(); }} className="flex h-11 items-center gap-2 rounded-lg border border-[#e4ddd8] bg-white px-3">
              <Search size={16} className="text-[#8c9197]" />
              <input value={locationQuery} onChange={(event) => setLocationQuery(event.target.value)} className="min-w-0 flex-1 bg-transparent text-[12px] font-bold outline-none" placeholder="제주 장소명 검색" />
            </form>
            <button onClick={useCurrentLocation} className="grid h-11 place-items-center rounded-lg bg-[#fff0e5] text-[#ff6f0f]" aria-label="현재 위치 사용"><LocateFixed size={18} /></button>
          </div>
          <p className="mt-2 truncate text-[10px] font-bold text-[#7b8188]">{center.name} · {center.lat.toFixed(4)}, {center.lng.toFixed(4)}</p>

          <p className="mt-5 text-[11px] font-black text-[#565b61]">탐험 반경</p>
          <div className="mt-2 grid grid-cols-4 gap-1.5">
            {[5, 15, 30, 60].map((value) => (
              <button key={value} onClick={() => setRadiusKm(value)} className={`h-10 rounded-lg text-[12px] font-black ${radiusKm === value ? "bg-[#ff6f0f] text-white" : "border border-[#e4ddd8] bg-white text-[#687078]"}`}>{value}km</button>
            ))}
          </div>
          <p className="mt-2 text-[9px] font-bold text-[#92969b]">선택한 거리 밖의 관광지는 루트에 포함하지 않습니다.</p>

          <p className="mt-5 text-[11px] font-black text-[#565b61]">첫 이야기 테마</p>
          <div className="mt-2 grid gap-2">
            {(Object.entries(routeThemeMeta) as Array<[RouteTheme, (typeof routeThemeMeta)[RouteTheme]]>).map(([id, item]) => {
              const Icon = item.icon;
              return (
                <button key={id} onClick={() => setTheme(id)} className={`grid h-14 grid-cols-[36px_1fr_20px] items-center gap-3 rounded-lg border px-3 text-left ${theme === id ? "border-[#ff6f0f] bg-[#fff0e5]" : "border-[#e4e7ea] bg-white"}`}>
                  <span className={`grid h-9 place-items-center rounded-lg ${theme === id ? "bg-[#ff6f0f] text-white" : "bg-[#f2f4f6] text-[#727980]"}`}><Icon size={17} /></span>
                  <span><strong className="block text-[12px] font-black">{item.title}</strong><small className="mt-0.5 block text-[9px] font-bold text-[#858b91]">{item.subtitle}</small></span>
                  {theme === id && <Check size={17} className="text-[#ff6f0f]" />}
                </button>
              );
            })}
          </div>
          {message && <p role="status" className="mt-3 text-[10px] font-bold text-[#c9570b]">{message}</p>}
        </div>

        <div className="border-t border-[#f0e8e2] bg-white px-5 py-3">
          <button onClick={completeSetup} disabled={loading} className="h-12 w-full rounded-lg bg-[#ff6f0f] text-[14px] font-black text-white shadow-[0_10px_24px_rgba(255,111,15,0.2)] disabled:opacity-60">{loading ? "추천 루트 만드는 중" : "이 범위로 탐험 시작"}</button>
        </div>
      </section>
    </main>
  );
}

function AppHeader({
  clearedCount,
  premium,
  profilePhoto,
  onToggleNav,
}: {
  clearedCount: number;
  premium: boolean;
  profilePhoto: string | null;
  onToggleNav: () => void;
}) {
  return (
    <header className="grid grid-cols-[38px_1fr_46px] items-center gap-2 border-b border-[#edf1f5] px-4">
      <div className="grid h-9 place-items-center rounded-lg bg-[#fff0df] text-[#f2693f]">
        <BrandLogo className="h-9 w-9 rounded-lg" />
      </div>
      <div className="min-w-0">
        <h1 className="truncate text-[17px] font-black leading-5">탐라탐락</h1>
        <div className="mt-0.5 flex items-center gap-1 text-[10px] font-bold text-[#7d8792]">
          <MapPin size={11} className="text-[#ff7a1a]" />
          제주 · 투어 {clearedCount}/8
        </div>
      </div>
      <button onClick={onToggleNav} className="relative grid h-10 place-items-center rounded-full border border-[#dde4e9] bg-white text-[#212124] shadow-sm" aria-label="프로필 메뉴 열기">
        {profilePhoto ? <span className="h-8 w-8 rounded-full bg-cover bg-center" role="img" aria-label="프로필 사진" style={{ backgroundImage: `url(${profilePhoto})` }} /> : <CircleUserRound size={21} />}
        <span className={`absolute -right-1 -top-1 grid h-5 w-5 place-items-center rounded-full border-2 border-white shadow-sm ${premium ? "bg-[#ffd788] text-[#212124]" : "bg-[#dce2e8] text-[#77838e]"}`}>
          <Gem size={10} />
        </span>
      </button>
    </header>
  );
}

function MapScreen({
  chapter,
  selectedSpot,
  routeSpots,
  visitPlaces,
  visitStatus,
  clearedCount,
  arrivedSpotIds,
  unlockedChapterIds,
  premium,
  profilePhoto,
  routeTheme,
  routeRadiusKm,
  routeCenter,
  onChooseChapter,
  onSelectSpot,
  onUnlockMission,
  onOpenMission,
  onToggleNav,
  onUpdatePreferences,
}: {
  chapter: Chapter;
  selectedSpot: Spot;
  routeSpots: Spot[];
  visitPlaces: VisitJejuPlace[];
  visitStatus: "loading" | "live" | "fallback";
  clearedCount: number;
  arrivedSpotIds: string[];
  unlockedChapterIds: ChapterId[];
  premium: boolean;
  profilePhoto: string | null;
  routeTheme: RouteTheme;
  routeRadiusKm: number;
  routeCenter: { name: string; lat: number; lng: number };
  onChooseChapter: (chapter: ChapterId) => void;
  onSelectSpot: (spotId: string) => void;
  onUnlockMission: (spotId: string) => void;
  onOpenMission: (spotId: string) => void;
  onToggleNav: () => void;
  onUpdatePreferences: (theme: RouteTheme, radiusKm: number) => void;
}) {
  const [sheetLevel, setSheetLevel] = useState<SheetLevel>("collapsed");
  const [mapMode, setMapMode] = useState<"route" | "spot" | "search">("route");
  const [mapQuery, setMapQuery] = useState("");
  const [searchLocation, setSearchLocation] = useState<MapLocation | null>(null);
  const [searchResults, setSearchResults] = useState<RoutePlace[]>([]);
  const [searching, setSearching] = useState(false);
  const [searchSource, setSearchSource] = useState("");
  const [preferenceOpen, setPreferenceOpen] = useState(false);
  const [draftTheme, setDraftTheme] = useState<RouteTheme>(routeTheme);
  const [draftRadius, setDraftRadius] = useState(routeRadiusKm);
  const [viewerLocation, setViewerLocation] = useState<{ lat: number; lng: number } | null>(null);
  const [dragOffset, setDragOffset] = useState<number | null>(null);
  const [pendingMissionId, setPendingMissionId] = useState<string | null>(null);
  const [arrivalCheck, setArrivalCheck] = useState<"idle" | "checking" | "far" | "error">("idle");
  const [arrivalMessage, setArrivalMessage] = useState("");
  const sheetRef = useRef<HTMLDivElement>(null);
  const routeChipRef = useRef<HTMLDivElement>(null);
  const dragRef = useRef<{ pointerId: number; startY: number; startOffset: number; currentOffset: number; height: number } | null>(null);
  const quickPlaces = routeSpots.slice(0, 3).map((spot) => {
    const fallback = spotToVisitPlace(spot);
    const livePlace = visitPlaces.find((place) => place.title.includes(spot.name));
    return livePlace
      ? { ...fallback, address: livePlace.address, introduction: livePlace.introduction, thumbnail: livePlace.thumbnail }
      : fallback;
  });
  const pendingMission = pendingMissionId ? routeSpots.find((spot) => spot.id === pendingMissionId) ?? getSpot(pendingMissionId) : null;
  const pendingMeta = pendingMission ? missionMeta[pendingMission.type] : null;
  const routeLocations = useMemo(() => routeSpots.map((spot, index) => spotLocation(spot, index + 1)), [routeSpots]);
  const visibleLocations = useMemo(
    () => (mapMode === "search" && searchLocation ? [searchLocation] : routeLocations),
    [mapMode, routeLocations, searchLocation],
  );
  const statusLabel =
    visitStatus === "live" ? "제주 관광빅데이터" : visitStatus === "loading" ? "관광정보 확인중" : "기본 스팟";
  const sheetTransform =
    dragOffset !== null
      ? `translateY(${dragOffset}px)`
      : sheetLevel === "expanded"
        ? "translateY(0)"
        : sheetLevel === "half"
          ? "translateY(calc(100% - 314px))"
          : "translateY(calc(100% - 78px))";

  useEffect(() => {
    routeChipRef.current
      ?.querySelector<HTMLElement>(`[data-route-chip="${selectedSpot.id}"]`)
      ?.scrollIntoView({ behavior: "smooth", block: "nearest", inline: "center" });
  }, [selectedSpot.id]);

  function startSheetDrag(event: PointerEvent<HTMLDivElement>) {
    const sheet = sheetRef.current;
    const parent = sheet?.parentElement;
    if (!sheet || !parent) return;

    const currentOffset = Math.max(0, sheet.getBoundingClientRect().top - parent.getBoundingClientRect().top - 76);
    dragRef.current = {
      pointerId: event.pointerId,
      startY: event.clientY,
      startOffset: currentOffset,
      currentOffset,
      height: sheet.offsetHeight,
    };
    event.currentTarget.setPointerCapture(event.pointerId);
    setDragOffset(currentOffset);
  }

  function moveSheet(event: PointerEvent<HTMLDivElement>) {
    const drag = dragRef.current;
    if (!drag || drag.pointerId !== event.pointerId) return;

    const nextOffset = Math.min(Math.max(0, drag.startOffset + event.clientY - drag.startY), Math.max(0, drag.height - 78));
    drag.currentOffset = nextOffset;
    setDragOffset(nextOffset);
  }

  function finishSheetDrag(event: PointerEvent<HTMLDivElement>) {
    const drag = dragRef.current;
    if (!drag || drag.pointerId !== event.pointerId) return;

    const snapPoints: Array<{ level: SheetLevel; offset: number }> = [
      { level: "expanded", offset: 0 },
      { level: "half", offset: Math.max(0, drag.height - 314) },
      { level: "collapsed", offset: Math.max(0, drag.height - 78) },
    ];
    const nearest = snapPoints.reduce((best, point) =>
      Math.abs(point.offset - drag.currentOffset) < Math.abs(best.offset - drag.currentOffset) ? point : best,
    );

    setSheetLevel(nearest.level);
    setDragOffset(null);
    dragRef.current = null;
  }

  function toggleSheet() {
    setSheetLevel((current) => (current === "collapsed" ? "half" : "collapsed"));
  }

  function requestMission(spotId: string) {
    onSelectSpot(spotId);
    setArrivalCheck("idle");
    setArrivalMessage("");
    setPendingMissionId(spotId);
  }

  function focusSpot(spotId: string) {
    onSelectSpot(spotId);
    setMapMode("spot");
  }

  function openGoogleDirections() {
    window.open(
      `https://www.google.com/maps/dir/?api=1&destination=${selectedSpot.lat},${selectedSpot.lng}&travelmode=walking`,
      "_blank",
      "noopener,noreferrer",
    );
  }

  async function openMapSearch() {
    const query = mapQuery.trim();
    if (!query) return;
    setSearching(true);
    setSearchResults([]);
    const match = routeSpots.find((spot) =>
      [spot.name, spot.area, spot.title, spot.dialect].some((value) => value.toLowerCase().includes(query.toLowerCase())),
    );
    if (match) {
      focusSpot(match.id);
      setSheetLevel("collapsed");
      setSearchSource("현재 루트");
      setSearching(false);
      return;
    }
    const visitMatch = visitPlaces.find((place) => [place.title, place.area, place.address].some((value) => value.toLowerCase().includes(query.toLowerCase())));
    if (visitMatch) {
      setSearchLocation({ id: `visit-${visitMatch.id}`, name: visitMatch.title, subtitle: visitMatch.address || visitMatch.area, lat: visitMatch.lat, lng: visitMatch.lng, index: 1 });
      setMapMode("search");
      setSheetLevel("collapsed");
      setSearchSource("제주 관광 데이터");
      setSearching(false);
      return;
    }
    try {
      const response = await fetch(`/api/places?q=${encodeURIComponent(query)}`);
      const data = (await response.json()) as { items?: RoutePlace[]; source?: string };
      const items = data.items || [];
      setSearchResults(items);
      setSearchSource(data.source === "google-places" ? "Google Places" : "제주 장소 검색");
      const place = items[0];
      if (!place) return;
      setSearchLocation({ ...place, id: `search-${place.id}`, subtitle: place.address || "제주 장소", index: 1 });
      setMapMode("search");
      setSheetLevel("collapsed");
    } catch {
      setSearchSource("검색 결과를 불러오지 못했습니다");
    } finally {
      setSearching(false);
    }
  }

  function selectSearchResult(place: RoutePlace) {
    setMapQuery(place.name);
    setSearchLocation({ ...place, id: `search-${place.id}`, subtitle: place.address || "제주 장소", index: 1 });
    setMapMode("search");
    setSearchResults([]);
    setSheetLevel("collapsed");
  }

  function locateNearestSpot() {
    if (!navigator.geolocation || !routeSpots.length) return;
    navigator.geolocation.getCurrentPosition((position) => {
      setViewerLocation({ lat: position.coords.latitude, lng: position.coords.longitude });
      const nearest = routeSpots.reduce((best, spot) => {
        const bestDistance = distanceInMeters(position.coords.latitude, position.coords.longitude, best.lat, best.lng);
        const spotDistance = distanceInMeters(position.coords.latitude, position.coords.longitude, spot.lat, spot.lng);
        return spotDistance < bestDistance ? spot : best;
      });
      focusSpot(nearest.id);
      const meters = distanceInMeters(position.coords.latitude, position.coords.longitude, nearest.lat, nearest.lng);
      const arrivalRadius = Math.max(150, position.coords.accuracy || 0);
      if (meters <= arrivalRadius) {
        onUnlockMission(nearest.id);
        setSheetLevel("half");
      }
    });
  }

  function confirmMission() {
    if (!pendingMissionId) return;
    const missionId = pendingMissionId;
    const mission = routeSpots.find((spot) => spot.id === missionId) ?? getSpot(missionId);

    if (arrivedSpotIds.includes(missionId)) {
      setPendingMissionId(null);
      onOpenMission(missionId);
      return;
    }

    if (!navigator.geolocation) {
      setArrivalCheck("error");
      setArrivalMessage("이 기기에서는 위치 확인을 사용할 수 없습니다.");
      return;
    }

    setArrivalCheck("checking");
    setArrivalMessage("GPS로 현재 위치를 확인하고 있습니다.");
    navigator.geolocation.getCurrentPosition(
      (position) => {
        const meters = distanceInMeters(position.coords.latitude, position.coords.longitude, mission.lat, mission.lng);
        const arrivalRadius = Math.max(150, position.coords.accuracy || 0);

        if (meters <= arrivalRadius) {
          onUnlockMission(missionId);
          setPendingMissionId(null);
          onOpenMission(missionId);
          return;
        }

        setArrivalCheck("far");
        setArrivalMessage(`미션 장소까지 약 ${meters < 1000 ? `${Math.round(meters)}m` : `${(meters / 1000).toFixed(1)}km`} 남았습니다.`);
      },
      (error) => {
        setArrivalCheck("error");
        setArrivalMessage(error.code === 1 ? "위치 권한을 허용한 뒤 다시 확인해 주세요." : "현재 위치를 확인하지 못했습니다. 잠시 후 다시 시도해 주세요.");
      },
      { enableHighAccuracy: true, timeout: 10_000, maximumAge: 5_000 },
    );
  }

  return (
    <section className="relative h-full w-full overflow-hidden bg-[#e9f1f7]">
      <MapFrame
        title={mapMode === "route" ? `${chapter.title} 경로 지도` : mapMode === "search" ? `${mapQuery} 검색 지도` : `${selectedSpot.name} 지도`}
        locations={visibleLocations}
        selectedId={mapMode === "route" ? undefined : mapMode === "search" ? searchLocation?.id : selectedSpot.id}
        onSelect={(id) => {
          if (routeSpots.some((spot) => spot.id === id)) focusSpot(id);
        }}
        className="!rounded-none !shadow-none"
        fill
      />

      {!routeSpots.length && (
        <div className="absolute inset-x-5 top-1/2 z-20 -translate-y-1/2 rounded-lg bg-white/95 p-5 text-center shadow-[0_18px_50px_rgba(25,58,84,0.22)] backdrop-blur-sm">
          {visitStatus === "loading" ? <span className="mx-auto block h-6 w-6 animate-spin rounded-full border-2 border-[#ffd3b5] border-t-[#ff6f0f]" /> : <MapPin size={24} className="mx-auto text-[#ff6f0f]" />}
          <h3 className="mt-3 text-[15px] font-black">{visitStatus === "loading" ? "반경 안의 제주 스팟을 찾는 중" : "이 반경에는 추천 스팟이 없어요"}</h3>
          <p className="mt-1 text-[10px] font-bold text-[#78838d]">설정한 중심점에서 {routeRadiusKm}km 안의 좌표만 경로에 사용합니다.</p>
          {visitStatus !== "loading" && <button onClick={() => setPreferenceOpen(true)} className="mt-4 h-10 w-full rounded-lg bg-[#ff6f0f] text-[11px] font-black text-white">추천 반경 다시 설정</button>}
        </div>
      )}

      <div className="absolute inset-x-3 top-2 z-20">
        <div className="grid h-12 grid-cols-[1fr_38px] items-center gap-1.5 rounded-lg bg-white px-2 shadow-[0_10px_28px_rgba(25,58,84,0.18)]">
          <form onSubmit={(event) => { event.preventDefault(); openMapSearch(); }} className="flex min-w-0 items-center gap-2">
            <Search size={16} className="shrink-0 text-[#8c97a2]" />
            <input
              value={mapQuery}
              onChange={(event) => { setMapQuery(event.target.value); setSearchResults([]); }}
              className="min-w-0 flex-1 bg-transparent text-[12px] font-bold text-[#212124] outline-none placeholder:text-[#8c97a2]"
              placeholder="Google 지도 장소 검색"
              aria-label="제주 지도 검색"
            />
            <button type="submit" disabled={searching} className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-[#fff0e5] text-[#ff6f0f] disabled:opacity-60" aria-label="지도 검색 실행">
              <Search size={15} />
            </button>
          </form>
          <button onClick={onToggleNav} className="relative grid h-9 place-items-center rounded-full bg-[#212124] text-white" aria-label="프로필 메뉴 열기">
            {profilePhoto ? <span className="h-8 w-8 rounded-full bg-cover bg-center" role="img" aria-label="프로필 사진" style={{ backgroundImage: `url(${profilePhoto})` }} /> : <CircleUserRound size={19} />}
            <span className={`absolute -right-1 -top-1 grid h-[18px] w-[18px] place-items-center rounded-full border-2 border-white ${premium ? "bg-[#ffd788] text-[#212124]" : "bg-[#dce2e8] text-[#77838e]"}`}><Gem size={9} /></span>
          </button>
        </div>

        <div className="mt-1.5 grid min-w-0 grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto] gap-1.5">
          {chapters.map((item) => (
            <button
              key={item.id}
              onClick={() => onChooseChapter(item.id)}
              className={`flex h-8 min-w-0 items-center justify-center gap-1 truncate rounded-full px-2 text-[11px] font-black shadow-sm ${
                chapter.id === item.id ? "bg-[#ff6f0f] text-white" : "bg-white/95 text-[#66717c]"
              }`}
            >
              {item.locked && !unlockedChapterIds.includes(item.id) && <LockKeyhole size={11} />}
              {item.title}
            </button>
          ))}
          <button onClick={() => { setDraftTheme(routeTheme); setDraftRadius(routeRadiusKm); setPreferenceOpen(true); }} className="flex h-8 items-center gap-1.5 rounded-full bg-white/95 px-2.5 text-[10px] font-black text-[#212124] shadow-sm" aria-label="추천 반경과 테마 수정">
            <span className={`h-2 w-2 rounded-full ${visitStatus === "live" ? "bg-[#ff6f0f]" : "bg-[#f2693f]"}`} />
            {clearedCount}/8 · {routeRadiusKm}km
          </button>
        </div>

        {searchResults.length > 0 && (
          <div className="mt-2 max-h-[210px] overflow-y-auto rounded-lg bg-white p-1.5 shadow-[0_16px_36px_rgba(25,58,84,0.24)]" aria-label={`${searchSource} 검색 결과`}>
            <div className="flex items-center justify-between px-2 py-1 text-[9px] font-black text-[#8a929a]"><span>{searchSource}</span><span>{searchResults.length}곳</span></div>
            {searchResults.map((place) => (
              <button key={place.id} onClick={() => selectSearchResult(place)} className="grid w-full grid-cols-[34px_1fr] items-center gap-2 rounded-lg px-2 py-2 text-left hover:bg-[#fff4ec]">
                <span className="grid h-8 w-8 place-items-center rounded-lg bg-[#fff0e5] bg-cover bg-center text-[#ff6f0f]" style={place.thumbnail ? { backgroundImage: `url(${place.thumbnail})` } : undefined}>{!place.thumbnail && <MapPin size={15} />}</span>
                <span className="min-w-0"><strong className="block truncate text-[11px]">{place.name}</strong><small className="mt-0.5 block truncate text-[9px] font-bold text-[#8a929a]">{place.address}</small></span>
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="absolute right-3 top-[98px] z-20 grid gap-2">
        <MapToolButton label="가까운 스팟 찾기" icon={LocateFixed} active={mapMode === "spot"} onClick={locateNearestSpot} />
      </div>

      <div
        ref={sheetRef}
        className={`absolute inset-x-0 bottom-0 top-[76px] z-30 will-change-transform ${routeSpots.length ? "" : "hidden"}`}
        style={{
          transform: sheetTransform,
          transition: dragOffset === null ? "transform 260ms cubic-bezier(0.22, 1, 0.36, 1)" : "none",
        }}
      >
        <div
          ref={routeChipRef}
          className={`absolute inset-x-3 -top-12 grid grid-cols-4 gap-1.5 ${
            sheetLevel === "expanded" && dragOffset === null ? "pointer-events-none opacity-0" : "opacity-100"
          }`}
        >
          {routeSpots.map((spot, index) => {
            const selected = selectedSpot.id === spot.id;
            return (
              <button
                key={spot.id}
                data-route-chip={spot.id}
                onClick={() => focusSpot(spot.id)}
                className={`grid h-9 min-w-0 grid-cols-[18px_1fr] items-center gap-1 rounded-full px-1.5 text-[10px] font-black shadow-sm ${
                  selected ? "bg-[#ff6f0f] text-white" : "bg-white/94 text-[#58636f]"
                }`}
              >
                <span className={`grid h-[18px] place-items-center rounded-full text-[10px] ${selected ? "bg-white/18" : "bg-[#fff0e5]"}`}>
                  {index + 1}
                </span>
                <span className="max-h-6 overflow-hidden break-keep text-center leading-3">{spot.name}</span>
              </button>
            );
          })}
        </div>

        <div className="h-full overflow-hidden rounded-t-[20px] bg-white shadow-[0_-12px_34px_rgba(25,58,84,0.2)]">
          <div className="h-[78px] border-b border-[#edf1f5] px-4">
            <div
              className="flex h-6 cursor-grab touch-none items-center justify-center active:cursor-grabbing"
              onPointerDown={startSheetDrag}
              onPointerMove={moveSheet}
              onPointerUp={finishSheetDrag}
              onPointerCancel={finishSheetDrag}
            >
              <span className="h-1 w-10 rounded-full bg-[#cbd2d9]" />
            </div>
            <div className="grid h-[48px] grid-cols-[1fr_40px] items-center gap-2">
              <div className="min-w-0">
                <p className="truncate text-[11px] font-black text-[#ff6f0f]">{chapter.price} · {chapter.subtitle}</p>
                <h2 className="truncate text-[19px] font-black leading-6">{selectedSpot.name}</h2>
              </div>
              <button
                onClick={toggleSheet}
                className="grid h-9 place-items-center rounded-lg bg-[#f1f6fc] text-[#ff6f0f]"
                aria-label={sheetLevel === "collapsed" ? "장소 정보 올리기" : "장소 정보 접기"}
              >
                {sheetLevel === "collapsed" ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
              </button>
            </div>
          </div>

          <div className="h-[calc(100%-78px)] overflow-y-auto overscroll-contain px-4 pb-8 pt-3">
            <div className="grid grid-cols-[1fr_44px] items-start gap-2">
              <div className="min-w-0">
                <p className="text-[12px] font-bold leading-5 text-[#6f7985]">{selectedSpot.clue}</p>
                <p className={`mt-1 inline-flex rounded-full px-2 py-1 text-[10px] font-black ${premium ? "bg-[#fff0e5] text-[#c9570b]" : "bg-[#fff0ea] text-[#c14e31]"}`}>
                  {premium ? `PREMIUM 적용 · ${selectedSpot.area} · ${selectedSpot.partner}` : `패스 해금 시 · ${selectedSpot.partner}`}
                </p>
              </div>
              <button className="grid h-11 place-items-center rounded-lg bg-[#f3f8fe] text-[#ff6f0f]" aria-label="저장">
                <Star size={18} />
              </button>
            </div>

            <div className="mt-3 grid grid-cols-2 gap-2">
              <button onClick={openGoogleDirections} className="flex h-11 items-center justify-center gap-2 rounded-lg bg-[#fff2e8] text-[13px] font-black text-[#ff6f0f]"><Navigation size={16} /> 길찾기</button>
              <button
                onClick={() => requestMission(selectedSpot.id)}
                disabled={!arrivedSpotIds.includes(selectedSpot.id)}
                className="h-11 rounded-lg bg-[#ff6f0f] px-2 text-[12px] font-black text-white disabled:bg-[#dce3e9] disabled:text-[#7b8792]"
              >
                {arrivedSpotIds.includes(selectedSpot.id) ? "미션 입장" : "현장 도착 후 활성화"}
              </button>
            </div>

            <div className="mt-4 flex items-center justify-between">
              <h3 className="text-[13px] font-black">주변 추천</h3>
              <span className="text-[10px] font-bold text-[#8d96a0]">{statusLabel}</span>
            </div>

            <div className="mt-2 grid gap-2">
              {quickPlaces.map((place, index) => {
                const missionSpot = routeSpots.find((spot) => spot.id === place.id);
                const reference = viewerLocation || routeCenter;
                const placeDistance = distanceInMeters(reference.lat, reference.lng, place.lat, place.lng);
                const distanceLabel = placeDistance < 1000 ? `${Math.round(placeDistance)}m` : `${(placeDistance / 1000).toFixed(1)}km`;
                return (
                  <button
                    key={place.id}
                    onClick={() => {
                      if (!missionSpot) return;
                      focusSpot(missionSpot.id);
                      setSheetLevel("collapsed");
                    }}
                    className="grid min-w-0 grid-cols-[72px_1fr_20px] items-center gap-3 rounded-lg border border-[#edf0f3] bg-[#f7f9fb] p-2 text-left"
                    aria-label={missionSpot ? `${place.title} 지도 핀 보기` : `${place.title} 장소 정보`}
                  >
                    <span
                      role="img"
                      aria-label={`${place.title} 대표 이미지`}
                      className="relative block h-[58px] w-[72px] overflow-hidden rounded-md bg-cover bg-center"
                      style={{ backgroundImage: `url(${place.thumbnail || "/jeju-map-fallback.webp"})` }}
                    >
                      <span className="absolute left-1.5 top-1.5 grid h-5 w-5 place-items-center rounded-full bg-[#ff6f0f] text-[9px] font-black text-white shadow-sm">{index + 1}</span>
                    </span>
                    <span className="min-w-0">
                      <span className="block truncate text-[12px] font-black">{place.title}</span>
                      <span className="mt-1 block truncate text-[10px] font-bold text-[#8d96a0]">{place.area || place.address}</span>
                      <span className="mt-1 block text-[9px] font-black text-[#ff6f0f]">{viewerLocation ? "현재 위치" : "시작점"}에서 {distanceLabel}</span>
                    </span>
                    <Navigation size={16} className="text-[#ff6f0f]" />
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      {preferenceOpen && (
        <div className="absolute inset-0 z-50 grid place-items-end bg-[#35271f]/42 backdrop-blur-[2px]" onClick={() => setPreferenceOpen(false)}>
          <div className="w-full rounded-t-[20px] bg-white p-5 shadow-[0_-18px_50px_rgba(25,58,84,0.24)]" onClick={(event) => event.stopPropagation()}>
            <div className="flex items-center justify-between">
              <div><p className="text-[10px] font-black text-[#ff6f0f]">ROUTE RECOMMENDATION</p><h3 className="mt-0.5 text-[19px] font-black">추천 범위 다시 설정</h3></div>
              <button onClick={() => setPreferenceOpen(false)} className="grid h-9 w-9 place-items-center rounded-lg bg-[#f2f4f6]" aria-label="추천 설정 닫기"><X size={17} /></button>
            </div>
            <p className="mt-1 text-[10px] font-bold text-[#7b848d]">{routeCenter.name}을 기준으로 새 관광지 루트를 만듭니다.</p>

            <p className="mt-5 text-[10px] font-black text-[#59616a]">탐험 반경</p>
            <div className="mt-2 grid grid-cols-4 gap-1.5">
              {[5, 15, 30, 60].map((value) => (
                <button key={value} onClick={() => setDraftRadius(value)} className={`h-10 rounded-lg text-[11px] font-black ${draftRadius === value ? "bg-[#ff6f0f] text-white" : "border border-[#e3e7ea] bg-white text-[#687078]"}`}>{value}km</button>
              ))}
            </div>

            <p className="mt-5 text-[10px] font-black text-[#59616a]">이야기 테마</p>
            <div className="mt-2 grid grid-cols-3 gap-1.5">
              {(Object.entries(routeThemeMeta) as Array<[RouteTheme, (typeof routeThemeMeta)[RouteTheme]]>).map(([id, item]) => {
                const Icon = item.icon;
                return (
                  <button key={id} onClick={() => setDraftTheme(id)} className={`grid h-16 place-items-center content-center gap-1 rounded-lg border text-[10px] font-black ${draftTheme === id ? "border-[#ff6f0f] bg-[#fff0e5] text-[#c9570b]" : "border-[#e3e7ea] bg-white text-[#6e7780]"}`}>
                    <Icon size={17} />{item.title}
                  </button>
                );
              })}
            </div>

            <button onClick={() => { onUpdatePreferences(draftTheme, draftRadius); setPreferenceOpen(false); setMapMode("route"); }} className="mt-5 h-12 w-full rounded-lg bg-[#ff6f0f] text-[13px] font-black text-white shadow-[0_10px_24px_rgba(255,111,15,0.2)]">새 추천 루트 만들기</button>
          </div>
        </div>
      )}

      {pendingMission && pendingMeta && (
        <div className="absolute inset-0 z-50 grid place-items-center bg-[#35271f]/38 px-5 backdrop-blur-[2px]" onClick={() => setPendingMissionId(null)}>
          <div
            className="mission-dialog w-full max-w-[340px] rounded-lg bg-white p-5 shadow-[0_24px_64px_rgba(16,43,36,0.3)]"
            role="dialog"
            aria-modal="true"
            aria-labelledby="mission-confirm-title"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="flex items-center gap-3">
              <div className={`grid h-11 w-11 shrink-0 place-items-center rounded-lg ${pendingMeta.color}`}>
                <pendingMeta.icon size={20} />
              </div>
              <div className="min-w-0">
                <p className="text-[11px] font-black text-[#f2693f]">{pendingMeta.label} 미션</p>
                <h3 id="mission-confirm-title" className="truncate text-[18px] font-black">{pendingMission.name}으로 이동할까요?</h3>
              </div>
            </div>
            <div className={`mt-4 rounded-lg p-3 text-[12px] font-bold leading-5 ${
              arrivalCheck === "far" || arrivalCheck === "error" ? "bg-[#fff0ea] text-[#b54724]" : "bg-[#f6f8fb] text-[#68737e]"
            }`}>
              <p className="font-black text-[#212124]">{pendingMission.title}</p>
              <p className="mt-1">
                {arrivedSpotIds.includes(pendingMission.id)
                  ? "현장 도착 확인이 완료되어 바로 시작할 수 있습니다."
                  : arrivalMessage || "GPS로 현장 도착을 확인하면 미션이 해금됩니다."}
              </p>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-2">
              <button onClick={() => setPendingMissionId(null)} className="h-11 rounded-lg bg-[#edf1f5] text-[13px] font-black text-[#5f6974]">
                취소
              </button>
              <button
                onClick={confirmMission}
                disabled={arrivalCheck === "checking"}
                className="h-11 rounded-lg bg-[#ff6f0f] text-[13px] font-black text-white disabled:bg-[#ffc79f]"
              >
                {arrivalCheck === "checking"
                  ? "위치 확인 중"
                  : arrivedSpotIds.includes(pendingMission.id)
                    ? "미션 시작"
                    : arrivalCheck === "far" || arrivalCheck === "error"
                      ? "다시 확인"
                      : "도착 확인"}
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}

function MapToolButton({
  label,
  icon: Icon,
  active = false,
  onClick,
}: {
  label: string;
  icon: IconComponent;
  active?: boolean;
  onClick?: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className={`grid h-9 w-9 place-items-center rounded-lg shadow-[0_8px_18px_rgba(25,58,84,0.14)] ${
        active ? "bg-[#ff6f0f] text-white" : "bg-white/95 text-[#4f5b67]"
      }`}
      aria-label={label}
    >
      <Icon size={18} />
    </button>
  );
}

function MissionScreen({
  spot,
  reward,
  answer,
  showDialect,
  cleared,
  correct,
  arrived,
  onAnswer,
  onClear,
  onBackToMap,
  onViewDex,
  onToggleDialect,
  onDemoArrive,
  premium,
}: {
  spot: Spot;
  reward: Reward;
  answer: string;
  showDialect: boolean;
  cleared: boolean;
  correct: boolean;
  arrived: boolean;
  onAnswer: (answer: string) => void;
  onClear: () => void;
  onBackToMap: () => void;
  onViewDex: () => void;
  onToggleDialect: () => void;
  onDemoArrive: () => void;
  premium: boolean;
}) {
  const [showRewardReveal, setShowRewardReveal] = useState(false);
  const meta = missionMeta[spot.type];
  const MissionIcon = meta.icon;

  function completeMission() {
    if (cleared || !correct) return;
    onClear();
    setShowRewardReveal(true);
  }

  if (!arrived) {
    return (
      <section className="relative h-full overflow-hidden rounded-lg bg-[#d8ecff]">
        <MapFrame locations={[spotLocation(spot, 1)]} selectedId={spot.id} title={`${spot.name} 도착 확인 지도`} className="!shadow-none" fill />
        <div className="absolute inset-0 bg-white/42 backdrop-blur-[1px]" />
        <div className="absolute inset-x-5 bottom-5 rounded-lg bg-white p-5 text-center shadow-[0_20px_50px_rgba(25,58,84,0.22)]">
          <div className="mx-auto grid h-12 w-12 place-items-center rounded-lg bg-[#212124] text-white">
            <LockKeyhole size={21} />
          </div>
          <p className="mt-3 text-[11px] font-black text-[#f2693f]">{spot.name} · 현장 해금</p>
          <h2 className="mt-1 text-[20px] font-black">도착하면 미션이 열립니다</h2>
          <p className="mx-auto mt-2 max-w-[260px] text-[12px] font-bold leading-5 text-[#6f7985]">
            지도에서 장소를 선택하고 GPS 도착 확인을 완료해 주세요.
          </p>
          <div className="mt-4 grid grid-cols-2 gap-2">
            <button onClick={onBackToMap} className="h-11 rounded-lg bg-[#fff2e8] text-[12px] font-black text-[#ff6f0f]">지도에서 확인</button>
            <button onClick={onDemoArrive} className="h-11 rounded-lg bg-[#ff6f0f] text-[12px] font-black text-white">데모 도착 처리</button>
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className="relative grid h-full grid-rows-[176px_minmax(0,1fr)_54px] gap-3">
      <MapFrame locations={[spotLocation(spot, 1)]} selectedId={spot.id} title={`${spot.name} 지도`} />

      <div className="grid min-h-0 grid-rows-[38px_1fr_76px] gap-2 rounded-lg bg-white p-3 shadow-[0_10px_30px_rgba(47,116,255,0.10)]">
        <div className="grid grid-cols-[1fr_auto_auto] items-center gap-2">
          <div className="min-w-0">
            <p className="text-[11px] font-black text-[#ff7a1a]">{spot.area}</p>
            <h2 className="truncate text-[19px] font-black">{spot.title}</h2>
          </div>
          <span className={`flex items-center gap-1 rounded-full px-2 py-1 text-[11px] font-black ${meta.color}`}>
            <MissionIcon size={13} />
            {meta.label}
          </span>
          {cleared && <BadgeCheck size={21} className="text-[#ff6f0f]" />}
        </div>

        <div className="relative min-h-0 rounded-lg bg-[#f8fafc] p-3">
          <p className="line-clamp-2 text-[13px] font-bold leading-5 text-[#58636f]">{spot.clue}</p>
          <p className={`mt-1 text-[10px] font-black ${premium ? "text-[#c9570b]" : "text-[#c14e31]"}`}>
            {premium ? `PREMIUM 혜택 적용 · ${spot.partner}` : `패스 이용 시 ${spot.partner}`}
          </p>
          <button
            onClick={onToggleDialect}
            className="mt-2 inline-flex items-center gap-1 rounded-full bg-white px-3 py-1 text-[12px] font-black text-[#212124]"
          >
            <span>💬</span>
            {spot.dialect}
          </button>
          {showDialect && (
            <div className="absolute bottom-3 right-3 max-w-[150px] rounded-lg bg-[#212124] p-2 text-[11px] font-bold leading-4 text-white shadow-xl">
              {spot.dialectHelp}
            </div>
          )}
        </div>

        {spot.type === "quiz" ? (
          <div className="grid grid-cols-3 gap-2">
            {spot.options?.map((option) => (
              <button
                key={option}
                onClick={() => onAnswer(option)}
                className={`rounded-lg text-[12px] font-black ${
                  answer === option ? "bg-[#ff7a1a] text-white" : "bg-[#fff2d1] text-[#6f5234]"
                }`}
              >
                {option}
              </button>
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-[1fr_116px] gap-2">
            <div className="rounded-lg bg-[#fff2d1] p-3">
              <p className="text-[11px] font-black text-[#9a5a00]">해금 보상</p>
              <p className="truncate text-[14px] font-black">{reward.name}</p>
            </div>
            <div className="grid place-items-center rounded-lg bg-[#212124] text-[12px] font-black text-white">
              {spot.type === "photo" ? "사진 인증" : "도착 확인"}
            </div>
          </div>
        )}
      </div>

      <button
        onClick={completeMission}
        disabled={cleared || !correct}
        className="rounded-lg bg-[#f2693f] text-[15px] font-black text-white disabled:bg-[#dce2e8] disabled:text-[#7c8793]"
      >
        {cleared ? `${reward.name} 획득 완료` : correct ? `${reward.name} 열기` : "정답을 골라주세요"}
      </button>

      {showRewardReveal && (
        <div className="reward-reveal absolute inset-0 z-40 grid place-items-center overflow-hidden rounded-lg bg-[#35271f]/82 px-5 text-white backdrop-blur-[4px]">
          <span className="reward-spark reward-spark-1">✦</span>
          <span className="reward-spark reward-spark-2">✦</span>
          <span className="reward-spark reward-spark-3">◆</span>
          <span className="reward-spark reward-spark-4">✦</span>
          <div className="relative z-10 w-full max-w-[300px] text-center">
            <p className="text-[12px] font-black text-[#ffd788]">도감 등록 완료</p>
            <div className="reward-token mx-auto mt-5 grid h-28 w-28 place-items-center rounded-full border-[6px] border-white/28 bg-[#fff0c7] text-[52px] text-[#212124] shadow-[0_0_0_12px_rgba(255,255,255,0.08),0_24px_60px_rgba(0,0,0,0.28)]">
              {reward.image ? <span role="img" aria-label={reward.name} className="h-[88px] w-[88px] bg-contain bg-center bg-no-repeat" style={{ backgroundImage: `url(${reward.image})` }} /> : reward.icon}
            </div>
            <h2 className="mt-5 text-[27px] font-black">{reward.name}</h2>
            <p className="mt-2 text-[12px] font-bold text-white/72">{reward.description}</p>
            <div className="mt-6 grid grid-cols-2 gap-2">
              <button onClick={() => setShowRewardReveal(false)} className="h-11 rounded-lg bg-white/14 text-[13px] font-black text-white">
                계속하기
              </button>
              <button onClick={onViewDex} className="h-11 rounded-lg bg-[#ffd788] text-[13px] font-black text-[#212124]">
                도감 확인
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}

function DexScreen({ clearedRewards }: { clearedRewards: Set<string> }) {
  const [roomOpen, setRoomOpen] = useState(false);
  const [roomReward, setRoomReward] = useState<Reward | null>(null);
  const [activeRewardId, setActiveRewardId] = useState<string | null>(null);
  const [roomMotions, setRoomMotions] = useState<CSSProperties[]>([]);
  const interactionTimerRef = useRef<number | null>(null);
  const collected = rewards.filter((reward) => clearedRewards.has(reward.id));
  const collectionPercent = Math.round((clearedRewards.size / rewards.length) * 100);

  useEffect(() => () => {
    if (interactionTimerRef.current) window.clearTimeout(interactionTimerRef.current);
  }, []);

  function interactWithReward(reward: Reward) {
    if (interactionTimerRef.current) window.clearTimeout(interactionTimerRef.current);
    setActiveRewardId(reward.id);
    interactionTimerRef.current = window.setTimeout(() => {
      setActiveRewardId(null);
      setRoomReward(reward);
    }, 760);
  }

  function openTreasureRoom() {
    setRoomMotions(treasureLaneAnchors.map((lane) => {
      const distance = randomBetween(20, 40);
      const duration = randomBetween(5.4, 8.8);
      return {
        left: `${lane.left + randomBetween(-3, 3)}%`,
        bottom: `${lane.bottom + randomBetween(-2, 2)}%`,
        animationDelay: `${randomBetween(-duration, 0)}s`,
        animationDuration: `${duration}s`,
        "--treasure-mid-x": `${distance * 0.52}px`,
        "--treasure-far-x": `${distance}px`,
        "--treasure-mid-y": `${randomBetween(-13, -6)}px`,
        "--treasure-far-y": `${randomBetween(-7, 2)}px`,
      } as CSSProperties;
    }));
    setRoomOpen(true);
  }

  if (roomOpen) {
    return (
      <section className="grid h-full grid-rows-[52px_minmax(0,1fr)_52px] overflow-hidden rounded-lg border border-[#eadfd7] bg-[#fff8f2]">
        <header className="grid grid-cols-[38px_1fr_38px] items-center gap-2 border-b border-[#eadfd7] bg-white px-3">
          <button onClick={() => setRoomOpen(false)} className="grid h-9 place-items-center rounded-lg bg-[#f3f4f5]" aria-label="도감 목록으로 돌아가기"><ChevronLeft size={18} /></button>
          <div className="text-center"><p className="text-[9px] font-black text-[#ff6f0f]">MY TREASURE ROOM</p><h2 className="text-[15px] font-black">탐라 보물 테라리움</h2></div>
          <span className="text-center text-[11px] font-black text-[#ff6f0f]">{collected.length}</span>
        </header>

        <div className="terrarium-room relative min-h-0 overflow-hidden" aria-label="수집한 보물이 움직이는 테라리움 방">
          {collected.length ? collected.map((reward, index) => {
            const motion = roomMotions[index] ?? treasureLaneAnchors[index];
            return (
              <button
                key={reward.id}
                onClick={() => interactWithReward(reward)}
                className={`treasure-creature ${activeRewardId === reward.id ? "is-interacting" : ""}`}
                style={motion}
                aria-label={`${reward.name} 획득 이야기 보기`}
              >
                <span className="treasure-walker" style={{ animationDelay: motion.animationDelay, animationDuration: motion.animationDuration }}>
                  <span className="treasure-body">
                    <span
                      role="img"
                      aria-label={reward.name}
                      className="treasure-visual"
                      style={{
                        ...(reward.image ? { backgroundImage: `url(${reward.image})` } : {}),
                        animationDelay: motion.animationDelay,
                        animationDuration: motion.animationDuration,
                      }}
                    >{!reward.image && reward.icon}</span>
                  </span>
                  <strong>{reward.name}</strong>
                  {activeRewardId === reward.id && <span className="treasure-reaction" aria-hidden="true">혼저옵서예!</span>}
                </span>
              </button>
            );
          }) : (
            <div className="absolute inset-x-5 top-1/2 -translate-y-1/2 rounded-lg bg-white/90 p-5 text-center shadow-sm">
              <LockKeyhole size={25} className="mx-auto text-[#ff6f0f]" />
              <p className="mt-2 text-[14px] font-black">첫 보물을 기다리고 있어요</p>
              <p className="mt-1 text-[10px] font-bold text-[#858b91]">현장 미션을 완료하면 이 방에서 움직이기 시작합니다.</p>
            </div>
          )}
          {roomReward && (
            <div className="mission-dialog absolute inset-x-5 top-[156px] z-10 rounded-lg border border-[#ffd5b8] bg-white p-4 shadow-[0_16px_40px_rgba(73,52,38,0.2)]">
              <button onClick={() => setRoomReward(null)} className="absolute right-2 top-2 grid h-8 w-8 place-items-center rounded-lg bg-[#f2f3f4]" aria-label="보물 이야기 닫기"><X size={15} /></button>
              <div className="grid grid-cols-[58px_1fr] items-center gap-3 pr-7">
                <span role="img" aria-label={roomReward.name} className="grid h-[58px] place-items-center rounded-lg bg-[#fff2e8] bg-contain bg-center bg-no-repeat text-[24px] font-black" style={roomReward.image ? { backgroundImage: `url(${roomReward.image})` } : undefined}>{!roomReward.image && roomReward.icon}</span>
                <div><p className="text-[9px] font-black text-[#ff6f0f]">{roomReward.group}</p><h3 className="mt-1 text-[16px] font-black">{roomReward.name}</h3></div>
              </div>
              <p className="mt-3 text-[10px] font-bold leading-4 text-[#777d83]">{roomReward.description}</p>
            </div>
          )}
        </div>

        <div className="flex items-center justify-center gap-2 border-t border-[#eadfd7] bg-white px-3 text-[10px] font-bold text-[#777d83]"><Sparkles size={13} className="text-[#ff6f0f]" /> 보물을 누르면 이름과 획득 이야기를 볼 수 있어요</div>
      </section>
    );
  }

  return (
    <section className="grid h-full grid-rows-[112px_minmax(0,1fr)_72px] gap-3">
      <div className="relative grid grid-cols-[1fr_96px] items-center gap-3 overflow-hidden rounded-lg bg-[#212124] p-4 text-white shadow-[0_16px_34px_rgba(33,33,36,0.18)]">
        <span className="absolute inset-y-0 left-0 w-1.5 bg-[#ff6f0f]" />
        <div className="min-w-0">
          <p className="flex items-center gap-1.5 text-[10px] font-black text-[#ffb27d]"><Gem size={12} /> JEJU TREASURE ARCHIVE</p>
          <div className="mt-1 flex items-end gap-2"><h2 className="text-[29px] font-black leading-8">{clearedRewards.size}<span className="text-[17px] text-white/55">/{rewards.length}</span></h2><span className="pb-0.5 text-[11px] font-bold text-white/68">수집 완료</span></div>
          <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-white/12"><div className="h-full rounded-full bg-[#ff6f0f]" style={{ width: `${collectionPercent}%` }} /></div>
          <p className="mt-1.5 truncate text-[9px] font-bold text-white/58">설화 4 · 무속·민속 4</p>
        </div>
        <div className="relative grid h-[82px] place-items-center rounded-lg border border-white/10 bg-white/8">
          <Trophy size={34} className="text-[#ffd08f]" />
          <span className="absolute bottom-2 rounded-full bg-[#ff6f0f] px-2 py-0.5 text-[8px] font-black">{collectionPercent}%</span>
        </div>
      </div>

      <div className="grid min-h-0 grid-cols-2 gap-2">
        {rewards.map((reward) => {
          const unlocked = clearedRewards.has(reward.id);
          return (
            <div
              key={reward.id}
              className={`grid grid-cols-[40px_1fr] items-center gap-2 rounded-lg border p-2 ${
                unlocked ? "border-[#ffe0ca] bg-white" : "border-[#edf0f3] bg-[#f7f8fa] text-[#8d96a0]"
              }`}
            >
              <div className={`grid h-10 place-items-center rounded-lg bg-contain bg-center bg-no-repeat text-[18px] font-black ${unlocked ? "bg-[#fff2d1]" : "bg-white"}`} style={unlocked && reward.image ? { backgroundImage: `url(${reward.image})` } : undefined}>
                {unlocked ? (!reward.image && reward.icon) : <LockKeyhole size={17} />}
              </div>
              <div className="min-w-0">
                <p className="truncate text-[12px] font-black">{unlocked ? reward.name : "미해금 보물"}</p>
                <p className="truncate text-[10px] font-bold text-[#8d96a0]">{reward.group}</p>
              </div>
            </div>
          );
        })}
      </div>

      <button onClick={openTreasureRoom} className="grid grid-cols-[84px_1fr_34px] items-center gap-3 overflow-hidden rounded-lg border border-[#ffd6ba] bg-[#fff3e8] px-3 text-left shadow-[0_8px_22px_rgba(255,111,15,0.1)]">
        <span className="mini-terrarium relative block h-12 overflow-hidden rounded-lg border border-[#f0c8ad] bg-[#cce8f2]"><i /><b style={collected[0]?.image ? { backgroundImage: `url(${collected[0].image})` } : undefined}>{!collected[0]?.image && (collected[0]?.icon || "◆")}</b></span>
        <span><strong className="block text-[13px] font-black">보물방 들어가기</strong><small className="mt-0.5 block text-[9px] font-bold text-[#858078]">수집한 보물이 방 안을 돌아다녀요</small></span>
        <span className="grid h-8 place-items-center rounded-lg bg-[#ff6f0f] text-white"><ChevronLeft size={17} className="rotate-180" /></span>
      </button>
    </section>
  );
}

function RecordScreen({
  clearedSpotCount,
  clearedRewards,
  distance,
  steps,
  seconds,
  folkUnlocked,
  premiumDays,
  onUnlockChapter,
}: {
  clearedSpotCount: number;
  clearedRewards: Set<string>;
  distance: string;
  steps: number;
  seconds: number;
  folkUnlocked: boolean;
  premiumDays: number | null;
  onUnlockChapter: () => void;
}) {
  const tourProgress = Math.round((clearedSpotCount / 8) * 100);
  const [partnerOpen, setPartnerOpen] = useState(false);
  const [partnerSubmitted, setPartnerSubmitted] = useState(false);
  const [partnerError, setPartnerError] = useState("");
  const [partnerLocation, setPartnerLocation] = useState<{ lat: number; lng: number } | null>(null);
  const [partnerIndex, setPartnerIndex] = useState(0);
  const partnerScrollRef = useRef<HTMLDivElement>(null);
  const partnerAds = [
    { name: "바당차방", offer: "전통차 10%", area: "용두암", position: "0% center" },
    { name: "탐라버스", offer: "패스 기간 무제한", area: "제주 전역", position: "50% center" },
    { name: "민속소품점", offer: "완주 기념품", area: "표선", position: "100% center" },
    { name: "귤빛상점", offer: "감귤 디저트 1개", area: "서귀포", position: "0% center" },
  ];

  function scrollPartners(direction: -1 | 1) {
    const container = partnerScrollRef.current;
    if (!container) return;
    const nextIndex = Math.min(partnerAds.length - 1, Math.max(0, partnerIndex + direction));
    container.scrollTo({ left: nextIndex * (container.clientWidth + 8), behavior: "smooth" });
    setPartnerIndex(nextIndex);
  }

  function locatePartner() {
    if (!navigator.geolocation) {
      setPartnerError("이 기기에서는 위치를 확인할 수 없습니다.");
      return;
    }
    setPartnerError("현재 위치를 확인하고 있어요.");
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setPartnerLocation({ lat: position.coords.latitude, lng: position.coords.longitude });
        setPartnerError("매장 좌표를 입력했습니다.");
      },
      () => setPartnerError("위치 권한을 허용하거나 주소만 입력해 주세요."),
      { enableHighAccuracy: true, timeout: 10_000 },
    );
  }

  async function submitPartner(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPartnerError("");
    const form = new FormData(event.currentTarget);
    const payload = Object.fromEntries(form.entries());
    const response = await fetch("/api/partners", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...payload, ...partnerLocation }),
    });
    const data = (await response.json()) as { error?: string };
    if (!response.ok) {
      setPartnerError(data.error || "제휴 요청을 저장하지 못했습니다.");
      return;
    }
    setPartnerSubmitted(true);
  }

  return (
    <section className="relative grid h-full grid-rows-[110px_68px_82px_minmax(0,1fr)] gap-2.5">
      <div className="relative overflow-hidden rounded-lg bg-[#212124] p-4 text-white shadow-[0_16px_34px_rgba(31,91,183,0.2)]">
        <div className="absolute right-4 top-4 grid h-[48px] w-[48px] place-items-center rounded-lg bg-[#ffd788] text-[#212124]">
          <Trophy size={25} />
        </div>
        <p className="text-[11px] font-black text-[#ffd788]">오늘의 탐험 리포트</p>
        <div className="mt-1 flex items-end gap-2">
          <h2 className="text-[28px] font-black leading-8">{clearedSpotCount}/8</h2>
          <span className="pb-0.5 text-[11px] font-bold text-white/64">미션 완료</span>
        </div>
        <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-white/12">
          <div className="h-full rounded-full bg-[#f2693f] transition-[width] duration-500" style={{ width: `${tourProgress}%` }} />
        </div>
        <div className="mt-2 flex justify-between text-[10px] font-bold text-white/68">
          <span>도감 {clearedRewards.size}/{rewards.length}</span>
          <span>{tourProgress}% 진행</span>
        </div>
      </div>

      <div className="grid grid-cols-3 divide-x divide-[#e7ebef] rounded-lg border border-[#e7ebef] bg-white px-1 shadow-[0_8px_24px_rgba(23,59,48,0.06)]">
        {[
          { icon: Route, label: "거리", value: `${distance}km` },
          { icon: Footprints, label: "걸음", value: steps.toLocaleString("ko-KR") },
          { icon: Timer, label: "시간", value: formatTime(seconds) },
        ].map((item) => (
          <div key={item.label} className="grid grid-cols-[28px_1fr] items-center gap-1.5 px-2">
            <div className="grid h-7 place-items-center rounded-lg bg-[#fff4ec] text-[#ff7a1a]">
              <item.icon size={14} />
            </div>
            <div className="min-w-0">
              <p className="text-[9px] font-black text-[#8d96a0]">{item.label}</p>
              <p className="truncate text-[12px] font-black">{item.value}</p>
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-2 gap-2">
        <div className="grid grid-cols-[34px_1fr_18px] items-center gap-2 rounded-lg border border-[#ffe0ca] bg-[#fff4ec] p-2.5">
          <div className="grid h-8 w-8 place-items-center rounded-lg bg-[#ff7a1a] text-white"><Sparkles size={15} /></div>
          <div className="min-w-0">
            <p className="truncate text-[12px] font-black">설화편</p>
            <p className="mt-0.5 truncate text-[9px] font-bold text-[#65717e]">무료 · 미션 4개</p>
          </div>
          <BadgeCheck size={17} className="text-[#ff6f0f]" />
        </div>
        <button
          onClick={folkUnlocked ? undefined : onUnlockChapter}
          className={`grid grid-cols-[34px_1fr_auto] items-center gap-2 rounded-lg border p-2.5 text-left ${
            folkUnlocked ? "border-[#ffd8bd] bg-[#fff4ec]" : "border-[#f2dfbd] bg-[#fff8e8]"
          }`}
        >
          <div className={`grid h-8 w-8 place-items-center rounded-lg ${folkUnlocked ? "bg-[#ff6f0f] text-white" : "bg-white text-[#9a5a00]"}`}>
            {folkUnlocked ? <Check size={15} /> : <LockKeyhole size={15} />}
          </div>
          <div className="min-w-0">
            <p className="truncate text-[12px] font-black">무속·민속편</p>
            <p className="mt-0.5 truncate text-[9px] font-bold text-[#65717e]">{folkUnlocked ? `${premiumDays}일 패스 이용 중` : "미션·보상 4개"}</p>
          </div>
          <span className={`text-[9px] font-black ${folkUnlocked ? "text-[#c9570b]" : "text-[#9a5a00]"}`}>{folkUnlocked ? "ACTIVE" : "해금"}</span>
        </button>
      </div>

      <div className={`flex min-h-0 flex-col overflow-hidden rounded-lg p-3 ${folkUnlocked ? "bg-[#212124] text-white" : "bg-[#fff2d1]"}`}>
        <div>
          <div className="flex items-center justify-between">
            <div>
              <p className={`text-[10px] font-black ${folkUnlocked ? "text-[#ffd788]" : "text-[#9a5a00]"}`}>{folkUnlocked ? `PREMIUM · ${premiumDays}일 패스` : "챕터 해금 혜택"}</p>
              <p className="mt-0.5 text-[14px] font-black">제주 로컬 혜택 패스</p>
            </div>
            <button onClick={() => setPartnerOpen(true)} className={`h-8 rounded-lg px-3 text-[10px] font-black ${folkUnlocked ? "bg-white/12 text-white" : "bg-white text-[#9a5a00]"}`}>제휴 등록</button>
          </div>
          <div className={`mt-3 grid gap-2 text-[11px] font-bold ${folkUnlocked ? "text-white/78" : "text-[#5e4a32]"}`}>
            <p className="flex items-center gap-2"><Check size={13} /> 민속 미션 4개 · 제주 유물 4종</p>
            <p className="flex items-center gap-2"><Check size={13} /> 매장 스탬프 · 특산물 쿠폰 · 기념품 응모</p>
            <p className="flex items-center gap-2"><Bus size={13} /> 구매 기간 제주 제휴 버스 무제한 패스</p>
          </div>
        </div>
        <div className={`mt-2 flex items-center justify-between text-[9px] font-black ${folkUnlocked ? "text-white/58" : "text-[#8b714f]"}`}>
          <span>제휴 업체 {partnerIndex + 1}/{partnerAds.length}</span>
          <span className="flex gap-1">
            <button onClick={() => scrollPartners(-1)} disabled={partnerIndex === 0} className={`grid h-7 w-7 place-items-center rounded-lg disabled:opacity-30 ${folkUnlocked ? "bg-white/12 text-white" : "bg-white text-[#8b714f]"}`} aria-label="이전 제휴 업체"><ChevronLeft size={14} /></button>
            <button onClick={() => scrollPartners(1)} disabled={partnerIndex === partnerAds.length - 1} className={`grid h-7 w-7 place-items-center rounded-lg disabled:opacity-30 ${folkUnlocked ? "bg-white/12 text-white" : "bg-white text-[#8b714f]"}`} aria-label="다음 제휴 업체"><ChevronRight size={14} /></button>
          </span>
        </div>
        <div
          ref={partnerScrollRef}
          onScroll={(event) => setPartnerIndex(Math.min(partnerAds.length - 1, Math.round(event.currentTarget.scrollLeft / (event.currentTarget.clientWidth + 8))))}
          className="mt-2 flex min-h-0 flex-1 touch-pan-x snap-x snap-mandatory gap-2 overflow-x-auto overscroll-x-contain scroll-smooth [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
          aria-label="제휴 업체 혜택 광고"
        >
          {partnerAds.map((partner) => (
            <article key={partner.name} className="grid h-full min-h-[116px] min-w-full snap-start snap-always grid-cols-[118px_1fr] overflow-hidden rounded-lg bg-white text-[#212124] shadow-[0_8px_22px_rgba(65,45,30,0.12)]">
              <div
                role="img"
                aria-label={`${partner.name} 제휴 혜택 이미지`}
                className="h-full min-h-[116px] w-[118px] bg-cover"
                style={{ backgroundImage: "url(/partner-benefits.webp)", backgroundPosition: partner.position, backgroundSize: "300% 100%" }}
              />
              <div className="min-w-0 self-center p-3">
                <p className="text-[8px] font-black text-[#ff6f0f]">PARTNER BENEFIT</p>
                <h3 className="mt-1 truncate text-[14px] font-black">{partner.name}</h3>
                <p className="mt-1 truncate text-[11px] font-black text-[#ff6f0f]">{partner.offer}</p>
                <p className="mt-1 text-[9px] font-bold text-[#8a95a0]">{partner.area} · 패스 전용</p>
              </div>
            </article>
          ))}
        </div>
      </div>

      {partnerOpen && (
        <div className="absolute inset-0 z-40 grid place-items-end bg-[#35271f]/48 backdrop-blur-[2px]" onClick={() => setPartnerOpen(false)}>
          <form
            className="payment-sheet max-h-full w-full overflow-y-auto rounded-t-[20px] bg-white p-5 shadow-[0_-18px_50px_rgba(16,43,36,0.22)]"
            onClick={(event) => event.stopPropagation()}
            onSubmit={submitPartner}
          >
            <div className="flex items-center justify-between">
              <div><p className="text-[10px] font-black text-[#f2693f]">LOCAL PARTNER</p><h3 className="text-[19px] font-black">제휴 혜택 등록</h3></div>
              <button type="button" onClick={() => setPartnerOpen(false)} className="grid h-9 w-9 place-items-center rounded-lg bg-[#f1f4f7]" aria-label="제휴 등록 닫기"><X size={17} /></button>
            </div>
            {partnerSubmitted ? (
              <div className="py-8 text-center"><BadgeCheck size={40} className="mx-auto text-[#ff6f0f]" /><p className="mt-3 text-[16px] font-black">제휴 검토 요청 완료</p><p className="mt-1 text-[11px] font-bold text-[#7a8590]">운영팀 확인 후 루트 혜택으로 연결됩니다.</p></div>
            ) : (
              <div className="mt-4 grid gap-3">
                <div className="grid grid-cols-2 gap-2">
                  <label className="text-[9px] font-black text-[#686f76]">매장명<input name="storeName" required placeholder="예: 바당차방" className="mt-1 h-10 w-full rounded-lg border border-[#dfe5ea] px-3 text-[11px] font-bold outline-none focus:border-[#ff6f0f]" /></label>
                  <label className="text-[9px] font-black text-[#686f76]">업종<select name="category" required defaultValue="" className="mt-1 h-10 w-full rounded-lg border border-[#dfe5ea] bg-white px-2 text-[11px] font-bold outline-none focus:border-[#ff6f0f]"><option value="" disabled>선택</option><option>카페·음식점</option><option>체험·관광</option><option>숙박</option><option>교통</option><option>기념품·소매</option></select></label>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <label className="text-[9px] font-black text-[#686f76]">담당자<input name="contactName" required placeholder="이름" className="mt-1 h-10 w-full rounded-lg border border-[#dfe5ea] px-3 text-[11px] font-bold outline-none focus:border-[#ff6f0f]" /></label>
                  <label className="text-[9px] font-black text-[#686f76]">연락처<input name="phone" required inputMode="tel" placeholder="010-0000-0000" className="mt-1 h-10 w-full rounded-lg border border-[#dfe5ea] px-3 text-[11px] font-bold outline-none focus:border-[#ff6f0f]" /></label>
                </div>
                <label className="text-[9px] font-black text-[#686f76]">업무 이메일<input name="email" type="email" required placeholder="partner@example.com" className="mt-1 h-10 w-full rounded-lg border border-[#dfe5ea] px-3 text-[11px] font-bold outline-none focus:border-[#ff6f0f]" /></label>
                <label className="text-[9px] font-black text-[#686f76]">매장 주소
                  <span className="mt-1 grid grid-cols-[1fr_40px] gap-2"><input name="address" required placeholder="제주특별자치도 주소" className="h-10 min-w-0 rounded-lg border border-[#dfe5ea] px-3 text-[11px] font-bold outline-none focus:border-[#ff6f0f]" /><button type="button" onClick={locatePartner} className="grid h-10 place-items-center rounded-lg bg-[#fff0e5] text-[#ff6f0f]" aria-label="현재 매장 좌표 입력"><LocateFixed size={17} /></button></span>
                </label>
                {partnerLocation && <p className="-mt-1 text-[9px] font-bold text-[#ff6f0f]">좌표 {partnerLocation.lat.toFixed(5)}, {partnerLocation.lng.toFixed(5)}</p>}
                <label className="text-[9px] font-black text-[#686f76]">제공 혜택<input name="benefitTitle" required placeholder="예: 전통차 10% 할인" className="mt-1 h-10 w-full rounded-lg border border-[#dfe5ea] px-3 text-[11px] font-bold outline-none focus:border-[#ff6f0f]" /></label>
                <label className="text-[9px] font-black text-[#686f76]">혜택 상세<textarea name="benefitDetails" required rows={3} placeholder="대상 상품, 이용 방법, 하루 제공 수량" className="mt-1 w-full resize-none rounded-lg border border-[#dfe5ea] p-3 text-[11px] font-bold outline-none focus:border-[#ff6f0f]" /></label>
                <div className="grid grid-cols-2 gap-2">
                  <label className="text-[9px] font-black text-[#686f76]">시작일<span className="relative mt-1 block"><CalendarDays size={14} className="pointer-events-none absolute left-2.5 top-3 text-[#ff6f0f]" /><input name="validFrom" type="date" required className="h-10 w-full rounded-lg border border-[#dfe5ea] pl-8 pr-1 text-[10px] font-bold outline-none focus:border-[#ff6f0f]" /></span></label>
                  <label className="text-[9px] font-black text-[#686f76]">종료일<span className="relative mt-1 block"><CalendarDays size={14} className="pointer-events-none absolute left-2.5 top-3 text-[#ff6f0f]" /><input name="validTo" type="date" required className="h-10 w-full rounded-lg border border-[#dfe5ea] pl-8 pr-1 text-[10px] font-bold outline-none focus:border-[#ff6f0f]" /></span></label>
                </div>
                <label className="text-[9px] font-black text-[#686f76]">이용 조건<input name="terms" placeholder="예: 1인 1회, 타 쿠폰 중복 불가" className="mt-1 h-10 w-full rounded-lg border border-[#dfe5ea] px-3 text-[11px] font-bold outline-none focus:border-[#ff6f0f]" /></label>
                <label className="flex items-start gap-2 rounded-lg bg-[#fff5ed] p-3 text-[9px] font-bold leading-4 text-[#7b5b45]"><input type="checkbox" required className="mt-0.5 accent-[#ff6f0f]" /> 입력한 사업자·연락처 정보를 제휴 검토와 회신 목적으로 처리하는 데 동의합니다.</label>
                {partnerError && <p role="status" className="text-[9px] font-bold text-[#c9570b]">{partnerError}</p>}
                <button className="h-11 rounded-lg bg-[#212124] text-[13px] font-black text-white"><Store size={15} className="mr-2 inline" />제휴 검토 요청</button>
              </div>
            )}
          </form>
        </div>
      )}
    </section>
  );
}

function ProfilePanel({
  premium,
  premiumDays,
  profileName,
  profilePhoto,
  isDemo,
  onClose,
  onLogout,
  onOpenCommunity,
  onSaveProfile,
  onResetDemo,
}: {
  premium: boolean;
  premiumDays: number | null;
  profileName: string;
  profilePhoto: string | null;
  isDemo: boolean;
  onClose: () => void;
  onLogout: () => void;
  onOpenCommunity: () => void;
  onSaveProfile: (name: string, photo: string | null) => void;
  onResetDemo: () => Promise<void>;
}) {
  const [view, setView] = useState<"menu" | "edit" | "privacy" | "logout" | "delete" | "reset">("menu");
  const [resetting, setResetting] = useState(false);
  const [draftName, setDraftName] = useState(profileName);
  const [draftPhoto, setDraftPhoto] = useState<string | null>(profilePhoto);

  function chooseProfilePhoto(file?: File) {
    if (!file || file.size > 5 * 1024 * 1024) return;
    const reader = new FileReader();
    reader.onload = () => setDraftPhoto(typeof reader.result === "string" ? reader.result : null);
    reader.readAsDataURL(file);
  }

  function saveProfile() {
    const name = draftName.trim();
    if (!name) return;
    onSaveProfile(name, draftPhoto);
    setView("menu");
  }

  return (
    <section className="profile-panel absolute inset-0 z-[80] grid grid-rows-[64px_minmax(0,1fr)] bg-[#f6f8fb]">
      <header className="grid grid-cols-[40px_1fr_40px] items-center gap-2 border-b border-[#e3e8ed] bg-white px-4">
        <button onClick={view === "menu" ? onClose : () => setView("menu")} className="grid h-9 place-items-center rounded-lg bg-[#f1f4f7] text-[#53606b]" aria-label={view === "menu" ? "프로필 닫기" : "프로필 메뉴로 돌아가기"}>
          {view === "menu" ? <X size={18} /> : <ChevronLeft size={19} />}
        </button>
        <h2 className="text-center text-[17px] font-black">
          {view === "edit" ? "프로필 편집" : view === "privacy" ? "개인정보 처리방침" : view === "logout" ? "로그아웃" : view === "delete" ? "회원탈퇴" : view === "reset" ? "데모 초기화" : "프로필"}
        </h2>
        <div />
      </header>

      {view === "menu" && (
        <div className="min-h-0 overflow-y-auto px-4 pb-6 pt-4">
          <button onClick={() => setView("edit")} className="grid w-full grid-cols-[54px_1fr_auto] items-center gap-3 rounded-lg bg-[#212124] p-4 text-left text-white" aria-label="이름과 프로필 사진 편집">
            <div className="relative grid h-[54px] place-items-center rounded-full bg-white/12 bg-cover bg-center" style={draftPhoto ? { backgroundImage: `url(${draftPhoto})` } : undefined}>
              {!draftPhoto && <CircleUserRound size={28} />}
              <span className={`absolute -right-1 -top-1 grid h-6 w-6 place-items-center rounded-full border-2 border-[#212124] ${premium ? "bg-[#ffd788] text-[#212124]" : "bg-[#dce2e8] text-[#77838e]"}`}><Gem size={12} /></span>
            </div>
            <div className="min-w-0">
              <p className="truncate text-[16px] font-black">{profileName}</p>
              <p className="mt-1 flex items-center gap-1 text-[10px] font-bold text-white/62">
                {premium && <Crown size={11} className="text-[#ffd788]" fill="currentColor" />}
                {premium ? `PREMIUM · ${premiumDays}일 패스 이용` : "FREE · 설화편 이용"}
              </p>
            </div>
            <span className="flex items-center gap-1 text-[9px] font-black text-white/70"><PenLine size={12} /> 편집</span>
          </button>

          <button onClick={onOpenCommunity} className="mt-4 flex h-12 w-full items-center justify-between rounded-lg bg-[#fff2d1] px-4 text-left">
            <span className="flex items-center gap-3 text-[13px] font-black text-[#6c4c22]"><Users size={18} /> 사용자 루트·랭킹</span>
            <ChevronLeft size={17} className="rotate-180 text-[#9a6c30]" />
          </button>

          <div className="mt-4 overflow-hidden rounded-lg border border-[#e1e6eb] bg-white">
            <button onClick={() => setView("privacy")} className="flex h-14 w-full items-center justify-between border-b border-[#edf0f3] px-4 text-[13px] font-black">
              <span className="flex items-center gap-3"><LockKeyhole size={18} className="text-[#ff6f0f]" /> 개인정보 처리방침</span>
              <ChevronLeft size={17} className="rotate-180 text-[#9da7b0]" />
            </button>
            <button onClick={() => setView("logout")} className="flex h-14 w-full items-center justify-between border-b border-[#edf0f3] px-4 text-[13px] font-black">
              <span className="flex items-center gap-3"><LogOut size={18} className="text-[#65717c]" /> 로그아웃</span>
              <ChevronLeft size={17} className="rotate-180 text-[#9da7b0]" />
            </button>
            {isDemo && (
              <button onClick={() => setView("reset")} className="flex h-14 w-full items-center justify-between border-b border-[#edf0f3] px-4 text-[13px] font-black text-[#ff6f0f]">
                <span className="flex items-center gap-3"><RotateCcw size={18} /> 데모 데이터 초기화</span>
                <ChevronLeft size={17} className="rotate-180 text-[#f0a16c]" />
              </button>
            )}
            <button onClick={() => setView("delete")} className="flex h-14 w-full items-center justify-between px-4 text-[13px] font-black text-[#c84b36]">
              <span className="flex items-center gap-3"><Trash2 size={18} /> 회원탈퇴</span>
              <ChevronLeft size={17} className="rotate-180 text-[#d6a098]" />
            </button>
          </div>
        </div>
      )}

      {view === "edit" && (
        <div className="min-h-0 overflow-y-auto px-5 pb-8 pt-6">
          <div className="text-center">
            <label className="relative mx-auto grid h-24 w-24 cursor-pointer place-items-center rounded-full border-4 border-white bg-[#fff0e5] bg-cover bg-center text-[#ff6f0f] shadow-[0_12px_30px_rgba(31,91,183,0.2)]" style={draftPhoto ? { backgroundImage: `url(${draftPhoto})` } : undefined}>
              {!draftPhoto && <CircleUserRound size={42} />}
              <span className="absolute -bottom-1 -right-1 grid h-9 w-9 place-items-center rounded-full border-2 border-white bg-[#ff6f0f] text-white"><Camera size={16} /></span>
              <input type="file" accept="image/png,image/jpeg,image/webp" className="sr-only" onChange={(event) => chooseProfilePhoto(event.target.files?.[0])} />
            </label>
            <p className="mt-3 text-[10px] font-bold text-[#7c8792]">JPG, PNG, WEBP · 최대 5MB</p>
          </div>

          <label className="mt-6 block text-[11px] font-black text-[#526171]">
            탐험가 이름
            <input value={draftName} onChange={(event) => setDraftName(event.target.value)} maxLength={16} className="mt-2 h-12 w-full rounded-lg border border-[#dce4ee] bg-white px-3 text-[14px] font-black outline-none focus:border-[#ff6f0f]" />
          </label>

          <div className="mt-5 rounded-lg bg-[#fff0e5] p-4 text-[11px] font-bold leading-5 text-[#a8490d]">
            이름과 사진은 루트 랭킹, 좋아요, 내가 만든 퀘스트에 함께 표시됩니다.
          </div>

          <div className="mt-6 grid grid-cols-2 gap-2">
            <button onClick={() => { setDraftName(profileName); setDraftPhoto(profilePhoto); setView("menu"); }} className="h-11 rounded-lg bg-[#edf1f5] text-[12px] font-black text-[#5f6b76]">취소</button>
            <button onClick={saveProfile} disabled={!draftName.trim()} className="h-11 rounded-lg bg-[#ff6f0f] text-[12px] font-black text-white disabled:bg-[#c7d0da]">저장</button>
          </div>
        </div>
      )}

      {view === "privacy" && (
        <div className="min-h-0 overflow-y-auto px-5 pb-10 pt-5 text-[11px] font-bold leading-5 text-[#5f6b76]">
          <div className="rounded-lg bg-[#fff4ec] p-4 text-[#c9570b]">
            <p className="font-black">개인정보 처리방침 · 위치기반서비스 안내</p>
            <p className="mt-1">시행일 2026. 8. 7 · 현재 데모 서비스 기준</p>
          </div>

          <h3 className="mt-5 text-[14px] font-black text-[#212124]">1. 적용 법령과 원칙</h3>
          <p className="mt-2">탐라탐락 운영팀은 「개인정보 보호법」 제15조, 제18조, 제21조, 제29조, 제30조와 「위치정보의 보호 및 이용 등에 관한 법률」 제15조 등 관계 법령에 따라 필요한 최소 정보만 처리합니다. 개인위치정보는 이용자의 명시적 허용 없이 수집·이용하거나 제3자에게 제공하지 않습니다.</p>

          <h3 className="mt-5 text-[14px] font-black text-[#212124]">2. 처리 항목과 수집 방법</h3>
          <div className="mt-2 grid gap-2">
            <p className="rounded-lg bg-white p-3"><strong className="text-[#212124]">계정</strong><br />로그인 식별값, 닉네임, 인증 제공자 정보</p>
            <p className="rounded-lg bg-white p-3"><strong className="text-[#212124]">서비스 기록</strong><br />미션 진행·정답·도감·좋아요·등록 루트·구매 패스·제휴 쿠폰 사용 기록</p>
            <p className="rounded-lg bg-white p-3"><strong className="text-[#212124]">위치</strong><br />사용자가 도착 확인을 누른 시점의 기기 위치와 정확도. 현재 데모는 기기 안에서 거리만 계산하고 원시 좌표를 서버에 저장하지 않습니다.</p>
            <p className="rounded-lg bg-white p-3"><strong className="text-[#212124]">자동 생성 정보</strong><br />접속 일시, 기기·브라우저 정보, 오류 로그, 부정 이용 방지 식별값</p>
          </div>

          <h3 className="mt-5 text-[14px] font-black text-[#212124]">3. 처리 목적</h3>
          <p className="mt-2">회원 인증, GPS 도착 판정, 미션 해금, 도감과 이동 기록 저장, 사용자 루트 공개·랭킹, 결제·환불, 제휴 혜택 지급, 고객 문의, 보안 사고 및 부정 이용 방지에 사용합니다. 동의받은 목적을 벗어난 이용·제공은 법률상 근거가 있거나 별도 동의를 받은 경우에만 수행합니다.</p>

          <h3 className="mt-5 text-[14px] font-black text-[#212124]">4. 보유 기간</h3>
          <p className="mt-2">계정과 진행 기록은 회원탈퇴 또는 목적 달성 시까지 보유합니다. 다만 「전자상거래 등에서의 소비자보호에 관한 법률」 및 시행령에 따라 표시·광고 기록은 6개월, 계약·청약철회 및 대금결제·재화 공급 기록은 5년, 소비자 불만·분쟁 처리 기록은 3년간 분리 보관할 수 있습니다.</p>

          <h3 className="mt-5 text-[14px] font-black text-[#212124]">5. 제3자 제공과 처리위탁</h3>
          <p className="mt-2">제휴 쿠폰을 사용하면 이용자가 선택한 제휴 매장에 쿠폰 식별값과 사용 여부를 제공할 수 있습니다. 지도·결제·로그인 사업자에게 서비스 제공에 필요한 처리를 위탁하는 경우 수탁자, 목적, 항목, 보유기간을 운영 전 별도 고지합니다. 동의 없는 판매나 광고 목적 제공은 하지 않습니다.</p>

          <h3 className="mt-5 text-[14px] font-black text-[#212124]">6. 파기와 보호조치</h3>
          <p className="mt-2">보유기간 종료 시 복구할 수 없도록 전자파일을 삭제하고 출력물은 파쇄합니다. 접근권한 최소화, 전송·저장 암호화, 접속기록 점검, 취약점 대응과 백업 분리를 적용합니다.</p>

          <h3 className="mt-5 text-[14px] font-black text-[#212124]">7. 이용자의 권리</h3>
          <p className="mt-2">이용자는 개인정보 열람·정정·삭제·처리정지와 동의 철회를 요청할 수 있습니다. 위치 권한은 기기 설정에서 언제든 철회할 수 있으며, 철회하면 현장 도착 미션만 제한됩니다. 만 14세 미만 이용자는 법정대리인 동의 절차를 거쳐야 합니다.</p>

          <h3 className="mt-5 text-[14px] font-black text-[#212124]">8. 문의와 변경 고지</h3>
          <p className="mt-2">개인정보 관련 요청은 앱 내 고객지원 메뉴에서 접수합니다. 사업자명, 개인정보 보호책임자, 수탁사와 국외 이전 정보는 상용 서비스 출시 전에 확정·공개하며, 중요한 변경은 시행 7일 전 앱에서 알립니다.</p>

          <p className="mt-5 rounded-lg bg-[#fff2d1] p-3 text-[#7a5522]">이 화면은 제품 데모용 정책 초안입니다. 실제 출시 전 사업자 정보, 서버 구성, 결제·지도 공급자 계약을 반영한 법률 검토가 필요합니다.</p>
        </div>
      )}

      {(view === "logout" || view === "delete" || view === "reset") && (
        <div className="grid place-items-center px-5 text-center">
          <div className="w-full rounded-lg bg-white p-5 shadow-[0_16px_40px_rgba(25,58,84,0.1)]">
            <div className={`mx-auto grid h-14 w-14 place-items-center rounded-lg ${view === "delete" ? "bg-[#fff0ea] text-[#c84b36]" : view === "reset" ? "bg-[#fff0e5] text-[#ff6f0f]" : "bg-[#fff4ec] text-[#ff6f0f]"}`}>
              {view === "delete" ? <Trash2 size={23} /> : view === "reset" ? <RotateCcw size={23} /> : <LogOut size={23} />}
            </div>
            <h3 className="mt-4 text-[20px] font-black">{view === "delete" ? "계정을 탈퇴할까요?" : view === "reset" ? "처음부터 다시 볼까요?" : "로그아웃할까요?"}</h3>
            <p className="mt-2 text-[12px] font-bold leading-5 text-[#77828d]">
              {view === "delete" ? "도감, 미션 기록과 등록한 루트가 삭제됩니다. 운영 버전에서는 본인 인증 후 처리됩니다." : view === "reset" ? "프로필, 도감, 미션, 좋아요와 패스 체험 기록을 데모 시작 상태로 되돌립니다." : "저장된 진행 기록은 계정에 유지됩니다."}
            </p>
            <div className="mt-5 grid grid-cols-2 gap-2">
              <button onClick={() => setView("menu")} className="h-11 rounded-lg bg-[#edf1f5] text-[13px] font-black text-[#596570]">취소</button>
              <button
                disabled={resetting}
                onClick={view === "logout" ? onLogout : view === "delete" ? onClose : async () => { setResetting(true); await onResetDemo(); setResetting(false); setView("menu"); }}
                className={`h-11 rounded-lg text-[13px] font-black text-white disabled:opacity-60 ${view === "delete" ? "bg-[#c84b36]" : view === "reset" ? "bg-[#ff6f0f]" : "bg-[#ff6f0f]"}`}
              >
                {view === "delete" ? "탈퇴 진행" : view === "reset" ? (resetting ? "초기화 중" : "초기화") : "로그아웃"}
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}

function CommunityRoutePanel({
  routes,
  likedRouteIds,
  onClose,
  onLike,
  onCreate,
}: {
  routes: CommunityRoute[];
  likedRouteIds: string[];
  onClose: () => void;
  onLike: (routeId: string) => void;
  onCreate: (route: CommunityRoute) => void;
}) {
  const [view, setView] = useState<"ranking" | "create" | "preview">("ranking");
  const [previewRouteId, setPreviewRouteId] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [theme, setTheme] = useState("제주 설화");
  const [placeInput, setPlaceInput] = useState("");
  const [routePlaces, setRoutePlaces] = useState<RoutePlace[]>([]);
  const [placeError, setPlaceError] = useState("");
  const [placeSearching, setPlaceSearching] = useState(false);
  const [advancedOpen, setAdvancedOpen] = useState(false);
  const [characterMode, setCharacterMode] = useState<"random" | "upload">("random");
  const [characterImage, setCharacterImage] = useState("");
  const [ordered, setOrdered] = useState(true);
  const placeNames = routePlaces.map((place) => place.name);
  const rankedRoutes = [...routes].sort((a, b) => b.likes - a.likes);
  const previewRoute = previewRouteId ? routes.find((route) => route.id === previewRouteId) : null;

  function submitRoute() {
    const nextTitle = title.trim();
    if (!nextTitle || placeNames.length < 4) return;
    const characterImages = rewards.flatMap((reward) => reward.image ? [reward.image] : []);
    onCreate({
      id: `route-${Date.now()}`,
      title: nextTitle,
      creator: "탐라 탐험가",
      theme,
      spots: placeNames.length,
      places: placeNames,
      locations: routePlaces.map((place, index) => ({ ...place, index: index + 1 })),
      likes: 0,
      players: 0,
      sponsored: false,
      characterImage: characterMode === "upload" && characterImage ? characterImage : characterImages[Math.floor(Math.random() * characterImages.length)],
      ordered,
    });
    setView("ranking");
    setTitle("");
    setRoutePlaces([]);
    setPlaceInput("");
  }

  async function addPlace() {
    const place = placeInput.trim();
    if (!place || placeNames.includes(place) || placeNames.length >= 8) return;
    setPlaceSearching(true);
    setPlaceError("");
    try {
      const response = await fetch(`/api/places?q=${encodeURIComponent(place)}`);
      const data = (await response.json()) as { items?: RoutePlace[]; error?: string };
      const match = data.items?.[0];
      if (!match) throw new Error(data.error || "제주 장소를 찾지 못했습니다.");
      setRoutePlaces((current) => [...current, { ...match, subtitle: match.address || "제주 장소" }]);
      setPlaceInput("");
    } catch (reason) {
      setPlaceError(reason instanceof Error ? reason.message : "장소 검색에 실패했습니다.");
    } finally {
      setPlaceSearching(false);
    }
  }

  function movePlace(index: number, direction: -1 | 1) {
    const target = index + direction;
    if (target < 0 || target >= routePlaces.length) return;
    setRoutePlaces((current) => {
      const next = [...current];
      [next[index], next[target]] = [next[target], next[index]];
      return next;
    });
  }

  return (
    <section className="community-panel absolute inset-x-0 bottom-[64px] top-0 z-[80] grid grid-rows-[64px_minmax(0,1fr)] bg-[#f6f8fb]">
      <header className="grid grid-cols-[40px_1fr_40px] items-center gap-2 border-b border-[#e3e8ed] bg-white px-4">
        <button onClick={view === "ranking" ? onClose : () => setView("ranking")} className="grid h-9 place-items-center rounded-lg bg-[#f1f4f7] text-[#53606b]" aria-label={view === "ranking" ? "루트 랭킹 닫기" : "랭킹으로 돌아가기"}>{view === "ranking" ? <X size={18} /> : <ChevronLeft size={19} />}</button>
        <div className="text-center">
          <p className="text-[10px] font-black text-[#f2693f]">COMMUNITY QUEST</p>
          <h2 className="text-[17px] font-black">탐라 루트 랭킹</h2>
        </div>
        <button onClick={() => setView(view === "ranking" ? "create" : "ranking")} className="grid h-9 place-items-center rounded-lg bg-[#212124] text-white" aria-label={view === "ranking" ? "새 루트 등록" : "랭킹 보기"}>
          {view === "ranking" ? <Plus size={18} /> : <Trophy size={17} />}
        </button>
      </header>

      {view === "ranking" ? (
        <div className="min-h-0 overflow-y-auto px-4 pb-6 pt-4">
          <div className="grid grid-cols-[1fr_76px] items-center gap-3 rounded-lg bg-[#212124] p-4 text-white">
            <div>
              <p className="text-[11px] font-black text-[#ffd788]">무료 루트 생태계</p>
              <h3 className="mt-1 text-[18px] font-black">만들고, 체험하고, 순위 경쟁</h3>
              <p className="mt-1 text-[10px] font-bold leading-4 text-white/64">입장료 없이 공개하고 제휴 리워드로 운영합니다.</p>
            </div>
            <div className="grid h-[68px] place-items-center rounded-lg bg-white/10"><Users size={28} className="text-[#ffd788]" /></div>
          </div>

          <div className="mt-4 flex items-center justify-between">
            <h3 className="text-[14px] font-black">이번 주 인기 루트</h3>
            <span className="text-[10px] font-bold text-[#87919b]">좋아요 순</span>
          </div>

          <div className="mt-2 grid gap-2">
            {rankedRoutes.map((route, index) => {
              const liked = likedRouteIds.includes(route.id);
              return (
                <article
                  key={route.id}
                  role="button"
                  tabIndex={0}
                  onClick={() => { setPreviewRouteId(route.id); setView("preview"); }}
                  onKeyDown={(event) => { if (event.key === "Enter") { setPreviewRouteId(route.id); setView("preview"); } }}
                  className="grid cursor-pointer grid-cols-[34px_1fr_auto] items-center gap-3 rounded-lg border border-[#e3e8ed] bg-white p-3 shadow-[0_7px_20px_rgba(23,59,48,0.05)]"
                >
                  <div
                    className={`relative grid h-9 overflow-hidden rounded-lg bg-contain bg-center bg-no-repeat text-[12px] font-black ${index === 0 ? "bg-[#ffd788] text-[#212124]" : "bg-[#eef2f5] text-[#65717c]"}`}
                    style={route.characterImage ? { backgroundImage: `url(${route.characterImage})` } : undefined}
                  >
                    {!route.characterImage && <span className="m-auto">{index + 1}</span>}
                    {route.characterImage && <span className="absolute bottom-0 left-0 grid h-4 w-4 place-items-center rounded-tr bg-[#212124] text-[8px] text-white">{index + 1}</span>}
                  </div>
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      <h4 className="truncate text-[13px] font-black">{route.title}</h4>
                      {route.sponsored && <span className="shrink-0 rounded-full bg-[#fff0df] px-1.5 py-0.5 text-[8px] font-black text-[#d85a32]">제휴</span>}
                    </div>
                    <p className="mt-1 truncate text-[10px] font-bold text-[#89939d]">{route.creator} · {route.theme} · {route.spots}스팟</p>
                    <div className="mt-1 flex items-center gap-2">
                      <p className="text-[9px] font-black text-[#ff6f0f]">무료 · {route.players.toLocaleString("ko-KR")}명 완료</p>
                      <span className="text-[9px] font-black text-[#ff6f0f]">지도 핀 보기</span>
                    </div>
                  </div>
                  <button onClick={(event) => { event.stopPropagation(); onLike(route.id); }} className={`grid h-10 min-w-[48px] place-items-center content-center gap-0.5 rounded-lg text-[9px] font-black ${liked ? "bg-[#fff0ea] text-[#ef5d3a]" : "bg-[#f4f7f9] text-[#71808d]"}`} aria-label={`${route.title} 좋아요`}>
                    <Heart size={15} fill={liked ? "currentColor" : "none"} />
                    {route.likes.toLocaleString("ko-KR")}
                  </button>
                </article>
              );
            })}
          </div>

          <button onClick={() => setView("create")} className="mt-4 flex h-12 w-full items-center justify-center gap-2 rounded-lg bg-[#ff6f0f] text-[13px] font-black text-white">
            <PenLine size={17} /> 내 루트 등록
          </button>
        </div>
      ) : view === "preview" && previewRoute ? (
        <div className="relative min-h-0 overflow-hidden">
          <MapFrame locations={communityLocations(previewRoute)} title={`${previewRoute.title} 사용자 루트 지도`} connectLocations={previewRoute.ordered !== false} fill className="!rounded-none !shadow-none" />
          <div className="absolute inset-x-3 bottom-3 rounded-lg bg-white p-4 shadow-[0_18px_50px_rgba(25,58,84,0.24)]">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="text-[10px] font-black text-[#ff6f0f]">무료 사용자 루트 · {previewRoute.players.toLocaleString("ko-KR")}명 체험</p>
                <h3 className="mt-1 truncate text-[19px] font-black">{previewRoute.title}</h3>
                <p className="mt-1 text-[10px] font-bold text-[#7d8791]">{previewRoute.creator} · {previewRoute.theme}</p>
              </div>
              <button onClick={() => onLike(previewRoute.id)} className={`grid h-10 min-w-[48px] place-items-center content-center rounded-lg text-[9px] font-black ${likedRouteIds.includes(previewRoute.id) ? "bg-[#fff0ea] text-[#ef5d3a]" : "bg-[#f3f6f8] text-[#71808d]"}`}>
                <Heart size={15} fill={likedRouteIds.includes(previewRoute.id) ? "currentColor" : "none"} />
                {previewRoute.likes.toLocaleString("ko-KR")}
              </button>
            </div>
            <div className="mt-3 flex gap-2 overflow-x-auto [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
              {(previewRoute.places ?? []).map((place, index) => (
                <span key={`${place}-${index}`} className="shrink-0 rounded-full bg-[#fff4ec] px-3 py-2 text-[10px] font-black text-[#b94e08]">{index + 1}. {place}</span>
              ))}
            </div>
          </div>
        </div>
      ) : (
        <div className="min-h-0 overflow-y-auto px-4 pb-6 pt-5">
          <p className="text-[11px] font-black text-[#f2693f]">ROUTE CREATOR</p>
          <h3 className="mt-1 text-[24px] font-black">나만의 제주 퀘스트</h3>
          <p className="mt-2 text-[12px] font-bold leading-5 text-[#75808b]">무료 공개 후 체험 수와 좋아요로 주간 랭킹에 진입합니다.</p>

          <label className="mt-6 block text-[11px] font-black text-[#5c6873]">
            루트 이름
            <input value={title} onChange={(event) => setTitle(event.target.value)} maxLength={24} placeholder="예: 동백꽃 비밀 지도" className="mt-2 h-12 w-full rounded-lg border border-[#dfe5ea] bg-white px-3 text-[13px] font-bold outline-none focus:border-[#ff6f0f]" />
          </label>

          <label className="mt-4 block text-[11px] font-black text-[#5c6873]">
            퀘스트 테마
            <select value={theme} onChange={(event) => setTheme(event.target.value)} className="mt-2 h-12 w-full rounded-lg border border-[#dfe5ea] bg-white px-3 text-[13px] font-bold outline-none focus:border-[#ff6f0f]">
              <option>제주 설화</option>
              <option>무속·민속</option>
              <option>자연 탐험</option>
              <option>원도심 역사</option>
              <option>맛집 보물찾기</option>
            </select>
          </label>

          <div className="mt-4">
            <div className="flex items-center justify-between text-[11px] font-black text-[#5c6873]"><span>제주 장소 직접 등록</span><span>{placeNames.length}/8개</span></div>
            <form onSubmit={(event) => { event.preventDefault(); addPlace(); }} className="mt-2 grid grid-cols-[1fr_70px] gap-2">
              <input value={placeInput} onChange={(event) => setPlaceInput(event.target.value)} maxLength={60} placeholder="예: 제주 동문시장" className="h-11 min-w-0 rounded-lg border border-[#dfe5ea] bg-white px-3 text-[12px] font-bold outline-none focus:border-[#ff6f0f]" />
              <button disabled={!placeInput.trim() || placeNames.length >= 8 || placeSearching} className="rounded-lg bg-[#ff6f0f] text-[11px] font-black text-white disabled:bg-[#cbd2d8]">{placeSearching ? "검색 중" : "핀 추가"}</button>
            </form>
            <div className="relative mt-2 h-[190px] overflow-hidden rounded-lg bg-[#d8ecff]">
              <MapFrame locations={routePlaces.map((place, index) => ({ ...place, index: index + 1 }))} title="사용자 루트 등록 지도 미리보기" connectLocations={ordered} fill className="!shadow-none" />
              {routePlaces.length === 0 && (
                <div className="pointer-events-none absolute inset-x-3 bottom-3 rounded-lg bg-white/92 px-3 py-2 text-center text-[10px] font-bold text-[#71808d] shadow-sm">
                  장소를 검색하면 지도에 핀과 동선이 등록됩니다.
                </div>
              )}
            </div>
            {placeError && <p className="mt-2 text-[10px] font-bold text-[#d24624]">{placeError}</p>}
            <p className="mt-2 text-[9px] font-bold text-[#87919b]">공개하려면 제주 좌표가 확인된 핀을 4~8개 등록해 주세요.</p>
          </div>

          <button onClick={() => setAdvancedOpen((current) => !current)} className="mt-4 flex h-11 w-full items-center justify-between rounded-lg border border-[#dfe5ea] bg-white px-3 text-[11px] font-black text-[#4f5963]" aria-expanded={advancedOpen}>
            캐릭터 · 동선 옵션
            {advancedOpen ? <ChevronUp size={17} /> : <ChevronDown size={17} />}
          </button>

          {advancedOpen && (
            <div className="mt-2 rounded-lg border border-[#e1e6eb] bg-white p-3">
              <div className="grid grid-cols-2 gap-2">
                <button onClick={() => setCharacterMode("random")} className={`h-10 rounded-lg text-[10px] font-black ${characterMode === "random" ? "bg-[#ff6f0f] text-white" : "bg-[#f1f4f7] text-[#65717c]"}`}><Sparkles size={14} className="mr-1 inline" />랜덤 캐릭터</button>
                <label className={`grid h-10 cursor-pointer place-items-center rounded-lg text-[10px] font-black ${characterMode === "upload" ? "bg-[#ff6f0f] text-white" : "bg-[#f1f4f7] text-[#65717c]"}`}>
                  <span><Camera size={14} className="mr-1 inline" />내 그림 등록</span>
                  <input type="file" accept="image/png,image/jpeg,image/webp" className="sr-only" onChange={(event) => {
                    const file = event.target.files?.[0];
                    if (!file) return;
                    if (file.size > 1_000_000) { setPlaceError("캐릭터 이미지는 1MB 이하로 등록해 주세요."); return; }
                    const reader = new FileReader();
                    reader.onload = () => { setCharacterImage(String(reader.result || "")); setCharacterMode("upload"); setPlaceError(""); };
                    reader.readAsDataURL(file);
                  }} />
                </label>
              </div>
              {characterMode === "upload" && characterImage && <span role="img" aria-label="등록 캐릭터 미리보기" className="mx-auto mt-3 block h-16 w-16 bg-contain bg-center bg-no-repeat" style={{ backgroundImage: `url(${characterImage})` }} />}

              <button onClick={() => setOrdered((current) => !current)} className="mt-3 flex h-10 w-full items-center justify-between rounded-lg bg-[#f5f7f9] px-3 text-[10px] font-black text-[#596570]">
                지정 순서대로 동선 제공
                <span className={`relative h-5 w-9 rounded-full ${ordered ? "bg-[#ff6f0f]" : "bg-[#cbd2d8]"}`}><i className={`absolute top-0.5 h-4 w-4 rounded-full bg-white transition-transform ${ordered ? "translate-x-[18px]" : "translate-x-0.5"}`} /></span>
              </button>

              <div className="mt-3 grid gap-1.5">
                {routePlaces.map((place, index) => (
                  <div key={place.id} className="grid grid-cols-[24px_1fr_auto] items-center gap-2 rounded-lg bg-[#f5f7f9] p-2 text-[10px] font-black">
                    <span className="grid h-6 place-items-center rounded-full bg-[#fff0e5] text-[#d85a32]">{index + 1}</span>
                    <span className="truncate">{place.name}</span>
                    <span className="flex gap-1">
                      {ordered && <><button onClick={() => movePlace(index, -1)} disabled={index === 0} className="grid h-7 w-7 place-items-center rounded bg-white disabled:opacity-30" aria-label={`${place.name} 순서 올리기`}><ChevronUp size={13} /></button><button onClick={() => movePlace(index, 1)} disabled={index === routePlaces.length - 1} className="grid h-7 w-7 place-items-center rounded bg-white disabled:opacity-30" aria-label={`${place.name} 순서 내리기`}><ChevronDown size={13} /></button></>}
                      <button onClick={() => setRoutePlaces((current) => current.filter((_, placeIndex) => placeIndex !== index))} className="grid h-7 w-7 place-items-center rounded bg-white text-[#c84b36]" aria-label={`${place.name} 삭제`}><X size={13} /></button>
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="mt-4 rounded-lg bg-[#fff2d1] p-4">
            <p className="text-[11px] font-black text-[#9a5a00]">무료 상용화 구조</p>
            <p className="mt-2 text-[11px] font-bold leading-5 text-[#665138]">루트는 무료 공개하고, 체험 수가 높은 루트에 매장 쿠폰·스탬프·기념품 제휴를 연결합니다.</p>
          </div>

          <button onClick={submitRoute} disabled={!title.trim() || placeNames.length < 4} className="mt-6 h-12 w-full rounded-lg bg-[#212124] text-[13px] font-black text-white disabled:bg-[#cbd2d8]">
            {placeNames.length < 4 ? `${4 - placeNames.length}개 핀 더 등록` : "무료 루트 공개"}
          </button>
        </div>
      )}
    </section>
  );
}

function ChapterUnlockModal({
  onClose,
  onUnlock,
  onExplore,
}: {
  onClose: () => void;
  onUnlock: (days: number) => void;
  onExplore: () => void;
}) {
  const [stage, setStage] = useState<"details" | "processing" | "success">("details");
  const [selectedDays, setSelectedDays] = useState(3);
  const paymentTimerRef = useRef<number | null>(null);
  const passPlans = [
    { days: 1, price: 2900 },
    { days: 2, price: 4900 },
    { days: 3, price: 6900 },
    { days: 7, price: 12900 },
  ];
  const selectedPlan = passPlans.find((plan) => plan.days === selectedDays) ?? passPlans[2];

  useEffect(
    () => () => {
      if (paymentTimerRef.current) window.clearTimeout(paymentTimerRef.current);
    },
    [],
  );

  function payAndUnlock() {
    setStage("processing");
    paymentTimerRef.current = window.setTimeout(() => {
      onUnlock(selectedDays);
      setStage("success");
    }, 1200);
  }

  return (
    <div className="absolute inset-0 z-[100] grid place-items-end bg-[#35271f]/55 p-3 backdrop-blur-[3px] sm:place-items-center" onClick={stage === "details" ? onClose : undefined}>
      <div
        className="payment-sheet w-full rounded-t-[20px] bg-white p-5 shadow-[0_28px_80px_rgba(16,43,36,0.34)] sm:max-w-[380px] sm:rounded-[20px]"
        role="dialog"
        aria-modal="true"
        aria-labelledby="chapter-unlock-title"
        onClick={(event) => event.stopPropagation()}
      >
        {stage === "details" && (
          <>
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-[11px] font-black text-[#f2693f]">PREMIUM CHAPTER</p>
                <h2 id="chapter-unlock-title" className="mt-1 text-[22px] font-black">무속·민속편 해금</h2>
                <p className="mt-1 text-[12px] font-bold text-[#7b8590]">여행 일정만큼 선택하는 기간 패스</p>
              </div>
              <button onClick={onClose} className="grid h-9 w-9 place-items-center rounded-lg bg-[#f1f4f7] text-[#5d6873]" aria-label="결제 닫기">
                <X size={18} />
              </button>
            </div>

            <div className="mt-4 flex items-center justify-between rounded-lg bg-[#212124] p-4 text-white">
              <div>
                <p className="text-[11px] font-bold text-white/64">{selectedDays}일 무제한 패스</p>
                <p className="mt-1 text-[14px] font-black">미션 · 제휴 혜택 · 버스 패스</p>
              </div>
              <strong className="text-[22px] font-black text-[#ffd788]">₩{selectedPlan.price.toLocaleString("ko-KR")}</strong>
            </div>

            <div className="mt-3 grid grid-cols-4 gap-2" aria-label="패스 기간 선택">
              {passPlans.map((plan) => (
                <button key={plan.days} onClick={() => setSelectedDays(plan.days)} className={`h-12 rounded-lg text-[11px] font-black ${selectedDays === plan.days ? "bg-[#ff6f0f] text-white shadow-[0_8px_18px_rgba(22,114,255,0.22)]" : "bg-[#eef2f5] text-[#65717c]"}`}>
                  {plan.days}일<br /><span className="text-[9px] opacity-75">₩{plan.price.toLocaleString("ko-KR")}</span>
                </button>
              ))}
            </div>

            <div className="mt-4 grid gap-2">
              {[
                "GPS 기반 현장 미션 4개",
                "민속 유물과 특산물 보상 4종",
                "제휴 매장 스탬프·쿠폰 혜택",
                "완주 기념품 교환 응모권",
                `${selectedDays}일간 제주 제휴 버스 무제한 패스`,
              ].map((benefit) => (
                <div key={benefit} className="flex h-9 items-center gap-2 rounded-lg bg-[#f7f9fb] px-3 text-[12px] font-bold text-[#4f5a65]">
                  <span className="grid h-5 w-5 place-items-center rounded-full bg-[#fff0e5] text-[#c9570b]"><Check size={12} /></span>
                  {benefit}
                </div>
              ))}
            </div>

            <div className="mt-4 grid grid-cols-[38px_1fr_auto] items-center gap-3 rounded-lg border border-[#e2e7ec] p-3">
              <div className="grid h-9 place-items-center rounded-lg bg-[#fff4ec] text-[#ff7a1a]"><CreditCard size={17} /></div>
              <div>
                <p className="text-[11px] font-black">데모 간편 결제</p>
                <p className="text-[10px] font-bold text-[#8d96a0]">실제 금액은 청구되지 않습니다</p>
              </div>
              <Check size={17} className="text-[#ff6f0f]" />
            </div>

            <button onClick={payAndUnlock} className="mt-4 h-12 w-full rounded-lg bg-[#ff6f0f] text-[14px] font-black text-white shadow-[0_12px_26px_rgba(22,114,255,0.24)]">
              ₩{selectedPlan.price.toLocaleString("ko-KR")} · {selectedDays}일 패스 시작
            </button>
          </>
        )}

        {stage === "processing" && (
          <div className="grid min-h-[300px] place-items-center text-center">
            <div>
              <div className="payment-loader mx-auto grid h-20 w-20 place-items-center rounded-full bg-[#fff4ec] text-[#ff6f0f]">
                <CreditCard size={28} />
              </div>
              <h2 className="mt-6 text-[21px] font-black">챕터를 해금하고 있어요</h2>
              <p className="mt-2 text-[12px] font-bold text-[#7b8590]">보상과 제휴 혜택을 연결하는 중입니다.</p>
            </div>
          </div>
        )}

        {stage === "success" && (
          <div className="grid min-h-[360px] place-items-center text-center">
            <div className="w-full">
              <div className="unlock-check mx-auto grid h-24 w-24 place-items-center rounded-full bg-[#212124] text-[#ffd788]">
                <Check size={42} strokeWidth={3} />
              </div>
              <p className="mt-5 text-[11px] font-black text-[#ff6f0f]">결제 데모 완료</p>
              <h2 className="mt-1 text-[24px] font-black">무속·민속편 해금!</h2>
              <p className="mx-auto mt-2 max-w-[260px] text-[12px] font-bold leading-5 text-[#73808b]">
                {selectedDays}일 동안 미션 4개, 도감 보상, 제휴 쿠폰과 버스 패스가 활성화됐습니다.
              </p>
              <button onClick={onExplore} className="mt-6 h-12 w-full rounded-lg bg-[#f2693f] text-[14px] font-black text-white">
                민속 보물길 시작
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function MapFrame({
  title,
  locations,
  selectedId,
  onSelect,
  connectLocations = true,
  fill = false,
  className = "",
}: {
  title: string;
  locations: MapLocation[];
  selectedId?: string;
  onSelect?: (id: string) => void;
  connectLocations?: boolean;
  fill?: boolean;
  className?: string;
}) {
  return (
    <div title={title} className={`${fill ? "absolute inset-0" : "relative h-full"} min-h-0 overflow-hidden rounded-lg bg-[#b7e3ef] shadow-[0_16px_35px_rgba(255,111,15,0.12)] ${className}`}>
      <InteractiveMap locations={locations} selectedId={selectedId} onSelect={onSelect} connectLocations={connectLocations} />
    </div>
  );
}

function BottomNav({
  active,
  communityOpen,
  onChange,
  onCommunity,
}: {
  active: Tab;
  communityOpen: boolean;
  onChange: (tab: Tab) => void;
  onCommunity: () => void;
}) {
  const navItems: Array<{ id: Tab | "community"; label: string; icon: IconComponent }> = [
    tabs[0],
    { id: "community", label: "랭킹", icon: Trophy },
    ...tabs.slice(1),
  ];

  return (
    <nav className="relative z-[90] mx-3 my-1 grid h-14 min-w-0 grid-cols-5 overflow-hidden rounded-[18px] bg-[#212124] p-1 shadow-[0_10px_26px_rgba(31,91,183,0.24)]">
      {navItems.map((item) => {
        const Icon = item.icon;
        const selected = item.id === "community" ? communityOpen : !communityOpen && active === item.id;
        return (
          <button
            key={item.id}
            onClick={() => item.id === "community" ? onCommunity() : onChange(item.id)}
            className={`relative grid h-12 min-w-0 place-items-center content-center gap-0.5 rounded-lg text-[9px] font-black ${
              selected ? "bg-white text-[#212124] shadow-sm" : "text-white/64"
            }`}
            aria-current={selected ? "page" : undefined}
          >
            {selected && <span className="absolute top-0 h-1 w-5 rounded-full bg-[#f2693f]" />}
            <Icon size={selected ? 20 : 18} strokeWidth={selected ? 2.5 : 2} />
            {item.label}
          </button>
        );
      })}
    </nav>
  );
}
