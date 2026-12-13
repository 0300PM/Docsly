import { ref } from 'vue'

const localeCache = new Map<string, Intl.NumberFormat>()
const dateCache = new Map<string, Intl.DateTimeFormat>()
const relativeCache = new Map<string, Intl.RelativeTimeFormat>()

const memo = <T>(cache: Map<string, T>, key: string, create: () => T): T => {
  const cached = cache.get(key)
  if (cached) return cached
  const created = create()
  cache.set(key, created)
  return created
}

export const numberFormatter = (
  locale: string,
  options: Intl.NumberFormatOptions,
): Intl.NumberFormat =>
  memo(
    localeCache,
    `${locale}|${JSON.stringify(options)}`,
    () => new Intl.NumberFormat(locale, options),
  )

export const dateFormatter = (
  locale: string,
  options: Intl.DateTimeFormatOptions,
): Intl.DateTimeFormat =>
  memo(
    dateCache,
    `${locale}|${JSON.stringify(options)}`,
    () => new Intl.DateTimeFormat(locale, options),
  )

export const relativeFormatter = (locale: string): Intl.RelativeTimeFormat =>
  memo(relativeCache, locale, () => new Intl.RelativeTimeFormat(locale, { numeric: 'auto' }))

const nowTick = ref(Date.now())
let ticker: ReturnType<typeof setInterval> | null = null

const ensureTicker = (): void => {
  if (ticker) return
  ticker = setInterval(() => {
    nowTick.value = Date.now()
  }, 60_000)
}

export const useNow = () => {
  ensureTicker()
  return nowTick
}
