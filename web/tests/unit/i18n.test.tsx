import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  LocaleBoundary,
  localeFromPath,
  localizedPath,
  useI18n,
} from "@/i18n";
import { initializationFailureCopy } from "@/i18n/boot";

function MessageProbe() {
  const { locale, t } = useI18n();
  return <p data-locale={locale}>{t("target.matching.count")}</p>;
}

describe("localized routing and catalogs", () => {
  it("detects canonical locales and preserves the route suffix", () => {
    expect(localeFromPath("/en/explorer")).toBe("en");
    expect(localeFromPath("/zh-Hans/formats")).toBe("zh-Hans");
    expect(localeFromPath("/explorer")).toBeNull();
    expect(localizedPath("/en/explorer", "zh-Hans")).toBe("/zh-Hans/explorer");
    expect(localizedPath("/zh-Hans/model", "en")).toBe("/en/model");
  });

  it("renders Simplified Chinese through the same message identity", () => {
    render(<LocaleBoundary locale="zh-Hans"><MessageProbe /></LocaleBoundary>);
    expect(screen.getByText("匹配点数量").getAttribute("data-locale")).toBe("zh-Hans");
    expect(document.documentElement.lang).toBe("zh-Hans");
  });

  it("localizes even the pre-provider initialization failure", () => {
    expect(initializationFailureCopy("/zh-Hans/explorer").heading).toBe(
      "OpenFusionLab 无法初始化",
    );
    expect(initializationFailureCopy("/en/explorer").heading).toBe(
      "OpenFusionLab could not initialize",
    );
  });
});
