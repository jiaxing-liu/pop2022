import { createContext, useContext, useEffect, type ReactNode } from "react";
import { IntlProvider, useIntl, type PrimitiveType } from "react-intl";

import rawEn from "./messages/en.json";
import zhHans from "./messages/zh-Hans.json";

const en: Record<string, string> = rawEn;

export const SUPPORTED_LOCALES = ["en", "zh-Hans"] as const;
export type AppLocale = (typeof SUPPORTED_LOCALES)[number];

const STORAGE_KEY = "openfusionlab.locale";
const catalogs: Record<AppLocale, Record<string, string>> = {
  en,
  "zh-Hans": zhHans,
};

interface LocaleContextValue {
  locale: AppLocale;
  path: (pathname: string, nextLocale?: AppLocale) => string;
}

const LocaleContext = createContext<LocaleContextValue | null>(null);

export function localeFromPath(pathname: string): AppLocale | null {
  const segment = pathname.split("/").filter(Boolean)[0];
  return SUPPORTED_LOCALES.find((item) => item === segment) ?? null;
}

export function preferredLocale(): AppLocale {
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    if (stored === "en" || stored === "zh-Hans") return stored;
  } catch {
    // Storage is an optional preference, never a routing dependency.
  }
  return navigator.language.toLowerCase().startsWith("zh") ? "zh-Hans" : "en";
}

export function localizedPath(pathname: string, locale: AppLocale): string {
  const parts = pathname.split("/").filter(Boolean);
  if (parts[0] === "en" || parts[0] === "zh-Hans") parts.shift();
  const suffix = parts.length ? `/${parts.join("/")}` : "";
  return `/${locale}${suffix}`;
}

export function LocaleBoundary({ locale, children }: { locale: AppLocale; children: ReactNode }) {
  useEffect(() => {
    document.documentElement.lang = locale;
    try { window.localStorage.setItem(STORAGE_KEY, locale); } catch { /* optional */ }
  }, [locale]);
  return (
    <IntlProvider locale={locale} defaultLocale="en" messages={catalogs[locale]} onError={(error) => {
      if (import.meta.env.DEV) console.error(error);
    }}>
      <LocaleContext.Provider value={{ locale, path: (pathname, next = locale) => localizedPath(pathname, next) }}>
        {children}
      </LocaleContext.Provider>
    </IntlProvider>
  );
}

export function useI18n() {
  const context = useContext(LocaleContext);
  const intl = useIntl();
  if (context === null) throw new Error("useI18n must be used inside LocaleBoundary");
  return {
    ...context,
    t: (id: string, values?: Record<string, PrimitiveType>) => intl.formatMessage(
      { id, defaultMessage: en[id] ?? id },
      values,
    ),
    number: intl.formatNumber,
  };
}
