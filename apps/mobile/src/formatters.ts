export const KOREAN_LOCALE = "ko-KR";
export const SEOUL_TIME_ZONE = "Asia/Seoul";

const koreanWonFormatter = new Intl.NumberFormat(KOREAN_LOCALE, {
  currency: "KRW",
  maximumFractionDigits: 0,
  minimumFractionDigits: 0,
  style: "currency",
});

const seoulDateFormatter = new Intl.DateTimeFormat(KOREAN_LOCALE, {
  day: "numeric",
  month: "numeric",
  timeZone: SEOUL_TIME_ZONE,
  weekday: "short",
  year: "numeric",
});

const formatPart = (
  parts: readonly Intl.DateTimeFormatPart[],
  type: Intl.DateTimeFormatPartTypes,
): string => parts.find((part) => part.type === type)?.value ?? "";

export const formatKrw = (amount: number): string =>
  koreanWonFormatter.format(Math.round(amount));

export const formatSeoulDate = (instant: Date): string => {
  const parts = seoulDateFormatter.formatToParts(instant);
  const year = formatPart(parts, "year");
  const month = formatPart(parts, "month");
  const day = formatPart(parts, "day");
  const weekday = formatPart(parts, "weekday");

  return `${year}년 ${month}월 ${day}일 (${weekday})`;
};
